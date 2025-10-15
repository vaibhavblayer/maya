"""Command line entry points for the Maya toolkit."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Optional

import click

from maya.ai_tools import DerivedGenerator
from maya.ai_tools.derived import DerivedProblemError
from maya.core import repository, schemas
from maya.core.db import (
    configure_engine,
    get_database_path,
    init_db,
    reset_engine,
    session_scope,
)

SUBJECT_PREFIX = {
    schemas.Subject.PHYSICS: "phy",
    schemas.Subject.MATH: "mat",
    schemas.Subject.BIOLOGY: "bio",
}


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
