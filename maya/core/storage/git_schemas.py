"""
Git-based file storage schemas for Maya problems.

This module defines the YAML schemas and validation functions for storing
problems in Git repositories using file-based storage.
"""

from __future__ import annotations

import enum
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator

from maya.core.schemas import Subject, ProblemFormType, DiagramType, LaTeXQuality, SolutionComplexity


class ProblemStatus(str, enum.Enum):
    """Problem status for Git workflow."""
    DRAFT = "draft"
    REVIEW = "review"
    APPROVED = "approved"
    ARCHIVED = "archived"


class RelationshipType(str, enum.Enum):
    """Type of relationship between problems."""
    DERIVED = "derived"
    VARIANT = "variant"


class VariantStrategy(str, enum.Enum):
    """Strategy used for creating variants."""
    NUMERICAL = "numerical"
    CONCEPTUAL = "conceptual"
    CONTEXT = "context"
    CALCULUS = "calculus"
    NUMERICAL_CONTEXT = "numerical_context"


class CanonicalProblemMetadata(BaseModel):
    """
    Metadata schema for canonical problems stored in metadata.yaml files.
    
    This represents the core information about a canonical problem that gets
    stored alongside the LaTeX content in Git repositories.
    """
    model_config = ConfigDict(extra="forbid")
    
    # Core identification
    problem_id: str = Field(..., description="Unique problem identifier")
    type: str = Field(default="canonical", description="Problem type")
    
    # Subject classification
    subject: Subject = Field(..., description="Subject area")
    chapter: Optional[str] = Field(None, description="Chapter or topic area")
    topics: List[str] = Field(default_factory=list, description="Specific topics covered")
    subtopics: List[str] = Field(default_factory=list, description="Detailed subtopics")
    
    # Difficulty and categorization
    difficulty: int = Field(..., ge=1, le=5, description="Difficulty level (1-5)")
    tags: List[str] = Field(default_factory=list, description="General tags")
    concepts: List[str] = Field(default_factory=list, description="Mathematical/scientific concepts")
    
    # Content characteristics
    has_formula: bool = Field(default=False, description="Contains mathematical formulas")
    has_calculation: bool = Field(default=False, description="Requires calculations")
    has_diagram: bool = Field(default=False, description="Contains diagrams")
    diagram_type: DiagramType = Field(default=DiagramType.NONE, description="Type of diagram")
    
    # Quality and complexity
    latex_quality: LaTeXQuality = Field(default=LaTeXQuality.GOOD, description="LaTeX quality assessment")
    solution_complexity: SolutionComplexity = Field(default=SolutionComplexity.MODERATE, description="Solution complexity")
    
    # Source information
    source_file: Optional[str] = Field(None, description="Original source file name")
    exam_tags: List[str] = Field(default_factory=list, description="Exam-related tags")
    exam_year: Optional[int] = Field(None, description="Year of exam if applicable")
    source_book: Optional[str] = Field(None, description="Source textbook or material")
    
    # Workflow metadata
    status: ProblemStatus = Field(default=ProblemStatus.DRAFT, description="Current status")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    created_by: Optional[str] = Field(None, description="Creator identifier")
    last_modified: datetime = Field(default_factory=datetime.utcnow, description="Last modification timestamp")
    modified_by: Optional[str] = Field(None, description="Last modifier identifier")
    
    # Version control
    version: int = Field(default=1, description="Version number")
    
    @field_validator("problem_id")
    @classmethod
    def validate_problem_id(cls, value: str) -> str:
        """Validate problem ID format."""
        if not value:
            raise ValueError("problem_id must be provided")
        if "_" not in value:
            raise ValueError("problem_id must include subject prefix (e.g. phy_001)")
        prefix, _, _ = value.partition("_")
        if prefix not in {subj.value[:3] for subj in Subject}:
            raise ValueError("problem_id prefix does not match a known subject")
        return value
    
    @model_validator(mode='after')
    def update_modified_timestamp(self) -> 'CanonicalProblemMetadata':
        """Update last_modified timestamp when model is created/updated."""
        self.last_modified = datetime.utcnow()
        return self


