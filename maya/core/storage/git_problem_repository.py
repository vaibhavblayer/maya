"""
Git-based problem repository for Maya's Git-native storage system.

This module provides the GitProblemRepository class that implements problem
storage and retrieval using Git repositories with file-based storage.
"""

import logging
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime

from .git_integration import GitRepository, GitError
from .git_directory import GitDirectoryManager, GitDirectoryUtils
from .git_schemas import (
    CanonicalProblemMetadata,
    ParentRelationshipMetadata,
    GitProblemSchema,
    ProblemStatus,
    RelationshipType,
    VariantStrategy
)
from maya.core.schemas import (
    ProblemRecord,
    DerivedProblemRecord,
    ProblemFormType,
    Subject,
    ProblemMetadata,
    OriginalProblemForm
)

logger = logging.getLogger(__name__)


class GitProblemNotFoundError(Exception):
    """Raised when a problem cannot be found in the Git repository."""
    pass


class GitProblemRepository:
    """
    Git-based problem repository for storing and retrieving Maya problems.
    
    This class provides the main interface for managing problems in Git repositories,
    handling canonical problems, derived problems, and variants with proper
    relationship tracking through directory structure and metadata files.
    """
    
    def __init__(self, git_repo: GitRepository):
        """
        Initialize GitProblemRepository.
        
        Args:
            git_repo: GitRepository instance for the target repository
        """
        self.git_repo = git_repo
        self.repo_root = git_repo.path
        self.directory_manager = GitDirectoryManager(git_repo)
        
        # Ensure repository structure exists
        if not self._is_maya_repository():
            logger.info("Initializing Maya repository structure")
            self.directory_manager.create_repository_structure()
    
    def _is_maya_repository(self) -> bool:
        """Check if the repository has Maya structure."""
        maya_config = self.repo_root / ".maya" / "config.yaml"
        return maya_config.exists()
    
    # -------------------------------------------------------------------------
    # Canonical Problem Operations (Sub-task 6.1)
    # -------------------------------------------------------------------------
    
    def create_canonical_problem(self, problem: ProblemRecord) -> Path:
        """
        Create a canonical problem in the Git repository.
        
        Args:
            problem: ProblemRecord containing all problem data
            
        Returns:
            Path to the created problem directory
            
        Raises:
            GitError: If Git operations fail
            ValueError: If problem data is invalid
        """
        logger.info(f"Creating canonical problem: {problem.problem_id}")
        
        # Create problem directory
        problem_dir = self.directory_manager.create_canonical_problem_directory(
            problem.problem_id
        )
        
        # Create metadata from ProblemRecord
        metadata = self._create_canonical_metadata_from_record(problem)
        
        # Write metadata.yaml
        metadata_file = problem_dir / "metadata.yaml"
        metadata_yaml = GitProblemSchema.serialize_canonical_metadata(metadata)
        with open(metadata_file, 'w', encoding='utf-8') as f:
            f.write(metadata_yaml)
        
        # Write problem.tex (LaTeX content)
        problem_tex_file = problem_dir / "problem.tex"
        latex_content = self._generate_canonical_latex(problem)
        with open(problem_tex_file, 'w', encoding='utf-8') as f:
            f.write(latex_content)
        
        # Write solution.tex if solution exists
        if problem.original_form.solution_text:
            solution_tex_file = problem_dir / "solution.tex"
            solution_content = self._generate_solution_latex(problem)
            with open(solution_tex_file, 'w', encoding='utf-8') as f:
                f.write(solution_content)
        
        # Create assets directory
        assets_dir = problem_dir / "assets"
        assets_dir.mkdir(exist_ok=True)
        
        logger.info(f"Created canonical problem at: {problem_dir}")
        return problem_dir
    
    def get_canonical_problem(self, problem_id: str) -> ProblemRecord:
        """
        Retrieve a canonical problem from the Git repository.
        
        Args:
            problem_id: Unique problem identifier
            
        Returns:
            ProblemRecord containing all problem data
            
        Raises:
            GitProblemNotFoundError: If problem doesn't exist
        """
        logger.debug(f"Retrieving canonical problem: {problem_id}")
        
        problem_dir = self.repo_root / "canonical" / problem_id
        if not problem_dir.exists():
            raise GitProblemNotFoundError(f"Canonical problem not found: {problem_id}")
        
        # Read metadata
        metadata_file = problem_dir / "metadata.yaml"
        if not metadata_file.exists():
            raise GitProblemNotFoundError(f"Metadata file missing for problem: {problem_id}")
        
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata_yaml = f.read()
        
        metadata = GitProblemSchema.deserialize_canonical_metadata(metadata_yaml)
        
        # Read LaTeX content
        problem_tex_file = problem_dir / "problem.tex"
        problem_text = ""
        if problem_tex_file.exists():
            with open(problem_tex_file, 'r', encoding='utf-8') as f:
                problem_text = f.read()
        
        # Read solution if exists
        solution_tex_file = problem_dir / "solution.tex"
        solution_text = None
        if solution_tex_file.exists():
            with open(solution_tex_file, 'r', encoding='utf-8') as f:
                solution_text = f.read()
        
        # Convert to ProblemRecord
        return self._create_problem_record_from_metadata(metadata, problem_text, solution_text)
    
    def list_canonical_problems(
        self,
        subject: Optional[Subject] = None,
        status: Optional[ProblemStatus] = None,
        limit: Optional[int] = None
    ) -> List[ProblemRecord]:
        """
        List canonical problems with optional filtering.
        
        Args:
            subject: Filter by subject
            status: Filter by status
            limit: Maximum number of problems to return
            
        Returns:
            List of ProblemRecord objects
        """
        logger.debug(f"Listing canonical problems (subject={subject}, status={status})")
        
        canonical_dir = self.repo_root / "canonical"
        if not canonical_dir.exists():
            return []
        
        problems = []
        count = 0
        
        for problem_dir in canonical_dir.iterdir():
            if not problem_dir.is_dir():
                continue
            
            if limit and count >= limit:
                break
            
            try:
                # Read metadata for filtering
                metadata_file = problem_dir / "metadata.yaml"
                if not metadata_file.exists():
                    continue
                
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata_yaml = f.read()
                
                metadata = GitProblemSchema.deserialize_canonical_metadata(metadata_yaml)
                
                # Apply filters
                if subject and metadata.subject != subject:
                    continue
                if status and metadata.status != status:
                    continue
                
                # Get full problem record
                problem = self.get_canonical_problem(problem_dir.name)
                problems.append(problem)
                count += 1
                
            except Exception as e:
                logger.warning(f"Error reading problem {problem_dir.name}: {e}")
                continue
        
        return problems
    
    def _create_canonical_metadata_from_record(self, problem: ProblemRecord) -> CanonicalProblemMetadata:
        """Convert ProblemRecord to CanonicalProblemMetadata."""
        return CanonicalProblemMetadata(
            problem_id=problem.problem_id,
            subject=problem.metadata.subject,
            chapter=problem.metadata.chapter,
            topics=problem.metadata.topics,
            difficulty=problem.metadata.difficulty or 2,
            tags=problem.metadata.tags,
            concepts=problem.concepts_used,
            has_formula=True,  # Default assumption for math problems
            has_calculation=True,  # Default assumption
            source_file=getattr(problem.original_form, 'source_file', None),
            exam_tags=problem.original_form.exam_tags,
            created_by=problem.original_form.created_by,
            created_at=problem.original_form.created_at or datetime.utcnow(),
            version=problem.version
        )
    
    def _create_problem_record_from_metadata(
        self,
        metadata: CanonicalProblemMetadata,
        problem_text: str,
        solution_text: Optional[str] = None
    ) -> ProblemRecord:
        """Convert CanonicalProblemMetadata back to ProblemRecord."""
        return ProblemRecord(
            problem_id=metadata.problem_id,
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,  # Default, could be inferred
                exam_tags=metadata.exam_tags,
                problem_text=problem_text,
                solution_text=solution_text,
                created_by=metadata.created_by,
                created_at=metadata.created_at
            ),
            metadata=ProblemMetadata(
                subject=metadata.subject,
                chapter=metadata.chapter,
                topics=metadata.topics,
                difficulty=metadata.difficulty,
                tags=metadata.tags
            ),
            concepts_used=metadata.concepts,
            version=metadata.version
        )
    
    def _generate_canonical_latex(self, problem: ProblemRecord) -> str:
        """Generate LaTeX content for canonical problem."""
        # Basic LaTeX template for canonical problems
        latex_content = f"""% Canonical Problem: {problem.problem_id}
% Subject: {problem.metadata.subject.value}
% Chapter: {problem.metadata.chapter or 'N/A'}
% Topics: {', '.join(problem.metadata.topics)}
% Difficulty: {problem.metadata.difficulty or 'N/A'}
% Created: {datetime.utcnow().isoformat()}

\\documentclass[preview,margin=2mm]{{standalone}}
\\usepackage{{amsmath}}
\\usepackage{{amssymb}}
\\usepackage{{tikz}}
\\usepackage{{enumitem}}

\\begin{{document}}

% Problem Statement
{problem.original_form.problem_text or '% Problem statement to be added'}

\\end{{document}}
"""
        return latex_content
    
    def _generate_solution_latex(self, problem: ProblemRecord) -> str:
        """Generate LaTeX content for solution."""
        latex_content = f"""% Solution for Problem: {problem.problem_id}

\\documentclass[preview,margin=2mm]{{standalone}}
\\usepackage{{amsmath}}
\\usepackage{{amssymb}}
\\usepackage{{tikz}}

\\begin{{document}}

% Solution
{problem.original_form.solution_text or '% Solution to be added'}

\\end{{document}}
"""
        return latex_content 
   # -------------------------------------------------------------------------
    # Derived Problem Operations (Sub-task 6.2)
    # -------------------------------------------------------------------------
    
    def create_derived_problem(
        self,
        parent_id: str,
        derived_record: DerivedProblemRecord
    ) -> Path:
        """
        Create a derived problem with parent relationship tracking.
        
        Args:
            parent_id: ID of the parent canonical problem
            derived_record: DerivedProblemRecord containing derived problem data
            
        Returns:
            Path to the created derived problem directory
            
        Raises:
            GitProblemNotFoundError: If parent problem doesn't exist
            GitError: If Git operations fail
        """
        logger.info(f"Creating derived problem: {parent_id} -> {derived_record.derived_type.value}")
        
        # Verify parent exists
        if not self._problem_exists(parent_id):
            raise GitProblemNotFoundError(f"Parent problem not found: {parent_id}")
        
        # Create derived problem directory
        problem_dir = self.directory_manager.create_derived_problem_directory(
            parent_id, derived_record.derived_type.value
        )
        
        # Create parent relationship metadata
        parent_metadata = ParentRelationshipMetadata(
            parent_id=parent_id,
            relationship_type=RelationshipType.DERIVED,
            derived_type=derived_record.derived_type,
            generation_model=getattr(derived_record, 'generation_model', None),
            generation_prompt_version=derived_record.prompt_version,
            status=self._map_derived_status_to_problem_status(derived_record.status)
        )
        
        # Write parent.yaml
        parent_file = problem_dir / "parent.yaml"
        parent_yaml = GitProblemSchema.serialize_parent_metadata(parent_metadata)
        with open(parent_file, 'w', encoding='utf-8') as f:
            f.write(parent_yaml)
        
        # Create derived problem metadata (simplified version of canonical)
        derived_metadata = self._create_derived_metadata(parent_id, derived_record)
        
        # Write metadata.yaml
        metadata_file = problem_dir / "metadata.yaml"
        metadata_yaml = GitProblemSchema.serialize_canonical_metadata(derived_metadata)
        with open(metadata_file, 'w', encoding='utf-8') as f:
            f.write(metadata_yaml)
        
        # Write problem.tex (derived LaTeX content)
        problem_tex_file = problem_dir / "problem.tex"
        latex_content = self._generate_derived_latex(parent_id, derived_record)
        with open(problem_tex_file, 'w', encoding='utf-8') as f:
            f.write(latex_content)
        
        # Write solution.tex if solution exists
        if derived_record.payload.solution:
            solution_tex_file = problem_dir / "solution.tex"
            solution_content = self._generate_derived_solution_latex(derived_record)
            with open(solution_tex_file, 'w', encoding='utf-8') as f:
                f.write(solution_content)
        
        # Create assets directory
        assets_dir = problem_dir / "assets"
        assets_dir.mkdir(exist_ok=True)
        
        logger.info(f"Created derived problem at: {problem_dir}")
        return problem_dir
    
    def get_derived_problem(self, parent_id: str, derived_type: ProblemFormType) -> DerivedProblemRecord:
        """
        Retrieve a derived problem from the Git repository.
        
        Args:
            parent_id: ID of the parent problem
            derived_type: Type of derived problem
            
        Returns:
            DerivedProblemRecord containing derived problem data
            
        Raises:
            GitProblemNotFoundError: If derived problem doesn't exist
        """
        logger.debug(f"Retrieving derived problem: {parent_id} -> {derived_type.value}")
        
        derived_id = f"{parent_id}_{derived_type.value}"
        problem_dir = self.repo_root / "derived" / derived_id
        
        if not problem_dir.exists():
            raise GitProblemNotFoundError(f"Derived problem not found: {derived_id}")
        
        # Read parent relationship metadata
        parent_file = problem_dir / "parent.yaml"
        if not parent_file.exists():
            raise GitProblemNotFoundError(f"Parent metadata missing for: {derived_id}")
        
        with open(parent_file, 'r', encoding='utf-8') as f:
            parent_yaml = f.read()
        
        parent_metadata = GitProblemSchema.deserialize_parent_metadata(parent_yaml)
        
        # Read LaTeX content
        problem_tex_file = problem_dir / "problem.tex"
        problem_text = ""
        if problem_tex_file.exists():
            with open(problem_tex_file, 'r', encoding='utf-8') as f:
                problem_text = f.read()
        
        # Read solution if exists
        solution_tex_file = problem_dir / "solution.tex"
        solution_text = None
        if solution_tex_file.exists():
            with open(solution_tex_file, 'r', encoding='utf-8') as f:
                solution_text = f.read()
        
        # Create DerivedProblemRecord
        from .schemas import DerivedProblemPayload, DerivedProblemStatus
        
        payload = DerivedProblemPayload(
            stem=problem_text,
            solution=solution_text,
            metadata={}
        )
        
        return DerivedProblemRecord(
            derived_type=derived_type,
            status=self._map_problem_status_to_derived_status(parent_metadata.status),
            version=1,  # Could be tracked in metadata
            prompt_version=parent_metadata.generation_prompt_version,
            payload=payload,
            review_notes=parent_metadata.review_notes
        )
    
    def list_derived_problems(self, parent_id: str) -> List[DerivedProblemRecord]:
        """
        List all derived problems for a parent problem.
        
        Args:
            parent_id: ID of the parent problem
            
        Returns:
            List of DerivedProblemRecord objects
        """
        logger.debug(f"Listing derived problems for parent: {parent_id}")
        
        derived_dir = self.repo_root / "derived"
        if not derived_dir.exists():
            return []
        
        derived_problems = []
        
        for problem_dir in derived_dir.iterdir():
            if not problem_dir.is_dir():
                continue
            
            # Check if this is a derived problem of the specified parent
            if not problem_dir.name.startswith(f"{parent_id}_"):
                continue
            
            try:
                # Extract derived type from directory name
                derived_type_str = problem_dir.name[len(f"{parent_id}_"):]
                derived_type = ProblemFormType(derived_type_str)
                
                # Get the derived problem
                derived_problem = self.get_derived_problem(parent_id, derived_type)
                derived_problems.append(derived_problem)
                
            except (ValueError, GitProblemNotFoundError) as e:
                logger.warning(f"Error reading derived problem {problem_dir.name}: {e}")
                continue
        
        return derived_problems
    
    def _create_derived_metadata(
        self,
        parent_id: str,
        derived_record: DerivedProblemRecord
    ) -> CanonicalProblemMetadata:
        """Create metadata for derived problem based on parent and derived record."""
        # Get parent metadata to inherit basic info
        try:
            parent_problem = self.get_canonical_problem(parent_id)
            parent_metadata = parent_problem.metadata
        except GitProblemNotFoundError:
            # Create minimal metadata if parent not found
            parent_metadata = ProblemMetadata(
                subject=Subject.PHYSICS,  # Default
                difficulty=2
            )
        
        derived_id = f"{parent_id}_{derived_record.derived_type.value}"
        
        return CanonicalProblemMetadata(
            problem_id=derived_id,
            type="derived",
            subject=parent_metadata.subject,
            chapter=parent_metadata.chapter,
            topics=parent_metadata.topics,
            difficulty=parent_metadata.difficulty or 2,
            tags=parent_metadata.tags + [f"derived_{derived_record.derived_type.value}"],
            status=self._map_derived_status_to_problem_status(derived_record.status),
            created_by=getattr(derived_record, 'created_by', None),
            version=derived_record.version
        )
    
    def _generate_derived_latex(
        self,
        parent_id: str,
        derived_record: DerivedProblemRecord
    ) -> str:
        """Generate LaTeX content for derived problem."""
        derived_id = f"{parent_id}_{derived_record.derived_type.value}"
        
        # Get problem content from payload
        problem_content = derived_record.payload.stem or "% Derived problem content to be added"
        
        # Handle options for MCQ types
        options_latex = ""
        if derived_record.derived_type in [ProblemFormType.MCQ_SINGLE, ProblemFormType.MCQ_MULTI]:
            if derived_record.payload.options:
                options_latex = "\\begin{enumerate}[label=(\\alph*)]\n"
                if isinstance(derived_record.payload.options, dict):
                    for key, value in derived_record.payload.options.items():
                        options_latex += f"\\item {value}\n"
                elif isinstance(derived_record.payload.options, list):
                    for option in derived_record.payload.options:
                        options_latex += f"\\item {option}\n"
                options_latex += "\\end{enumerate}\n"
        
        latex_content = f"""% Derived Problem: {derived_id}
% Parent: {parent_id}
% Type: {derived_record.derived_type.value}
% Status: {derived_record.status.value}
% Created: {datetime.utcnow().isoformat()}

\\documentclass[preview,margin=2mm]{{standalone}}
\\usepackage{{amsmath}}
\\usepackage{{amssymb}}
\\usepackage{{tikz}}
\\usepackage{{enumitem}}

\\begin{{document}}

% Problem Statement
{problem_content}

{options_latex}

\\end{{document}}
"""
        return latex_content
    
    def _generate_derived_solution_latex(self, derived_record: DerivedProblemRecord) -> str:
        """Generate LaTeX content for derived problem solution."""
        solution_content = derived_record.payload.solution or "% Solution to be added"
        
        latex_content = f"""% Solution for Derived Problem
% Type: {derived_record.derived_type.value}

\\documentclass[preview,margin=2mm]{{standalone}}
\\usepackage{{amsmath}}
\\usepackage{{amssymb}}
\\usepackage{{tikz}}

\\begin{{document}}

% Solution
{solution_content}

\\end{{document}}
"""
        return latex_content
    
    # -------------------------------------------------------------------------
    # Variant Problem Operations (Sub-task 6.3)
    # -------------------------------------------------------------------------
    
    def create_variant_problem(
        self,
        parent_id: str,
        strategy: VariantStrategy,
        variant_data: Dict[str, Any]
    ) -> Path:
        """
        Create a variant problem with strategy tracking.
        
        Args:
            parent_id: ID of the parent problem (canonical or derived)
            strategy: Strategy used for creating the variant
            variant_data: Dictionary containing variant-specific data
            
        Returns:
            Path to the created variant problem directory
            
        Raises:
            GitProblemNotFoundError: If parent problem doesn't exist
            GitError: If Git operations fail
        """
        logger.info(f"Creating variant problem: {parent_id} -> {strategy.value}")
        
        # Verify parent exists (check both canonical and derived)
        if not self._problem_exists(parent_id, check_derived=True):
            raise GitProblemNotFoundError(f"Parent problem not found: {parent_id}")
        
        # Get next variant number
        variant_number = self.directory_manager.get_next_variant_number(parent_id)
        
        # Create variant problem directory
        problem_dir = self.directory_manager.create_variant_problem_directory(
            parent_id, variant_number
        )
        
        variant_id = f"{parent_id}_var_{variant_number:03d}"
        
        # Create parent relationship metadata
        parent_metadata = ParentRelationshipMetadata(
            parent_id=parent_id,
            relationship_type=RelationshipType.VARIANT,
            variant_strategy=strategy,
            variant_number=variant_number,
            generation_model=variant_data.get('generation_model'),
            generation_prompt_version=variant_data.get('prompt_version'),
            status=ProblemStatus.DRAFT
        )
        
        # Write parent.yaml
        parent_file = problem_dir / "parent.yaml"
        parent_yaml = GitProblemSchema.serialize_parent_metadata(parent_metadata)
        with open(parent_file, 'w', encoding='utf-8') as f:
            f.write(parent_yaml)
        
        # Create variant metadata
        variant_metadata = self._create_variant_metadata(parent_id, variant_id, strategy, variant_data)
        
        # Write metadata.yaml
        metadata_file = problem_dir / "metadata.yaml"
        metadata_yaml = GitProblemSchema.serialize_canonical_metadata(variant_metadata)
        with open(metadata_file, 'w', encoding='utf-8') as f:
            f.write(metadata_yaml)
        
        # Write problem.tex (variant LaTeX content)
        problem_tex_file = problem_dir / "problem.tex"
        latex_content = self._generate_variant_latex(parent_id, variant_id, strategy, variant_data)
        with open(problem_tex_file, 'w', encoding='utf-8') as f:
            f.write(latex_content)
        
        # Write solution.tex if solution exists
        if variant_data.get('solution'):
            solution_tex_file = problem_dir / "solution.tex"
            solution_content = self._generate_variant_solution_latex(variant_id, strategy, variant_data)
            with open(solution_tex_file, 'w', encoding='utf-8') as f:
                f.write(solution_content)
        
        # Create assets directory
        assets_dir = problem_dir / "assets"
        assets_dir.mkdir(exist_ok=True)
        
        logger.info(f"Created variant problem at: {problem_dir}")
        return problem_dir
    
    def get_variant_problem(self, parent_id: str, variant_number: int) -> Dict[str, Any]:
        """
        Retrieve a variant problem from the Git repository.
        
        Args:
            parent_id: ID of the parent problem
            variant_number: Variant sequence number
            
        Returns:
            Dictionary containing variant problem data
            
        Raises:
            GitProblemNotFoundError: If variant problem doesn't exist
        """
        logger.debug(f"Retrieving variant problem: {parent_id}_var_{variant_number:03d}")
        
        variant_id = f"{parent_id}_var_{variant_number:03d}"
        problem_dir = self.repo_root / "variants" / variant_id
        
        if not problem_dir.exists():
            raise GitProblemNotFoundError(f"Variant problem not found: {variant_id}")
        
        # Read parent relationship metadata
        parent_file = problem_dir / "parent.yaml"
        if not parent_file.exists():
            raise GitProblemNotFoundError(f"Parent metadata missing for: {variant_id}")
        
        with open(parent_file, 'r', encoding='utf-8') as f:
            parent_yaml = f.read()
        
        parent_metadata = GitProblemSchema.deserialize_parent_metadata(parent_yaml)
        
        # Read metadata
        metadata_file = problem_dir / "metadata.yaml"
        if metadata_file.exists():
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata_yaml = f.read()
            metadata = GitProblemSchema.deserialize_canonical_metadata(metadata_yaml)
        else:
            metadata = None
        
        # Read LaTeX content
        problem_tex_file = problem_dir / "problem.tex"
        problem_text = ""
        if problem_tex_file.exists():
            with open(problem_tex_file, 'r', encoding='utf-8') as f:
                problem_text = f.read()
        
        # Read solution if exists
        solution_tex_file = problem_dir / "solution.tex"
        solution_text = None
        if solution_tex_file.exists():
            with open(solution_tex_file, 'r', encoding='utf-8') as f:
                solution_text = f.read()
        
        return {
            'variant_id': variant_id,
            'parent_id': parent_id,
            'variant_number': variant_number,
            'strategy': parent_metadata.variant_strategy,
            'status': parent_metadata.status,
            'problem_text': problem_text,
            'solution_text': solution_text,
            'metadata': metadata,
            'parent_metadata': parent_metadata
        }
    
    def list_variant_problems(self, parent_id: str) -> List[Dict[str, Any]]:
        """
        List all variant problems for a parent problem.
        
        Args:
            parent_id: ID of the parent problem
            
        Returns:
            List of dictionaries containing variant problem data
        """
        logger.debug(f"Listing variant problems for parent: {parent_id}")
        
        variants_dir = self.repo_root / "variants"
        if not variants_dir.exists():
            return []
        
        variant_problems = []
        
        for problem_dir in variants_dir.iterdir():
            if not problem_dir.is_dir():
                continue
            
            # Check if this is a variant of the specified parent
            if not problem_dir.name.startswith(f"{parent_id}_var_"):
                continue
            
            try:
                # Extract variant number from directory name
                variant_suffix = problem_dir.name[len(f"{parent_id}_var_"):]
                variant_number = int(variant_suffix)
                
                # Get the variant problem
                variant_problem = self.get_variant_problem(parent_id, variant_number)
                variant_problems.append(variant_problem)
                
            except (ValueError, GitProblemNotFoundError) as e:
                logger.warning(f"Error reading variant problem {problem_dir.name}: {e}")
                continue
        
        # Sort by variant number
        variant_problems.sort(key=lambda x: x['variant_number'])
        return variant_problems
    
    def _create_variant_metadata(
        self,
        parent_id: str,
        variant_id: str,
        strategy: VariantStrategy,
        variant_data: Dict[str, Any]
    ) -> CanonicalProblemMetadata:
        """Create metadata for variant problem."""
        # Try to get parent metadata to inherit basic info
        try:
            if self._is_canonical_problem(parent_id):
                parent_problem = self.get_canonical_problem(parent_id)
                parent_metadata = parent_problem.metadata
            else:
                # Parent might be a derived problem, create minimal metadata
                parent_metadata = ProblemMetadata(
                    subject=Subject.PHYSICS,  # Default
                    difficulty=2
                )
        except GitProblemNotFoundError:
            parent_metadata = ProblemMetadata(
                subject=Subject.PHYSICS,  # Default
                difficulty=2
            )
        
        return CanonicalProblemMetadata(
            problem_id=variant_id,
            type="variant",
            subject=parent_metadata.subject,
            chapter=parent_metadata.chapter,
            topics=parent_metadata.topics,
            difficulty=parent_metadata.difficulty or 2,
            tags=parent_metadata.tags + [f"variant_{strategy.value}"],
            status=ProblemStatus.DRAFT,
            created_by=variant_data.get('created_by'),
            version=1
        )
    
    def _generate_variant_latex(
        self,
        parent_id: str,
        variant_id: str,
        strategy: VariantStrategy,
        variant_data: Dict[str, Any]
    ) -> str:
        """Generate LaTeX content for variant problem."""
        problem_content = variant_data.get('problem_text', '% Variant problem content to be added')
        
        latex_content = f"""% Variant Problem: {variant_id}
% Parent: {parent_id}
% Strategy: {strategy.value}
% Created: {datetime.utcnow().isoformat()}

\\documentclass[preview,margin=2mm]{{standalone}}
\\usepackage{{amsmath}}
\\usepackage{{amssymb}}
\\usepackage{{tikz}}
\\usepackage{{enumitem}}

\\begin{{document}}

% Problem Statement
{problem_content}

\\end{{document}}
"""
        return latex_content
    
    def _generate_variant_solution_latex(
        self,
        variant_id: str,
        strategy: VariantStrategy,
        variant_data: Dict[str, Any]
    ) -> str:
        """Generate LaTeX content for variant problem solution."""
        solution_content = variant_data.get('solution', '% Solution to be added')
        
        latex_content = f"""% Solution for Variant Problem: {variant_id}
% Strategy: {strategy.value}

\\documentclass[preview,margin=2mm]{{standalone}}
\\usepackage{{amsmath}}
\\usepackage{{amssymb}}
\\usepackage{{tikz}}

\\begin{{document}}

% Solution
{solution_content}

\\end{{document}}
"""
        return latex_content 
   # -------------------------------------------------------------------------
    # Problem Listing and Filtering Capabilities (Sub-task 6.4)
    # -------------------------------------------------------------------------
    
    def list_problems(
        self,
        problem_type: Optional[str] = None,
        subject: Optional[Subject] = None,
        status: Optional[ProblemStatus] = None,
        tags: Optional[List[str]] = None,
        difficulty_min: Optional[int] = None,
        difficulty_max: Optional[int] = None,
        limit: Optional[int] = None,
        order: str = "created_at_desc"
    ) -> List[Dict[str, Any]]:
        """
        List problems with comprehensive filtering capabilities.
        
        Args:
            problem_type: Filter by type ("canonical", "derived", "variant")
            subject: Filter by subject
            status: Filter by status
            tags: Filter by tags (problem must have all specified tags)
            difficulty_min: Minimum difficulty level
            difficulty_max: Maximum difficulty level
            limit: Maximum number of problems to return
            order: Sort order ("created_at_desc", "created_at_asc", "difficulty_asc", "difficulty_desc")
            
        Returns:
            List of dictionaries containing problem information
        """
        logger.debug(f"Listing problems with filters: type={problem_type}, subject={subject}")
        
        all_problems = []
        
        # Collect problems based on type filter
        if problem_type is None or problem_type == "canonical":
            all_problems.extend(self._collect_canonical_problems())
        
        if problem_type is None or problem_type == "derived":
            all_problems.extend(self._collect_derived_problems())
        
        if problem_type is None or problem_type == "variant":
            all_problems.extend(self._collect_variant_problems())
        
        # Apply filters
        filtered_problems = []
        for problem in all_problems:
            if not self._matches_filters(
                problem, subject, status, tags, difficulty_min, difficulty_max
            ):
                continue
            filtered_problems.append(problem)
        
        # Sort problems
        filtered_problems = self._sort_problems(filtered_problems, order)
        
        # Apply limit
        if limit:
            filtered_problems = filtered_problems[:limit]
        
        return filtered_problems
    
    def get_problem_relationships(self, problem_id: str) -> Dict[str, List[str]]:
        """
        Get relationship graph for a problem showing all related problems.
        
        Args:
            problem_id: ID of the problem to get relationships for
            
        Returns:
            Dictionary with keys "derived", "variants", "parent" containing related problem IDs
        """
        logger.debug(f"Getting relationships for problem: {problem_id}")
        
        relationships = {
            "derived": [],
            "variants": [],
            "parent": None
        }
        
        # Check if this is a canonical problem - find its derived and variants
        if self._is_canonical_problem(problem_id):
            # Find derived problems
            derived_dir = self.repo_root / "derived"
            if derived_dir.exists():
                for problem_dir in derived_dir.iterdir():
                    if problem_dir.is_dir() and problem_dir.name.startswith(f"{problem_id}_"):
                        relationships["derived"].append(problem_dir.name)
            
            # Find variants
            variants_dir = self.repo_root / "variants"
            if variants_dir.exists():
                for problem_dir in variants_dir.iterdir():
                    if problem_dir.is_dir() and problem_dir.name.startswith(f"{problem_id}_var_"):
                        relationships["variants"].append(problem_dir.name)
        
        # Check if this is a derived or variant problem - find its parent
        else:
            parent_id = self._get_parent_id(problem_id)
            if parent_id:
                relationships["parent"] = parent_id
                
                # If this is a derived problem, it can also have variants
                if self._is_derived_problem(problem_id):
                    variants_dir = self.repo_root / "variants"
                    if variants_dir.exists():
                        for problem_dir in variants_dir.iterdir():
                            if problem_dir.is_dir() and problem_dir.name.startswith(f"{problem_id}_var_"):
                                relationships["variants"].append(problem_dir.name)
        
        return relationships
    
    def search_problems(
        self,
        query: str,
        search_fields: List[str] = None,
        problem_type: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Search problems by text content in specified fields.
        
        Args:
            query: Search query string
            search_fields: Fields to search in ("problem_text", "solution_text", "topics", "tags")
            problem_type: Filter by problem type
            limit: Maximum number of results
            
        Returns:
            List of matching problems with relevance scoring
        """
        if search_fields is None:
            search_fields = ["problem_text", "topics", "tags"]
        
        logger.debug(f"Searching problems for query: '{query}' in fields: {search_fields}")
        
        query_lower = query.lower()
        matching_problems = []
        
        # Get all problems
        all_problems = self.list_problems(problem_type=problem_type)
        
        for problem in all_problems:
            relevance_score = 0
            
            # Search in specified fields
            if "problem_text" in search_fields and problem.get("problem_text"):
                if query_lower in problem["problem_text"].lower():
                    relevance_score += 3
            
            if "solution_text" in search_fields and problem.get("solution_text"):
                if query_lower in problem["solution_text"].lower():
                    relevance_score += 2
            
            if "topics" in search_fields and problem.get("topics"):
                for topic in problem["topics"]:
                    if query_lower in topic.lower():
                        relevance_score += 2
            
            if "tags" in search_fields and problem.get("tags"):
                for tag in problem["tags"]:
                    if query_lower in tag.lower():
                        relevance_score += 1
            
            if "chapter" in search_fields and problem.get("chapter"):
                if query_lower in problem["chapter"].lower():
                    relevance_score += 1
            
            if relevance_score > 0:
                problem["relevance_score"] = relevance_score
                matching_problems.append(problem)
        
        # Sort by relevance score (descending)
        matching_problems.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        # Apply limit
        if limit:
            matching_problems = matching_problems[:limit]
        
        return matching_problems
    
    def get_problem_statistics(self) -> Dict[str, Any]:
        """
        Get statistics about problems in the repository.
        
        Returns:
            Dictionary containing various statistics
        """
        logger.debug("Calculating problem statistics")
        
        stats = {
            "total_problems": 0,
            "canonical_problems": 0,
            "derived_problems": 0,
            "variant_problems": 0,
            "by_subject": {},
            "by_difficulty": {},
            "by_status": {},
            "by_type": {}
        }
        
        # Get all problems
        all_problems = self.list_problems()
        
        stats["total_problems"] = len(all_problems)
        
        for problem in all_problems:
            problem_type = problem.get("type", "unknown")
            subject = problem.get("subject", "unknown")
            difficulty = problem.get("difficulty", 0)
            status = problem.get("status", "unknown")
            
            # Count by type
            if problem_type == "canonical":
                stats["canonical_problems"] += 1
            elif problem_type == "derived":
                stats["derived_problems"] += 1
            elif problem_type == "variant":
                stats["variant_problems"] += 1
            
            # Count by subject
            stats["by_subject"][subject] = stats["by_subject"].get(subject, 0) + 1
            
            # Count by difficulty
            stats["by_difficulty"][difficulty] = stats["by_difficulty"].get(difficulty, 0) + 1
            
            # Count by status
            stats["by_status"][status] = stats["by_status"].get(status, 0) + 1
            
            # Count by type
            stats["by_type"][problem_type] = stats["by_type"].get(problem_type, 0) + 1
        
        return stats
    
    # -------------------------------------------------------------------------
    # Helper Methods
    # -------------------------------------------------------------------------
    
    def _problem_exists(self, problem_id: str, check_derived: bool = False) -> bool:
        """Check if a problem exists in the repository."""
        # Check canonical
        canonical_dir = self.repo_root / "canonical" / problem_id
        if canonical_dir.exists():
            return True
        
        # Check derived if requested
        if check_derived:
            # Check if the problem_id itself is a derived problem
            derived_dir = self.repo_root / "derived" / problem_id
            if derived_dir.exists():
                return True
            
            # Also check if problem_id is a canonical that has derived problems
            derived_parent_dir = self.repo_root / "derived"
            if derived_parent_dir.exists():
                for problem_dir in derived_parent_dir.iterdir():
                    if problem_dir.is_dir() and problem_dir.name.startswith(f"{problem_id}_"):
                        return True
        
        return False
    
    def _is_canonical_problem(self, problem_id: str) -> bool:
        """Check if a problem is canonical."""
        canonical_dir = self.repo_root / "canonical" / problem_id
        return canonical_dir.exists()
    
    def _is_derived_problem(self, problem_id: str) -> bool:
        """Check if a problem is derived."""
        derived_dir = self.repo_root / "derived" / problem_id
        return derived_dir.exists()
    
    def _get_parent_id(self, problem_id: str) -> Optional[str]:
        """Get parent ID for a derived or variant problem."""
        # Check derived problems
        if "_" in problem_id and not problem_id.endswith("_var_"):
            # This might be a derived problem like "phy_001_mcq_single"
            parts = problem_id.split("_")
            if len(parts) >= 3:
                return "_".join(parts[:-2])  # Return "phy_001"
        
        # Check variant problems
        if "_var_" in problem_id:
            return problem_id.split("_var_")[0]
        
        return None
    
    def _collect_canonical_problems(self) -> List[Dict[str, Any]]:
        """Collect all canonical problems."""
        problems = []
        canonical_dir = self.repo_root / "canonical"
        
        if not canonical_dir.exists():
            return problems
        
        for problem_dir in canonical_dir.iterdir():
            if not problem_dir.is_dir():
                continue
            
            try:
                problem_info = self._get_problem_info(problem_dir, "canonical")
                if problem_info:
                    problems.append(problem_info)
            except Exception as e:
                logger.warning(f"Error reading canonical problem {problem_dir.name}: {e}")
        
        return problems
    
    def _collect_derived_problems(self) -> List[Dict[str, Any]]:
        """Collect all derived problems."""
        problems = []
        derived_dir = self.repo_root / "derived"
        
        if not derived_dir.exists():
            return problems
        
        for problem_dir in derived_dir.iterdir():
            if not problem_dir.is_dir():
                continue
            
            try:
                problem_info = self._get_problem_info(problem_dir, "derived")
                if problem_info:
                    problems.append(problem_info)
            except Exception as e:
                logger.warning(f"Error reading derived problem {problem_dir.name}: {e}")
        
        return problems
    
    def _collect_variant_problems(self) -> List[Dict[str, Any]]:
        """Collect all variant problems."""
        problems = []
        variants_dir = self.repo_root / "variants"
        
        if not variants_dir.exists():
            return problems
        
        for problem_dir in variants_dir.iterdir():
            if not problem_dir.is_dir():
                continue
            
            try:
                problem_info = self._get_problem_info(problem_dir, "variant")
                if problem_info:
                    problems.append(problem_info)
            except Exception as e:
                logger.warning(f"Error reading variant problem {problem_dir.name}: {e}")
        
        return problems
    
    def _get_problem_info(self, problem_dir: Path, problem_type: str) -> Optional[Dict[str, Any]]:
        """Extract problem information from directory."""
        metadata_file = problem_dir / "metadata.yaml"
        if not metadata_file.exists():
            return None
        
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata_yaml = f.read()
            
            metadata = GitProblemSchema.deserialize_canonical_metadata(metadata_yaml)
            
            # Read problem text
            problem_tex_file = problem_dir / "problem.tex"
            problem_text = ""
            if problem_tex_file.exists():
                with open(problem_tex_file, 'r', encoding='utf-8') as f:
                    problem_text = f.read()
            
            # Read solution text
            solution_tex_file = problem_dir / "solution.tex"
            solution_text = ""
            if solution_tex_file.exists():
                with open(solution_tex_file, 'r', encoding='utf-8') as f:
                    solution_text = f.read()
            
            return {
                "problem_id": metadata.problem_id,
                "type": problem_type,
                "subject": metadata.subject.value,
                "chapter": metadata.chapter,
                "topics": metadata.topics,
                "difficulty": metadata.difficulty,
                "tags": metadata.tags,
                "status": metadata.status.value,
                "created_at": metadata.created_at,
                "created_by": metadata.created_by,
                "problem_text": problem_text,
                "solution_text": solution_text,
                "path": str(problem_dir)
            }
            
        except Exception as e:
            logger.error(f"Error parsing metadata for {problem_dir}: {e}")
            return None
    
    def _matches_filters(
        self,
        problem: Dict[str, Any],
        subject: Optional[Subject],
        status: Optional[ProblemStatus],
        tags: Optional[List[str]],
        difficulty_min: Optional[int],
        difficulty_max: Optional[int]
    ) -> bool:
        """Check if problem matches the specified filters."""
        # Subject filter
        if subject and problem.get("subject") != subject.value:
            return False
        
        # Status filter
        if status and problem.get("status") != status.value:
            return False
        
        # Tags filter (problem must have all specified tags)
        if tags:
            problem_tags = problem.get("tags", [])
            for tag in tags:
                if tag not in problem_tags:
                    return False
        
        # Difficulty filters
        problem_difficulty = problem.get("difficulty", 0)
        if difficulty_min is not None and problem_difficulty < difficulty_min:
            return False
        if difficulty_max is not None and problem_difficulty > difficulty_max:
            return False
        
        return True
    
    def _sort_problems(self, problems: List[Dict[str, Any]], order: str) -> List[Dict[str, Any]]:
        """Sort problems according to the specified order."""
        if order == "created_at_desc":
            return sorted(problems, key=lambda x: x.get("created_at", datetime.min), reverse=True)
        elif order == "created_at_asc":
            return sorted(problems, key=lambda x: x.get("created_at", datetime.min))
        elif order == "difficulty_asc":
            return sorted(problems, key=lambda x: x.get("difficulty", 0))
        elif order == "difficulty_desc":
            return sorted(problems, key=lambda x: x.get("difficulty", 0), reverse=True)
        else:
            # Default to created_at_desc
            return sorted(problems, key=lambda x: x.get("created_at", datetime.min), reverse=True)   
 
    def _map_derived_status_to_problem_status(self, derived_status):
        """Map DerivedProblemStatus to ProblemStatus."""
        from .schemas import DerivedProblemStatus
        
        mapping = {
            DerivedProblemStatus.DRAFT: ProblemStatus.DRAFT,
            DerivedProblemStatus.ACCEPTED: ProblemStatus.APPROVED,
            DerivedProblemStatus.REJECTED: ProblemStatus.ARCHIVED
        }
        
        return mapping.get(derived_status, ProblemStatus.DRAFT)
    
    def _map_problem_status_to_derived_status(self, problem_status):
        """Map ProblemStatus to DerivedProblemStatus."""
        from .schemas import DerivedProblemStatus
        
        mapping = {
            ProblemStatus.DRAFT: DerivedProblemStatus.DRAFT,
            ProblemStatus.APPROVED: DerivedProblemStatus.ACCEPTED,
            ProblemStatus.REVIEW: DerivedProblemStatus.DRAFT,  # Map review to draft
            ProblemStatus.ARCHIVED: DerivedProblemStatus.REJECTED
        }
        
        return mapping.get(problem_status, DerivedProblemStatus.DRAFT)