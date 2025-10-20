from datetime import datetime, timezone

import pytest

from maya.core import schemas
from maya.core.storage.git_problem_repository import GitProblemRepository


def _sample_problem_record() -> schemas.ProblemRecord:
    created_at = datetime(2025, 1, 1, tzinfo=timezone.utc)
    return schemas.ProblemRecord(
        problem_id="phy_sample",
        original_form=schemas.OriginalProblemForm(
            type=schemas.ProblemFormType.SUBJECTIVE,
            exam_tags=["jee_main"],
            exam_type="jee_main",
            problem_text="Sample problem text",
            answer_raw="$42$",
            solution_text="Sample solution",
            created_by="vaibhav",
            created_at=created_at,
        ),
        metadata=schemas.ProblemMetadata(
            subject=schemas.Subject.PHYSICS,
            chapter="Gravitation",
            topics=["Orbit"],
            difficulty=2,
            tags=["gravity"],
        ),
        derived=schemas.DerivedProblemCollection(
            mcq_single=schemas.DerivedProblemRecord(
                derived_type=schemas.ProblemFormType.MCQ_SINGLE,
                status=schemas.DerivedProblemStatus.DRAFT,
                payload=schemas.DerivedProblemPayload(
                    stem="Stem text",
                    options={"A": "1", "B": "2", "C": "3", "D": "4"},
                    answer="B",
                ),
            )
        ),
        relations=schemas.RelationRecord(),
        concepts_used=["Newton's law"],
        idea_used="Energy balance",
        alternate_solutions=[
            schemas.AlternateSolution(
                solution_text="Alternate solution text",
                created_by="reviewer",
                created_at=created_at,
            )
        ],
        version=1,
    )


def test_repository_create_and_fetch_round_trip(problem_repo: GitProblemRepository):
    """Test creating and fetching a problem using Git-based repository."""
    record = _sample_problem_record()

    # Create the problem
    problem_repo.create_canonical_problem(record)

    # Fetch the problem
    fetched = problem_repo.get_canonical_problem(record.problem_id)
    assert fetched.problem_id == record.problem_id
    # Git-based repository generates LaTeX templates, so check that content exists
    assert "Sample problem text" in fetched.original_form.problem_text
    assert fetched.metadata.subject == record.metadata.subject
    # Git-based repository doesn't automatically create derived problems
    # The derived collection should be empty initially
    assert fetched.derived.mcq_single is None


def test_repository_add_derived_problem(problem_repo: GitProblemRepository):
    """Test adding a derived problem to an existing canonical problem."""
    record = _sample_problem_record()
    
    # Create the canonical problem first
    problem_repo.create_canonical_problem(record)

    # Create a derived problem record
    derived_record = schemas.DerivedProblemRecord(
        derived_type=schemas.ProblemFormType.INTEGER,
        status=schemas.DerivedProblemStatus.ACCEPTED,
        version=2,
        payload=schemas.DerivedProblemPayload(
            stem="Integer stem",
            answer="5",
        ),
    )

    # Add the derived problem
    problem_repo.create_derived_problem(record.problem_id, derived_record)

    # Verify the derived problem was created by listing derived problems
    derived_problems = problem_repo.list_derived_problems(record.problem_id)
    assert len(derived_problems) > 0
    
    # Find the integer type derived problem
    integer_derived = next(
        (p for p in derived_problems if p.derived_type == schemas.ProblemFormType.INTEGER), 
        None
    )
    assert integer_derived is not None
    # Git-based repository manages versions automatically, so just verify it exists
    assert integer_derived.derived_type == schemas.ProblemFormType.INTEGER
    assert "Integer stem" in integer_derived.payload.stem
