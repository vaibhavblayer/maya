"""Core ingestion functionality using existing LLM and prompt infrastructure."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple

import click
from rich.console import Console
from rich.panel import Panel

from maya.ai_tools import DerivedGenerator
from maya.ai_tools.transcribe import ImageTranscriber
from maya.core import repository, schemas
from maya.core.config import get_llm_config, get_ingestion_config
# Removed SQLite dependency - using Git-based storage
from maya.core.llm_service import LLMResponse
from maya.core.content.latex_templates import LaTeXTemplateEngine, TemplateContext
from maya.core.storage.git_directory import GitDirectoryManager
from maya.core.storage.git_integration import GitRepository
from maya.core.git_config import GitConfigLoader
from maya.llm.classify import classify_image


class IngestionError(Exception):
    """Base exception for ingestion errors."""
    pass


class ChatModeReporter:
    """Real-time chat mode reporter for LLM operations."""
    
    def __init__(self, console: Console, enabled: bool = True):
        self.console = console
        self.enabled = enabled
        self.llm_call_count = 0
        self.total_tokens = 0
    
    def report_llm_call(self, prompt_name: str, model: str, reasoning_effort: str = None):
        """Report LLM call start."""
        if not self.enabled:
            return
        
        self.llm_call_count += 1
        effort_text = f" (reasoning: {reasoning_effort})" if reasoning_effort else ""
        
        self.console.print(f"🧠 [cyan]LLM Call #{self.llm_call_count}[/cyan]: {prompt_name} → {model}{effort_text}")
    
    def report_llm_response(self, response: LLMResponse, show_content: bool = False):
        """Report LLM response with optional content visibility."""
        if not self.enabled:
            return
        
        if response.success:
            tokens = response.usage.get('total_tokens', 0) if response.usage else 0
            self.total_tokens += tokens
            
            reasoning_tokens = response.reasoning_tokens
            reasoning_text = f" (reasoning: {reasoning_tokens})" if reasoning_tokens else ""
            
            self.console.print(f"✅ [green]Response received[/green]: {tokens} tokens{reasoning_text}")
            
            if show_content and response.content:
                # Show first 200 chars of response
                preview = response.content[:200] + "..." if len(response.content) > 200 else response.content
                
                if response.parsed_data:
                    self.console.print("📊 [blue]Parsed JSON data available[/blue]")
                
                # Show content in a panel
                content_panel = Panel(
                    preview,
                    title="LLM Response Preview",
                    border_style="blue",
                    expand=False
                )
                self.console.print(content_panel)
        else:
            self.console.print(f"❌ [red]LLM call failed[/red]: {response.error_message}")
    
    def report_agentic_step(self, step_name: str, description: str):
        """Report agentic workflow step."""
        if not self.enabled:
            return
        
        self.console.print(f"🤖 [magenta]Agentic Step[/magenta]: {step_name}")
        self.console.print(f"   {description}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current statistics."""
        return {
            "llm_calls": self.llm_call_count,
            "total_tokens": self.total_tokens
        }


class IngestionWorkflow:
    """Core ingestion workflow using existing infrastructure."""

    def __init__(self):
        self.successes = 0
        self.failures = 0
        self.ingested_problems: List[str] = []
        self.llm_config = get_llm_config()
        self.ingestion_config = get_ingestion_config()


