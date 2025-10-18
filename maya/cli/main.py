"""Root command group for the Maya CLI."""

from __future__ import annotations

import ast
import json
import uuid
from pathlib import Path
from typing import Optional

import click
from openai import OpenAI as _ChatOpenAI

from maya.ai_tools import DerivedGenerator
from maya.ai_tools.derived import DerivedProblemError
from maya.ai_tools.transcribe import ImageTranscriber
from maya.core import models, repository, schemas
from maya.core.db import (
    configure_engine,
    get_database_path,
    init_db as _init_db,
    reset_engine,
    session_scope,
)
from maya.llm.classify import classify_image

# Re-export OpenAI for backwards-compatible monkeypatching in tests
OpenAI = _ChatOpenAI


# ---------------------------------------------------------------------------
# Engine helpers
# ---------------------------------------------------------------------------


def _ensure_engine(reset_flag: bool) -> None:
    if reset_flag:
        reset_engine()
    else:
        configure_engine()


# ---------------------------------------------------------------------------
# CLI group
# ---------------------------------------------------------------------------


@click.group()
def cli() -> None:
    """Maya CLI for managing canonical and derived STEM problems."""


# ---------------------------------------------------------------------------
# Database initialisation
# ---------------------------------------------------------------------------


@cli.command("init-db")
@click.option(
    "--reset-engine",
    "reset_engine_flag",
    is_flag=True,
    help="Reload the database engine before initializing (useful after changing environment variables).",
)
def init_db_command(reset_engine_flag: bool) -> None:
    """Create the Maya database schema if it does not already exist."""
    _ensure_engine(reset_engine_flag)
    _init_db()
    db_path = get_database_path()
    click.secho(f"Database initialized at {db_path}", fg="green")


# ---------------------------------------------------------------------------
# Problem ingestion utilities
# ---------------------------------------------------------------------------


SUBJECT_PREFIX = {
    schemas.Subject.PHYSICS: "phy",
    schemas.Subject.MATH: "mat",
    schemas.Subject.BIOLOGY: "bio",
}


def _parse_tex_metadata(tex_content: str) -> dict:
    metadata: dict = {}
    lines = tex_content.splitlines()
    for line in lines:
        if not line.startswith("%"):
            break
        try:
            key, value = line[1:].split(":", 1)
        except ValueError:
            continue
        key = key.strip().lower().replace(" ", "_")
        value = value.strip()
        if key in {"topics", "tags"}:
            try:
                parsed = ast.literal_eval(value)
                if isinstance(parsed, (list, tuple)):
                    metadata[key] = [str(v).strip(" '\"\n[]") for v in parsed if str(v).strip()]
                    continue
            except Exception:
                pass
            cleaned = value.strip()
            if cleaned.startswith("[") and cleaned.endswith("]"):
                cleaned = cleaned[1:-1]
            items = [item.strip(" '\"\n[]") for item in cleaned.split(",")]
            metadata[key] = [item for item in items if item]
        else:
            metadata[key] = value
    return metadata


TYPE_MAP = {
    "mcq_sc": schemas.ProblemFormType.MCQ_SINGLE,
    "mcq_single": schemas.ProblemFormType.MCQ_SINGLE,
    "mcq": schemas.ProblemFormType.MCQ_SINGLE,
    "mcq_multi": schemas.ProblemFormType.MCQ_MULTI,
    "mcq_mc": schemas.ProblemFormType.MCQ_MULTI,
    "integer": schemas.ProblemFormType.INTEGER,
    "integer_type": schemas.ProblemFormType.INTEGER,
    "subjective": schemas.ProblemFormType.SUBJECTIVE_TYPE,
    "subjective_type": schemas.ProblemFormType.SUBJECTIVE_TYPE,
    "match": schemas.ProblemFormType.MATCH_TYPE,
    "match_type": schemas.ProblemFormType.MATCH_TYPE,
    "assertion_reason": schemas.ProblemFormType.ASSERTION_REASON,
    "assertion_reason_type": schemas.ProblemFormType.ASSERTION_REASON,
}

DIFFICULTY_MAP = {"easy": 1, "medium": 2, "hard": 3}


def _map_problem_type(type_str: Optional[str]) -> schemas.ProblemFormType:
    if type_str:
        key = type_str.strip().lower()
        if key in TYPE_MAP:
            return TYPE_MAP[key]
    return schemas.ProblemFormType.SUBJECTIVE


def _map_subject(subject_str: Optional[str], fallback: Optional[str] = None) -> schemas.Subject:
    value = (subject_str or fallback or "").strip().lower()
    if not value:
        raise ValueError("Subject is required for ingestion.")
    for subject in schemas.Subject:
        if subject.value == value:
            return subject
    raise ValueError(f"Unsupported subject: {subject_str or fallback}")


