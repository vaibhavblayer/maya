from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from maya.core import repository, schemas
from maya.core.db import Base


def _make_session() -> Session:
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, expire_on_commit=False, future=True)
    return TestingSession()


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


def test_repository_create_and_fetch_round_trip():
    session = _make_session()
    try:
        repo = repository.ProblemRepository(session)
        record = _sample_problem_record()

        repo.create_problem(record)
        session.commit()

        fetched = repo.get_problem(record.problem_id)
        assert fetched.problem_id == record.problem_id
        assert fetched.original_form.problem_text == record.original_form.problem_text
        assert fetched.metadata.subject == record.metadata.subject
        assert fetched.derived.mcq_single is not None
        assert (
            fetched.alternate_solutions[0].solution_text
            == record.alternate_solutions[0].solution_text
        )
    finally:
        session.close()


def test_repository_add_derived_problem():
    session = _make_session()
    try:
        repo = repository.ProblemRepository(session)
        record = _sample_problem_record()
        repo.create_problem(record)
        session.commit()

        derived_record = schemas.DerivedProblemRecord(
            derived_type=schemas.ProblemFormType.INTEGER,
            status=schemas.DerivedProblemStatus.ACCEPTED,
            version=2,
            payload=schemas.DerivedProblemPayload(
                stem="Integer stem",
                answer="5",
            ),
        )

        repo.add_derived_problem(record.problem_id, derived_record)
        session.commit()

        fetched = repo.get_problem(record.problem_id)
        assert fetched.derived.integer_type is not None
        assert fetched.derived.integer_type.version == 2
    finally:
        session.close()