class GitBasedIngestionWorkflow:
    """Git-based ingestion workflow with LaTeX template generation."""

    def __init__(self, repo_path: Path):
        """
        Initialize Git-based ingestion workflow.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path)
        self.git_repo = GitRepository(repo_path)
        self.dir_manager = GitDirectoryManager(self.git_repo)
        self.template_engine = LaTeXTemplateEngine()
        self.config_loader = GitConfigLoader(repo_path)
        
        self.successes = 0
        self.failures = 0
        self.ingested_problems: List[str] = []
        self.llm_config = get_llm_config()
        self.ingestion_config = get_ingestion_config()
        
        # Ensure repository structure exists
        if not self.git_repo.is_git_repository():
            self.git_repo.init_repository()
        self.dir_manager.create_repository_structure()

    def ingest_image_with_templates(
        self,
        image_path: Path,
        *,
        subject_override: Optional[str] = None,
        chapter_override: Optional[str] = None,
        topics_override: Optional[List[str]] = None,
        difficulty_override: Optional[int] = None,
        problem_id: Optional[str] = None,
        interactive: Optional[bool] = None,
    ) -> Optional[str]:
        """
        Ingest a single image with classification, transcription, and template generation.

        Args:
            image_path: Path to the image file
            subject_override: Override subject classification
            chapter_override: Override chapter classification
            topics_override: Override topics classification
            difficulty_override: Override difficulty classification
            problem_id: Custom problem ID
            interactive: Whether to ask for user confirmation

        Returns:
            Problem ID if successful, None if failed
        """
        if interactive is None:
            interactive = self.ingestion_config.interactive_mode

        if not image_path.exists():
            click.secho(f"❌ Image not found: {image_path}", fg="red")
            return None

        click.secho(f"🔍 Processing image: {image_path.name}", fg="blue")

        # Step 1: Classify the image
        classification = {}
        if self.ingestion_config.auto_classify:
            click.echo("📊 Classifying image...")
            try:
                classification, usage = classify_image(
                    str(image_path),
                    model=self.llm_config.classification_model,
                    allowed_types=["mcq_single", "mcq_multi", "integer_type",
                                   "subjective", "assertion_reason", "match_type"],
                    reasoning_effort=self.llm_config.classification_effort,
                )

                click.secho(
                    f"✅ Classification complete (tokens: {usage.get('total_tokens', 0)})", fg="green")
                self._display_classification(classification)

            except Exception as e:
                click.secho(f"❌ Classification failed: {e}", fg="red")
                if interactive and not click.confirm("Continue without classification?"):
                    return None

        # Step 2: Resolve metadata
        final_metadata = self._resolve_metadata(
            classification,
            subject_override,
            chapter_override,
            topics_override,
            difficulty_override,
            interactive
        )

        if not final_metadata:
            click.secho("❌ Metadata resolution failed", fg="red")
            return None

        # Step 3: Transcribe the image
        transcription = {}
        if self.ingestion_config.auto_transcribe:
            click.echo("📝 Transcribing image to LaTeX...")
            try:
                transcriber = ImageTranscriber(
                    model=self.llm_config.transcription_model)

                problem_type = schemas.ProblemFormType(
                    final_metadata.get("type", "subjective"))
                transcription = transcriber.transcribe(
                    image_path, problem_type)

                click.secho("✅ Transcription complete", fg="green")
                self._display_transcription_preview(transcription)

            except Exception as e:
                click.secho(f"❌ Transcription failed: {e}", fg="red")
                if interactive and not click.confirm("Continue without transcription?"):
                    return None
                transcription = {
                    "problem_text": f"% Failed to transcribe {image_path.name}", 
                    "solution_text": None
                }
        else:
            transcription = {
                "problem_text": f"% Image: {image_path.name}", 
                "solution_text": None
            }

        # Step 4: Generate problem ID if not provided
        if not problem_id:
            problem_id = self._generate_problem_id(final_metadata["subject"])

        # Step 5: Create Git-based problem with templates
        return self._create_git_problem_with_templates(
            problem_id=problem_id,
            transcription=transcription,
            metadata=final_metadata,
            source_info=f"image:{image_path.name}",
            interactive=interactive,
        )

    def ingest_tex_with_templates(
        self,
        tex_path: Path,
        *,
        subject_override: Optional[str] = None,
        chapter_override: Optional[str] = None,
        topics_override: Optional[List[str]] = None,
        difficulty_override: Optional[int] = None,
        problem_id: Optional[str] = None,
        interactive: Optional[bool] = None,
    ) -> Optional[str]:
        """Ingest LaTeX file with template generation."""
        if interactive is None:
            interactive = self.ingestion_config.interactive_mode

        if not tex_path.exists():
            click.secho(f"❌ LaTeX file not found: {tex_path}", fg="red")
            return None

        click.secho(f"📝 Processing LaTeX: {tex_path.name}", fg="blue")

        # Read and parse LaTeX content
        try:
            tex_content = tex_path.read_text(encoding='utf-8')
            tex_metadata = self._parse_tex_metadata(tex_content)
            problem_text, solution_text = self._extract_problem_and_solution(tex_content)
        except Exception as e:
            click.secho(f"❌ Failed to read LaTeX file: {e}", fg="red")
            return None

        # Resolve metadata
        final_metadata = self._resolve_metadata(
            tex_metadata,
            subject_override,
            chapter_override,
            topics_override,
            difficulty_override,
            interactive
        )

        if not final_metadata:
            return None

        # Generate problem ID if not provided
        if not problem_id:
            problem_id = self._generate_problem_id(final_metadata["subject"])

        # Create transcription object
        transcription = {
            "problem_text": problem_text,
            "solution_text": solution_text,
            "type": final_metadata.get("type"),
        }

        # Create Git-based problem with templates
        return self._create_git_problem_with_templates(
            problem_id=problem_id,
            transcription=transcription,
            metadata=final_metadata,
            source_info=f"tex:{tex_path.name}",
            interactive=interactive,
        )

    def _create_git_problem_with_templates(
        self,
        problem_id: str,
        transcription: Dict[str, Any],
        metadata: Dict[str, Any],
        source_info: str,
        interactive: bool,
    ) -> Optional[str]:
        """
        Create Git-based problem with LaTeX template generation.
        
        This method creates the problem directory structure, generates LaTeX templates,
        and creates all necessary files for a canonical problem.
        """
        try:
            # Create problem directory
            problem_dir = self.dir_manager.create_canonical_problem_directory(problem_id)
            
            # Create template context
            context = TemplateContext(
                problem_id=problem_id,
                subject=metadata.get("subject", "Physics"),
                chapter=metadata.get("chapter", ""),
                topics=metadata.get("topics", []),
                difficulty=metadata.get("difficulty", 2),
                statement=transcription.get("problem_text", ""),
                solution=transcription.get("solution_text"),
                tags=metadata.get("tags", []),
                concepts=metadata.get("concepts", [])
            )
            
            # Generate LaTeX template with customization
            click.echo("🎨 Generating LaTeX template...")
            customization_config = self.config_loader.get_customization_config()
            latex_content = self._generate_customized_template(
                template_type="canonical",
                context=context,
                customization=customization_config
            )
            
            # Write problem.tex file
            problem_file = problem_dir / "problem.tex"
            problem_file.write_text(latex_content, encoding='utf-8')
            
            # Write metadata.yaml file
            metadata_content = self._generate_metadata_yaml(context, metadata, source_info)
            metadata_file = problem_dir / "metadata.yaml"
            metadata_file.write_text(metadata_content, encoding='utf-8')
            
            # Create assets directory if needed
            assets_dir = problem_dir / "assets"
            assets_dir.mkdir(exist_ok=True)
            
            click.secho(f"✅ Problem created with templates: {problem_id}", fg="green")
            click.echo(f"   📁 Directory: {problem_dir}")
            click.echo(f"   📄 LaTeX: {problem_file}")
            click.echo(f"   📋 Metadata: {metadata_file}")
            
            self.successes += 1
            self.ingested_problems.append(problem_id)
            
            return problem_id
            
        except Exception as e:
            click.secho(f"❌ Failed to create Git problem: {e}", fg="red")
            self.failures += 1
            return None

    def _generate_problem_id(self, subject: str) -> str:
        """Generate a unique problem ID based on subject."""
        import uuid
        
        # Map subject to prefix
        subject_prefixes = {
            "physics": "phy",
            "chemistry": "che", 
            "mathematics": "mat",
            "biology": "bio"
        }
        
        prefix = subject_prefixes.get(subject.lower(), "prb")
        unique_id = str(uuid.uuid4())[:8]  # Use first 8 chars of UUID
        
        return f"{prefix}_{unique_id}"

    def _generate_metadata_yaml(self, context: TemplateContext, metadata: Dict[str, Any], source_info: str) -> str:
        """Generate metadata.yaml content."""
        from datetime import datetime
        
        return f"""# Problem Metadata
