"""Robust data pipeline for automated ingestion with indexing and resume capability."""

from __future__ import annotations

import json
import hashlib
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple, Iterator
from dataclasses import dataclass, asdict
from enum import Enum

import click
from maya.ai_tools import DerivedGenerator
from maya.ai_tools.transcribe import ImageTranscriber
from maya.core import repository, schemas
from maya.core.config import get_llm_config
from maya.core.storage.git_integration import GitError
from maya.core.storage.git_problem_repository import GitProblemNotFoundError
# Using Git-based storage for all operations
from maya.llm.classify import classify_image


class ProcessingStage(Enum):
    """Processing stages for pipeline tracking."""
    DISCOVERED = "discovered"
    ANALYZED = "analyzed"
    EXTRACTED = "extracted"
    PROCESSED = "processed"
    DERIVED = "derived"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class FileIndex:
    """Index entry for tracking file processing."""
    file_path: str
    file_hash: str
    file_type: str  # 'tex' or 'image'
    stage: ProcessingStage
    problem_count: int = 0
    problem_ids: List[str] = None
    metadata: Dict[str, Any] = None
    error_message: Optional[str] = None
    created_at: str = None
    updated_at: str = None
    
    def __post_init__(self):
        if self.problem_ids is None:
            self.problem_ids = []
        if self.metadata is None:
            self.metadata = {}
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        if self.updated_at is None:
            self.updated_at = self.created_at


class PipelineIndex:
    """Manages pipeline indexing and resume capability."""
    
    def __init__(self, index_dir: Path):
        self.index_dir = index_dir
        self.index_file = index_dir / "pipeline_index.json"
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._index: Dict[str, FileIndex] = {}
        self._load_index()
        
    def _load_index(self) -> None:
        """Load existing index from disk."""
        if self.index_file.exists():
            try:
                data = json.loads(self.index_file.read_text())
                for key, value in data.items():
                    # Convert stage string back to enum
                    if "stage" in value and isinstance(value["stage"], str):
                        value["stage"] = ProcessingStage(value["stage"])
                    self._index[key] = FileIndex(**value)
            except Exception as e:
                click.secho(f"⚠️  Failed to load index: {e}", fg="yellow")
                
    def _save_index(self) -> None:
        """Save index to disk."""
        try:
            data = {}
            for key, value in self._index.items():
                entry_dict = asdict(value)
                # Convert enum to string for JSON serialization
                entry_dict["stage"] = value.stage.value
                data[key] = entry_dict
            self.index_file.write_text(json.dumps(data, indent=2))
        except Exception as e:
            click.secho(f"⚠️  Failed to save index: {e}", fg="yellow")
            
    def get_file_hash(self, file_path: Path) -> str:
        """Calculate file hash for change detection."""
        try:
            content = file_path.read_bytes()
            return hashlib.sha256(content).hexdigest()[:16]
        except Exception:
            return "unknown"
            
    def add_file(self, file_path: Path, file_type: str) -> FileIndex:
        """Add or update file in index."""
        file_hash = self.get_file_hash(file_path)
        key = str(file_path)
        
        if key in self._index:
            entry = self._index[key]
            if entry.file_hash != file_hash:
                # File changed, reset processing
                entry.file_hash = file_hash
                entry.stage = ProcessingStage.DISCOVERED
                entry.problem_count = 0
                entry.problem_ids = []
                entry.error_message = None
                entry.updated_at = datetime.now().isoformat()
        else:
            entry = FileIndex(
                file_path=key,
                file_hash=file_hash,
                file_type=file_type,
                stage=ProcessingStage.DISCOVERED
            )
            
        self._index[key] = entry
        self._save_index()
        return entry
        
    def update_stage(self, file_path: Path, stage: ProcessingStage, **kwargs) -> None:
        """Update processing stage for a file."""
        key = str(file_path)
        if key in self._index:
            entry = self._index[key]
            entry.stage = stage
            entry.updated_at = datetime.now().isoformat()
            
            # Update additional fields
            for field, value in kwargs.items():
                if hasattr(entry, field):
                    setattr(entry, field, value)
                    
            self._save_index()
            
    def get_files_by_stage(self, stage: ProcessingStage) -> List[FileIndex]:
        """Get all files at a specific processing stage."""
        return [entry for entry in self._index.values() if entry.stage == stage]
        
    def get_stats(self) -> Dict[str, int]:
        """Get processing statistics."""
        stats = {}
        for stage in ProcessingStage:
            stats[stage.value] = len(self.get_files_by_stage(stage))
        return stats


