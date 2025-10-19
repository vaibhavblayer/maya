"""
Enhanced schemas for the LaTeX-first pipeline.
These extend the existing schemas with richer structure and validation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from enum import Enum

from pydantic import BaseModel, Field, field_validator


class LaTeXQuality(str, Enum):
    """LaTeX quality levels."""
    EXCELLENT = "excellent"  # Compiles perfectly, well-formatted
    GOOD = "good"           # Compiles with minor issues
    FAIR = "fair"           # Compiles but needs improvement
    POOR = "poor"           # Compilation issues or poor formatting


class DiagramType(str, Enum):
    """Types of diagrams in problems."""
    TIKZ = "tikz"           # Pure TikZ code
    CIRCUIT = "circuit"     # Circuit diagrams
    GEOMETRY = "geometry"   # Geometric figures
    GRAPH = "graph"         # Mathematical graphs
    PHYSICS = "physics"     # Physics diagrams (forces, etc.)
    NONE = "none"          # No diagram


class SolutionComplexity(str, Enum):
    """Solution complexity levels."""
    SIMPLE = "simple"       # 1-2 steps
    MODERATE = "moderate"   # 3-5 steps
    COMPLEX = "complex"     # 6+ steps or advanced concepts


class EnhancedProblemMetadata(BaseModel):
    """Rich metadata for problems."""
    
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


class EnhancedCanonicalProblem(BaseModel):
    """Enhanced canonical problem with rich structure."""
    
    # Identification
    problem_id: str
    version: int = 1
    
    # Metadata
    metadata: EnhancedProblemMetadata
    
    # Content
    latex_content: LaTeXContent
    answer: AnswerStructure
    
    # Solutions
    primary_solution: SolutionMethod
    alternative_solutions: List[SolutionMethod] = Field(default_factory=list)
    
    # Concept explanation
    concept_explanation: Optional[str] = None
    concept_latex: Optional[str] = None
    
    # Source tracking
    source_file: Optional[str] = None
    created_by: str = "system"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Quality assessment
    quality_score: float = Field(default=0.0, ge=0.0, le=1.0)
    review_status: str = "pending"  # pending, approved, rejected, needs_revision
    review_notes: Optional[str] = None
    
    @field_validator('problem_id')
    @classmethod
    def validate_problem_id(cls, v):
        if not v or '_' not in v:
            raise ValueError('Problem ID must follow format: {subject}_{uuid}')
        prefix = v.split('_')[0]
        if prefix not in ['phy', 'mat', 'bio']:
            raise ValueError('Problem ID must start with valid subject prefix')
        return v


class DerivedProblemSpec(BaseModel):
    """Specification for derived problem generation."""
    
    # Target type
    target_type: str  # mcq_single, mcq_multi, integer_type, etc.
    
    # Generation parameters
    maintain_difficulty: bool = True
    preserve_concepts: bool = True
    add_distractors: bool = True
    
    # LaTeX requirements
    use_tikz: bool = True
    use_align_env: bool = True
    use_tasks_package: bool = True
    
    # Content requirements
    include_multiple_solutions: bool = True
    include_concept_explanation: bool = True
    include_common_mistakes: bool = False
    
    # Validation requirements
    must_compile: bool = True
    generate_preview: bool = True


class EnhancedDerivedProblem(BaseModel):
    """Enhanced derived problem with validation."""
    
    # Relationship
    parent_problem_id: str
    derived_type: str
    version: int = 1
    
    # Generation info
    generation_spec: DerivedProblemSpec
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    generated_by: str = "llm"
    
    # Content
    latex_content: LaTeXContent
    answer: AnswerStructure
    solutions: List[SolutionMethod] = Field(default_factory=list)
    
    # Validation
    validation_passed: bool = False
    validation_errors: List[str] = Field(default_factory=list)
    
    # Quality
    quality_score: float = Field(default=0.0, ge=0.0, le=1.0)
    human_reviewed: bool = False
    
    # Status
    status: str = "draft"  # draft, validated, approved, published


class PipelineResult(BaseModel):
    """Result of processing through the enhanced pipeline."""
    
    # Input info
    source_file: str
    processed_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Canonical result
    canonical_problem: EnhancedCanonicalProblem
    canonical_success: bool = True
    canonical_errors: List[str] = Field(default_factory=list)
    
    # Derived results
    derived_problems: Dict[str, EnhancedDerivedProblem] = Field(default_factory=dict)
    derived_success_count: int = 0
    derived_total_count: int = 0
    
    # Overall metrics
    processing_time: float = 0.0  # seconds
    overall_success: bool = True
    quality_score: float = Field(default=0.0, ge=0.0, le=1.0)
    
    # Validation summary
    latex_compilation_success: bool = True
    preview_files_generated: List[str] = Field(default_factory=list)
    
    @property
    def success_rate(self) -> float:
        if self.derived_total_count == 0:
            return 1.0 if self.canonical_success else 0.0
        return self.derived_success_count / self.derived_total_count


class BatchProcessingResult(BaseModel):
    """Result of batch processing multiple files."""
    
    # Batch info
    batch_id: str
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    
    # File results
    file_results: List[PipelineResult] = Field(default_factory=list)
    
    # Summary statistics
    total_files: int = 0
    successful_files: int = 0
    failed_files: int = 0
    
    total_problems: int = 0
    successful_problems: int = 0
    
    # Quality metrics
    average_quality_score: float = 0.0
    latex_success_rate: float = 0.0
    
    # Performance
    total_processing_time: float = 0.0
    average_time_per_file: float = 0.0
    
    @property
    def success_rate(self) -> float:
        return self.successful_files / self.total_files if self.total_files > 0 else 0.0


# LaTeX template configurations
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