def _map_difficulty(diff_str: Optional[str], fallback: Optional[int] = None) -> Optional[int]:
    if diff_str:
        return DIFFICULTY_MAP.get(diff_str.strip().lower(), fallback)
    return fallback


def _load_payload_from_transcriber(
    transcriber: ImageTranscriber,
    image_path: Path,
    derived_type: schemas.ProblemFormType,
) -> dict:
    output = transcriber.transcribe(image_path, derived_type)
    if "problem_text" not in output:
        raise DerivedProblemError("Transcriber response missing problem_text")
    return output


# ---------------------------------------------------------------------------
# Add canonical problem
# ---------------------------------------------------------------------------


@cli.command("add")
@click.option(
    "--subject",
    type=click.Choice([s.value for s in schemas.Subject], case_sensitive=False),
    required=True,
)
@click.option("--chapter", required=False)
@click.option("--topic", "topics", multiple=True, help="Topic tag. Use multiple times to add more.")
@click.option(
    "--difficulty",
    type=int,
    required=False,
    help="Difficulty level (integer scale).",
)
@click.option("--tag", "tags", multiple=True, help="Free-form tag. Use multiple times to add more.")
@click.option(
    "--file",
    "problem_file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=True,
    help="Path to LaTeX problem statement.",
)
@click.option(
    "--solution-file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=False,
    help="Optional LaTeX solution file.",
)
@click.option("--exam-tag", "exam_tags", multiple=True, help="Exam tag (e.g., jee_main).")
@click.option("--exam-type", required=False)
@click.option(
    "--form-type",
    type=click.Choice([ft.value for ft in schemas.ProblemFormType], case_sensitive=False),
    default=schemas.ProblemFormType.SUBJECTIVE.value,
    show_default=True,
)
@click.option("--created-by", required=False)
@click.option("--problem-id", required=False, help="Provide a custom problem identifier.")
@click.option(
    "--reset-engine",
    "reset_engine_flag",
    is_flag=True,
    help="Reload the database engine before adding the problem.",
)
def add_problem(
    subject: str,
    chapter: Optional[str],
    topics: tuple[str, ...],
    difficulty: Optional[int],
    tags: tuple[str, ...],
    problem_file: Path,
    solution_file: Optional[Path],
    exam_tags: tuple[str, ...],
    exam_type: Optional[str],
    form_type: str,
    created_by: Optional[str],
    problem_id: Optional[str],
    reset_engine_flag: bool,
) -> None:
    """Add a canonical problem to the Maya database."""
    _ensure_engine(reset_engine_flag)
    _init_db()

    subject_enum = schemas.Subject(subject.lower())
    form_type_enum = schemas.ProblemFormType(form_type)

    problem_text = problem_file.read_text()
    solution_text = solution_file.read_text() if solution_file else None

    if problem_id is None:
        problem_id = f"{SUBJECT_PREFIX[subject_enum]}_{uuid.uuid4()}"

    record = schemas.ProblemRecord(
        problem_id=problem_id,
        original_form=schemas.OriginalProblemForm(
            type=form_type_enum,
            exam_tags=list(exam_tags),
            exam_type=exam_type,
            problem_text=problem_text,
            solution_text=solution_text,
            created_by=created_by,
        ),
        metadata=schemas.ProblemMetadata(
            subject=subject_enum,
            chapter=chapter,
            topics=list(topics),
            difficulty=difficulty,
            tags=list(tags),
        ),
    )

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        repo.create_problem(record)
        session.commit()

    click.secho(f"Problem created with ID {problem_id}", fg="green")


# ---------------------------------------------------------------------------
# Generate derived problem
# ---------------------------------------------------------------------------


@cli.group()
def generate() -> None:
    """Generation related commands."""


