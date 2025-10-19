"""Pydantic models mirroring the canonical problem schema."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Any, Dict, List, Optional, Union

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
    COMPREHENSION = "comprehension"


class DerivedProblemStatus(str, enum.Enum):
    DRAFT = "draft"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class LaTeXQuality(str, enum.Enum):
    """LaTeX quality levels."""
    EXCELLENT = "excellent"  # Compiles perfectly, well-formatted
    GOOD = "good"           # Compiles with minor issues
    FAIR = "fair"           # Compiles but needs improvement
    POOR = "poor"           # Compilation issues or poor formatting


class DiagramType(str, enum.Enum):
    """Types of diagrams in problems."""
    TIKZ = "tikz"           # Pure TikZ code
    CIRCUIT = "circuit"     # Circuit diagrams
    GEOMETRY = "geometry"   # Geometric figures
    GRAPH = "graph"         # Mathematical graphs
    PHYSICS = "physics"     # Physics diagrams (forces, etc.)
    NONE = "none"          # No diagram


class SolutionComplexity(str, enum.Enum):
    """Solution complexity levels."""
    SIMPLE = "simple"       # 1-2 steps
    MODERATE = "moderate"   # 3-5 steps
    COMPLEX = "complex"     # 6+ steps or advanced concepts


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


class EnhancedProblemMetadata(BaseModel):
    """Rich metadata for problems with enhanced categorization."""
    
    # Basic classification
    subject: str
    chapter: str
    topics: List[str] = Field(default_factory=list)
    subtopics: List[str] = Field(default_factory=list)
    difficulty: int = Field(ge=1, le=3)
    
    # Enhanced categorization
    concepts: List[str] = Field(default_factory=list)
    prerequisites: List[str] = Field(default_factory=list)
    learning_objectives: List[str] = Field(default_factory=list)
    
    # Cognitive classification
    bloom_level: str = "remember"  # remember, understand, apply, analyze, evaluate, create
    cognitive_load: str = "low"    # low, medium, high
    
    # Content characteristics
    has_formula: bool = False
    has_calculation: bool = False
    has_diagram: bool = False
    diagram_type: DiagramType = DiagramType.NONE
    
    # Exam/source info
    exam_tags: List[str] = Field(default_factory=list)
    exam_year: Optional[int] = None
    source_book: Optional[str] = None
    
    # Quality metrics
    latex_quality: LaTeXQuality = LaTeXQuality.GOOD
    solution_complexity: SolutionComplexity = SolutionComplexity.MODERATE
    completeness_score: float = Field(default=0.0, ge=0.0, le=1.0)


class LaTeXContent(BaseModel):
    """Structured LaTeX content."""
    
    # Raw content
    raw_latex: str
    
    # Processed content
    problem_statement: str
    options: Optional[Dict[str, str]] = None
    solution_latex: str
    
    # Diagram content
    tikz_code: Optional[str] = None
    diagram_description: Optional[str] = None
    
    # Validation
    compiles: bool = False
    compilation_errors: List[str] = Field(default_factory=list)
    preview_path: Optional[str] = None
    
    # LaTeX packages required
    required_packages: List[str] = Field(default_factory=lambda: ["amsmath", "tikz", "tasks"])


class AnswerStructure(BaseModel):
    """Flexible answer structure for different problem types."""
    
    # Answer value(s)
    value: Union[str, int, float, List[str], Dict[str, Any]]
    
    # Answer metadata
    answer_type: str  # "single_choice", "multiple_choice", "numerical", "text"
    unit: Optional[str] = None
    tolerance: Optional[float] = None
    
    # For MCQ
    options: Optional[Dict[str, str]] = None
    correct_options: Optional[List[str]] = None
    
    # For numerical
    significant_figures: Optional[int] = None
    range_min: Optional[float] = None
    range_max: Optional[float] = None
    
    # Explanation
    explanation: Optional[str] = None
    common_mistakes: List[str] = Field(default_factory=list)


class SolutionMethod(BaseModel):
    """Individual solution approach."""
    
    # Method identification
    method_name: str
    method_type: str = "standard"  # standard, alternative, shortcut, conceptual
    
    # Content
    idea: str
    approach: str
    latex_content: str
    
    # Characteristics
    difficulty: int = Field(default=2, ge=1, le=3)  # Default to medium difficulty
    time_estimate: int = 0  # minutes
    requires_diagram: bool = False
    
    # Validation
    compiles: bool = False
    preview_path: Optional[str] = None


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


class LaTeXTemplate(BaseModel):
    """LaTeX template configuration."""
    
    template_name: str
    document_class: str = "standalone"
    document_options: List[str] = Field(default_factory=lambda: ["preview", "margin=2mm"])
    
    required_packages: List[str] = Field(default_factory=lambda: [
        "amsmath", "amssymb", "tikz", "tasks", "enumitem"
    ])
    
    tikz_libraries: List[str] = Field(default_factory=lambda: [
        "arrows.meta", "positioning", "shapes", "calc"
    ])
    
    custom_commands: List[str] = Field(default_factory=list)
    
    def generate_preamble(self) -> str:
        """Generate LaTeX preamble."""
        options = ",".join(self.document_options)
        preamble = f"\\documentclass[{options}]{{{self.document_class}}}\n"
        
        for package in self.required_packages:
            preamble += f"\\usepackage{{{package}}}\n"
        
        if self.tikz_libraries:
            libs = ",".join(self.tikz_libraries)
            preamble += f"\\usetikzlibrary{{{libs}}}\n"
        
        for command in self.custom_commands:
            preamble += f"{command}\n"
        
        return preamble


# Default templates for different problem types
MCQ_TEMPLATE = LaTeXTemplate(
    template_name="mcq_standard",
    required_packages=["amsmath", "amssymb", "enumitem"],
    tikz_libraries=["arrows.meta", "positioning"]
)

SUBJECTIVE_TEMPLATE = LaTeXTemplate(
    template_name="subjective_standard", 
    required_packages=["amsmath", "amssymb", "tikz", "enumitem"],
    tikz_libraries=["arrows.meta", "positioning", "shapes"]
)

INTEGER_TEMPLATE = LaTeXTemplate(
    template_name="integer_standard",
    required_packages=["amsmath", "tikz"],
    tikz_libraries=["arrows.meta"]
)