problem_id: {context.problem_id}
type: canonical
subject: {context.subject.lower()}
chapter: "{context.chapter}"
topics:
{self._format_yaml_list(context.topics)}
difficulty: {context.difficulty}
tags:
{self._format_yaml_list(context.tags)}
concepts:
{self._format_yaml_list(context.concepts)}
created_at: "{datetime.now().isoformat()}"
created_by: "maya_git_ingest"
source_info: "{source_info}"
status: "draft"
"""

    def _format_yaml_list(self, items: Optional[List[str]]) -> str:
        """Format a list for YAML output."""
        if not items:
            return "  []"
        return "\n".join(f'  - "{item}"' for item in items)

    def _display_classification(self, classification: Dict[str, Any]) -> None:
        """Display classification results."""
        click.echo("📊 Classification Results:")
        click.echo(f"   Subject: {classification.get('subject', 'Unknown')}")
        click.echo(f"   Chapter: {classification.get('chapter', 'Unknown')}")
        click.echo(f"   Topics: {', '.join(classification.get('topics', []))}")
        click.echo(f"   Type: {classification.get('type', 'Unknown')}")
        click.echo(f"   Difficulty: {classification.get('difficulty', 'Unknown')}")
        click.echo(f"   Has Diagram: {classification.get('contains_diagram', False)}")

    def _display_transcription_preview(self, transcription: Dict[str, Any]) -> None:
        """Display transcription preview."""
        problem_text = transcription.get("problem_text", "")
        preview = problem_text[:200] + "..." if len(problem_text) > 200 else problem_text

        click.echo("📝 Transcription Preview:")
        click.echo(f"   Type: {transcription.get('type', 'Unknown')}")
        click.echo(f"   Problem: {preview}")
        if transcription.get("solution_text"):
            click.echo("   ✅ Solution included")
        else:
            click.echo("   ⚠️  No solution found")

    def _parse_tex_metadata(self, tex_content: str) -> Dict[str, Any]:
        """Parse metadata from LaTeX comments."""
        metadata = {}
        lines = tex_content.splitlines()

        for line in lines:
            if not line.startswith("%"):
                break
            try:
                key, value = line[1:].split(":", 1)
                key = key.strip().lower().replace(" ", "_")
                value = value.strip()

                if key in {"topics", "tags"}:
                    # Parse list format
                    if value.startswith("[") and value.endswith("]"):
                        value = value[1:-1]
                    items = [item.strip(" '\"") for item in value.split(",")]
                    metadata[key] = [item for item in items if item]
                else:
                    metadata[key] = value
            except ValueError:
                continue

        return metadata

    def _extract_problem_and_solution(self, tex_content: str) -> Tuple[str, Optional[str]]:
        """Extract problem text and solution from LaTeX content."""
        problem_text = tex_content
        solution_text = None

        if "\\begin{solution}" in tex_content:
            parts = tex_content.split("\\begin{solution}", 1)
            problem_text = parts[0].strip()

            if len(parts) > 1 and "\\end{solution}" in parts[1]:
                solution_text = parts[1].split("\\end{solution}")[0].strip()

        return problem_text, solution_text

    def _resolve_metadata(
        self,
        base_metadata: Dict[str, Any],
        subject_override: Optional[str],
        chapter_override: Optional[str],
        topics_override: Optional[List[str]],
        difficulty_override: Optional[int],
        interactive: bool,
    ) -> Optional[Dict[str, Any]]:
        """Resolve final metadata with overrides and user input."""
        # Start with base metadata
        final = dict(base_metadata)

        # Apply overrides
        if subject_override:
            final["subject"] = subject_override
        if chapter_override:
            final["chapter"] = chapter_override
        if topics_override:
            final["topics"] = topics_override
        if difficulty_override:
            final["difficulty"] = difficulty_override

        # Ensure required fields
        if not final.get("subject"):
            if interactive:
                final["subject"] = click.prompt("Subject", default="Physics")
            else:
                final["subject"] = "Physics"

        if not final.get("chapter"):
            if interactive:
                final["chapter"] = click.prompt("Chapter", default="")
            else:
                final["chapter"] = ""

        if not final.get("topics"):
            if interactive:
                topics_str = click.prompt("Topics (comma-separated)", default="")
                final["topics"] = [t.strip() for t in topics_str.split(",") if t.strip()]
            else:
                final["topics"] = []

        # Map difficulty
        difficulty = final.get("difficulty")
        if isinstance(difficulty, str):
            difficulty_map = {"easy": 1, "medium": 2, "hard": 3}
            final["difficulty"] = difficulty_map.get(difficulty.lower(), 2)
        elif not isinstance(difficulty, int):
            final["difficulty"] = 2

        # Map type
        problem_type = final.get("type", "subjective")
        type_map = {
            "mcq_sc": "mcq_single",
            "mcq": "mcq_single",
            "mcq_single": "mcq_single",
            "mcq_multi": "mcq_multi",
            "mcq_mc": "mcq_multi",
            "integer": "integer_type",
            "integer_type": "integer_type",
            "subjective": "subjective",
            "assertion_reason": "assertion_reason",
            "match": "match_type",
            "match_type": "match_type",
        }
        final["type"] = type_map.get(str(problem_type).lower(), "subjective")

        return final

    def create_derived_problem_with_templates(
        self,
        parent_id: str,
        problem_type: schemas.ProblemFormType,
        derived_data: Dict[str, Any],
        interactive: Optional[bool] = None,
    ) -> Optional[str]:
        """
        Create a derived problem with LaTeX template generation.
        
        Args:
            parent_id: ID of the parent canonical problem
            problem_type: Type of derived problem (MCQ, integer, etc.)
            derived_data: Data for the derived problem (statement, options, etc.)
            interactive: Whether to ask for user confirmation
            
        Returns:
            Derived problem ID if successful, None if failed
        """
        if interactive is None:
            interactive = self.ingestion_config.interactive_mode

        try:
            # Validate parent exists
            parent_dir = self.repo_path / "canonical" / parent_id
            if not parent_dir.exists():
                click.secho(f"❌ Parent problem not found: {parent_id}", fg="red")
                return None

            # Read parent metadata
            parent_metadata_file = parent_dir / "metadata.yaml"
            if parent_metadata_file.exists():
                import yaml
                with open(parent_metadata_file, 'r', encoding='utf-8') as f:
                    parent_metadata = yaml.safe_load(f)
            else:
                parent_metadata = {}

            # Create derived problem directory
            derived_id = f"{parent_id}_{problem_type.value}"
            derived_dir = self.dir_manager.create_derived_problem_directory(parent_id, problem_type.value)
            
            # Create template context
            context = TemplateContext(
                problem_id=derived_id,
                parent_id=parent_id,
                subject=derived_data.get("subject") or parent_metadata.get("subject", "Physics"),
                chapter=derived_data.get("chapter") or parent_metadata.get("chapter", ""),
                topics=derived_data.get("topics") or parent_metadata.get("topics", []),
                difficulty=derived_data.get("difficulty") or parent_metadata.get("difficulty", 2),
                statement=derived_data.get("statement", ""),
                solution=derived_data.get("solution"),
                tags=derived_data.get("tags") or parent_metadata.get("tags", []),
                concepts=derived_data.get("concepts") or parent_metadata.get("concepts", []),
                options=derived_data.get("options"),
                correct_answer=derived_data.get("correct_answer"),
                answer_data=derived_data.get("answer_data")
            )
            
            # Generate LaTeX template for derived problem
            click.echo(f"🎨 Generating {problem_type.value} template...")
            customization_config = self.config_loader.get_customization_config()
            latex_content = self._generate_customized_template(
                template_type="derived",
                context=context,
                customization=customization_config,
                problem_type=problem_type
            )
            
            # Write problem.tex file
            problem_file = derived_dir / "problem.tex"
            problem_file.write_text(latex_content, encoding='utf-8')
            
            # Write metadata.yaml file
            metadata_content = self._generate_derived_metadata_yaml(context, derived_data, parent_metadata)
            metadata_file = derived_dir / "metadata.yaml"
            metadata_file.write_text(metadata_content, encoding='utf-8')
            
            # Write parent.yaml file
            parent_content = self._generate_parent_yaml(parent_id, "derived", problem_type.value)
            parent_file = derived_dir / "parent.yaml"
            parent_file.write_text(parent_content, encoding='utf-8')
            
            # Create assets directory if needed
            assets_dir = derived_dir / "assets"
            assets_dir.mkdir(exist_ok=True)
            
            click.secho(f"✅ Derived problem created: {derived_id}", fg="green")
            click.echo(f"   📁 Directory: {derived_dir}")
            click.echo(f"   📄 LaTeX: {problem_file}")
            click.echo(f"   📋 Metadata: {metadata_file}")
            click.echo(f"   🔗 Parent: {parent_file}")
            
            self.successes += 1
            self.ingested_problems.append(derived_id)
            
            return derived_id
            
        except Exception as e:
            click.secho(f"❌ Failed to create derived problem: {e}", fg="red")
            self.failures += 1
            return None

    def _generate_derived_metadata_yaml(
        self, 
        context: TemplateContext, 
        derived_data: Dict[str, Any],
        parent_metadata: Dict[str, Any]
    ) -> str:
        """Generate metadata.yaml content for derived problems."""
        from datetime import datetime
        
        return f"""# Derived Problem Metadata
