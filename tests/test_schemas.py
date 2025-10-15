from datetime import datetime, timezone

import pytest

from maya.core import schemas


def _build_problem_record() -> schemas.ProblemRecord:
    created_at = datetime(2025, 1, 1, tzinfo=timezone.utc)

    return schemas.ProblemRecord(
        problem_id="phy_1234",
        original_form=schemas.OriginalProblemForm(
            type=schemas.ProblemFormType.SUBJECTIVE,
            exam_tags=["jee_main"],
            exam_type="jee_main",
            problem_text="Sample LaTeX problem",
            solution_text="Sample solution",
            created_by="vaibhav",
            created_at=created_at,
        ),
        metadata=schemas.ProblemMetadata(
            subject=schemas.Subject.PHYSICS,
            chapter="Gravitation",
            topics=["Gravitation", "Orbit"],
            difficulty=2,
            tags=["satellite", "energy"],
        ),
        derived=schemas.DerivedProblemCollection(
            mcq_single=schemas.DerivedProblemRecord(
                derived_type=schemas.ProblemFormType.MCQ_SINGLE,
                status=schemas.DerivedProblemStatus.DRAFT,
                payload=schemas.DerivedProblemPayload(
                    stem="Derived stem",
                    options=["A", "B", "C", "D"],
                    answer="A",
                ),
            )
        ),
        relations=schemas.RelationRecord(
            variants_of=[],
            variant_children=[],
        ),
        concepts_used=["Newton's law", "Energy conservation"],
        idea_used="Reduce to circular orbit",
        alternate_solutions=[
            schemas.AlternateSolution(
                solution_text="Alternative approach using energy balance.",
                created_by="reviewer_1",
                created_at=created_at,
            )
        ],
        version=1,
    )


def test_problem_record_round_trip():
    record = _build_problem_record()
    serialized = record.model_dump()
    restored = schemas.ProblemRecord.model_validate(serialized)
    assert restored == record


def test_problem_record_requires_subject_prefix():
    with pytest.raises(ValueError):
        schemas.ProblemRecord(
            problem_id="1234",
            original_form=_build_problem_record().original_form,
            metadata=_build_problem_record().metadata,
        )
