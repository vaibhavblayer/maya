"""SQLAlchemy ORM models representing Maya's problem domain."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from maya.core.db import Base


class SubjectEnum(str, enum.Enum):
    PHYSICS = "physics"
    MATH = "math"
    BIOLOGY = "biology"


class ProblemFormType(str, enum.Enum):
    SUBJECTIVE = "subjective"
    MCQ_SINGLE = "mcq_single"
    MCQ_MULTI = "mcq_multi"
    INTEGER = "integer_type"
    ASSERTION_REASON = "assertion_reason"
    MATCH_TYPE = "match_type"
    SUBJECTIVE_TYPE = "subjective_type"


class DerivedProblemStatus(str, enum.Enum):
    DRAFT = "draft"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Problem(Base):
    __tablename__ = "problems"

    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    subject: Mapped[str] = mapped_column(String(32), nullable=False)
    chapter: Mapped[str | None] = mapped_column(String(128))
    topics: Mapped[list[str]] = mapped_column(JSON, default=list)
    difficulty: Mapped[int | None] = mapped_column(Integer)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    concepts_used: Mapped[list[str]] = mapped_column(JSON, default=list)
    idea_used: Mapped[str | None] = mapped_column(Text)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    original_form: Mapped["ProblemOriginal"] = relationship(
        "ProblemOriginal",
        uselist=False,
        back_populates="problem",
        cascade="all, delete-orphan",
    )
    derived_problems: Mapped[list["DerivedProblem"]] = relationship(
        "DerivedProblem",
        back_populates="problem",
        cascade="all, delete-orphan",
    )
    alternate_solutions: Mapped[list["AlternateSolution"]] = relationship(
        "AlternateSolution",
        back_populates="problem",
        cascade="all, delete-orphan",
    )
    parent_variants: Mapped[list["ProblemVariant"]] = relationship(
        "ProblemVariant",
        foreign_keys="ProblemVariant.parent_problem_id",
        back_populates="parent",
        cascade="all, delete-orphan",
    )
    child_variants: Mapped[list["ProblemVariant"]] = relationship(
        "ProblemVariant",
        foreign_keys="ProblemVariant.child_problem_id",
        back_populates="child",
        cascade="all, delete-orphan",
    )


class ProblemOriginal(Base):
    __tablename__ = "problem_originals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("problems.id", ondelete="CASCADE"), unique=True
    )
    form_type: Mapped[str] = mapped_column(String(32), nullable=False)
    exam_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    exam_type: Mapped[str | None] = mapped_column(String(64))
    problem_text: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[dict | list | None] = mapped_column(JSON)
    answer_raw: Mapped[str | None] = mapped_column(Text)
    solution_text: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    problem: Mapped[Problem] = relationship("Problem", back_populates="original_form")


class DerivedProblem(Base):
    __tablename__ = "derived_problems"
    __table_args__ = (
        UniqueConstraint("problem_id", "derived_type", "version", name="uq_derived_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False
    )
    derived_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=DerivedProblemStatus.DRAFT.value
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    prompt_version: Mapped[str | None] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    review_notes: Mapped[str | None] = mapped_column(Text)
    pdf_path: Mapped[str | None] = mapped_column(String(256))
    pdf_hash: Mapped[str | None] = mapped_column(String(128))
    thumbnail_path: Mapped[str | None] = mapped_column(String(256))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    problem: Mapped[Problem] = relationship("Problem", back_populates="derived_problems")


class ProblemVariant(Base):
    __tablename__ = "problem_variants"
    __table_args__ = (
        UniqueConstraint(
            "parent_problem_id",
            "child_problem_id",
            name="uq_variant_relationship",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_problem_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False
    )
    child_problem_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False
    )
    relation_type: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    parent: Mapped[Problem] = relationship(
        "Problem",
        foreign_keys=[parent_problem_id],
        back_populates="parent_variants",
    )
    child: Mapped[Problem] = relationship(
        "Problem",
        foreign_keys=[child_problem_id],
        back_populates="child_variants",
    )


class AuditLogEntry(Base):
    __tablename__ = "audit_log_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str | None] = mapped_column(String(48), ForeignKey("problems.id"))
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    result: Mapped[str | None] = mapped_column(String(32))
    model: Mapped[str | None] = mapped_column(String(64))
    prompt_hash: Mapped[str | None] = mapped_column(String(128))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    problem: Mapped[Problem | None] = relationship("Problem")


class AlternateSolution(Base):
    __tablename__ = "alternate_solutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False
    )
    solution_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    problem: Mapped[Problem] = relationship("Problem", back_populates="alternate_solutions")


class PrivilegedCommand(Base):
    __tablename__ = "privileged_commands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    command_name: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    requested_by: Mapped[str | None] = mapped_column(String(64))
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    approved_by: Mapped[str | None] = mapped_column(String(64))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result_summary: Mapped[str | None] = mapped_column(Text)
    error_message: Mapped[str | None] = mapped_column(Text)