@generate.command("derived")
@click.argument("problem_id")
@click.option(
    "--to",
    "to_type",
    type=click.Choice([ft.value for ft in schemas.ProblemFormType], case_sensitive=False),
    required=True,
    help="Derived problem type to generate.",
)
@click.option(
    "--payload-file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    required=False,
    help="JSON file containing the derived problem payload.",
)
@click.option(
    "--prompt-version",
    required=False,
    help="Identifier for the prompt template used.",
)
@click.option(
    "--status",
    type=click.Choice([s.value for s in schemas.DerivedProblemStatus], case_sensitive=False),
    default=schemas.DerivedProblemStatus.DRAFT.value,
    show_default=True,
)
@click.option(
    "--version",
    type=int,
    required=False,
    help="Override the version number; defaults to next available.",
)
@click.option("--pdf-path", required=False)
@click.option("--pdf-hash", required=False)
@click.option("--thumbnail-path", required=False)
@click.option("--review-notes", required=False)
@click.option("--use-llm/--no-llm",
    default=False,
    help="Generate using an LLM instead of providing a payload file.",
)
@click.option("--model",
    default="gpt-5.1-mini",
    show_default=True,
    help="OpenAI model to use when --use-llm is enabled.",
)
@click.option(
    "--reset-engine",
    "reset_engine_flag",
    is_flag=True,
    help="Reload the database engine before generating the derived problem.",
)
def generate_derived(
    problem_id: str,
    to_type: str,
    payload_file: Optional[Path],
    prompt_version: Optional[str],
    status: str,
    version: Optional[int],
    pdf_path: Optional[str],
    pdf_hash: Optional[str],
    thumbnail_path: Optional[str],
    review_notes: Optional[str],
    use_llm: bool,
    model: str,
    reset_engine_flag: bool,
) -> None:
    """Record or generate a derived problem for an existing canonical problem."""
    _ensure_engine(reset_engine_flag)
    _init_db()

    derived_type = schemas.ProblemFormType(to_type)
    status_enum = schemas.DerivedProblemStatus(status)


    if payload_file is None:
        if not use_llm:
            raise click.ClickException("Provide --payload-file or enable --use-llm.")
        generator = DerivedGenerator(model=model)
        try:
            result = generator.generate(
                problem_id,
                derived_type,
                status=status_enum,
                prompt_version=prompt_version,
                review_notes=review_notes,
            )
        except DerivedProblemError as exc:
            raise click.ClickException(str(exc)) from exc
        token_usage = result.usage
        click.secho(
            f"Derived problem generated via LLM for {problem_id} type={derived_type.value} version={result.version}",
            fg="green",
        )
        click.echo(
            f"Token usage: input={token_usage.get('input_tokens', 0)}, "
            f"output={token_usage.get('output_tokens', 0)}, total={token_usage.get('total_tokens', 0)}"
        )
        return

    try:
        payload_data = json.loads(payload_file.read_text())
    except json.JSONDecodeError as exc:
        raise click.ClickException(f"Invalid JSON in {payload_file}: {exc}") from exc

    payload = schemas.DerivedProblemPayload.model_validate(payload_data)

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        if version is None:
            version = repo.next_derived_version(problem_id, derived_type)
        derived_record = schemas.DerivedProblemRecord(
            derived_type=derived_type,
            status=status_enum,
            version=version,
            prompt_version=prompt_version,
            payload=payload,
            pdf_path=pdf_path,
            pdf_hash=pdf_hash,
            thumbnail_path=thumbnail_path,
            review_notes=review_notes,
        )
        repo.add_derived_problem(problem_id, derived_record)
        session.commit()

    click.secho(
        f"Derived problem recorded for {problem_id} type={derived_type.value} version={version}",
        fg="green",
    )


# ---------------------------------------------------------------------------
# Ingest command
# ---------------------------------------------------------------------------


