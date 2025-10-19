"""Core ingestion functionality using existing LLM and prompt infrastructure."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple

import click
from maya.ai_tools import DerivedGenerator
from maya.ai_tools.transcribe import ImageTranscriber
from maya.core import models, repository, schemas
from maya.core.config import get_llm_config, get_ingestion_config
from maya.core.db import session_scope
from maya.llm.classify import classify_image


class IngestionError(Exception):
    """Base exception for ingestion errors."""
    pass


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

        # Save to database
        try:
            with session_scope() as session:
                repo = repository.ProblemRepository(session)

                # Check if problem already exists
                existing = session.get(models.Problem, problem_id)
                if existing:
                    click.secho(
                        f"⚠️  Problem {problem_id} already exists", fg="yellow")
                    if interactive and not click.confirm("Overwrite existing problem?"):
                        return None

                repo.create_problem(record)
                session.commit()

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
