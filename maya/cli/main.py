"""Command line entry points for the Maya toolkit."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Optional, List
from datetime import datetime, timezone
import os
import shutil
import subprocess
import sys

import click
from click.testing import CliRunner
from openai import OpenAI
from openai import OpenAIError

from maya.ai_tools import DerivedGenerator
from maya.ai_tools.derived import DerivedProblemError
from maya.ai_tools.openai_client import extract_output_text
from maya.ai_tools.transcribe import ImageTranscriber
from maya.core import models, repository, schemas
from maya.core.repository import _to_problem_record
from maya.core.db import (
    configure_engine,
    get_database_path,
    init_db,
    reset_engine,
    session_scope,
)
from maya.llm.classify import classify_image
from maya.core import models

import ast
from copy import deepcopy

LOG_DIR = Path.home() / ".maya" / "logs"


def _log_chat_event(event_type: str, data: dict) -> None:
    entry = {
        "time": datetime.now(timezone.utc).isoformat(),
        "event": event_type,
        "data": data,
    }
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with (LOG_DIR / "chat.log").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
    except Exception:
        pass

SUBJECT_PREFIX = {
    schemas.Subject.PHYSICS: "phy",
    schemas.Subject.MATH: "mat",
    schemas.Subject.BIOLOGY: "bio",
}

COLUMN_ALIASES = {
    "id": "problem_id",
    "problem": "problem_text",
    "statement": "problem_text",
    "chapter": "chapter",
    "topics": "topics_summary",
    "topics_summary": "topics_summary",
    "topics_count": "topics_count",
    "difficulty": "difficulty",
    "type": "type",
    "created_at": "created_at",
}


def _print_table(rows: list[dict], columns: list[str]) -> None:
    if not rows:
        click.echo("No records found.")
        return
    widths = {col: len(col) for col in columns}
    for row in rows:
        for col in columns:
            value = row.get(col)
            text = ", ".join(value) if isinstance(value, (list, tuple)) else ("" if value is None else str(value))
            widths[col] = max(widths[col], len(text))
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    divider = "-+-".join("-" * widths[col] for col in columns)
    click.echo(header)
    click.echo(divider)
    for row in rows:
        rendered = []
        for col in columns:
            value = row.get(col)
            text = ", ".join(value) if isinstance(value, (list, tuple)) else ("" if value is None else str(value))
            rendered.append(text.ljust(widths[col]))
        click.echo(" | ".join(rendered))


def _resolve_columns(columns: Optional[list[str]], rows: list[dict]) -> list[str]:
    if not rows:
        return []
    available_keys = set()
    for row in rows:
        available_keys.update(row.keys())
    resolved = []
    for col in columns or []:
        key = COLUMN_ALIASES.get(col, col)
        if key in available_keys:
            resolved.append(key)
    return resolved


def _display_problems(result: dict, mode: str = "table", columns: Optional[list[str]] = None) -> None:
    rows = result.get("rows", []) if isinstance(result, dict) else result
    if mode == "json":
        click.echo(json.dumps(result, indent=2))
        return

    if mode == "meta":
        use_bat = shutil.which("bat") is not None and sys.stdout.isatty()
        for row in rows:
            metadata = {
                "problem_id": row.get("problem_id"),
                "subject": row.get("subject"),
                "chapter": row.get("chapter"),
                "topics": row.get("topics"),
                "difficulty": row.get("difficulty"),
                "type": row.get("type"),
                "created_at": row.get("created_at"),
            }
            text = json.dumps(metadata, indent=2)
            if use_bat:
                try:
                    env = os.environ.copy()
                    env.update({"BAT_PAGER": "", "PAGER": ""})
                    subprocess.run(
                        ["bat", "--plain", "--language=json", "--paging=never"],
                        input=text.encode("utf-8"),
                        check=False,
                        env=env,
                    )
                except Exception:
                    click.echo(text)
            else:
                click.echo(text)
            click.echo()
        return

    if mode == "ids":
        if not rows:
            click.echo("No records found.")
            return
        for row in rows:
            click.echo(row.get("problem_id"))
        total = result.get("total") if isinstance(result, dict) else None
        if total is not None and total > len(rows):
            click.secho(f"(Only showing {len(rows)} of {total} problems)", fg="yellow")
        return

    default_cols = ["problem_id", "subject", "chapter", "difficulty", "type", "topics_count", "topics_summary"]
    resolved_columns = _resolve_columns(columns, rows)
    if not resolved_columns:
        resolved_columns = default_cols
    _print_table(rows, resolved_columns)

    if mode in {"table", "full"}:
        use_bat = shutil.which("bat") is not None and sys.stdout.isatty()
        for row in rows:
            click.echo("\n" + "-" * 40)
            click.echo(f"Problem {row.get('problem_id')}")
            click.echo("-" * 40)
            if row.get("topics_summary"):
                click.secho(f"Topics: {row['topics_summary']}", fg="blue")
            if row.get("difficulty") is not None:
                click.secho(f"Difficulty: {row['difficulty']}", fg="blue")
            problem_text = row.get("problem_text", "").strip()
            if use_bat and problem_text:
                try:
                    env = os.environ.copy()
                    env.update({"BAT_PAGER": "", "PAGER": ""})
                    subprocess.run(
                        ["bat", "--plain", "--language=latex", "--paging=never"],
                        input=problem_text.encode("utf-8"),
                        check=False,
                        env=env,
                    )
                except Exception:
                    click.echo(problem_text)
            else:
                click.echo(problem_text)
            click.echo()

    if isinstance(result, dict):
        total = result.get("total", 0)
        returned = result.get("returned", len(rows))
        if result.get("truncated") and total:
            click.secho(
                f"Showing {returned} of {total} problems. Refine your filters or use display='json' for complete export.",
                fg="yellow",
            )


def _privileged_rows(commands: list[models.PrivilegedCommand]) -> list[dict]:
    rows = []
    for cmd in commands:
        rows.append(
            {
                "id": cmd.id,
                "command": cmd.command_name,
                "status": cmd.status,
                "requested_by": cmd.requested_by,
                "requested_at": cmd.requested_at.isoformat() if cmd.requested_at else None,
                "approved_by": cmd.approved_by,
                "approved_at": cmd.approved_at.isoformat() if cmd.approved_at else None,
                "executed_at": cmd.executed_at.isoformat() if cmd.executed_at else None,
            }
        )
    return rows


def _ensure_engine(reset_engine_flag: bool) -> None:
    if reset_engine_flag:
        reset_engine()
    else:
        configure_engine()


@click.group()
def cli() -> None:
    """Maya CLI for managing canonical and derived STEM problems."""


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
    init_db()
    db_path = get_database_path()
    click.secho(f"Database initialized at {db_path}", fg="green")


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
    init_db()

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

    click.secho(f"Problem created with ID {problem_id}", fg="green")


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
@click.option(
    "--reset-engine",
    "reset_engine_flag",
    is_flag=True,
    help="Reload the database engine before generating the derived problem.",
)
@click.option(
    "--use-llm/--no-llm",
    default=False,
    help="Generate the payload via LLM instead of providing a JSON file.",
)
@click.option(
    "--model",
    default="gpt-5.1-mini",
    show_default=True,
    help="OpenAI model to use when --use-llm is enabled.",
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
    reset_engine_flag: bool,
    use_llm: bool,
    model: str,
) -> None:
    """Record a derived problem payload for an existing canonical problem."""
    _ensure_engine(reset_engine_flag)
    init_db()

    try:
        derived_type = schemas.ProblemFormType(to_type)
        status_enum = schemas.DerivedProblemStatus(status)
    except ValueError as exc:
        raise click.BadParameter(str(exc)) from exc

    if use_llm:
        if payload_file is not None:
            raise click.UsageError("Specify either --payload-file or --use-llm, not both.")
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
        version = result.version
        click.secho(
            f"Derived problem generated via LLM for {problem_id} type={derived_type.value} version={version}",
            fg="green",
        )
        click.echo(
            f"Token usage: input={result.usage.get('input_tokens', 0)}, "
            f"output={result.usage.get('output_tokens', 0)}, "
            f"total={result.usage.get('total_tokens', 0)}",
        )
        return

    if payload_file is None:
        raise click.UsageError("Provide --payload-file or enable --use-llm.")

    try:
        payload_data = json.loads(payload_file.read_text())
    except json.JSONDecodeError as exc:
        raise click.BadParameter(f"Invalid JSON in {payload_file}: {exc}") from exc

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

    click.secho(
        f"Derived problem recorded for {problem_id} type={derived_type.value} version={version}",
        fg="green",
    )


def _render_template(template: Optional[str], index: Optional[int], padding: int = 1) -> Optional[Path]:
    if template is None:
        return None
    template = str(template)
    if "{n" in template:
        if index is None:
            raise click.UsageError("Range is required when template contains {n}")
        formatted = str(index).zfill(padding)
        return Path(template.format(n=formatted))
    return Path(template)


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
                    metadata[key] = [str(v).strip() for v in parsed if str(v).strip()]
                    continue
            except Exception:
                pass
            cleaned = value.strip()
            if cleaned.startswith("[") and cleaned.endswith("]"):
                cleaned = cleaned[1:-1]
            items = [item.strip().strip("'\"") for item in cleaned.split(",")]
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
@click.option("--reset-engine", "reset_engine_flag", is_flag=True, help="Reload database engine before ingestion.")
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
    _ensure_engine(reset_engine_flag)
    init_db()

    indices: list[Optional[int]] = []
    if range:
        start, end = range
        if start > end:
            raise click.BadParameter("Range start must be <= end.")
        indices = list(range(start, end + 1))
    elif image_template and "{n" in image_template or tex_template and "{n" in tex_template:
        raise click.UsageError("Provide --range when templates contain {n}.")
    else:
        indices = [None]

    if not image_paths and not tex_paths and not image_template and not tex_template:
        raise click.UsageError("Provide image/tex paths or templates to ingest.")

    transcriber = ImageTranscriber(model=transcribe_model) if llm_transcribe else None
    generate_enums: list[schemas.ProblemFormType] = []
    for dtype in generate_types:
        try:
            generate_enums.append(schemas.ProblemFormType(dtype.lower()))
        except ValueError:
            raise click.BadParameter(f"Unsupported derived type for --generate: {dtype}") from None
    derived_generator: Optional[DerivedGenerator] = None
    if generate_enums:
        derived_generator = DerivedGenerator(model=generate_model)

    successes = 0
    failures = 0

    for idx in indices:
        expanded_images: list[Path] = []
        expanded_tex: list[Path] = []

        if idx is None:
            expanded_images = list(image_paths)
            expanded_tex = list(tex_paths)
            if image_template and "{n" not in image_template:
                expanded_images.append(Path(image_template))
            if tex_template and "{n" not in tex_template:
                expanded_tex.append(Path(tex_template))
        else:
            if image_template:
                expanded_images.append(_render_template(image_template, idx, padding))
            if tex_template:
                expanded_tex.append(_render_template(tex_template, idx, padding))

        bundle = list(set(expanded_images + expanded_tex))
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
                effort_value = None if classifier_effort.lower() == "none" else classifier_effort.lower()
                try:
                    classification, _usage = classify_image(
                        str(image_path),
                        model=classifier_model,
                        allowed_types=list(TYPE_MAP.keys()),
                        reasoning_effort=effort_value,
                    )
                except Exception as exc:  # noqa: BLE001
                    message = str(exc).lower()
                    if effort_value and ("reasoning" in message and "effort" in message or "unsupported_parameter" in message):
                        click.secho(
                            f"[warn] Classifier model does not support reasoning effort '{effort_value}'. Retrying without reasoning.",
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
                if "{n" in id_template:
                    problem_id = id_template.format(n=str(idx).zfill(padding) if idx is not None else "")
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


def _tool_get_problems(payload: dict) -> dict:
    limit_value = payload.get("limit")
    show_all = isinstance(limit_value, str) and limit_value.lower() in {"all", "*", "infinite"}
    if not limit_value or (isinstance(limit_value, int) and limit_value <= 0) or show_all:
        desired_limit = None
    else:
        desired_limit = int(limit_value)

    subject_value = payload.get("subject")
    if subject_value:
        try:
            subject_enum = schemas.Subject(subject_value.lower())
        except ValueError as exc:
            raise click.ClickException(f"Unsupported subject: {subject_value}") from exc
    else:
        subject_enum = schemas.Subject.PHYSICS
    topics = payload.get("topics") or []
    if isinstance(topics, str):
        topics = [topics]
    difficulty_min = payload.get("difficulty_min")
    difficulty_max = payload.get("difficulty_max")
    if difficulty_min is not None:
        difficulty_min = int(difficulty_min)
    if difficulty_max is not None:
        difficulty_max = int(difficulty_max)
    order = payload.get("order") or "created_at_desc"

    MAX_DISPLAY = 50

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        total = repo.count_problems(
            subject=subject_enum,
            topics=topics,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
        )
        if desired_limit is None:
            applied_limit = min(total, MAX_DISPLAY) if total else 0
        else:
            applied_limit = min(desired_limit, MAX_DISPLAY)
        if applied_limit == 0 and total > 0:
            applied_limit = min(total, MAX_DISPLAY)
        raw_records = repo.list_problems(
            subject=subject_enum,
            topics=topics,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
            limit=applied_limit if applied_limit else None,
            order=order,
            raw=True,
        )

        rows = []
        for problem in raw_records:
            record = _to_problem_record(problem)  # type: ignore[arg-type]
            topics_list = [str(t).strip("'\" ") for t in (record.metadata.topics or []) if str(t).strip()]
            topics_summary = ", ".join(topics_list)
            rows.append(
                {
                    "problem_id": record.problem_id,
                    "subject": record.metadata.subject.value,
                    "chapter": record.metadata.chapter,
                    "topics": topics_list,
                    "topics_summary": topics_summary,
                    "topics_count": len(topics_list),
                    "difficulty": record.metadata.difficulty,
                    "problem_text": record.original_form.problem_text,
                    "type": record.original_form.type.value,
                    "created_at": (problem.created_at.isoformat() if problem.created_at else None),
                }
            )

    over_limit = total > len(rows)
    return {
        "rows": rows,
        "total": total,
        "returned": len(rows),
        "limit": applied_limit if applied_limit is not None else None,
        "truncated": over_limit,
    }


def _tool_generate_derived(payload: dict) -> dict:
    problem_id = payload.get("problem_id")
    to_type = payload.get("to_type")
    if not problem_id or not to_type:
        raise click.ClickException("problem_id and to_type are required")

    derived_type = schemas.ProblemFormType(to_type)
    use_llm = payload.get("use_llm", True)
    model = payload.get("model", "gpt-5.1-mini")
    status = schemas.DerivedProblemStatus.ACCEPTED if payload.get("review") else schemas.DerivedProblemStatus.DRAFT
    prompt_version = payload.get("prompt_version")
    review_notes = payload.get("review_notes")

    token_usage: dict[str, int] = {}

    if not use_llm or payload.get("payload") is not None:
        payload_data = payload.get("payload")
        if payload_data is None:
            raise click.ClickException("payload object must be provided when use_llm is false")

        derived_payload = schemas.DerivedProblemPayload.model_validate(payload_data)

        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            version = repo.next_derived_version(problem_id, derived_type)
            derived_record = schemas.DerivedProblemRecord(
                derived_type=derived_type,
                status=status,
                version=version,
                prompt_version=prompt_version,
                payload=derived_payload,
                review_notes=review_notes,
            )
            repo.add_derived_problem(problem_id, derived_record)
        return {"status": "ok", "version": version, "token_usage": token_usage}

    generator = DerivedGenerator(model=model)
    try:
        result = generator.generate(
            problem_id,
            derived_type,
            status=status,
            prompt_version=prompt_version,
            review_notes=review_notes,
        )
    except DerivedProblemError as exc:
        raise click.ClickException(str(exc)) from exc

    token_usage = result.usage
    return {
        "status": "ok",
        "version": result.version,
        "token_usage": token_usage,
    }


def _build_ingest_args(payload: dict) -> list[str]:
    args = ["ingest"]
    if payload.get("image"):
        args.extend(["--image", payload["image"]])
    if payload.get("tex"):
        args.extend(["--tex", payload["tex"]])
    if payload.get("subject"):
        args.extend(["--subject", payload["subject"]])
    if payload.get("chapter"):
        args.extend(["--chapter", payload["chapter"]])
    for topic in payload.get("topics", []) or []:
        args.extend(["--topic", topic])
    for tag in payload.get("tags", []) or []:
        args.extend(["--tag", tag])
    if payload.get("difficulty") is not None:
        args.extend(["--difficulty", str(payload["difficulty"])])
    if payload.get("id_template"):
        args.extend(["--id-template", payload["id_template"]])
    if payload.get("generate"):
        for dtype in payload["generate"]:
            args.extend(["--generate", dtype])
    if payload.get("classifier_model"):
        args.extend(["--classifier-model", payload["classifier_model"]])
    if payload.get("classifier_effort"):
        args.extend(["--classifier-effort", payload["classifier_effort"]])
    if payload.get("llm_transcribe"):
        args.append("--llm-transcribe")
    if payload.get("transcribe_model"):
        args.extend(["--transcribe-model", payload["transcribe_model"]])
    return args


def _render_latex_document(problems: list[schemas.ProblemRecord]) -> str:
    body_lines = ["\\begin{enumerate}"]
    for record in problems:
        body_lines.append(record.original_form.problem_text.strip())
    body_lines.append("\\end{enumerate}")
    body = "\n".join(body_lines)
    return (
        "\\documentclass{article}\n"
        "\\usepackage{enumitem}\n"
        "\\begin{document}\n"
        f"{body}\n"
        "\\end{document}\n"
    )


def _tool_create_dpp(payload: dict) -> dict:
    topics = payload.get("topics") or []
    count = payload.get("count")
    output_path = payload.get("output")
    if not topics or count is None or output_path is None:
        raise click.ClickException("topics, count, and output are required")

    difficulty_max = payload.get("difficulty_max")
    format_value = payload.get("format", "latex").lower()

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        problems = repo.list_problems(
            topics=topics,
            difficulty_max=difficulty_max,
            limit=count,
        )

    if not problems:
        return {"status": "empty", "output_path": None}

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    if format_value == "latex":
        content = _render_latex_document(problems)
        output.write_text(content)
    elif format_value == "json":
        data = [
            {
                "problem_id": record.problem_id,
                "problem_text": record.original_form.problem_text,
                "chapter": record.metadata.chapter,
                "topics": record.metadata.topics,
            }
            for record in problems
        ]
        output.write_text(json.dumps(data, indent=2))
    elif format_value == "pdf":
        raise click.ClickException("PDF output not yet implemented; choose latex or json")
    else:
        raise click.ClickException(f"Unsupported format: {format_value}")

    return {"status": "ok", "output_path": str(output)}


def _tool_review_problem(payload: dict) -> dict:
    problem_id = payload.get("problem_id")
    decision = payload.get("decision")
    target = (payload.get("target") or "derived").lower()
    derived_type_value = payload.get("derived_type") or payload.get("to_type")
    version_value = payload.get("version")

    if not problem_id or not decision:
        raise click.ClickException("problem_id and decision are required")
    if target != "derived":
        raise click.ClickException("Only derived target is supported")
    if not derived_type_value:
        raise click.ClickException("derived_type is required for review")

    derived_type = schemas.ProblemFormType(derived_type_value)
    decision_lower = decision.lower()
    if decision_lower not in {"accept", "reject"}:
        raise click.ClickException("decision must be 'accept' or 'reject'")

    status = (
        schemas.DerivedProblemStatus.ACCEPTED
        if decision_lower == "accept"
        else schemas.DerivedProblemStatus.REJECTED
    )

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        updated_version = repo.update_derived_status(problem_id, derived_type, status, version_value)

    return {"status": "ok", "updated_version": updated_version}


def _execute_privileged_command(command: models.PrivilegedCommand) -> str:
    runner = CliRunner()
    if command.command_name == "ingest":
        args = _build_ingest_args(command.payload or {})
        result = runner.invoke(cli, args, catch_exceptions=False)
        if result.exit_code != 0:
            raise click.ClickException(result.output.strip())
        return result.output.strip()
    raise click.ClickException(f"Unsupported privileged command: {command.command_name}")


@cli.command(
    "chat",
    help=(
        "Conversational interface that maps natural language requests to Maya tools. "
        "Powered by an OpenAI planner. Type 'exit' to leave."
    ),
)
@click.option("--model", default="gpt-5-mini", show_default=True, help="OpenAI model used for instruction planning.")
@click.option("--reset-engine", "reset_engine_flag", is_flag=True, help="Reload engine before starting conversation.")
def chat(model: str, reset_engine_flag: bool) -> None:
    _ensure_engine(reset_engine_flag)
    init_db()

    try:
        client = OpenAI()
    except OpenAIError as exc:
        raise click.ClickException("OpenAI API key missing; set OPENAI_API_KEY before using chat.") from exc
    planner_prompt = (
        "You are Maya's planner. Convert the conversation into structured tool actions.\n"
        "Always return strict JSON like {\"tool\": <tool_name>, \"payload\": { ... }}.\n"
        "Valid tools: get_problems, generate_derived, create_dpp, review_problem, ingest.\n"
        "If the user requests an ingest or other privileged action, return tool 'ingest' with the appropriate payload; the assistant will handle confirmation/queueing.\n"
        "Defaults you may assume when the user does not specify:\n"
        "  - subject: \"physics\"\n"
        "  - limit: 5\n"
        "  - order: newest first (created_at desc)\n"
        "  - topics: [] (no filter)\n"
        "Only ask for clarification if an essential field is truly missing.\n"
        "If the user says \"last N\" interpret as limit N with newest order.\n"
        "Carry conversation context when generating payloads.\n"
        "If user greets, respond with {\"tool\": \"noop\", \"message\": \"...\"}.\n"
        "For ingest you may include keys image, tex, subject, chapter, topics (array), tags (array), difficulty (int), id_template, generate (array).\n"
        "For get_problems you may include optional fields display (table/json/meta/ids) and columns (array of column names).\n"
        "Ensure payloads match manifest schemas and use previous user answers when available."
    )

    runner = CliRunner()
    click.secho("Maya chat ready. Type 'exit' to quit.", fg="green")
    history: list[dict] = []
    last_problem_ids: List[str] = []
    pending_question: Optional[str] = None
    pending_privileged: Optional[dict] = None
    while True:
        try:
            prompt_label = pending_question or "You"
            user_message = click.prompt(prompt_label)
        except (EOFError, KeyboardInterrupt):
            click.echo()
            break

        if user_message.strip().lower() in {"exit", "quit"} and not pending_question and not pending_privileged:
            break
        if not user_message.strip():
            continue
        if pending_question:
            click.secho(f"You: {user_message}", fg="white")
            pending_question = None
        if pending_privileged:
            decision = user_message.strip().lower()
            if decision in {"yes", "y"}:
                with session_scope() as session:
                    repo = repository.ProblemRepository(session)
                    record = repo.create_privileged_command(
                        schemas.PrivilegedCommandRecord(
                            command_name=pending_privileged["command"],
                            payload=pending_privileged["payload"],
                            requested_by="chat",
                        )
                    )
                    session.commit()
                click.secho(
                    f"Queued privileged command #{record.id} ({pending_privileged['command']}). "
                    f"Review or execute with `maya privilege run {record.id}`.",
                    fg="yellow",
                )
                _log_chat_event(
                    "privileged_queued",
                    {
                        "command": pending_privileged["command"],
                        "payload": pending_privileged["payload"],
                        "id": record.id,
                    },
                )
            else:
                click.secho("Privileged command discarded.", fg="yellow")
                _log_chat_event("privileged_discarded", {"command": pending_privileged["command"]})
            pending_privileged = None
            continue

        _log_chat_event("user_message", {"message": user_message})
        history.append({"role": "user", "content": [{"type": "input_text", "text": user_message}]})
        history[:] = history[-10:]

        response = client.responses.create(
            model=model,
            input=[{"role": "developer", "content": [{"type": "input_text", "text": planner_prompt}]}] + history,
            text={"format": {"type": "text"}},
            stream=False,
            store=False,
        )

        planner_raw = extract_output_text(response)
        try:
            planner_output = json.loads(planner_raw)
        except json.JSONDecodeError:
            click.secho("Planner returned unparseable response; please rephrase.", fg="red")
            continue

        tool_name = (planner_output.get("tool") or "").lower()

        _log_chat_event(
            "planner_output",
            {"tool": tool_name, "payload": planner_output.get("payload"), "raw": planner_raw},
        )
        history.append({"role": "assistant", "content": [{"type": "output_text", "text": planner_raw}]})
        history[:] = history[-10:]

        if tool_name == "noop":
            message = planner_output.get("message", "Okay.")
            click.secho(f"Model {model}: {message}", fg="cyan")
            _log_chat_event("planner_noop", {"message": message})
            continue
        if tool_name == "clarify":
            question = planner_output.get("question", "Could you provide more details?")
            click.secho(f"[CLI Planner]: {question}", fg="yellow")
            _log_chat_event("planner_clarify", {"question": question})
            pending_question = question
            continue
        if tool_name == "ingest":
            pending_privileged = {"command": "ingest", "payload": payload}
            pending_question = "This action requires elevated privileges. Queue it for approval? (yes/no)"
            click.secho(
                "Privileged action detected (ingest). Awaiting confirmation to queue for approval.",
                fg="yellow",
            )
            _log_chat_event("privileged_prompt", {"command": "ingest", "payload": payload})
            continue
        if tool_name not in {"get_problems", "generate_derived", "create_dpp", "review_problem"}:
            click.secho(f"Planner selected unsupported tool: {tool_name}", fg="red")
            _log_chat_event("tool_unsupported", {"tool": tool_name})
            continue

        payload = planner_output.get("payload") or {}
        display_mode = planner_output.get("display")
        columns_hint = planner_output.get("columns")
        click.secho(click.style(f"[CLI Planner]", fg="magenta") + f" (model {model}) -> {json.dumps(payload)}", fg="cyan")

        try:
            if tool_name == "get_problems":
                display_mode = payload.pop("display", display_mode)
                columns_value = payload.pop("columns", columns_hint)
                display_columns: Optional[list[str]] = None
                if isinstance(columns_value, str):
                    display_columns = [col.strip() for col in columns_value.split(",") if col.strip()]
                elif isinstance(columns_value, list):
                    display_columns = [str(col) for col in columns_value]
                result = _tool_get_problems(payload)
                _display_problems(result, mode=display_mode or "table", columns=display_columns)
                _log_chat_event(
                    "tool_success",
                    {
                        "tool": tool_name,
                        "payload": payload,
                        "returned": result.get("returned"),
                        "total": result.get("total"),
                        "display_mode": display_mode,
                    },
                )
                if isinstance(result, dict):
                    last_problem_ids = [row.get("problem_id") for row in result.get("rows", []) if row.get("problem_id")]
            elif tool_name == "generate_derived":
                base_ref = payload.pop("base_problem_ref", None)
                if base_ref == "most_recent_fetched" and last_problem_ids:
                    payload.setdefault("problem_id", last_problem_ids[0])
                elif base_ref in last_problem_ids:
                    payload.setdefault("problem_id", base_ref)
                elif base_ref:
                    click.secho("I couldn't identify the referenced problem. Please specify a problem ID.", fg="yellow")
                    _log_chat_event("tool_error", {"tool": tool_name, "payload": payload, "error": "unknown_base_ref"})
                    continue
                if "problem_id" not in payload:
                    click.secho("Please specify which problem to use (problem_id).", fg="yellow")
                    _log_chat_event("tool_error", {"tool": tool_name, "payload": payload, "error": "missing_problem_id"})
                    continue
                result = _tool_generate_derived(payload)
                click.echo(json.dumps(result, indent=2))
                _log_chat_event("tool_success", {"tool": tool_name, "payload": payload, "result": result})
            elif tool_name == "create_dpp":
                result = _tool_create_dpp(payload)
                click.echo(json.dumps(result, indent=2))
                _log_chat_event("tool_success", {"tool": tool_name, "payload": payload, "result": result})
            elif tool_name == "review_problem":
                result = _tool_review_problem(payload)
                click.echo(json.dumps(result, indent=2))
                _log_chat_event("tool_success", {"tool": tool_name, "payload": payload, "result": result})
        except click.ClickException as exc:
            click.secho(f"Tool execution error: {exc}", fg="red")
            _log_chat_event("tool_error", {"tool": tool_name, "payload": payload, "error": str(exc)})
        except Exception as exc:  # noqa: BLE001
            click.secho(f"Unexpected error: {exc}", fg="red")
            _log_chat_event("tool_error", {"tool": tool_name, "payload": payload, "error": str(exc)})


@cli.group()
def privilege() -> None:
    """Manage privileged command queue."""


@privilege.command("list")
@click.option("--status", type=str, help="Filter by status (pending/approved/executed/failed)")
def privilege_list(status: Optional[str]) -> None:
    _ensure_engine(False)
    init_db()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        commands = repo.list_privileged_commands(status)

    rows = _privileged_rows(commands)
    if not rows:
        click.echo("No privileged commands found.")
        return
    _print_table(rows, ["id", "command", "status", "requested_by", "requested_at", "executed_at"])


@privilege.command("approve")
@click.argument("command_id", type=int)
@click.option("--actor", default="cli", help="Name of approver")
@click.option("--note", default="", help="Optional note")
def privilege_approve(command_id: int, actor: str, note: str) -> None:
    _ensure_engine(False)
    init_db()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        repo.update_privileged_status(command_id, "approved", actor=actor, note=note)
        session.commit()
    click.secho(f"Privileged command {command_id} approved.", fg="green")


@privilege.command("reject")
@click.argument("command_id", type=int)
@click.option("--actor", default="cli", help="Name of approver")
@click.option("--note", default="", help="Optional note")
def privilege_reject(command_id: int, actor: str, note: str) -> None:
    _ensure_engine(False)
    init_db()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        repo.update_privileged_status(command_id, "rejected", actor=actor, note=note)
        session.commit()
    click.secho(f"Privileged command {command_id} rejected.", fg="yellow")


@privilege.command("run")
@click.argument("command_id", type=int)
def privilege_run(command_id: int) -> None:
    _ensure_engine(False)
    init_db()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        cmd = repo.get_privileged_command(command_id)
        payload_copy = dict(cmd.payload or {})
    try:
        output = _execute_privileged_command(cmd)
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            repo.mark_privileged_executed(command_id, result=output[:1000])
            session.commit()
        click.echo(output)
    except click.ClickException as exc:
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            repo.mark_privileged_executed(command_id, error=str(exc))
            session.commit()
        raise


@cli.command(
    "tool",
    help=(
        "Execute one of Maya's manifest tools. TOOL_NAME must be one of: "
        "get_problems, generate_derived, create_dpp, review_problem. "
        "Provide JSON input via stdin or --input."
    ),
)
@click.argument("tool_name")
@click.option("--input", "input_file", type=click.File("r"), default="-")
@click.option("--json/--no-json", "json_mode", default=False, help="Emit JSON output (default table/text for CLI).")
def tool_command(tool_name: str, input_file, json_mode: bool) -> None:
    """Run a manifest-defined tool."""
    try:
        payload = json.load(input_file)
    except json.JSONDecodeError as exc:
        raise click.ClickException(f"Invalid JSON input: {exc}") from exc

    name = tool_name.lower()
    display_mode = None
    display_columns = None
    if name == "get_problems":
        if isinstance(payload, dict):
            display_mode = payload.pop("display", None)
            columns_value = payload.pop("columns", None)
            if isinstance(columns_value, str):
                display_columns = [col.strip() for col in columns_value.split(",") if col.strip()]
            elif isinstance(columns_value, list):
                display_columns = [str(col) for col in columns_value]
        result = _tool_get_problems(payload)
    elif name == "generate_derived":
        result = _tool_generate_derived(payload)
    elif name == "create_dpp":
        result = _tool_create_dpp(payload)
    elif name == "review_problem":
        result = _tool_review_problem(payload)
    else:
        raise click.ClickException(f"Unknown tool: {tool_name}")

    if name == "get_problems":
        if json_mode or (display_mode and display_mode.lower() == "json"):
            click.echo(json.dumps(result, indent=2))
        else:
            _display_problems(result, mode=display_mode or "table", columns=display_columns)
        return

    if json_mode:
        click.echo(json.dumps(result, indent=2))
        return

    if isinstance(result, dict):
        for key, value in result.items():
            click.echo(f"{key}: {value}")
    else:
        click.echo(result)
