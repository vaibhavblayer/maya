"""Repository layer for interacting with Maya database models."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Optional

from sqlalchemy import func, select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.orm import Session

from maya.core import models, schemas


class ProblemNotFoundError(Exception):
    """Raised when a problem cannot be located in the database."""


class ProblemRepository:
    """High-level database operations for canonical and derived problems."""

    def __init__(self, session: Session):
        self._session = session

    # ------------------------------------------------------------------
    # Create operations
    # ------------------------------------------------------------------
    def create_problem(self, record: schemas.ProblemRecord) -> models.Problem:
        """Persist a new canonical problem along with nested records."""
        problem = models.Problem(
            id=record.problem_id,
            subject=record.metadata.subject.value,
            chapter=record.metadata.chapter,
            topics=record.metadata.topics,
            difficulty=record.metadata.difficulty,
            tags=record.metadata.tags,
            concepts_used=record.concepts_used,
            idea_used=record.idea_used,
            version=record.version,
        )

        original_form = record.original_form
        problem.original_form = models.ProblemOriginal(
            form_type=original_form.type.value,
            exam_tags=original_form.exam_tags,
            exam_type=original_form.exam_type,
            problem_text=original_form.problem_text,
            options=original_form.options,
            answer_raw=original_form.answer_raw,
            solution_text=original_form.solution_text,
            created_by=original_form.created_by,
            created_at=original_form.created_at,
        )

        for derived in _iter_derived_records(record.derived):
            problem.derived_problems.append(_to_derived_model(record.problem_id, derived))

        for alt_solution in record.alternate_solutions:
            problem.alternate_solutions.append(
                models.AlternateSolution(
                    solution_text=alt_solution.solution_text,
                    created_by=alt_solution.created_by,
                    created_at=alt_solution.created_at,
                )
            )

        self._session.add(problem)
        return problem

    # ------------------------------------------------------------------
    # Fetch operations
    # ------------------------------------------------------------------
    def get_problem(self, problem_id: str) -> schemas.ProblemRecord:
        """Fetch a problem by ID, returning the canonical Pydantic record."""
        stmt = select(models.Problem).where(models.Problem.id == problem_id)

        try:
            problem = self._session.execute(stmt).scalar_one()
        except NoResultFound as exc:
            raise ProblemNotFoundError(problem_id) from exc

        return _to_problem_record(problem)

    def _problems_query(
        self,
        *,
        subject: Optional[schemas.Subject] = None,
        topics: Optional[Iterable[str]] = None,
        difficulty_min: Optional[int] = None,
        difficulty_max: Optional[int] = None,
    ):
        stmt = select(models.Problem)
        if subject:
            stmt = stmt.where(models.Problem.subject == subject.value)
        if difficulty_min is not None:
            stmt = stmt.where(models.Problem.difficulty >= difficulty_min)
        if difficulty_max is not None:
            stmt = stmt.where(models.Problem.difficulty <= difficulty_max)
        if topics:
            for topic in topics:
                stmt = stmt.where(models.Problem.topics.contains([topic]))
        return stmt

    def list_problems(
        self,
        *,
        subject: Optional[schemas.Subject] = None,
        topics: Optional[Iterable[str]] = None,
        difficulty_min: Optional[int] = None,
        difficulty_max: Optional[int] = None,
        limit: Optional[int] = None,
        order: str = "created_at_desc",
        raw: bool = False,
    ):
        """Return problems filtered by optional criteria."""
        stmt = self._problems_query(
            subject=subject,
            topics=topics,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
        )

        order_lower = (order or "created_at_desc").lower()
        if order_lower in {"created_at_desc", "newest", "desc"}:
            stmt = stmt.order_by(models.Problem.created_at.desc())
        elif order_lower in {"created_at_asc", "oldest", "asc"}:
            stmt = stmt.order_by(models.Problem.created_at.asc())
        else:
            stmt = stmt.order_by(models.Problem.created_at.desc())

        if limit is not None:
            stmt = stmt.limit(limit)

        results = self._session.execute(stmt).scalars().all()
        if raw:
            return results
        return [_to_problem_record(problem) for problem in results]

    def count_problems(
        self,
        *,
        subject: Optional[schemas.Subject] = None,
        topics: Optional[Iterable[str]] = None,
        difficulty_min: Optional[int] = None,
        difficulty_max: Optional[int] = None,
    ) -> int:
        stmt = self._problems_query(
            subject=subject,
            topics=topics,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
        )
        count_stmt = stmt.with_only_columns(func.count()).order_by(None)
        return int(self._session.execute(count_stmt).scalar() or 0)

    # ------------------------------------------------------------------
    # Derived & alternate solution operations
    # ------------------------------------------------------------------
    def add_derived_problem(
        self, problem_id: str, derived_record: schemas.DerivedProblemRecord
    ) -> models.DerivedProblem:
        problem = self._session.get(models.Problem, problem_id)
        if not problem:
            raise ProblemNotFoundError(problem_id)

        derived = _to_derived_model(problem_id, derived_record)
        problem.derived_problems.append(derived)
        return derived

    def add_alternate_solution(
        self, problem_id: str, solution: schemas.AlternateSolution
    ) -> models.AlternateSolution:
        problem = self._session.get(models.Problem, problem_id)
        if not problem:
            raise ProblemNotFoundError(problem_id)

        alt = models.AlternateSolution(
            solution_text=solution.solution_text,
            created_by=solution.created_by,
            created_at=solution.created_at,
        )
        problem.alternate_solutions.append(alt)
        return alt

    def add_variant_relation(
        self,
        parent_problem_id: str,
        child_problem_id: str,
        relation_type: str,
    ) -> models.ProblemVariant:
        parent = self._session.get(models.Problem, parent_problem_id)
        child = self._session.get(models.Problem, child_problem_id)
        if not parent or not child:
            missing = parent_problem_id if not parent else child_problem_id
            raise ProblemNotFoundError(missing)
        variant = models.ProblemVariant(
            parent_problem_id=parent_problem_id,
            child_problem_id=child_problem_id,
            relation_type=relation_type,
        )
        self._session.add(variant)
        return variant

    def next_derived_version(
        self, problem_id: str, derived_type: schemas.ProblemFormType
    ) -> int:
        """Return the next version number for a derived type of a problem."""
        stmt = (
            select(func.max(models.DerivedProblem.version))
            .where(models.DerivedProblem.problem_id == problem_id)
            .where(models.DerivedProblem.derived_type == derived_type.value)
        )
        current = self._session.execute(stmt).scalar()
        if current is None:
            return 1
        return current + 1

    def get_derived_problem(
        self,
        problem_id: str,
        derived_type: schemas.ProblemFormType,
        version: Optional[int] = None,
    ) -> models.DerivedProblem:
        stmt = select(models.DerivedProblem).where(
            models.DerivedProblem.problem_id == problem_id,
            models.DerivedProblem.derived_type == derived_type.value,
        )
        if version is not None:
            stmt = stmt.where(models.DerivedProblem.version == version)
        else:
            stmt = stmt.order_by(models.DerivedProblem.version.desc()).limit(1)

        try:
            derived = self._session.execute(stmt).scalar_one()
        except NoResultFound as exc:
            raise ProblemNotFoundError(
                f"Derived problem not found for {problem_id} ({derived_type.value})"
            ) from exc
        return derived

    def update_derived_status(
        self,
        problem_id: str,
        derived_type: schemas.ProblemFormType,
        status: schemas.DerivedProblemStatus,
        version: Optional[int] = None,
    ) -> int:
        derived = self.get_derived_problem(problem_id, derived_type, version)
        derived.status = status.value
        self._session.add(derived)
        return derived.version

    def list_derived_problems(
        self,
        problem_id: str,
        status: Optional[schemas.DerivedProblemStatus] = None
    ) -> list[models.DerivedProblem]:
        """Get all derived problems for a canonical problem."""
        stmt = select(models.DerivedProblem).where(
            models.DerivedProblem.problem_id == problem_id
        )
        if status:
            stmt = stmt.where(models.DerivedProblem.status == status.value)
        
        stmt = stmt.order_by(
            models.DerivedProblem.derived_type,
            models.DerivedProblem.version.desc()
        )
        
        return self._session.execute(stmt).scalars().all()

    # Privileged command helpers -------------------------------------------------

    def create_privileged_command(
        self,
        command: schemas.PrivilegedCommandRecord,
    ) -> models.PrivilegedCommand:
        record = models.PrivilegedCommand(
            command_name=command.command_name,
            payload=command.payload,
            status=command.status,
            requested_by=command.requested_by,
        )
        self._session.add(record)
        self._session.flush()
        return record

    def list_privileged_commands(self, status: Optional[str] = None) -> list[models.PrivilegedCommand]:
        stmt = select(models.PrivilegedCommand)
        if status:
            stmt = stmt.where(models.PrivilegedCommand.status == status)
        stmt = stmt.order_by(models.PrivilegedCommand.requested_at.desc())
        return self._session.execute(stmt).scalars().all()

    def get_privileged_command(self, command_id: int) -> models.PrivilegedCommand:
        cmd = self._session.get(models.PrivilegedCommand, command_id)
        if not cmd:
            raise ProblemNotFoundError(f"Privileged command {command_id} not found")
        return cmd

    def update_privileged_status(
        self,
        command_id: int,
        status: str,
        *,
        actor: Optional[str] = None,
        note: Optional[str] = None,
    ) -> models.PrivilegedCommand:
        cmd = self.get_privileged_command(command_id)
        cmd.status = status
        if status in {"approved", "rejected"}:
            cmd.approved_by = actor
            cmd.approved_at = datetime.now(timezone.utc)
            if note:
                cmd.result_summary = note
        self._session.add(cmd)
        return cmd

    def mark_privileged_executed(
        self,
        command_id: int,
        *,
        result: Optional[str] = None,
        error: Optional[str] = None,
    ) -> models.PrivilegedCommand:
        cmd = self.get_privileged_command(command_id)
        cmd.executed_at = datetime.now(timezone.utc)
        if result:
            cmd.result_summary = result
        if error:
            cmd.error_message = error
            cmd.status = "failed"
        else:
            cmd.status = "executed"
        self._session.add(cmd)
        return cmd


# ------------------------------------------------------------------------------
# Conversion helpers
# ------------------------------------------------------------------------------
def _iter_derived_records(
    collection: schemas.DerivedProblemCollection,
) -> Iterable[schemas.DerivedProblemRecord]:
    for attr in (
        "mcq_single",
        "mcq_multi",
        "integer_type",
        "assertion_reason",
        "match_type",
        "subjective_type",
    ):
        record = getattr(collection, attr, None)
        if record is not None:
            yield record


def _to_derived_model(
    problem_id: str, derived_record: schemas.DerivedProblemRecord
) -> models.DerivedProblem:
    return models.DerivedProblem(
        problem_id=problem_id,
        derived_type=derived_record.derived_type.value,
        status=derived_record.status.value,
        version=derived_record.version,
        prompt_version=derived_record.prompt_version,
        payload=derived_record.payload.model_dump(),
        review_notes=derived_record.review_notes,
        pdf_path=derived_record.pdf_path,
        pdf_hash=derived_record.pdf_hash,
        thumbnail_path=derived_record.thumbnail_path,
    )


def _to_problem_record(problem: models.Problem) -> schemas.ProblemRecord:
    original = problem.original_form
    derived_collection = schemas.DerivedProblemCollection()

    for derived in problem.derived_problems:
        record = schemas.DerivedProblemRecord(
            derived_type=schemas.ProblemFormType(derived.derived_type),
            status=schemas.DerivedProblemStatus(derived.status),
            version=derived.version,
            prompt_version=derived.prompt_version,
            payload=schemas.DerivedProblemPayload.model_validate(derived.payload),
            pdf_path=derived.pdf_path,
            pdf_hash=derived.pdf_hash,
            thumbnail_path=derived.thumbnail_path,
            review_notes=derived.review_notes,
        )
        setattr(
            derived_collection,
            derived.derived_type,
            record,
        )

    alternate_solutions = [
        schemas.AlternateSolution(
            solution_text=alt.solution_text,
            created_by=alt.created_by,
            created_at=alt.created_at,
        )
        for alt in problem.alternate_solutions
    ]

    return schemas.ProblemRecord(
        problem_id=problem.id,
        original_form=schemas.OriginalProblemForm(
            type=schemas.ProblemFormType(original.form_type),
            exam_tags=original.exam_tags,
            exam_type=original.exam_type,
            problem_text=original.problem_text,
            options=original.options,
            answer_raw=original.answer_raw,
            solution_text=original.solution_text,
            created_by=original.created_by,
            created_at=original.created_at,
        ),
        metadata=schemas.ProblemMetadata(
            subject=schemas.Subject(problem.subject),
            chapter=problem.chapter,
            topics=problem.topics or [],
            difficulty=problem.difficulty,
            tags=problem.tags or [],
        ),
        derived=derived_collection,
        relations=schemas.RelationRecord(
            variants_of=[variant.parent_problem_id for variant in problem.child_variants],
            variant_children=[variant.child_problem_id for variant in problem.parent_variants],
        ),
        concepts_used=problem.concepts_used or [],
        idea_used=problem.idea_used,
        alternate_solutions=alternate_solutions,
        version=problem.version,
    )