problem_id: {context.problem_id}
type: derived
parent_id: {context.parent_id}
derived_type: {context.problem_id.split('_')[-1]}
subject: {context.subject.lower()}
chapter: "{context.chapter}"
topics:
{self._format_yaml_list(context.topics)}
difficulty: {context.difficulty}
tags:
{self._format_yaml_list(context.tags)}
concepts:
{self._format_yaml_list(context.concepts)}
created_at: "{datetime.now().isoformat()}"
created_by: "maya_git_derive"
generation_model: "{self.llm_config.generation_model}"
status: "draft"
"""

    def _generate_parent_yaml(self, parent_id: str, relationship_type: str, subtype: str) -> str:
        """Generate parent.yaml content."""
        from datetime import datetime
        
        return f"""# Parent Relationship Metadata
parent_id: {parent_id}
relationship_type: {relationship_type}
{relationship_type}_type: {subtype}
generation_timestamp: "{datetime.now().isoformat()}"
generation_model: "{self.llm_config.generation_model}"
"""

    def create_variant_problem_with_templates(
        self,
        parent_id: str,
        strategy: str,
        variant_data: Dict[str, Any],
        interactive: Optional[bool] = None,
    ) -> Optional[str]:
        """
        Create a variant problem with LaTeX template generation.
        
        Args:
            parent_id: ID of the parent problem (canonical or derived)
            strategy: Variant generation strategy (numerical, conceptual, context)
            variant_data: Data for the variant problem
            interactive: Whether to ask for user confirmation
            
        Returns:
            Variant problem ID if successful, None if failed
        """
        if interactive is None:
            interactive = self.ingestion_config.interactive_mode

        try:
            # Validate parent exists (check both canonical and derived)
            parent_dir = None
            for parent_type in ["canonical", "derived"]:
                potential_dir = self.repo_path / parent_type / parent_id
                if potential_dir.exists():
                    parent_dir = potential_dir
                    break
            
            if not parent_dir:
                click.secho(f"❌ Parent problem not found: {parent_id}", fg="red")
                return None

            # Read parent metadata
            parent_metadata_file = parent_dir / "metadata.yaml"
            if parent_metadata_file.exists():
                import yaml
                with open(parent_metadata_file, 'r', encoding='utf-8') as f:
                    parent_metadata = yaml.safe_load(f)
            else:
                parent_metadata = {}

            # Get next variant number
            variant_number = self.dir_manager.get_next_variant_number(parent_id)
            variant_id = f"{parent_id}_var_{variant_number:03d}"
            
            # Create variant problem directory
            variant_dir = self.dir_manager.create_variant_problem_directory(parent_id, variant_number)
            
            # Create template context
            context = TemplateContext(
                problem_id=variant_id,
                parent_id=parent_id,
                variant_strategy=strategy,
                subject=variant_data.get("subject") or parent_metadata.get("subject", "Physics"),
                chapter=variant_data.get("chapter") or parent_metadata.get("chapter", ""),
                topics=variant_data.get("topics") or parent_metadata.get("topics", []),
                difficulty=variant_data.get("difficulty") or parent_metadata.get("difficulty", 2),
                statement=variant_data.get("statement", ""),
                solution=variant_data.get("solution"),
                tags=variant_data.get("tags") or parent_metadata.get("tags", []),
                concepts=variant_data.get("concepts") or parent_metadata.get("concepts", []),
                options=variant_data.get("options"),
                correct_answer=variant_data.get("correct_answer"),
                answer_data=variant_data.get("answer_data")
            )
            
            # Generate LaTeX template for variant problem
            click.echo(f"🎨 Generating {strategy} variant template...")
            customization_config = self.config_loader.get_customization_config()
            variant_config = self.config_loader.get_variant_config(strategy)
            latex_content = self._generate_customized_template(
                template_type="variant",
                context=context,
                customization=customization_config,
                strategy=strategy,
                variant_config=variant_config
            )
            
            # Write problem.tex file
            problem_file = variant_dir / "problem.tex"
            problem_file.write_text(latex_content, encoding='utf-8')
            
            # Write metadata.yaml file
            metadata_content = self._generate_variant_metadata_yaml(context, variant_data, parent_metadata)
            metadata_file = variant_dir / "metadata.yaml"
            metadata_file.write_text(metadata_content, encoding='utf-8')
            
            # Write parent.yaml file
            parent_content = self._generate_parent_yaml(parent_id, "variant", strategy)
            parent_file = variant_dir / "parent.yaml"
            parent_file.write_text(parent_content, encoding='utf-8')
            
            # Create assets directory if needed
            assets_dir = variant_dir / "assets"
            assets_dir.mkdir(exist_ok=True)
            
            click.secho(f"✅ Variant problem created: {variant_id}", fg="green")
            click.echo(f"   📁 Directory: {variant_dir}")
            click.echo(f"   📄 LaTeX: {problem_file}")
            click.echo(f"   📋 Metadata: {metadata_file}")
            click.echo(f"   🔗 Parent: {parent_file}")
            click.echo(f"   🎯 Strategy: {strategy}")
            
            self.successes += 1
            self.ingested_problems.append(variant_id)
            
            return variant_id
            
        except Exception as e:
            click.secho(f"❌ Failed to create variant problem: {e}", fg="red")
            self.failures += 1
            return None

    def create_multiple_variants(
        self,
        parent_id: str,
        strategies: List[str],
        base_variant_data: Dict[str, Any],
        count_per_strategy: int = 1,
        interactive: Optional[bool] = None,
    ) -> List[str]:
        """
        Create multiple variant problems from a single parent.
        
        Args:
            parent_id: ID of the parent problem
            strategies: List of variant strategies to use
            base_variant_data: Base data for variant problems
            count_per_strategy: Number of variants to create per strategy
            interactive: Whether to ask for user confirmation
            
        Returns:
            List of created variant problem IDs
        """
        created_variants = []
        
        for strategy in strategies:
            for i in range(count_per_strategy):
                click.echo(f"\n🔄 Creating {strategy} variant #{i+1} from {parent_id}...")
                
                # Customize data for specific strategy
                variant_data = dict(base_variant_data)
                variant_data = self._customize_variant_data_for_strategy(variant_data, strategy)
                
                variant_id = self.create_variant_problem_with_templates(
                    parent_id=parent_id,
                    strategy=strategy,
                    variant_data=variant_data,
                    interactive=interactive
                )
                
                if variant_id:
                    created_variants.append(variant_id)
        
        return created_variants

    def _customize_variant_data_for_strategy(
        self, 
        base_data: Dict[str, Any], 
        strategy: str
    ) -> Dict[str, Any]:
        """
        Customize variant data based on strategy.
        
        This method adds strategy-specific guidance and placeholders
        for different variant generation strategies.
        """
        data = dict(base_data)
        
        if strategy == "numerical":
            # Add numerical variant guidance
            if not data.get("statement"):
                data["statement"] = "% Modify numerical values by 20-50% from parent problem"
            if not data.get("solution"):
                data["solution"] = "% Update solution with new numerical values"
                
        elif strategy == "conceptual":
            # Add conceptual variant guidance
            if not data.get("statement"):
                data["statement"] = "% Focus on conceptual understanding, reduce calculations"
            if not data.get("solution"):
                data["solution"] = "% Emphasize conceptual reasoning over numerical computation"
                
        elif strategy == "context":
            # Add context variant guidance
            if not data.get("statement"):
                data["statement"] = "% Apply same concepts in different real-world context"
            if not data.get("solution"):
                data["solution"] = "% Adapt solution approach to new context"
                
        elif strategy == "calculus":
            # Add calculus variant guidance
            if not data.get("statement"):
                data["statement"] = "% Add calculus-based approach to the problem"
            if not data.get("solution"):
                data["solution"] = "% Show calculus-based derivation and solution"
        
        return data

    def _generate_variant_metadata_yaml(
        self, 
        context: TemplateContext, 
        variant_data: Dict[str, Any],
        parent_metadata: Dict[str, Any]
    ) -> str:
        """Generate metadata.yaml content for variant problems."""
        from datetime import datetime
        
        return f"""# Variant Problem Metadata