@cli.command("ingest")
@click.option("--image-template", type=str, help="Template for image paths, e.g. 'images/Problem_{n}.png'.")
@click.option("--tex-template", type=str, help="Template for LaTeX paths, e.g. 'src/src_tex/problem_{n}.tex'.")
@click.option("--image", "image_paths", multiple=True, type=click.Path(path_type=Path), help="Specific image file(s).")
@click.option("--tex", "tex_paths", multiple=True, type=click.Path(path_type=Path), help="Specific LaTeX file(s).")
@click.option("--range", nargs=2, type=int, help="Inclusive range for template expansion, e.g. --range 1 5.")
@click.option("--padding", type=int, default=1, show_default=True, help="Zero padding for template index.")
@click.option("--id-template", type=str, help="Template for problem_id, e.g. 'phy_rotation_{n}'.")
@click.option("--subject", type=str, help="Override subject if classification unavailable.")
@click.option("--chapter", type=str, help="Override chapter.")
@click.option("--topic", "topics_override", multiple=True, help="Override topics (repeat option).")
@click.option("--tag", "tags_override", multiple=True, help="Tags to attach (repeat option).")
@click.option("--difficulty", type=int, help="Override difficulty (integer scale).")
@click.option("--exam-tag", "exam_tags", multiple=True, help="Exam tags to store (repeat option).")
@click.option("--use-classifier/--no-classifier", default=True, help="Classify images to infer metadata.")
@click.option("--classifier-model", type=str, default="gpt-5", show_default=True, help="Model to use for image classification.")
@click.option(
    "--classifier-effort",
    type=click.Choice(["low", "medium", "high", "none"], case_sensitive=False),
    default="medium",
    show_default=True,
    help="Reasoning effort for the classifier (set to 'none' if the model does not support reasoning).",
)
@click.option("--llm-transcribe/--no-llm-transcribe", default=False, help="Use LLM to transcribe image into LaTeX when tex is missing.")
@click.option("--transcribe-model", type=str, default="gpt-4o-mini", show_default=True, help="Model used for image transcription.")
@click.option(
    "--generate",
    "generate_types",
    multiple=True,
    type=click.Choice(
        [
            schemas.ProblemFormType.MCQ_SINGLE.value,
            schemas.ProblemFormType.MCQ_MULTI.value,
            schemas.ProblemFormType.INTEGER.value,
            schemas.ProblemFormType.SUBJECTIVE_TYPE.value,
            schemas.ProblemFormType.MATCH_TYPE.value,
            schemas.ProblemFormType.ASSERTION_REASON.value,
        ],
        case_sensitive=False,
    ),
    help="Derived problem types to auto-generate after ingestion.",
)
@click.option(
    "--generate-model",
    type=str,
    default="gpt-5.1-mini",
    show_default=True,
    help="LLM model to use when auto-generating derived problems.",
)
@click.option("--reset-engine", "reset_engine_flag", is_flag=True, help="Reload the database engine before ingestion.")
def ingest(
    image_template: Optional[str],
    tex_template: Optional[str],
    image_paths: tuple[Path, ...],
    tex_paths: tuple[Path, ...],
    range: Optional[tuple[int, int]],
    padding: int,
    id_template: Optional[str],
    subject: Optional[str],
    chapter: Optional[str],
    topics_override: tuple[str, ...],
    tags_override: tuple[str, ...],
    difficulty: Optional[int],
    exam_tags: tuple[str, ...],
    use_classifier: bool,
    classifier_model: str,
    classifier_effort: str,
    llm_transcribe: bool,
    transcribe_model: str,
    reset_engine_flag: bool,
    generate_types: tuple[str, ...],
    generate_model: str,
) -> None:
    """Bulk ingest problems from images/tex files."""
    from maya.cli.display import display_problems  # lazy import for optional path

    _ensure_engine(reset_engine_flag)
    _init_db()

    if range:
        start, end = range
        if start > end:
            raise click.BadParameter("Range start must be <= end.")
        indices: list[Optional[int]] = list(range(start, end + 1))
    elif (image_template and "{n" in image_template) or (tex_template and "{n" in tex_template):
        raise click.UsageError("Provide --range when templates contain {n}.")
    else:
        indices = [None]

    if not image_paths and not tex_paths and not image_template and not tex_template:
        raise click.UsageError("Provide image/tex paths or templates to ingest.")

    transcriber = ImageTranscriber(model=transcribe_model) if llm_transcribe else None
    generate_enums = [schemas.ProblemFormType(dtype.lower()) for dtype in generate_types]
    derived_generator = DerivedGenerator(model=generate_model) if generate_enums else None

    successes = 0
    failures = 0

    for idx in indices:
        expanded_images: list[Path] = []
        expanded_tex: list[Path] = []

        if idx is None:
            expanded_images.extend(image_paths)
            expanded_tex.extend(tex_paths)
            if image_template and "{n" not in image_template:
                expanded_images.append(Path(image_template))
            if tex_template and "{n" not in tex_template:
                expanded_tex.append(Path(tex_template))
        else:
            if image_template:
                expanded_images.append(Path(image_template.format(n=str(idx).zfill(padding))))
            if tex_template:
                expanded_tex.append(Path(tex_template.format(n=str(idx).zfill(padding))))

        bundle = list({*expanded_images, *expanded_tex})
        if not bundle:
            click.secho(f"[skip] No inputs resolved for index {idx}", fg="yellow")
            continue

        try:
            tex_path = expanded_tex[0] if expanded_tex else None
            image_path = expanded_images[0] if expanded_images else None

            tex_content = tex_path.read_text() if tex_path and tex_path.exists() else None
            if tex_path and not tex_path.exists():
                click.secho(f"[warn] Missing tex file {tex_path}", fg="yellow")
            if image_path and not image_path.exists():
                click.secho(f"[warn] Missing image {image_path}", fg="yellow")

            metadata = _parse_tex_metadata(tex_content) if tex_content else {}

            classification = {}
            if use_classifier and image_path and image_path.exists():
                eff = None if classifier_effort.lower() == "none" else classifier_effort.lower()
                try:
                    classification, _usage = classify_image(
                        str(image_path),
                        model=classifier_model,
                        allowed_types=list(TYPE_MAP.keys()),
                        reasoning_effort=eff,
                    )
                except Exception as exc:  # noqa: BLE001
                    message = str(exc).lower()
                    if eff and "reasoning" in message and "effort" in message:
                        click.secho(
                            f"[warn] Classifier model does not support reasoning effort '{eff}'. Retrying without reasoning.",
                            fg="yellow",
                        )
                        try:
                            classification, _usage = classify_image(
                                str(image_path),
                                model=classifier_model,
                                allowed_types=list(TYPE_MAP.keys()),
                                reasoning_effort=None,
                            )
                        except Exception as exc2:  # noqa: BLE001
                            click.secho(f"[warn] Classification failed for {image_path}: {exc2}", fg="yellow")
                    else:
                        click.secho(f"[warn] Classification failed for {image_path}: {exc}", fg="yellow")

            final_subject = subject or metadata.get("subject") or classification.get("subject")
            subject_enum = _map_subject(final_subject)

            chapter_value = chapter or metadata.get("chapter") or classification.get("chapter")
            topics_value = list(topics_override) or metadata.get("topics") or classification.get("topics") or []
            if isinstance(topics_value, str):
                topics_value = [topics_value]

            tags_value = list(tags_override) or metadata.get("tags", [])

            difficulty_value = difficulty or metadata.get("difficulty") or classification.get("difficulty")
            difficulty_int = _map_difficulty(difficulty_value)

            type_value = metadata.get("type") or classification.get("type")
            problem_type = _map_problem_type(type_value)

            problem_text = tex_content
            solution_text = None
            if tex_content and "\\begin{solution}" in tex_content:
                solution_text = tex_content.split("\\begin{solution}", 1)[1]

            if not problem_text and transcriber and image_path and image_path.exists():
                transcription = _load_payload_from_transcriber(transcriber, image_path, problem_type)
                problem_text = transcription.get("problem_text")
                solution_text = transcription.get("solution_text")
                type_override = transcription.get("type")
                if type_override:
                    problem_type = _map_problem_type(type_override)

            if not problem_text:
                raise click.ClickException("Problem text unavailable; provide tex or enable --llm-transcribe.")

            if id_template:
                if "{n" in id_template and idx is not None:
                    problem_id = id_template.format(n=str(idx).zfill(padding))
                else:
                    problem_id = id_template
            else:
                prefix = SUBJECT_PREFIX.get(subject_enum, "prb")
                problem_id = f"{prefix}_{uuid.uuid4()}"

            record = schemas.ProblemRecord(
                problem_id=problem_id,
                original_form=schemas.OriginalProblemForm(
                    type=problem_type,
                    exam_tags=list(exam_tags),
                    exam_type=metadata.get("exam_type"),
                    problem_text=problem_text,
                    solution_text=solution_text,
                    created_by=metadata.get("created_by"),
                ),
                metadata=schemas.ProblemMetadata(
                    subject=subject_enum,
                    chapter=chapter_value,
                    topics=topics_value,
                    difficulty=difficulty_int,
                    tags=tags_value,
                ),
                version=1,
            )

            with session_scope() as session:
                existing = session.get(models.Problem, problem_id)
                if existing:
                    click.secho(f"[skip] Problem {problem_id} already exists; skipping.", fg="yellow")
                    continue
                repo = repository.ProblemRepository(session)
                repo.create_problem(record)
                session.commit()

            successes += 1
            click.secho(f"[ok] Ingested {problem_id}", fg="green")

            if derived_generator and generate_enums:
                for dtype in generate_enums:
                    try:
                        result = derived_generator.generate(problem_id, dtype)
                        click.secho(
                            f"    ↳ generated {dtype.value} v{result.version} "
                            f"(tokens: {result.usage.get('total_tokens', 0)})",
                            fg="cyan",
                        )
                    except Exception as exc:  # noqa: BLE001
                        click.secho(
                            f"[warn] Derived generation failed for {problem_id} ({dtype.value}): {exc}",
                            fg="yellow",
                        )
                        continue
        except Exception as exc:  # noqa: BLE001
            failures += 1
            click.secho(f"[error] Failed ingest for index {idx}: {exc}", fg="red")

    click.echo(f"Ingestion complete: {successes} succeeded, {failures} failed.")


# ---------------------------------------------------------------------------
# Register additional command modules
# ---------------------------------------------------------------------------


from .tools_cli import register_tool_command
from .privilege_cli import register_privilege_commands
from .chat_cli import register_chat_command


register_tool_command(cli)
register_privilege_commands(cli, cli)
register_chat_command(cli)