class RobustPipeline:
    """Robust data pipeline with multi-stage processing."""
    
    def __init__(self, base_dir: Path = None):
        self.base_dir = base_dir or Path.cwd()
        self.index = PipelineIndex(self.base_dir / ".maya_pipeline")
        self.llm_config = get_llm_config()
        
    def discover_files(
        self, 
        path: Path, 
        file_type: str, 
        pattern: str = None,
        recursive: bool = True,
        max_depth: int = 10
    ) -> List[FileIndex]:
        """Discover and index files in the given path."""
        
        if not path.exists():
            click.secho(f"❌ Path not found: {path}", fg="red")
            return []
            
        click.secho(f"🔍 Discovering {file_type} files in {path}", fg="blue")
        
        # Set default patterns
        if pattern is None:
            pattern = "*.tex" if file_type == "tex" else "*.png"
            
        # Discover files
        discovered = []
        if recursive:
            files = list(path.rglob(pattern))
        else:
            files = list(path.glob(pattern))
            
        # Filter by depth if needed
        if max_depth < 10:
            base_parts = len(path.parts)
            files = [f for f in files if len(f.parts) - base_parts <= max_depth]
            
        click.echo(f"📁 Found {len(files)} {file_type} files")
        
        # Add to index
        for file_path in files:
            entry = self.index.add_file(file_path, file_type)
            discovered.append(entry)
            
        return discovered
        
    def process_tex_files(self, entries: List[FileIndex] = None) -> None:
        """Process LaTeX files through the pipeline stages."""
        
        if entries is None:
            entries = self.index.get_files_by_stage(ProcessingStage.DISCOVERED)
            entries = [e for e in entries if e.file_type == "tex"]
            
        if not entries:
            click.echo("📄 No LaTeX files to process")
            return
            
        click.secho(f"📝 Processing {len(entries)} LaTeX files", fg="cyan")
        
        for entry in entries:
            try:
                self._process_single_tex_file(Path(entry.file_path))
            except Exception as e:
                click.secho(f"❌ Failed to process {entry.file_path}: {e}", fg="red")
                self.index.update_stage(
                    Path(entry.file_path), 
                    ProcessingStage.FAILED,
                    error_message=str(e)
                )
                
    def _process_single_tex_file(self, tex_path: Path) -> None:
        """Process a single LaTeX file through all stages."""
        
        click.echo(f"📝 Processing: {tex_path.name}")
        
        # Stage 1: Analyze file structure
        self.index.update_stage(tex_path, ProcessingStage.ANALYZED)
        
        try:
            tex_content = tex_path.read_text(encoding='utf-8')
        except Exception as e:
            raise Exception(f"Failed to read file: {e}")
            
        # Get basic info using lightweight model
        basic_info = self._analyze_tex_structure(tex_content, tex_path)
        
        # Stage 2: Extract individual problems
        self.index.update_stage(tex_path, ProcessingStage.EXTRACTED)
        problems = self._extract_problems_from_tex(tex_content, basic_info)
        
        if not problems:
            click.secho(f"⚠️  No problems found in {tex_path.name}", fg="yellow")
            return
            
        click.echo(f"   Found {len(problems)} problems")
        
        # Stage 3: Process each problem
        self.index.update_stage(tex_path, ProcessingStage.PROCESSED)
        problem_ids = []
        
        for i, problem_data in enumerate(problems, 1):
            try:
                problem_id = self._process_single_problem(
                    problem_data, 
                    tex_path, 
                    i,
                    basic_info
                )
                if problem_id:
                    problem_ids.append(problem_id)
                    click.echo(f"   ✅ Problem {i}: {problem_id}")
                else:
                    click.echo(f"   ❌ Problem {i}: Failed")
            except Exception as e:
                click.secho(f"   ❌ Problem {i}: {e}", fg="red")
                
        # Update index with results
        self.index.update_stage(
            tex_path,
            ProcessingStage.COMPLETED,
            problem_count=len(problem_ids),
            problem_ids=problem_ids,
            metadata=basic_info
        )
        
    def _analyze_tex_structure(self, tex_content: str, tex_path: Path) -> Dict[str, Any]:
        """Analyze LaTeX structure using lightweight model."""
        
        # Extract metadata from comments
        metadata = self._parse_tex_metadata(tex_content)
        
        # Use lightweight model for basic analysis
        analysis_prompt = f"""
Analyze this LaTeX file and return JSON with basic information:
{{
  "subject": "Physics/Math/Biology",
  "chapter": "chapter name if identifiable",
  "topics": ["topic1", "topic2"],
  "difficulty": "Easy/Medium/Hard",
  "problem_count": number_of_problems,
  "has_solutions": true/false,
  "problem_types": ["mcq_single", "subjective", etc]
}}

LaTeX content (first 1000 chars):
{tex_content[:1000]}
"""

        try:
            from maya.ai_tools.openai_client import get_openai_client
            client = get_openai_client()
            
            response = client.responses.create(
                model="gpt-5-mini",  # Lightweight model for analysis
                input=[
                    {"role": "user", "content": [{"type": "input_text", "text": analysis_prompt}]}
                ],
                text={"format": {"type": "text"}},
                stream=False,
            )
            
            from maya.ai_tools.openai_client import extract_output_text
            raw_response = extract_output_text(response)
            
            try:
                llm_analysis = json.loads(raw_response)
            except json.JSONDecodeError:
                llm_analysis = {}
                
        except Exception as e:
            click.secho(f"⚠️  LLM analysis failed: {e}", fg="yellow")
            llm_analysis = {}
            
        # Merge metadata sources
        final_info = {
            "source_file": str(tex_path),
            "subject": metadata.get("subject") or llm_analysis.get("subject", "Physics"),
            "chapter": metadata.get("chapter") or llm_analysis.get("chapter", ""),
            "topics": metadata.get("topics") or llm_analysis.get("topics", []),
            "difficulty": metadata.get("difficulty") or llm_analysis.get("difficulty", "Medium"),
            "problem_count": llm_analysis.get("problem_count", 1),
            "has_solutions": llm_analysis.get("has_solutions", False),
            "problem_types": llm_analysis.get("problem_types", ["subjective"]),
        }
        
        return final_info
        
    def _extract_problems_from_tex(self, tex_content: str, basic_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract individual problems from LaTeX content."""
        
        problems = []
        
        # Simple extraction based on \item markers
        if "\\item" in tex_content:
            # Split by \item and process each part
            parts = tex_content.split("\\item")
            
            for i, part in enumerate(parts[1:], 1):  # Skip first empty part
                if part.strip():
                    # Find the end of this problem (next \item or end of content)
                    problem_text = f"\\item{part}"
                    
                    # Extract solution if present
                    solution_text = None
                    if "\\begin{solution}" in problem_text:
                        solution_parts = problem_text.split("\\begin{solution}", 1)
                        if len(solution_parts) > 1 and "\\end{solution}" in solution_parts[1]:
                            solution_text = solution_parts[1].split("\\end{solution}")[0].strip()
                            
                    problems.append({
                        "index": i,
                        "problem_text": problem_text.strip(),
                        "solution_text": solution_text,
                        "basic_info": basic_info,
                    })
        else:
            # Treat entire content as single problem
            problems.append({
                "index": 1,
                "problem_text": tex_content.strip(),
                "solution_text": None,
                "basic_info": basic_info,
            })
            
        return problems
        
    def _process_single_problem(
        self, 
        problem_data: Dict[str, Any], 
        source_file: Path,
        problem_index: int,
        basic_info: Dict[str, Any]
    ) -> Optional[str]:
        """Process a single problem with GPT-5 for grammar and solution."""
        
        problem_text = problem_data["problem_text"]
        
        # Use GPT-5 to fix grammar, syntax, and add solution if missing
        processing_prompt = f"""
Fix the LaTeX grammar and syntax for this physics problem. If no solution exists, create one.
Return the complete problem in this exact format:

\\item [problem statement with proper LaTeX]
[optional tikz diagrams if needed]
\\begin{{solution}}
[detailed step-by-step solution]
\\end{{solution}}

Original problem:
{problem_text}

Requirements:
- Fix any LaTeX syntax errors
- Ensure proper math formatting with $ ... $
- Add solution if missing
- Keep the same problem concept and difficulty
- Use proper physics notation and units
"""

        try:
            from maya.ai_tools.openai_client import get_openai_client
            client = get_openai_client()
            
            response = client.responses.create(
                model=self.llm_config.transcription_model,  # Use GPT-5
                input=[
                    {"role": "user", "content": [{"type": "input_text", "text": processing_prompt}]}
                ],
                text={"format": {"type": "text"}},
                reasoning={"effort": self.llm_config.transcription_effort},
                stream=False,
            )
            
            from maya.ai_tools.openai_client import extract_output_text
            processed_text = extract_output_text(response)
            
            # Extract problem and solution
            final_problem_text = processed_text
            final_solution_text = None
            
            if "\\begin{solution}" in processed_text:
                parts = processed_text.split("\\begin{solution}", 1)
                final_problem_text = parts[0].strip()
                if len(parts) > 1 and "\\end{solution}" in parts[1]:
                    final_solution_text = parts[1].split("\\end{solution}")[0].strip()
                    
            # Create problem record
            problem_id = self._create_problem_record(
                problem_text=final_problem_text,
                solution_text=final_solution_text,
                basic_info=basic_info,
                source_file=source_file,
                problem_index=problem_index
            )
            
            return problem_id
            
        except (GitError, GitProblemNotFoundError) as e:
            raise Exception(f"Git repository error while processing problem: {e}") from e
        except Exception as e:
            raise Exception(f"Failed to process problem: {e}") from e
            
    def _create_problem_record(
        self,
        problem_text: str,
        solution_text: Optional[str],
        basic_info: Dict[str, Any],
        source_file: Path,
        problem_index: int
    ) -> str:
        """Create and save problem record to Git repository."""
        
        # Generate problem ID
        subject = basic_info.get("subject", "Physics").lower()
        prefix = {"physics": "phy", "math": "mat", "biology": "bio"}.get(subject, "prb")
        problem_id = f"{prefix}_{uuid.uuid4()}"
        
        # Map difficulty
        difficulty_map = {"easy": 1, "medium": 2, "hard": 3}
        difficulty = difficulty_map.get(basic_info.get("difficulty", "medium").lower(), 2)
        
        # Determine problem type from content
        problem_type = self._determine_problem_type(problem_text)
        
        # Create record
        record = schemas.ProblemRecord(
            problem_id=problem_id,
            original_form=schemas.OriginalProblemForm(
                type=problem_type,
                exam_tags=[],
                exam_type=None,
                problem_text=problem_text,
                solution_text=solution_text,
                created_by=f"pipeline_{source_file.name}_{problem_index}",
            ),
            metadata=schemas.ProblemMetadata(
                subject=schemas.Subject(subject),
                chapter=basic_info.get("chapter"),
                topics=basic_info.get("topics", []),
                difficulty=difficulty,
                tags=[f"source:{source_file.stem}"],
            ),
            version=1,
        )
        
        # Save to Git repository
        try:
            repo = repository.ProblemRepository()
            repo.create_problem(record)
        except (GitError, GitProblemNotFoundError) as e:
            raise Exception(f"Failed to save problem to Git repository: {e}") from e
            
        return problem_id
        
    def _determine_problem_type(self, problem_text: str) -> schemas.ProblemFormType:
        """Determine problem type from content."""
        
        text_lower = problem_text.lower()
        
        if "\\begin{tasks}" in problem_text or "\\task" in problem_text:
            return schemas.ProblemFormType.MCQ_SINGLE
        elif "assertion" in text_lower and "reason" in text_lower:
            return schemas.ProblemFormType.ASSERTION_REASON
        elif "match" in text_lower or "column" in text_lower:
            return schemas.ProblemFormType.MATCH_TYPE
        else:
            return schemas.ProblemFormType.SUBJECTIVE
            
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
        
    def process_image_files(self, entries: List[FileIndex] = None) -> None:
        """Process image files through the pipeline."""
        
        if entries is None:
            entries = self.index.get_files_by_stage(ProcessingStage.DISCOVERED)
            entries = [e for e in entries if e.file_type == "image"]
            
        if not entries:
            click.echo("🖼️  No image files to process")
            return
            
        click.secho(f"🖼️  Processing {len(entries)} image files", fg="cyan")
        
        for entry in entries:
            try:
                self._process_single_image_file(Path(entry.file_path))
            except Exception as e:
                click.secho(f"❌ Failed to process {entry.file_path}: {e}", fg="red")
                self.index.update_stage(
                    Path(entry.file_path),
                    ProcessingStage.FAILED,
                    error_message=str(e)
                )
                
    def _process_single_image_file(self, image_path: Path) -> None:
        """Process a single image file."""
        
        click.echo(f"🖼️  Processing: {image_path.name}")
        
        # Stage 1: Analyze image structure
        self.index.update_stage(image_path, ProcessingStage.ANALYZED)
        
        # Get basic info about image content
        basic_info = self._analyze_image_structure(image_path)
        
        # Stage 2: Extract problems based on analysis
        self.index.update_stage(image_path, ProcessingStage.EXTRACTED)
        
        if basic_info.get("multiple_problems", False):
            # Handle multiple problems in single image
            problems = self._extract_multiple_problems_from_image(image_path, basic_info)
        else:
            # Single problem
            problems = [{"index": 1, "image_path": image_path, "basic_info": basic_info}]
            
        # Stage 3: Process each problem
        self.index.update_stage(image_path, ProcessingStage.PROCESSED)
        problem_ids = []
        
        for i, problem_data in enumerate(problems, 1):
            try:
                problem_id = self._process_single_image_problem(problem_data, image_path, i)
                if problem_id:
                    problem_ids.append(problem_id)
                    click.echo(f"   ✅ Problem {i}: {problem_id}")
            except Exception as e:
                click.secho(f"   ❌ Problem {i}: {e}", fg="red")
                
        # Update index
        self.index.update_stage(
            image_path,
            ProcessingStage.COMPLETED,
            problem_count=len(problem_ids),
            problem_ids=problem_ids,
            metadata=basic_info
        )
        
    def _analyze_image_structure(self, image_path: Path) -> Dict[str, Any]:
        """Analyze image structure using lightweight model."""
        
        analysis_prompt = """
Analyze this image and return JSON with basic information:
{
  "subject": "Physics/Math/Biology",
  "chapter": "chapter name if identifiable",
  "topics": ["topic1", "topic2"],
  "difficulty": "Easy/Medium/Hard",
  "multiple_problems": true/false,
  "problem_count": number_of_problems,
  "has_diagrams": true/false,
  "problem_type": "mcq_single/subjective/integer_type/etc"
}
"""

        try:
            from maya.ai_tools.openai_client import get_openai_client
            from maya.llm.utils import make_data_url
            
            client = get_openai_client()
            data_url = make_data_url(str(image_path))
            
            response = client.responses.create(
                model="gpt-5-mini",  # Lightweight model
                input=[
                    {"role": "user", "content": [
                        {"type": "input_text", "text": analysis_prompt},
                        {"type": "input_image", "image_url": data_url}
                    ]}
                ],
                text={"format": {"type": "text"}},
                stream=False,
            )
            
            from maya.ai_tools.openai_client import extract_output_text
            raw_response = extract_output_text(response)
            
            try:
                analysis = json.loads(raw_response)
            except json.JSONDecodeError:
                analysis = {}
                
        except Exception as e:
            click.secho(f"⚠️  Image analysis failed: {e}", fg="yellow")
            analysis = {}
            
        # Set defaults
        return {
            "source_file": str(image_path),
            "subject": analysis.get("subject", "Physics"),
            "chapter": analysis.get("chapter", ""),
            "topics": analysis.get("topics", []),
            "difficulty": analysis.get("difficulty", "Medium"),
            "multiple_problems": analysis.get("multiple_problems", False),
            "problem_count": analysis.get("problem_count", 1),
            "has_diagrams": analysis.get("has_diagrams", False),
            "problem_type": analysis.get("problem_type", "subjective"),
        }
        
    def _extract_multiple_problems_from_image(self, image_path: Path, basic_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract multiple problems from a single image."""
        
        # For now, treat as single problem
        # TODO: Implement image segmentation for multiple problems
        return [{"index": 1, "image_path": image_path, "basic_info": basic_info}]
        
    def _process_single_image_problem(self, problem_data: Dict[str, Any], source_file: Path, problem_index: int) -> Optional[str]:
        """Process a single problem from an image."""
        
        image_path = problem_data["image_path"]
        basic_info = problem_data["basic_info"]
        
        # Use GPT-5 to transcribe image to LaTeX
        try:
            transcriber = ImageTranscriber(model=self.llm_config.transcription_model)
            
            # Determine problem type
            problem_type_str = basic_info.get("problem_type", "subjective")
            try:
                problem_type = schemas.ProblemFormType(problem_type_str)
            except ValueError:
                problem_type = schemas.ProblemFormType.SUBJECTIVE
                
            transcription = transcriber.transcribe(image_path, problem_type)
            
            # Create problem record
            problem_id = self._create_problem_record(
                problem_text=transcription.get("problem_text", ""),
                solution_text=transcription.get("solution_text"),
                basic_info=basic_info,
                source_file=source_file,
                problem_index=problem_index
            )
            
            return problem_id
            
        except (GitError, GitProblemNotFoundError) as e:
            raise Exception(f"Git repository error while processing image: {e}") from e
        except Exception as e:
            raise Exception(f"Failed to transcribe image: {e}") from e
            
    def generate_derived_problems(self, problem_ids: List[str] = None) -> None:
        """Generate derived problems for processed problems."""
        
        if problem_ids is None:
            # Get all completed entries
            completed_entries = self.index.get_files_by_stage(ProcessingStage.COMPLETED)
            problem_ids = []
            for entry in completed_entries:
                problem_ids.extend(entry.problem_ids)
                
        if not problem_ids:
            click.echo("🔄 No problems found for variant generation")
            return
            
        click.secho(f"🔄 Generating derived problems for {len(problem_ids)} problems", fg="cyan")
        
        # Standard derived types to generate
        derived_types = [
            schemas.ProblemFormType.MCQ_SINGLE,
            schemas.ProblemFormType.INTEGER,
            schemas.ProblemFormType.ASSERTION_REASON,
        ]
        
        generator = DerivedGenerator(model=self.llm_config.generation_model)
        
        for problem_id in problem_ids:
            click.echo(f"🔄 Processing {problem_id}...")
            
            for derived_type in derived_types:
                try:
                    result = generator.generate(
                        problem_id,
                        derived_type,
                        status=schemas.DerivedProblemStatus.DRAFT,
                    )
                    click.echo(f"   ✅ {derived_type.value} v{result.version}")
                except (GitError, GitProblemNotFoundError) as e:
                    click.secho(f"   ❌ {derived_type.value} (Git error): {e}", fg="red")
                except Exception as e:
                    click.secho(f"   ❌ {derived_type.value}: {e}", fg="red")
                    
    def show_status(self) -> None:
        """Show pipeline processing status."""
        
        stats = self.index.get_stats()
        
        click.secho("📊 Pipeline Status", fg="cyan", bold=True)
        click.echo("=" * 40)
        
        for stage, count in stats.items():
            if count > 0:
                emoji = {
                    "discovered": "🔍",
                    "analyzed": "📊", 
                    "extracted": "📝",
                    "processed": "⚙️",
                    "derived": "🔄",
                    "completed": "✅",
                    "failed": "❌"
                }.get(stage, "📄")
                
                click.echo(f"{emoji} {stage.title()}: {count} files")
                
        # Show recent activity
        recent_completed = [e for e in self.index._index.values() 
                          if e.stage == ProcessingStage.COMPLETED][-5:]
        
        if recent_completed:
            click.echo("\n📋 Recent Completions:")
            for entry in recent_completed:
                file_name = Path(entry.file_path).name
                click.echo(f"   ✅ {file_name}: {entry.problem_count} problems")
                
    def resume_processing(self) -> None:
        """Resume processing from where it left off."""
        
        click.secho("🔄 Resuming pipeline processing", fg="cyan")
        
        # Process files that are discovered but not analyzed
        discovered = self.index.get_files_by_stage(ProcessingStage.DISCOVERED)
        if discovered:
            tex_files = [e for e in discovered if e.file_type == "tex"]
            image_files = [e for e in discovered if e.file_type == "image"]
            
            if tex_files:
                self.process_tex_files(tex_files)
            if image_files:
                self.process_image_files(image_files)
                
        # Generate derived problems for completed files
        self.generate_derived_problems()
        
        click.secho("✅ Resume processing complete", fg="green")