class ParentRelationshipMetadata(BaseModel):
    """
    Metadata schema for derived problems and variants stored in parent.yaml files.
    
    This tracks the relationship between derived/variant problems and their parents.
    """
    model_config = ConfigDict(extra="forbid")
    
    # Parent relationship
    parent_id: str = Field(..., description="ID of the parent problem")
    relationship_type: RelationshipType = Field(..., description="Type of relationship")
    
    # Derived problem specific
    derived_type: Optional[ProblemFormType] = Field(None, description="Type of derived problem")
    
    # Variant specific
    variant_strategy: Optional[VariantStrategy] = Field(None, description="Strategy used for variant")
    variant_number: Optional[int] = Field(None, description="Variant sequence number")
    
    # Generation metadata
    generation_model: Optional[str] = Field(None, description="Model used for generation")
    generation_timestamp: datetime = Field(default_factory=datetime.utcnow, description="When generated")
    generation_prompt_version: Optional[str] = Field(None, description="Prompt version used")
    
    # Quality and status
    status: ProblemStatus = Field(default=ProblemStatus.DRAFT, description="Current status")
    review_notes: Optional[str] = Field(None, description="Review comments")
    
    @model_validator(mode='after')
    def validate_relationship_fields(self) -> 'ParentRelationshipMetadata':
        """Validate that appropriate fields are set based on relationship type."""
        if self.relationship_type == RelationshipType.DERIVED:
            if not self.derived_type:
                raise ValueError("derived_type must be set for derived problems")
        elif self.relationship_type == RelationshipType.VARIANT:
            if not self.variant_strategy:
                raise ValueError("variant_strategy must be set for variants")
        return self


class GitProblemSchema:
    """
    Utility class for handling YAML serialization/deserialization of problem schemas.
    """
    
    @staticmethod
    def serialize_canonical_metadata(metadata: CanonicalProblemMetadata) -> str:
        """Serialize canonical problem metadata to YAML string."""
        # Convert to dict and handle datetime serialization
        data = metadata.model_dump(mode='json')  # Use JSON mode to get string values for enums
        data['created_at'] = metadata.created_at.isoformat()
        data['last_modified'] = metadata.last_modified.isoformat()
        
        return yaml.dump(data, default_flow_style=False, sort_keys=False)
    
    @staticmethod
    def deserialize_canonical_metadata(yaml_content: str) -> CanonicalProblemMetadata:
        """Deserialize YAML string to canonical problem metadata."""
        data = yaml.safe_load(yaml_content)
        
        # Handle datetime parsing
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        if 'last_modified' in data and isinstance(data['last_modified'], str):
            data['last_modified'] = datetime.fromisoformat(data['last_modified'])
        
        return CanonicalProblemMetadata(**data)
    
    @staticmethod
    def serialize_parent_metadata(metadata: ParentRelationshipMetadata) -> str:
        """Serialize parent relationship metadata to YAML string."""
        data = metadata.model_dump(mode='json')  # Use JSON mode to get string values for enums
        data['generation_timestamp'] = metadata.generation_timestamp.isoformat()
        
        return yaml.dump(data, default_flow_style=False, sort_keys=False)
    
    @staticmethod
    def deserialize_parent_metadata(yaml_content: str) -> ParentRelationshipMetadata:
        """Deserialize YAML string to parent relationship metadata."""
        data = yaml.safe_load(yaml_content)
        
        # Handle datetime parsing
        if 'generation_timestamp' in data and isinstance(data['generation_timestamp'], str):
            data['generation_timestamp'] = datetime.fromisoformat(data['generation_timestamp'])
        
        return ParentRelationshipMetadata(**data)


