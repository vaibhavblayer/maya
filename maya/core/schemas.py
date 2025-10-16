"""Pydantic models mirroring the canonical problem schema."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, ConfigDict, field_validator


class Subject(str, enum.Enum):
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


class OriginalProblemForm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: ProblemFormType
    exam_tags: List[str] = Field(default_factory=list)
    exam_type: Optional[str] = None
    problem_text: str
    options: Optional[Any] = None
    answer_raw: Optional[str] = None
    solution_text: Optional[str] = None
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None


class ProblemMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: Subject
    chapter: Optional[str] = None
    topics: List[str] = Field(default_factory=list)
    difficulty: Optional[int] = None
    tags: List[str] = Field(default_factory=list)


class DerivedProblemPayload(BaseModel):
    model_config = ConfigDict(extra="allow")

    stem: Optional[str] = None
    options: Optional[Any] = None
    answer: Optional[str] = None
    solution: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DerivedProblemRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    derived_type: ProblemFormType
    status: DerivedProblemStatus = DerivedProblemStatus.DRAFT
    version: int = 1
    prompt_version: Optional[str] = None
    payload: DerivedProblemPayload = Field(default_factory=DerivedProblemPayload)
    pdf_path: Optional[str] = None
    pdf_hash: Optional[str] = None
    thumbnail_path: Optional[str] = None
    review_notes: Optional[str] = None


class DerivedProblemCollection(BaseModel):
    model_config = ConfigDict(extra="allow")

    mcq_single: Optional[DerivedProblemRecord] = None
    mcq_multi: Optional[DerivedProblemRecord] = None
    integer_type: Optional[DerivedProblemRecord] = None
    assertion_reason: Optional[DerivedProblemRecord] = None
    match_type: Optional[DerivedProblemRecord] = None
    subjective_type: Optional[DerivedProblemRecord] = None


class RelationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    variants_of: List[str] = Field(default_factory=list)
    variant_children: List[str] = Field(default_factory=list)


class AuditLogEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actor: str
    action: str
    result: Optional[str] = None
    model: Optional[str] = None
    prompt_hash: Optional[str] = None
    time: datetime = Field(default_factory=datetime.utcnow)
    payload: Dict[str, Any] = Field(default_factory=dict)


class ProblemRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    problem_id: str
    original_form: OriginalProblemForm
    metadata: ProblemMetadata
    derived: DerivedProblemCollection = Field(default_factory=DerivedProblemCollection)
    relations: RelationRecord = Field(default_factory=RelationRecord)
    concepts_used: List[str] = Field(default_factory=list)
    idea_used: Optional[str] = None
    alternate_solutions: List["AlternateSolution"] = Field(default_factory=list)
    version: int = 1

    @field_validator("problem_id")
    @classmethod
    def validate_problem_id(cls, value: str) -> str:
        if not value:
            raise ValueError("problem_id must be provided")
        if "_" not in value:
            raise ValueError("problem_id must include subject prefix (e.g. phy_<uuid>)")
        prefix, _, _ = value.partition("_")
        if prefix not in {subj.value[:3] for subj in Subject}:  # type: ignore[attr-defined]
            raise ValueError("problem_id prefix does not match a known subject")
        return value


class AlternateSolution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    solution_text: str
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None


ProblemRecord.model_rebuild()


class PrivilegedCommandRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[int] = None
    command_name: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    status: str = "pending"
    requested_by: Optional[str] = None
    requested_at: Optional[datetime] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    executed_at: Optional[datetime] = None
    result_summary: Optional[str] = None
    error_message: Optional[str] = None