problem_id: {context.problem_id}
type: variant
parent_id: {context.parent_id}
variant_strategy: {context.variant_strategy}
variant_number: {int(context.problem_id.split('_var_')[1])}
subject: {context.subject.lower()}
chapter: "{context.chapter}"
topics:
{self._format_yaml_list(context.topics)}
difficulty: {context.difficulty}
tags:
{self._format_yaml_list(context.tags)}
concepts:
{self._format_yaml_list(context.concepts)}
created_at: "{datetime.now().isoformat()}"
created_by: "maya_git_variant"
generation_model: "{self.llm_config.generation_model}"
status: "draft"
"""

    def _generate_customized_template(
        self,
        template_type: str,
        context: TemplateContext,
        customization: Any,
        problem_type: Optional[schemas.ProblemFormType] = None,
        strategy: Optional[str] = None,
        variant_config: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate a customized LaTeX template based on configuration.
        
        Args:
            template_type: Type of template (canonical, derived, variant)
            context: Template context
            customization: Customization configuration
            problem_type: Problem type for derived problems
            strategy: Strategy for variant problems
            variant_config: Variant-specific configuration
            
        Returns:
            Customized LaTeX template content
        """
        # Generate base template
        if template_type == "canonical":
            base_template = self.template_engine.generate_canonical_template(context)
        elif template_type == "derived" and problem_type:
            base_template = self.template_engine.generate_derived_template(problem_type, context)
        elif template_type == "variant" and strategy:
            base_template = self.template_engine.generate_variant_template(strategy, context)
        else:
            base_template = self.template_engine.generate_canonical_template(context)
        
        # Apply customizations
        customized_template = self._apply_template_customizations(
            base_template, context, customization, variant_config
        )
        
        return customized_template

    def _apply_template_customizations(
        self,
        template: str,
        context: TemplateContext,
        customization: Any,
        variant_config: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Apply customization options to a template.
        
        Args:
            template: Base template content
            context: Template context
            customization: Customization configuration
            variant_config: Variant-specific configuration
            
        Returns:
            Customized template content
        """
        customized = template
        
        # Apply header customizations
        if hasattr(customization, 'header'):
            customized = self._apply_header_customizations(customized, context, customization.header)
        
        # Apply formatting customizations
        if hasattr(customization, 'formatting'):
            customized = self._apply_formatting_customizations(customized, customization.formatting)
        
        # Apply placeholder customizations
        if hasattr(customization, 'placeholders'):
            customized = self._apply_placeholder_customizations(customized, customization.placeholders)
        
        # Apply variant-specific customizations
        if variant_config:
            customized = self._apply_variant_customizations(customized, variant_config)
        
        return customized

    def _apply_header_customizations(self, template: str, context: TemplateContext, header_config: Any) -> str:
        """Apply header customization options."""
        lines = template.split('\n')
        header_lines = []
        
        # Add custom header text if specified
        if hasattr(header_config, 'custom_header_text') and header_config.custom_header_text:
            header_lines.append(f"% {header_config.custom_header_text}")
        
        # Add metadata comments based on configuration
        if hasattr(header_config, 'include_metadata_comments') and header_config.include_metadata_comments:
            if hasattr(header_config, 'include_problem_id') and header_config.include_problem_id:
                header_lines.append(f"% Problem ID: {context.problem_id}")
            
            if hasattr(header_config, 'include_parent_reference') and header_config.include_parent_reference and context.parent_id:
                header_lines.append(f"% Parent: {context.parent_id}")
            
            if hasattr(header_config, 'include_creation_date') and header_config.include_creation_date:
                from datetime import datetime
                header_lines.append(f"% Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Insert header lines at the beginning
        if header_lines:
            # Find where to insert (after any existing header comments)
            insert_index = 0
            for i, line in enumerate(lines):
                if line.startswith('%'):
                    insert_index = i + 1
                else:
                    break
            
            # Insert header lines
            lines[insert_index:insert_index] = header_lines
        
        return '\n'.join(lines)

    def _apply_formatting_customizations(self, template: str, formatting_config: Any) -> str:
        """Apply formatting customization options."""
        customized = template
        
        # Replace solution environment if customized
        if hasattr(formatting_config, 'solution_environment'):
            default_env = "solution"
            custom_env = formatting_config.solution_environment
            if custom_env != default_env:
                customized = customized.replace(f"\\begin{{{default_env}}}", f"\\begin{{{custom_env}}}")
                customized = customized.replace(f"\\end{{{default_env}}}", f"\\end{{{custom_env}}}")
        
        # Replace answer command if customized
        if hasattr(formatting_config, 'answer_command'):
            default_cmd = "\\ans"
            custom_cmd = formatting_config.answer_command
            if custom_cmd != default_cmd:
                customized = customized.replace(default_cmd, custom_cmd)
        
        # Replace options environment and label format
        if hasattr(formatting_config, 'options_environment') and hasattr(formatting_config, 'options_label_format'):
            default_env = "enumerate"
            default_label = "(\\alph*)"
            custom_env = formatting_config.options_environment
            custom_label = formatting_config.options_label_format
            
            if custom_env != default_env or custom_label != default_label:
                old_pattern = f"\\begin{{{default_env}}}[label={default_label}]"
                new_pattern = f"\\begin{{{custom_env}}}[label={custom_label}]"
                customized = customized.replace(old_pattern, new_pattern)
                customized = customized.replace(f"\\end{{{default_env}}}", f"\\end{{{custom_env}}}")
        
        return customized

    def _apply_placeholder_customizations(self, template: str, placeholders_config: Any) -> str:
        """Apply placeholder customization options."""
        customized = template
        
        # Replace default placeholders with customized ones
        if hasattr(placeholders_config, 'default_statement'):
            customized = customized.replace("% Problem statement to be added", placeholders_config.default_statement)
        
        if hasattr(placeholders_config, 'default_solution'):
            customized = customized.replace("% Solution to be added", placeholders_config.default_solution)
        
        if hasattr(placeholders_config, 'default_answer_value'):
            customized = customized.replace("{{answer_value}}", placeholders_config.default_answer_value)
        
        if hasattr(placeholders_config, 'default_answer_unit'):
            customized = customized.replace("{{answer_unit}}", placeholders_config.default_answer_unit)
        
        return customized

    def _apply_variant_customizations(self, template: str, variant_config: Dict[str, Any]) -> str:
        """Apply variant-specific customization options."""
        customized = template
        
        # Add variant-specific guidance comments
        if "value_change_range" in variant_config:
            range_min, range_max = variant_config["value_change_range"]
            guidance = f"% Modify numerical values by {int(range_min*100)}-{int(range_max*100)}% from parent"
            customized = guidance + "\n" + customized
        
        if variant_config.get("remove_calculations", False):
            guidance = "% Focus on conceptual understanding, minimize calculations"
            customized = guidance + "\n" + customized
        
        if variant_config.get("preserve_math_relationships", False):
            guidance = "% Preserve mathematical relationships while changing context"
            customized = guidance + "\n" + customized
        
        return customized


class IngestionWorkflow:
    """Core ingestion workflow using existing infrastructure."""

    def __init__(self):
        self.successes = 0
        self.failures = 0
        self.ingested_problems: List[str] = []
        self.llm_config = get_llm_config()
        self.ingestion_config = get_ingestion_config()

    def ingest_image(
        self,
        image_path: Path,
        *,
        subject_override: Optional[str] = None,
        chapter_override: Optional[str] = None,
        topics_override: Optional[List[str]] = None,
        difficulty_override: Optional[int] = None,
        problem_id: Optional[str] = None,
        interactive: Optional[bool] = None,
    ) -> Optional[str]:
        """Ingest a single image with classification and transcription.

        Args:
            image_path: Path to the image file
            subject_override: Override subject classification
            chapter_override: Override chapter classification
            topics_override: Override topics classification
            difficulty_override: Override difficulty classification
            problem_id: Custom problem ID
            interactive: Whether to ask for user confirmation (uses config default if None)

        Returns:
            Problem ID if successful, None if failed
        """
        if interactive is None:
            interactive = self.ingestion_config.interactive_mode

        if not image_path.exists():
            click.secho(f"❌ Image not found: {image_path}", fg="red")
            return None

        click.secho(f"🔍 Processing image: {image_path.name}", fg="blue")

        # Step 1: Classify the image
        classification = {}
        if self.ingestion_config.auto_classify:
            click.echo("📊 Classifying image...")
            try:
                classification, usage = classify_image(
                    str(image_path),
                    model=self.llm_config.classification_model,
                    allowed_types=["mcq_single", "mcq_multi", "integer_type",
                                   "subjective", "assertion_reason", "match_type"],
                    reasoning_effort=self.llm_config.classification_effort,
                )

                click.secho(
                    f"✅ Classification complete (tokens: {usage.get('total_tokens', 0)})", fg="green")
                self._display_classification(classification)

            except Exception as e:
                click.secho(f"❌ Classification failed: {e}", fg="red")
                if interactive and not click.confirm("Continue without classification?"):
                    return None

        # Step 2: Resolve metadata
        final_metadata = self._resolve_metadata(
            classification,
            subject_override,
            chapter_override,
            topics_override,
            difficulty_override,
            interactive
        )

        if not final_metadata:
            click.secho("❌ Metadata resolution failed", fg="red")
            return None

        # Step 3: Transcribe the image
        transcription = {}
        if self.ingestion_config.auto_transcribe:
            click.echo("📝 Transcribing image to LaTeX...")
            try:
                transcriber = ImageTranscriber(
                    model=self.llm_config.transcription_model)

                # Use classified type for transcription
                problem_type = schemas.ProblemFormType(
                    final_metadata.get("type", "subjective"))
                transcription = transcriber.transcribe(
                    image_path, problem_type)

                click.secho("✅ Transcription complete", fg="green")
                self._display_transcription_preview(transcription)

            except Exception as e:
                click.secho(f"❌ Transcription failed: {e}", fg="red")
                if interactive and not click.confirm("Continue without transcription?"):
                    return None
                transcription = {
                    "problem_text": f"% Failed to transcribe {image_path.name}", "solution_text": None}
        else:
            transcription = {
                "problem_text": f"% Image: {image_path.name}", "solution_text": None}

        # Step 4: Create and save problem
        return self._create_and_save_problem(
            transcription=transcription,
            metadata=final_metadata,
            problem_id=problem_id,
            source_info=f"image:{image_path.name}",
            interactive=interactive,
        )

    def ingest_image_and_tex(
        self,
        image_path: Path,
        tex_path: Path,
        *,
        subject_override: Optional[str] = None,
        chapter_override: Optional[str] = None,
        topics_override: Optional[List[str]] = None,
        difficulty_override: Optional[int] = None,
        problem_id: Optional[str] = None,
        interactive: Optional[bool] = None,
    ) -> Optional[str]:
        """Ingest image and LaTeX file together."""
        if interactive is None:
            interactive = self.ingestion_config.interactive_mode

        if not image_path.exists():
            click.secho(f"❌ Image not found: {image_path}", fg="red")
            return None

        if not tex_path.exists():
            click.secho(f"❌ LaTeX file not found: {tex_path}", fg="red")
            return None

        click.secho(
            f"🔍 Processing: {image_path.name} + {tex_path.name}", fg="blue")

        # Step 1: Read LaTeX content
        try:
            tex_content = tex_path.read_text(encoding='utf-8')
            tex_metadata = self._parse_tex_metadata(tex_content)

            # Extract problem and solution
            problem_text, solution_text = self._extract_problem_and_solution(
                tex_content)

        except Exception as e:
            click.secho(f"❌ Failed to read LaTeX file: {e}", fg="red")
            return None

        # Step 2: Classify image for additional metadata
        classification = {}
        if self.ingestion_config.auto_classify and image_path.exists():
            click.echo("📊 Classifying image for metadata...")
            try:
                classification, usage = classify_image(
                    str(image_path),
                    model=self.llm_config.classification_model,
                    allowed_types=["mcq_single", "mcq_multi", "integer_type",
                                   "subjective", "assertion_reason", "match_type"],
                    reasoning_effort=self.llm_config.classification_effort,
                )
                click.secho(
                    f"✅ Classification complete (tokens: {usage.get('total_tokens', 0)})", fg="green")
                self._display_classification(classification)

            except Exception as e:
                click.secho(f"⚠️  Classification failed: {e}", fg="yellow")

        # Step 3: Merge metadata sources
        final_metadata = self._merge_metadata_sources(
            tex_metadata,
            classification,
            subject_override,
            chapter_override,
            topics_override,
            difficulty_override,
            interactive
        )

        if not final_metadata:
            return None

        # Step 4: Create transcription object
        transcription = {
            "problem_text": problem_text,
            "solution_text": solution_text,
            "type": final_metadata.get("type"),
        }

        # Step 5: Create and save problem
        return self._create_and_save_problem(
            transcription=transcription,
            metadata=final_metadata,
            problem_id=problem_id,
            source_info=f"image+tex:{image_path.name}+{tex_path.name}",
            interactive=interactive,
        )

    def ingest_tex(
        self,
        tex_path: Path,
        *,
        subject_override: Optional[str] = None,
        chapter_override: Optional[str] = None,
        topics_override: Optional[List[str]] = None,
        difficulty_override: Optional[int] = None,
        problem_id: Optional[str] = None,
        interactive: Optional[bool] = None,
    ) -> Optional[str]:
        """Ingest LaTeX file only."""
        if interactive is None:
            interactive = self.ingestion_config.interactive_mode

        if not tex_path.exists():
            click.secho(f"❌ LaTeX file not found: {tex_path}", fg="red")
            return None

        click.secho(f"📝 Processing LaTeX: {tex_path.name}", fg="blue")

        # Read and parse LaTeX content
        try:
            tex_content = tex_path.read_text(encoding='utf-8')
            tex_metadata = self._parse_tex_metadata(tex_content)

            # Extract problem and solution
            problem_text, solution_text = self._extract_problem_and_solution(
                tex_content)

        except Exception as e:
            click.secho(f"❌ Failed to read LaTeX file: {e}", fg="red")
            return None

        # Resolve metadata
        final_metadata = self._resolve_metadata(
            tex_metadata,
            subject_override,
            chapter_override,
            topics_override,
            difficulty_override,
            interactive
        )

        if not final_metadata:
            return None

        # Create transcription object
        transcription = {
            "problem_text": problem_text,
            "solution_text": solution_text,
            "type": final_metadata.get("type"),
        }

        # Create and save problem
        return self._create_and_save_problem(
            transcription=transcription,
            metadata=final_metadata,
            problem_id=problem_id,
            source_info=f"tex:{tex_path.name}",
            interactive=interactive,
        )

    def ask_for_variants(self, problem_ids: List[str], interactive: Optional[bool] = None) -> None:
        """Ask user if they want to generate variants for ingested problems."""
        if interactive is None:
            interactive = self.ingestion_config.interactive_mode

        if not problem_ids or not interactive:
            return

        click.echo(f"\n🎯 Successfully ingested {len(problem_ids)} problems:")
        for pid in problem_ids:
            click.echo(f"   • {pid}")

        if not click.confirm("\n🔄 Would you like to generate variants for these problems?"):
            return

        # Ask which variant types to generate
        variant_types = []
        available_types = [
            ("mcq_single", "Multiple Choice (Single Correct)"),
            ("mcq_multi", "Multiple Choice (Multiple Correct)"),
            ("integer_type", "Integer Type"),
            ("assertion_reason", "Assertion-Reason"),
            ("match_type", "Match the Following"),
        ]

        click.echo("\n📝 Select variant types to generate:")
        for code, description in available_types:
            if click.confirm(f"   Generate {description}?"):
                variant_types.append(code)

        if not variant_types:
            click.echo("No variants selected.")
            return

        # Generate variants
        generator = DerivedGenerator(model=self.llm_config.generation_model)

        for problem_id in problem_ids:
            click.echo(f"\n🔄 Generating variants for {problem_id}...")

            for variant_type in variant_types:
                try:
                    result = generator.generate(
                        problem_id,
                        schemas.ProblemFormType(variant_type),
                        status=schemas.DerivedProblemStatus.DRAFT,
                    )

                    click.secho(
                        f"   ✅ {variant_type} v{result.version} "
                        f"(tokens: {result.usage.get('total_tokens', 0)})",
                        fg="green"
                    )

                except Exception as e:
                    click.secho(f"   ❌ {variant_type} failed: {e}", fg="red")

    def generate_auto_variants(self, problem_ids: List[str], variant_types: List[str] = None) -> None:
        """Auto-generate variants without user interaction."""
        if not problem_ids:
            return

        if variant_types is None:
            variant_types = ["mcq_single", "integer_type"]

        click.echo(
            f"🔄 Auto-generating variants for {len(problem_ids)} problems...")

        generator = DerivedGenerator(model=self.llm_config.generation_model)

        for problem_id in problem_ids:
            for variant_type in variant_types:
                try:
                    result = generator.generate(
                        problem_id,
                        schemas.ProblemFormType(variant_type),
                        status=schemas.DerivedProblemStatus.DRAFT,
                    )
                    click.secho(
                        f"   ✅ {problem_id} {variant_type} v{result.version}", fg="green")
                except Exception as e:
                    click.secho(
                        f"   ❌ {problem_id} {variant_type} failed: {e}", fg="red")

    def _display_classification(self, classification: Dict[str, Any]) -> None:
        """Display classification results."""
        click.echo("📊 Classification Results:")
        click.echo(f"   Subject: {classification.get('subject', 'Unknown')}")
        click.echo(f"   Chapter: {classification.get('chapter', 'Unknown')}")
        click.echo(f"   Topics: {', '.join(classification.get('topics', []))}")
        click.echo(f"   Type: {classification.get('type', 'Unknown')}")
        click.echo(
            f"   Difficulty: {classification.get('difficulty', 'Unknown')}")
        click.echo(
            f"   Has Diagram: {classification.get('contains_diagram', False)}")

    def _display_transcription_preview(self, transcription: Dict[str, Any]) -> None:
        """Display transcription preview."""
        problem_text = transcription.get("problem_text", "")
        preview = problem_text[:200] + \
            "..." if len(problem_text) > 200 else problem_text

        click.echo("📝 Transcription Preview:")
        click.echo(f"   Type: {transcription.get('type', 'Unknown')}")
        click.echo(f"   Problem: {preview}")
        if transcription.get("solution_text"):
            click.echo("   ✅ Solution included")
        else:
            click.echo("   ⚠️  No solution found")

    def _parse_tex_metadata(self, tex_content: str) -> Dict[str, Any]:
        """Parse metadata from LaTeX comments."""
        metadata = {}
        lines = tex_content.splitlines()

        for line in lines:
            if not line.startswith("%"):
                break
            try:
                key, value = line[1:].split(":", 1)
                key = key.strip().lower().replace(" ", "_")
                value = value.strip()

                if key in {"topics", "tags"}:
                    # Parse list format
                    if value.startswith("[") and value.endswith("]"):
                        value = value[1:-1]
                    items = [item.strip(" '\"") for item in value.split(",")]
                    metadata[key] = [item for item in items if item]
                else:
                    metadata[key] = value
            except ValueError:
                continue

        return metadata

    def _extract_problem_and_solution(self, tex_content: str) -> Tuple[str, Optional[str]]:
        """Extract problem text and solution from LaTeX content."""
        problem_text = tex_content
        solution_text = None

        if "\\begin{solution}" in tex_content:
            parts = tex_content.split("\\begin{solution}", 1)
            problem_text = parts[0].strip()

            if len(parts) > 1 and "\\end{solution}" in parts[1]:
                solution_text = parts[1].split("\\end{solution}")[0].strip()

        return problem_text, solution_text

    def _resolve_metadata(
        self,
        base_metadata: Dict[str, Any],
        subject_override: Optional[str],
        chapter_override: Optional[str],
        topics_override: Optional[List[str]],
        difficulty_override: Optional[int],
        interactive: bool,
    ) -> Optional[Dict[str, Any]]:
        """Resolve final metadata with overrides and user input."""

        # Start with base metadata
        final = dict(base_metadata)

        # Apply overrides
        if subject_override:
            final["subject"] = subject_override
        if chapter_override:
            final["chapter"] = chapter_override
        if topics_override:
            final["topics"] = topics_override
        if difficulty_override:
            final["difficulty"] = difficulty_override

        # Ensure required fields
        if not final.get("subject"):
            if interactive:
                final["subject"] = click.prompt("Subject", default="Physics")
            else:
                final["subject"] = "Physics"

        if not final.get("chapter"):
            if interactive:
                final["chapter"] = click.prompt("Chapter", default="")
            else:
                final["chapter"] = ""

        if not final.get("topics"):
            if interactive:
                topics_str = click.prompt(
                    "Topics (comma-separated)", default="")
                final["topics"] = [t.strip()
                                   for t in topics_str.split(",") if t.strip()]
            else:
                final["topics"] = []

        # Map difficulty
        difficulty = final.get("difficulty")
        if isinstance(difficulty, str):
            difficulty_map = {"easy": 1, "medium": 2, "hard": 3}
            final["difficulty"] = difficulty_map.get(difficulty.lower(), 2)
        elif not isinstance(difficulty, int):
            final["difficulty"] = 2

        # Map type
        problem_type = final.get("type", "subjective")
        type_map = {
            "mcq_sc": "mcq_single",
            "mcq": "mcq_single",
            "mcq_single": "mcq_single",
            "mcq_multi": "mcq_multi",
            "mcq_mc": "mcq_multi",
            "integer": "integer_type",
            "integer_type": "integer_type",
            "subjective": "subjective",
            "assertion_reason": "assertion_reason",
            "match": "match_type",
            "match_type": "match_type",
        }
        final["type"] = type_map.get(str(problem_type).lower(), "subjective")

        return final

    def _merge_metadata_sources(
        self,
        tex_metadata: Dict[str, Any],
        classification: Dict[str, Any],
        subject_override: Optional[str],
        chapter_override: Optional[str],
        topics_override: Optional[List[str]],
        difficulty_override: Optional[int],
        interactive: bool,
    ) -> Optional[Dict[str, Any]]:
        """Merge metadata from multiple sources."""

        # Priority: overrides > tex metadata > classification
        merged = {}

        # Subject
        merged["subject"] = (
            subject_override or
            tex_metadata.get("subject") or
            classification.get("subject") or
            "Physics"
        )

        # Chapter
        merged["chapter"] = (
            chapter_override or
            tex_metadata.get("chapter") or
            classification.get("chapter") or
            ""
        )

        # Topics
        merged["topics"] = (
            topics_override or
            tex_metadata.get("topics") or
            classification.get("topics") or
            []
        )

        # Difficulty
        merged["difficulty"] = (
            difficulty_override or
            tex_metadata.get("difficulty") or
            classification.get("difficulty") or
            2
        )

        # Type
        merged["type"] = (
            tex_metadata.get("type") or
            classification.get("type") or
            "subjective"
        )

        return self._resolve_metadata(merged, None, None, None, None, interactive)

    def _create_and_save_problem(
        self,
        transcription: Dict[str, Any],
        metadata: Dict[str, Any],
        problem_id: Optional[str],
        source_info: str,
        interactive: bool,
    ) -> Optional[str]:
        """Create and save problem record."""

        # Generate problem ID if not provided
        if not problem_id:
            subject_enum = schemas.Subject(metadata["subject"].lower())
            prefix = {"physics": "phy", "math": "mat",
                      "biology": "bio"}.get(subject_enum.value, "prb")
            problem_id = f"{prefix}_{uuid.uuid4()}"

        # Create record
        record = self._create_problem_record(
            problem_id=problem_id,
            transcription=transcription,
            metadata=metadata,
            source_info=source_info,
        )

        # Save to Git repository
        try:
            repo = repository.ProblemRepository()

            # Check if problem already exists
            try:
                existing = repo.get_problem(problem_id)
                if existing:
                    click.secho(
                        f"⚠️  Problem {problem_id} already exists", fg="yellow")
                    if interactive and not click.confirm("Overwrite existing problem?"):
                        return None
            except repository.ProblemNotFoundError:
                # Problem doesn't exist, which is fine
                pass

            repo.create_problem(record)

            click.secho(f"✅ Problem saved: {problem_id}", fg="green")
            self.successes += 1
            self.ingested_problems.append(problem_id)

            return problem_id

        except Exception as e:
            click.secho(f"❌ Failed to save problem: {e}", fg="red")
            self.failures += 1
            return None

    def _create_problem_record(
        self,
        problem_id: str,
        transcription: Dict[str, Any],
        metadata: Dict[str, Any],
        source_info: str,
    ) -> schemas.ProblemRecord:
        """Create a problem record from transcription and metadata."""

        # Map type
        problem_type = schemas.ProblemFormType(metadata["type"])
        subject_enum = schemas.Subject(metadata["subject"].lower())

        # Create record
        record = schemas.ProblemRecord(
            problem_id=problem_id,
            original_form=schemas.OriginalProblemForm(
                type=problem_type,
                exam_tags=[],
                exam_type=metadata.get("exam_type"),
                problem_text=transcription["problem_text"],
                solution_text=transcription.get("solution_text"),
                created_by=f"maya_ingest_{source_info}",
            ),
            metadata=schemas.ProblemMetadata(
                subject=subject_enum,
                chapter=metadata.get("chapter"),
                topics=metadata.get("topics", []),
                difficulty=metadata.get("difficulty"),
                tags=metadata.get("tags", []),
            ),
            version=1,
        )

        return record