class GitProblemValidator:
    """
    Validation functions for Git-based problem storage.
    """
    
    @staticmethod
    def validate_canonical_metadata_file(file_path: Path) -> tuple[bool, List[str]]:
        """
        Validate a metadata.yaml file for canonical problems.
        
        Returns:
            tuple: (is_valid, list_of_errors)
        """
        errors = []
        
        if not file_path.exists():
            errors.append(f"Metadata file does not exist: {file_path}")
            return False, errors
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Try to deserialize
            GitProblemSchema.deserialize_canonical_metadata(content)
            
        except yaml.YAMLError as e:
            errors.append(f"Invalid YAML syntax: {e}")
        except ValueError as e:
            errors.append(f"Validation error: {e}")
        except Exception as e:
            errors.append(f"Unexpected error: {e}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_parent_metadata_file(file_path: Path) -> tuple[bool, List[str]]:
        """
        Validate a parent.yaml file for derived/variant problems.
        
        Returns:
            tuple: (is_valid, list_of_errors)
        """
        errors = []
        
        if not file_path.exists():
            errors.append(f"Parent metadata file does not exist: {file_path}")
            return False, errors
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Try to deserialize
            GitProblemSchema.deserialize_parent_metadata(content)
            
        except yaml.YAMLError as e:
            errors.append(f"Invalid YAML syntax: {e}")
        except ValueError as e:
            errors.append(f"Validation error: {e}")
        except Exception as e:
            errors.append(f"Unexpected error: {e}")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_problem_directory(problem_dir: Path) -> tuple[bool, List[str]]:
        """
        Validate a complete problem directory structure.
        
        Expected structure:
        - metadata.yaml (required)
        - problem.tex (required)
        - solution.tex (optional)
        - parent.yaml (required for derived/variants)
        - assets/ (optional)
        
        Returns:
            tuple: (is_valid, list_of_errors)
        """
        errors = []
        
        if not problem_dir.exists():
            errors.append(f"Problem directory does not exist: {problem_dir}")
            return False, errors
        
        if not problem_dir.is_dir():
            errors.append(f"Path is not a directory: {problem_dir}")
            return False, errors
        
        # Check required files
        metadata_file = problem_dir / "metadata.yaml"
        problem_file = problem_dir / "problem.tex"
        
        if not metadata_file.exists():
            errors.append(f"Missing required metadata.yaml in {problem_dir}")
        else:
            # Validate metadata file
            is_valid, metadata_errors = GitProblemValidator.validate_canonical_metadata_file(metadata_file)
            if not is_valid:
                errors.extend([f"metadata.yaml: {err}" for err in metadata_errors])
        
        if not problem_file.exists():
            errors.append(f"Missing required problem.tex in {problem_dir}")
        
        # Check for parent.yaml in derived/variant directories
        parent_file = problem_dir / "parent.yaml"
        if parent_file.exists():
            is_valid, parent_errors = GitProblemValidator.validate_parent_metadata_file(parent_file)
            if not is_valid:
                errors.extend([f"parent.yaml: {err}" for err in parent_errors])
        
        return len(errors) == 0, errors


# Example metadata instances for documentation
EXAMPLE_CANONICAL_METADATA = CanonicalProblemMetadata(
    problem_id="phy_001",
    subject=Subject.PHYSICS,
    chapter="Rotational Motion",
    topics=["Angular Momentum", "Kepler's Laws"],
    difficulty=2,
    tags=["conceptual", "derivation"],
    has_formula=True,
    has_calculation=True,
    source_file="original_problem.png",
    created_by="user@example.com"
)

EXAMPLE_DERIVED_PARENT_METADATA = ParentRelationshipMetadata(
    parent_id="phy_001",
    relationship_type=RelationshipType.DERIVED,
    derived_type=ProblemFormType.MCQ_SINGLE,
    generation_model="gpt-4",
    generation_prompt_version="v2.1"
)

EXAMPLE_VARIANT_PARENT_METADATA = ParentRelationshipMetadata(
    parent_id="phy_001",
    relationship_type=RelationshipType.VARIANT,
    variant_strategy=VariantStrategy.NUMERICAL,
    variant_number=1,
    generation_model="gpt-4",
    generation_prompt_version="v2.1"
)


class GitProblemFile(BaseModel):
    """
    Represents a complete problem stored in Git with all its files.
    """
    model_config = ConfigDict(extra="forbid")
    
    # Core metadata
    metadata: CanonicalProblemMetadata
    parent_metadata: Optional[ParentRelationshipMetadata] = None
    
    # LaTeX content
    problem_latex: str = Field(..., description="LaTeX content for the problem")
    solution_latex: Optional[str] = Field(None, description="LaTeX content for the solution")
    
    # File paths (relative to problem directory)
    problem_file: str = Field(default="problem.tex", description="Problem LaTeX file name")
    solution_file: str = Field(default="solution.tex", description="Solution LaTeX file name")
    assets_dir: str = Field(default="assets", description="Assets directory name")
    
    # Assets
    asset_files: List[str] = Field(default_factory=list, description="List of asset file names")


class GitProblemSerializer:
    """
    Handles serialization and deserialization of problems to/from Git file structure.
    """
    
    @staticmethod
    def serialize_problem_to_directory(problem: GitProblemFile, base_dir: Path) -> None:
        """
        Serialize a GitProblemFile to a directory structure.
        
        Creates:
        - metadata.yaml
        - problem.tex
        - solution.tex (if present)
        - parent.yaml (if present)
        - assets/ directory (if assets exist)
        
        Args:
            problem: The problem to serialize
            base_dir: Base directory to create the problem structure in
        """
        # Create base directory
        base_dir.mkdir(parents=True, exist_ok=True)
        
        # Write metadata.yaml
        metadata_path = base_dir / "metadata.yaml"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            f.write(GitProblemSchema.serialize_canonical_metadata(problem.metadata))
        
        # Write parent.yaml if present
        if problem.parent_metadata:
            parent_path = base_dir / "parent.yaml"
            with open(parent_path, 'w', encoding='utf-8') as f:
                f.write(GitProblemSchema.serialize_parent_metadata(problem.parent_metadata))
        
        # Write problem.tex
        problem_path = base_dir / problem.problem_file
        with open(problem_path, 'w', encoding='utf-8') as f:
            f.write(problem.problem_latex)
        
        # Write solution.tex if present
        if problem.solution_latex:
            solution_path = base_dir / problem.solution_file
            with open(solution_path, 'w', encoding='utf-8') as f:
                f.write(problem.solution_latex)
        
        # Create assets directory if assets exist
        if problem.asset_files:
            assets_dir = base_dir / problem.assets_dir
            assets_dir.mkdir(exist_ok=True)
    
    @staticmethod
    def deserialize_problem_from_directory(problem_dir: Path) -> GitProblemFile:
        """
        Deserialize a GitProblemFile from a directory structure.
        
        Args:
            problem_dir: Directory containing the problem files
            
        Returns:
            GitProblemFile: The deserialized problem
            
        Raises:
            FileNotFoundError: If required files are missing
            ValueError: If files contain invalid data
        """
        if not problem_dir.exists():
            raise FileNotFoundError(f"Problem directory does not exist: {problem_dir}")
        
        # Read metadata.yaml
        metadata_path = problem_dir / "metadata.yaml"
        if not metadata_path.exists():
            raise FileNotFoundError(f"Missing metadata.yaml in {problem_dir}")
        
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = GitProblemSchema.deserialize_canonical_metadata(f.read())
        
        # Read parent.yaml if present
        parent_metadata = None
        parent_path = problem_dir / "parent.yaml"
        if parent_path.exists():
            with open(parent_path, 'r', encoding='utf-8') as f:
                parent_metadata = GitProblemSchema.deserialize_parent_metadata(f.read())
        
        # Read problem.tex
        problem_path = problem_dir / "problem.tex"
        if not problem_path.exists():
            raise FileNotFoundError(f"Missing problem.tex in {problem_dir}")
        
        with open(problem_path, 'r', encoding='utf-8') as f:
            problem_latex = f.read()
        
        # Read solution.tex if present
        solution_latex = None
        solution_path = problem_dir / "solution.tex"
        if solution_path.exists():
            with open(solution_path, 'r', encoding='utf-8') as f:
                solution_latex = f.read()
        
        # Check for assets
        asset_files = []
        assets_dir = problem_dir / "assets"
        if assets_dir.exists() and assets_dir.is_dir():
            asset_files = [f.name for f in assets_dir.iterdir() if f.is_file()]
        
        return GitProblemFile(
            metadata=metadata,
            parent_metadata=parent_metadata,
            problem_latex=problem_latex,
            solution_latex=solution_latex,
            asset_files=asset_files
        )
    
    @staticmethod
    def update_problem_in_directory(problem_dir: Path, updates: Dict[str, Any]) -> GitProblemFile:
        """
        Update specific fields of a problem in a directory.
        
        Args:
            problem_dir: Directory containing the problem
            updates: Dictionary of fields to update
            
        Returns:
            GitProblemFile: The updated problem
        """
        # First deserialize the existing problem
        problem = GitProblemSerializer.deserialize_problem_from_directory(problem_dir)
        
        # Apply updates to metadata
        if 'metadata' in updates:
            for key, value in updates['metadata'].items():
                if hasattr(problem.metadata, key):
                    setattr(problem.metadata, key, value)
        
        # Apply updates to parent metadata
        if 'parent_metadata' in updates and problem.parent_metadata:
            for key, value in updates['parent_metadata'].items():
                if hasattr(problem.parent_metadata, key):
                    setattr(problem.parent_metadata, key, value)
        
        # Apply updates to LaTeX content
        if 'problem_latex' in updates:
            problem.problem_latex = updates['problem_latex']
        
        if 'solution_latex' in updates:
            problem.solution_latex = updates['solution_latex']
        
        # Serialize back to directory
        GitProblemSerializer.serialize_problem_to_directory(problem, problem_dir)
        
        return problem
    
    @staticmethod
    def copy_problem_to_new_directory(source_dir: Path, target_dir: Path, 
                                    metadata_updates: Optional[Dict[str, Any]] = None) -> GitProblemFile:
        """
        Copy a problem from one directory to another with optional metadata updates.
        
        Args:
            source_dir: Source problem directory
            target_dir: Target directory to copy to
            metadata_updates: Optional updates to apply to metadata
            
        Returns:
            GitProblemFile: The copied problem
        """
        # Deserialize source problem
        problem = GitProblemSerializer.deserialize_problem_from_directory(source_dir)
        
        # Apply metadata updates if provided
        if metadata_updates:
            for key, value in metadata_updates.items():
                if hasattr(problem.metadata, key):
                    setattr(problem.metadata, key, value)
        
        # Copy assets if they exist
        source_assets = source_dir / "assets"
        if source_assets.exists():
            target_assets = target_dir / "assets"
            target_assets.mkdir(parents=True, exist_ok=True)
            
            import shutil
            for asset_file in source_assets.iterdir():
                if asset_file.is_file():
                    shutil.copy2(asset_file, target_assets / asset_file.name)
        
        # Serialize to target directory
        GitProblemSerializer.serialize_problem_to_directory(problem, target_dir)
        
        return problem


class GitProblemBatch:
    """
    Utility for batch operations on multiple problems in a Git repository.
    """
    
    @staticmethod
    def find_all_problems(repo_root: Path) -> Dict[str, Path]:
        """
        Find all problems in a Git repository.
        
        Args:
            repo_root: Root of the Git repository
            
        Returns:
            Dict mapping problem_id to problem directory path
        """
        problems = {}
        
        # Search in canonical, derived, and variants directories
        for subdir in ["canonical", "derived", "variants"]:
            subdir_path = repo_root / subdir
            if subdir_path.exists():
                for problem_dir in subdir_path.iterdir():
                    if problem_dir.is_dir():
                        metadata_file = problem_dir / "metadata.yaml"
                        if metadata_file.exists():
                            try:
                                with open(metadata_file, 'r', encoding='utf-8') as f:
                                    metadata = GitProblemSchema.deserialize_canonical_metadata(f.read())
                                problems[metadata.problem_id] = problem_dir
                            except Exception:
                                # Skip invalid problems
                                continue
        
        return problems
    
    @staticmethod
    def validate_repository(repo_root: Path) -> Dict[str, List[str]]:
        """
        Validate all problems in a repository.
        
        Args:
            repo_root: Root of the Git repository
            
        Returns:
            Dict mapping problem_id to list of validation errors
        """
        problems = GitProblemBatch.find_all_problems(repo_root)
        validation_results = {}
        
        for problem_id, problem_dir in problems.items():
            is_valid, errors = GitProblemValidator.validate_problem_directory(problem_dir)
            if not is_valid:
                validation_results[problem_id] = errors
        
        return validation_results
    
    @staticmethod
    def export_problems_to_dict(repo_root: Path) -> Dict[str, Dict[str, Any]]:
        """
        Export all problems in a repository to a dictionary format.
        
        Args:
            repo_root: Root of the Git repository
            
        Returns:
            Dict mapping problem_id to problem data
        """
        problems = GitProblemBatch.find_all_problems(repo_root)
        exported = {}
        
        for problem_id, problem_dir in problems.items():
            try:
                problem = GitProblemSerializer.deserialize_problem_from_directory(problem_dir)
                exported[problem_id] = {
                    'metadata': problem.metadata.model_dump(),
                    'parent_metadata': problem.parent_metadata.model_dump() if problem.parent_metadata else None,
                    'problem_latex': problem.problem_latex,
                    'solution_latex': problem.solution_latex,
                    'asset_files': problem.asset_files
                }
            except Exception as e:
                exported[problem_id] = {'error': str(e)}
        
        return exported