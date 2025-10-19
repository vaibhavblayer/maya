"""
Git-based directory structure management for Maya problems.

This module provides utilities for creating, managing, and validating the
directory structure used in Git-based problem storage.
"""

import logging
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .git_integration import GitRepository
from .git_schemas import (
    CanonicalProblemMetadata,
    ParentRelationshipMetadata,
    RelationshipType,
    ProblemStatus,
    GitProblemValidator
)

logger = logging.getLogger(__name__)


class GitDirectoryManager:
    """
    Manages directory structure for Git-based Maya problem storage.
    
    Handles creation, validation, and cleanup of the canonical/, derived/,
    and variants/ directory structure used for organizing problems.
    """
    
    # Standard directory names
    CANONICAL_DIR = "canonical"
    DERIVED_DIR = "derived"
    VARIANTS_DIR = "variants"
    MAYA_CONFIG_DIR = ".maya"
    
    # Required subdirectories in .maya/
    MAYA_SUBDIRS = ["templates", "hooks"]
    
    def __init__(self, git_repo: GitRepository):
        """
        Initialize directory manager.
        
        Args:
            git_repo: GitRepository instance for the target repository
        """
        self.git_repo = git_repo
        self.repo_root = git_repo.path
    
    def create_repository_structure(self) -> None:
        """
        Create the complete directory structure for a Maya Git repository.
        
        Creates:
        - canonical/ (for original problems)
        - derived/ (for derived problems like MCQ, integer, etc.)
        - variants/ (for problem variants)
        - .maya/ (for Maya configuration and templates)
        - .maya/templates/ (for LaTeX templates)
        - .maya/hooks/ (for Git hooks)
        - README.md (repository documentation)
        
        Raises:
            OSError: If directory creation fails
        """
        logger.info(f"Creating Maya Git repository structure at {self.repo_root}")
        
        # Create main problem directories
        directories_to_create = [
            self.repo_root / self.CANONICAL_DIR,
            self.repo_root / self.DERIVED_DIR,
            self.repo_root / self.VARIANTS_DIR,
            self.repo_root / self.MAYA_CONFIG_DIR,
        ]
        
        # Add Maya subdirectories
        for subdir in self.MAYA_SUBDIRS:
            directories_to_create.append(self.repo_root / self.MAYA_CONFIG_DIR / subdir)
        
        # Create all directories
        for directory in directories_to_create:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Created directory: {directory}")
        
        # Create initial configuration file
        self._create_initial_config()
        
        # Create README.md if it doesn't exist
        self._create_initial_readme()
        
        # Create .gitignore if it doesn't exist
        self._create_initial_gitignore()
        
        logger.info("Maya Git repository structure created successfully")
    
    def create_canonical_problem_directory(self, problem_id: str) -> Path:
        """
        Create directory structure for a canonical problem.
        
        Creates: canonical/{problem_id}/
        
        Args:
            problem_id: Unique problem identifier (e.g., "phy_001")
            
        Returns:
            Path to the created problem directory
            
        Raises:
            ValueError: If problem_id is invalid
            OSError: If directory creation fails
        """
        self._validate_problem_id(problem_id)
        
        problem_dir = self.repo_root / self.CANONICAL_DIR / problem_id
        
        if problem_dir.exists():
            logger.warning(f"Canonical problem directory already exists: {problem_dir}")
        else:
            problem_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created canonical problem directory: {problem_dir}")
        
        return problem_dir
    
    def create_derived_problem_directory(self, parent_id: str, derived_type: str) -> Path:
        """
        Create directory structure for a derived problem.
        
        Creates: derived/{parent_id}_{derived_type}/
        
        Args:
            parent_id: ID of the parent canonical problem
            derived_type: Type of derived problem (e.g., "mcq_single", "integer")
            
        Returns:
            Path to the created derived problem directory
            
        Raises:
            ValueError: If parent_id is invalid or parent doesn't exist
            OSError: If directory creation fails
        """
        self._validate_problem_id(parent_id)
        self._validate_parent_exists(parent_id)
        
        # Create derived problem ID
        derived_id = f"{parent_id}_{derived_type}"
        problem_dir = self.repo_root / self.DERIVED_DIR / derived_id
        
        if problem_dir.exists():
            logger.warning(f"Derived problem directory already exists: {problem_dir}")
        else:
            problem_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created derived problem directory: {problem_dir}")
        
        return problem_dir
    
    def create_variant_problem_directory(self, parent_id: str, variant_number: int) -> Path:
        """
        Create directory structure for a variant problem.
        
        Creates: variants/{parent_id}_var_{variant_number:03d}/
        
        Args:
            parent_id: ID of the parent problem (canonical or derived)
            variant_number: Sequential variant number
            
        Returns:
            Path to the created variant problem directory
            
        Raises:
            ValueError: If parent_id is invalid or parent doesn't exist
            OSError: If directory creation fails
        """
        self._validate_problem_id(parent_id)
        self._validate_parent_exists(parent_id, check_derived=True)
        
        # Create variant problem ID with zero-padded number
        variant_id = f"{parent_id}_var_{variant_number:03d}"
        problem_dir = self.repo_root / self.VARIANTS_DIR / variant_id
        
        if problem_dir.exists():
            logger.warning(f"Variant problem directory already exists: {problem_dir}")
        else:
            problem_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created variant problem directory: {problem_dir}")
        
        return problem_dir
    
    def get_next_variant_number(self, parent_id: str) -> int:
        """
        Get the next available variant number for a parent problem.
        
        Args:
            parent_id: ID of the parent problem
            
        Returns:
            Next available variant number (starting from 1)
        """
        variants_dir = self.repo_root / self.VARIANTS_DIR
        if not variants_dir.exists():
            return 1
        
        # Find existing variants for this parent
        variant_prefix = f"{parent_id}_var_"
        existing_numbers = []
        
        for variant_dir in variants_dir.iterdir():
            if variant_dir.is_dir() and variant_dir.name.startswith(variant_prefix):
                # Extract variant number
                suffix = variant_dir.name[len(variant_prefix):]
                try:
                    variant_num = int(suffix)
                    existing_numbers.append(variant_num)
                except ValueError:
                    continue
        
        # Return next available number
        if not existing_numbers:
            return 1
        else:
            return max(existing_numbers) + 1
    
    def _validate_problem_id(self, problem_id: str) -> None:
        """
        Validate problem ID format.
        
        Args:
            problem_id: Problem ID to validate
            
        Raises:
            ValueError: If problem ID format is invalid
        """
        if not problem_id:
            raise ValueError("Problem ID cannot be empty")
        
        if "_" not in problem_id:
            raise ValueError("Problem ID must include subject prefix (e.g., phy_001)")
        
        # Check for invalid characters
        invalid_chars = set(problem_id) - set("abcdefghijklmnopqrstuvwxyz0123456789_")
        if invalid_chars:
            raise ValueError(f"Problem ID contains invalid characters: {invalid_chars}")
    
    def _validate_parent_exists(self, parent_id: str, check_derived: bool = False) -> None:
        """
        Validate that a parent problem exists.
        
        Args:
            parent_id: ID of the parent problem
            check_derived: Whether to also check derived directory
            
        Raises:
            ValueError: If parent problem doesn't exist
        """
        # Check canonical directory
        canonical_dir = self.repo_root / self.CANONICAL_DIR / parent_id
        if canonical_dir.exists():
            return
        
        # Check derived directory if requested
        if check_derived:
            # Check if the parent_id itself is a derived problem
            derived_dir = self.repo_root / self.DERIVED_DIR / parent_id
            if derived_dir.exists():
                return
            
            # Also check if parent_id is a canonical that has derived problems
            derived_parent_dir = self.repo_root / self.DERIVED_DIR
            if derived_parent_dir.exists():
                for problem_dir in derived_parent_dir.iterdir():
                    if problem_dir.is_dir() and problem_dir.name.startswith(f"{parent_id}_"):
                        return
        
        raise ValueError(f"Parent problem does not exist: {parent_id}")
    
    def _create_initial_config(self) -> None:
        """Create initial Maya configuration file."""
        config_file = self.repo_root / self.MAYA_CONFIG_DIR / "config.yaml"
        
        if config_file.exists():
            return
        
        config_content = """# Maya Git Repository Configuration
# This file contains configuration for Maya's Git-based workflow

# Repository metadata
repository:
  name: "Maya Problem Repository"
  description: "Git-based storage for Maya mathematical problems"
  version: "1.0.0"

# Problem generation settings
generation:
  default_model: "gpt-4"
  prompt_version: "v2.1"
  
# LaTeX template settings
templates:
  # Template engine settings
  engine:
    auto_generate: true
    validate_context: true
    clean_placeholders: true
  
  # Template file locations (relative to .maya/templates/)
  files:
    canonical: "canonical_problem.tex"
    mcq_single: "mcq_single_problem.tex"
    mcq_multi: "mcq_multi_problem.tex"
    integer: "integer_problem.tex"
    subjective: "subjective_problem.tex"
    assertion_reason: "assertion_reason_problem.tex"
    match_type: "match_type_problem.tex"
    comprehension: "comprehension_problem.tex"
    
  # Variant template files
  variants:
    numerical: "variant_numerical.tex"
    conceptual: "variant_conceptual.tex"
    context: "variant_context.tex"
    calculus: "variant_calculus.tex"
    numerical_context: "variant_numerical_context.tex"
  
  # Template customization options
  customization:
    # Header and footer customization
    header:
      include_metadata_comments: true
      include_creation_date: true
      include_problem_id: true
      include_parent_reference: true
      custom_header_text: ""
    
    # LaTeX package and styling options
    packages:
      default_packages:
        - "amsmath"
        - "amssymb"
        - "enumerate"
        - "tikz"
        - "geometry"
      custom_packages: []
      geometry_options: "margin=1in"
    
    # Problem formatting options
    formatting:
      solution_environment: "solution"
      answer_command: "\\ans"
      diagram_environment: "center"
      options_environment: "enumerate"
      options_label_format: "(\\alph*)"
      
    # Content placeholders and defaults
    placeholders:
      default_statement: "% Problem statement to be added"
      default_solution: "% Solution to be added"
      default_options:
        A: "Option A"
        B: "Option B"
        C: "Option C"
        D: "Option D"
      default_answer_value: "42"
      default_answer_unit: "units"
      
    # Template generation behavior
    generation:
      include_solution_by_default: true
      include_metadata_in_latex: true
      create_assets_directory: true
      copy_parent_assets: false
      
    # Variant-specific customizations
    variant_customization:
      numerical:
        value_change_range: [0.2, 0.5]  # 20-50% change
        preserve_order_of_magnitude: true
        use_round_numbers: true
        
      conceptual:
        remove_calculations: true
        focus_on_principles: true
        add_why_questions: true
        
      context:
        preserve_math_relationships: true
        change_scenario: true
        maintain_difficulty: true
        
# Git workflow settings
workflow:
  default_branch: "main"
  draft_branch: "draft"
  review_branch: "review"
  auto_commit_templates: false
  commit_message_template: "Add {problem_type} problem: {problem_id}"
  
# Validation settings
validation:
  require_metadata: true
  require_latex: true
  validate_on_commit: true
  validate_template_syntax: true
  check_placeholder_completion: false
  
# Integration settings
integration:
  # Database integration (for migration)
  database:
    enable_sqlite_fallback: false
    migration_mode: false
    
  # Web deployment settings
  web:
    enable_static_generation: false
    output_directory: "web_output"
    include_solutions: false
    
  # External tool integration
  external:
    latex_compiler: "pdflatex"
    enable_tikz_externalization: false
    image_optimization: true
"""
        
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write(config_content)
        
        logger.debug(f"Created initial config file: {config_file}")
    
    def _create_initial_readme(self) -> None:
        """Create initial README.md file."""
        readme_file = self.repo_root / "README.md"
        
        if readme_file.exists():
            return
        
        readme_content = """# Maya Problem Repository

This repository contains mathematical problems managed by Maya using Git-based storage.

## Structure

- `canonical/` - Original problems ingested from source materials
- `derived/` - Problems derived from canonical problems (MCQ, integer, subjective)
- `variants/` - Variants of problems with different parameters or contexts
- `.maya/` - Maya configuration and templates

## Problem Organization

Each problem is stored in its own directory with the following structure:

```
problem_directory/
├── metadata.yaml    # Problem metadata and classification
├── problem.tex      # LaTeX content for the problem
├── solution.tex     # LaTeX content for the solution (optional)
├── parent.yaml      # Parent relationship (for derived/variants)
└── assets/          # Images, diagrams, and other assets
```

## Usage

Use Maya CLI commands to manage problems:

```bash
# Initialize repository
maya local init

# Check status
maya local status

# Commit changes
maya local commit "Add new physics problems"

# Sync with remote
maya local sync
```

## Collaboration

This repository uses standard Git workflows:

1. Create feature branches for new problems
2. Use pull requests for review
3. Merge to main branch when approved

## Web Deployment

This repository can be deployed to web platforms:

- Push to GitHub/GitLab for web access
- Generate static sites from problem content
- Build REST APIs from Git data
"""
        
        with open(readme_file, 'w', encoding='utf-8') as f:
            f.write(readme_content)
        
        logger.debug(f"Created initial README: {readme_file}")
    
    def _create_initial_gitignore(self) -> None:
        """Create initial .gitignore file."""
        gitignore_file = self.repo_root / ".gitignore"
        
        if gitignore_file.exists():
            return
        
        gitignore_content = """# Maya Git Repository .gitignore

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# LaTeX
*.aux
*.bbl
*.blg
*.fdb_latexmk
*.fls
*.log
*.out
*.synctex.gz
*.toc
*.pdf

# Temporary files
*.tmp
*.temp
*~
.DS_Store
Thumbs.db

# IDE
.vscode/
.idea/
*.swp
*.swo

# Maya specific
.maya/cache/
.maya/temp/
"""
        
        with open(gitignore_file, 'w', encoding='utf-8') as f:
            f.write(gitignore_content)
        
        logger.debug(f"Created initial .gitignore: {gitignore_file}")


class GitDirectoryValidator:
    """
    Validates directory structure and provides cleanup utilities.
    """
    
    def __init__(self, repo_root: Path):
        """
        Initialize directory validator.
        
        Args:
            repo_root: Root path of the Git repository
        """
        self.repo_root = Path(repo_root)
    
    def validate_repository_structure(self) -> Tuple[bool, List[str]]:
        """
        Validate the overall repository structure.
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check if it's a Git repository
        if not (self.repo_root / ".git").exists():
            errors.append("Not a Git repository (missing .git directory)")
        
        # Check required directories
        required_dirs = [
            GitDirectoryManager.CANONICAL_DIR,
            GitDirectoryManager.DERIVED_DIR,
            GitDirectoryManager.VARIANTS_DIR,
            GitDirectoryManager.MAYA_CONFIG_DIR
        ]
        
        for dir_name in required_dirs:
            dir_path = self.repo_root / dir_name
            if not dir_path.exists():
                errors.append(f"Missing required directory: {dir_name}")
            elif not dir_path.is_dir():
                errors.append(f"Path exists but is not a directory: {dir_name}")
        
        # Check Maya subdirectories
        maya_dir = self.repo_root / GitDirectoryManager.MAYA_CONFIG_DIR
        if maya_dir.exists():
            for subdir in GitDirectoryManager.MAYA_SUBDIRS:
                subdir_path = maya_dir / subdir
                if not subdir_path.exists():
                    errors.append(f"Missing Maya subdirectory: .maya/{subdir}")
        
        # Check configuration file
        config_file = self.repo_root / GitDirectoryManager.MAYA_CONFIG_DIR / "config.yaml"
        if not config_file.exists():
            errors.append("Missing Maya configuration file: .maya/config.yaml")
        
        return len(errors) == 0, errors
    
    def validate_problem_directories(self) -> Dict[str, List[str]]:
        """
        Validate all problem directories in the repository.
        
        Returns:
            Dictionary mapping problem paths to validation errors
        """
        validation_results = {}
        
        # Check canonical problems
        canonical_dir = self.repo_root / GitDirectoryManager.CANONICAL_DIR
        if canonical_dir.exists():
            for problem_dir in canonical_dir.iterdir():
                if problem_dir.is_dir():
                    is_valid, errors = GitProblemValidator.validate_problem_directory(problem_dir)
                    if not is_valid:
                        validation_results[str(problem_dir)] = errors
        
        # Check derived problems
        derived_dir = self.repo_root / GitDirectoryManager.DERIVED_DIR
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir():
                    is_valid, errors = GitProblemValidator.validate_problem_directory(problem_dir)
                    if not is_valid:
                        validation_results[str(problem_dir)] = errors
        
        # Check variant problems
        variants_dir = self.repo_root / GitDirectoryManager.VARIANTS_DIR
        if variants_dir.exists():
            for problem_dir in variants_dir.iterdir():
                if problem_dir.is_dir():
                    is_valid, errors = GitProblemValidator.validate_problem_directory(problem_dir)
                    if not is_valid:
                        validation_results[str(problem_dir)] = errors
        
        return validation_results
    
    def find_orphaned_problems(self) -> List[str]:
        """
        Find derived and variant problems whose parents don't exist.
        
        Returns:
            List of orphaned problem paths
        """
        orphaned = []
        
        # Get all canonical problem IDs
        canonical_ids = set()
        canonical_dir = self.repo_root / GitDirectoryManager.CANONICAL_DIR
        if canonical_dir.exists():
            for problem_dir in canonical_dir.iterdir():
                if problem_dir.is_dir():
                    canonical_ids.add(problem_dir.name)
        
        # Get all derived problem IDs (they can also be parents for variants)
        derived_ids = set()
        derived_dir = self.repo_root / GitDirectoryManager.DERIVED_DIR
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir():
                    derived_ids.add(problem_dir.name)
        
        all_parent_ids = canonical_ids | derived_ids
        
        # Check derived problems
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir():
                    # Extract parent ID from derived problem name
                    problem_name = problem_dir.name
                    parent_id = GitDirectoryUtils.extract_parent_id_from_derived(problem_name)
                    if parent_id and parent_id not in canonical_ids:
                        orphaned.append(str(problem_dir))
        
        # Check variant problems
        variants_dir = self.repo_root / GitDirectoryManager.VARIANTS_DIR
        if variants_dir.exists():
            for problem_dir in variants_dir.iterdir():
                if problem_dir.is_dir():
                    # Extract parent ID from variant problem name
                    problem_name = problem_dir.name
                    if "_var_" in problem_name:
                        parent_id = problem_name.split("_var_")[0]
                        if parent_id not in all_parent_ids:
                            orphaned.append(str(problem_dir))
        
        return orphaned
    
    def cleanup_empty_directories(self) -> List[str]:
        """
        Remove empty directories from the repository.
        
        Returns:
            List of removed directory paths
        """
        removed = []
        
        # Check each main directory
        for main_dir in [GitDirectoryManager.CANONICAL_DIR, 
                        GitDirectoryManager.DERIVED_DIR, 
                        GitDirectoryManager.VARIANTS_DIR]:
            dir_path = self.repo_root / main_dir
            if dir_path.exists():
                removed.extend(self._remove_empty_subdirectories(dir_path))
        
        return removed
    
    def _remove_empty_subdirectories(self, parent_dir: Path) -> List[str]:
        """
        Recursively remove empty subdirectories.
        
        Args:
            parent_dir: Parent directory to check
            
        Returns:
            List of removed directory paths
        """
        removed = []
        
        for item in parent_dir.iterdir():
            if item.is_dir():
                # Recursively check subdirectories first
                removed.extend(self._remove_empty_subdirectories(item))
                
                # Check if directory is now empty
                try:
                    if not any(item.iterdir()):
                        item.rmdir()
                        removed.append(str(item))
                        logger.info(f"Removed empty directory: {item}")
                except OSError:
                    # Directory not empty or permission issue
                    pass
        
        return removed


class GitDirectoryUtils:
    """
    Utility functions for working with Git directory structure.
    """
    
    @staticmethod
    def get_problem_type_from_path(problem_path: Path) -> str:
        """
        Determine problem type from its directory path.
        
        Args:
            problem_path: Path to the problem directory
            
        Returns:
            Problem type: "canonical", "derived", or "variant"
        """
        path_parts = problem_path.parts
        
        if GitDirectoryManager.CANONICAL_DIR in path_parts:
            return "canonical"
        elif GitDirectoryManager.DERIVED_DIR in path_parts:
            return "derived"
        elif GitDirectoryManager.VARIANTS_DIR in path_parts:
            return "variant"
        else:
            return "unknown"
    
    @staticmethod
    def extract_parent_id_from_derived(derived_name: str) -> Optional[str]:
        """
        Extract parent problem ID from derived problem directory name.
        
        Args:
            derived_name: Derived problem directory name (e.g., "phy_001_mcq_single", "phy_001_subjective")
            
        Returns:
            Parent problem ID or None if invalid format
        """
        if "_" not in derived_name:
            return None
        
        parts = derived_name.split("_")
        if len(parts) < 3:
            return None
        
        # Import here to avoid circular imports
        from .schemas import ProblemFormType
        
        # Try to match against known derived types to find the correct split point
        for form_type in ProblemFormType:
            type_parts = form_type.value.split("_")
            if len(parts) >= len(type_parts) + 2:  # At least subject_number_type
                # Check if the end matches this form type
                if "_".join(parts[-len(type_parts):]) == form_type.value:
                    # Parent ID is everything except the matched type parts
                    return "_".join(parts[:-len(type_parts)])
        
        # Fallback: assume single-word derived type (like "subjective")
        if len(parts) >= 3:
            return "_".join(parts[:-1])
        
        return None
    
    @staticmethod
    def extract_parent_id_from_variant(variant_name: str) -> Optional[str]:
        """
        Extract parent problem ID from variant problem directory name.
        
        Args:
            variant_name: Variant problem directory name (e.g., "phy_001_var_001")
            
        Returns:
            Parent problem ID or None if invalid format
        """
        if "_var_" not in variant_name:
            return None
        
        return variant_name.split("_var_")[0]
    
    @staticmethod
    def extract_variant_number_from_name(variant_name: str) -> Optional[int]:
        """
        Extract variant number from variant problem directory name.
        
        Args:
            variant_name: Variant problem directory name (e.g., "phy_001_var_001")
            
        Returns:
            Variant number or None if invalid format
        """
        if "_var_" not in variant_name:
            return None
        
        try:
            variant_suffix = variant_name.split("_var_")[1]
            return int(variant_suffix)
        except (IndexError, ValueError):
            return None
    
    @staticmethod
    def list_problems_by_type(repo_root: Path) -> Dict[str, List[Path]]:
        """
        List all problems in the repository organized by type.
        
        Args:
            repo_root: Root path of the Git repository
            
        Returns:
            Dictionary with keys "canonical", "derived", "variant" and lists of paths
        """
        problems = {
            "canonical": [],
            "derived": [],
            "variant": []
        }
        
        # List canonical problems
        canonical_dir = repo_root / GitDirectoryManager.CANONICAL_DIR
        if canonical_dir.exists():
            for problem_dir in canonical_dir.iterdir():
                if problem_dir.is_dir():
                    problems["canonical"].append(problem_dir)
        
        # List derived problems
        derived_dir = repo_root / GitDirectoryManager.DERIVED_DIR
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir():
                    problems["derived"].append(problem_dir)
        
        # List variant problems
        variants_dir = repo_root / GitDirectoryManager.VARIANTS_DIR
        if variants_dir.exists():
            for problem_dir in variants_dir.iterdir():
                if problem_dir.is_dir():
                    problems["variant"].append(problem_dir)
        
        return problems
    
    @staticmethod
    def get_problem_relationships(repo_root: Path) -> Dict[str, Dict[str, List[str]]]:
        """
        Build a map of problem relationships.
        
        Args:
            repo_root: Root path of the Git repository
            
        Returns:
            Dictionary mapping problem IDs to their children
        """
        relationships = {}
        
        # Get all problems by type
        problems = GitDirectoryUtils.list_problems_by_type(repo_root)
        
        # Initialize relationships for canonical problems
        for canonical_path in problems["canonical"]:
            problem_id = canonical_path.name
            relationships[problem_id] = {"derived": [], "variants": []}
        
        # Add derived problems
        for derived_path in problems["derived"]:
            derived_name = derived_path.name
            parent_id = GitDirectoryUtils.extract_parent_id_from_derived(derived_name)
            if parent_id and parent_id in relationships:
                relationships[parent_id]["derived"].append(derived_name)
                # Initialize relationships for derived problem (can have variants)
                relationships[derived_name] = {"derived": [], "variants": []}
        
        # Add variant problems
        for variant_path in problems["variant"]:
            variant_name = variant_path.name
            parent_id = GitDirectoryUtils.extract_parent_id_from_variant(variant_name)
            if parent_id and parent_id in relationships:
                relationships[parent_id]["variants"].append(variant_name)
        
        return relationships
    
    @staticmethod
    def move_problem_directory(source_path: Path, target_path: Path) -> None:
        """
        Move a problem directory to a new location.
        
        Args:
            source_path: Current problem directory path
            target_path: Target problem directory path
            
        Raises:
            OSError: If move operation fails
        """
        if not source_path.exists():
            raise OSError(f"Source directory does not exist: {source_path}")
        
        if target_path.exists():
            raise OSError(f"Target directory already exists: {target_path}")
        
        # Create parent directory if needed
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Move the directory
        shutil.move(str(source_path), str(target_path))
        logger.info(f"Moved problem directory: {source_path} -> {target_path}")
    
    @staticmethod
    def copy_problem_directory(source_path: Path, target_path: Path) -> None:
        """
        Copy a problem directory to a new location.
        
        Args:
            source_path: Source problem directory path
            target_path: Target problem directory path
            
        Raises:
            OSError: If copy operation fails
        """
        if not source_path.exists():
            raise OSError(f"Source directory does not exist: {source_path}")
        
        if target_path.exists():
            raise OSError(f"Target directory already exists: {target_path}")
        
        # Create parent directory if needed
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Copy the directory
        shutil.copytree(source_path, target_path)
        logger.info(f"Copied problem directory: {source_path} -> {target_path}")


class GitNamingConventions:
    """
    Utilities for managing naming conventions in Git-based problem storage.
    
    Handles generation, validation, and parsing of problem IDs and directory names
    according to Maya's naming conventions.
    """
    
    # Subject prefixes mapping
    SUBJECT_PREFIXES = {
        "physics": "phy",
        "chemistry": "che", 
        "mathematics": "mat",
        "biology": "bio",
        "computer_science": "cs",
        "engineering": "eng"
    }
    
    # Reverse mapping for validation
    PREFIX_TO_SUBJECT = {v: k for k, v in SUBJECT_PREFIXES.items()}
    
    # Problem type suffixes for derived problems
    DERIVED_TYPE_SUFFIXES = {
        "mcq_single": "mcq_single",
        "mcq_multiple": "mcq_multi", 
        "integer": "integer",
        "subjective": "subjective",
        "assertion_reason": "assert_reason",
        "match": "match"
    }
    
    # Variant strategy suffixes
    VARIANT_STRATEGY_SUFFIXES = {
        "numerical": "num",
        "conceptual": "con",
        "context": "ctx", 
        "calculus": "calc",
        "numerical_context": "numctx"
    }
    
    @classmethod
    def generate_canonical_id(cls, subject: str, sequence_number: int) -> str:
        """
        Generate a canonical problem ID.
        
        Format: {subject_prefix}_{sequence_number:03d}
        Example: phy_001, che_042, mat_123
        
        Args:
            subject: Subject name (e.g., "physics", "chemistry")
            sequence_number: Sequential number for the problem
            
        Returns:
            Generated problem ID
            
        Raises:
            ValueError: If subject is not recognized
        """
        if subject not in cls.SUBJECT_PREFIXES:
            raise ValueError(f"Unknown subject: {subject}. Valid subjects: {list(cls.SUBJECT_PREFIXES.keys())}")
        
        prefix = cls.SUBJECT_PREFIXES[subject]
        return f"{prefix}_{sequence_number:03d}"
    
    @classmethod
    def generate_derived_id(cls, parent_id: str, derived_type: str) -> str:
        """
        Generate a derived problem ID.
        
        Format: {parent_id}_{derived_type_suffix}
        Example: phy_001_mcq_single, che_042_integer
        
        Args:
            parent_id: ID of the parent canonical problem
            derived_type: Type of derived problem
            
        Returns:
            Generated derived problem ID
            
        Raises:
            ValueError: If parent_id or derived_type is invalid
        """
        cls.validate_problem_id(parent_id)
        
        if derived_type not in cls.DERIVED_TYPE_SUFFIXES:
            raise ValueError(f"Unknown derived type: {derived_type}. Valid types: {list(cls.DERIVED_TYPE_SUFFIXES.keys())}")
        
        suffix = cls.DERIVED_TYPE_SUFFIXES[derived_type]
        return f"{parent_id}_{suffix}"
    
    @classmethod
    def generate_variant_id(cls, parent_id: str, variant_number: int, strategy: Optional[str] = None) -> str:
        """
        Generate a variant problem ID.
        
        Format: {parent_id}_var_{variant_number:03d}
        Or with strategy: {parent_id}_var_{strategy}_{variant_number:03d}
        
        Examples: 
        - phy_001_var_001
        - phy_001_var_num_001 (with numerical strategy)
        
        Args:
            parent_id: ID of the parent problem (canonical or derived)
            variant_number: Sequential variant number
            strategy: Optional variant strategy
            
        Returns:
            Generated variant problem ID
            
        Raises:
            ValueError: If parent_id or strategy is invalid
        """
        cls.validate_problem_id(parent_id)
        
        if strategy and strategy not in cls.VARIANT_STRATEGY_SUFFIXES:
            raise ValueError(f"Unknown variant strategy: {strategy}. Valid strategies: {list(cls.VARIANT_STRATEGY_SUFFIXES.keys())}")
        
        if strategy:
            strategy_suffix = cls.VARIANT_STRATEGY_SUFFIXES[strategy]
            return f"{parent_id}_var_{strategy_suffix}_{variant_number:03d}"
        else:
            return f"{parent_id}_var_{variant_number:03d}"
    
    @classmethod
    def parse_problem_id(cls, problem_id: str) -> Dict[str, any]:
        """
        Parse a problem ID to extract its components.
        
        Args:
            problem_id: Problem ID to parse
            
        Returns:
            Dictionary with parsed components:
            - type: "canonical", "derived", or "variant"
            - subject: Subject name
            - base_number: Base sequence number (for canonical)
            - parent_id: Parent problem ID (for derived/variant)
            - derived_type: Derived problem type (for derived)
            - variant_number: Variant number (for variant)
            - variant_strategy: Variant strategy (for variant, if present)
            
        Raises:
            ValueError: If problem ID format is invalid
        """
        if not problem_id:
            raise ValueError("Problem ID cannot be empty")
        
        parts = problem_id.split("_")
        if len(parts) < 2:
            raise ValueError("Invalid problem ID format")
        
        # Extract subject prefix
        prefix = parts[0]
        if prefix not in cls.PREFIX_TO_SUBJECT:
            raise ValueError(f"Unknown subject prefix: {prefix}")
        
        subject = cls.PREFIX_TO_SUBJECT[prefix]
        
        # Determine problem type and parse accordingly
        if "var" in parts:
            # Variant problem
            return cls._parse_variant_id(problem_id, subject, parts)
        elif len(parts) > 2:
            # Derived problem (has more than subject_number)
            return cls._parse_derived_id(problem_id, subject, parts)
        else:
            # Canonical problem
            return cls._parse_canonical_id(problem_id, subject, parts)
    
    @classmethod
    def _parse_canonical_id(cls, problem_id: str, subject: str, parts: List[str]) -> Dict[str, any]:
        """Parse canonical problem ID."""
        if len(parts) != 2:
            raise ValueError(f"Invalid canonical problem ID format: {problem_id}")
        
        try:
            base_number = int(parts[1])
        except ValueError:
            raise ValueError(f"Invalid sequence number in problem ID: {problem_id}")
        
        return {
            "type": "canonical",
            "subject": subject,
            "base_number": base_number,
            "parent_id": None,
            "derived_type": None,
            "variant_number": None,
            "variant_strategy": None
        }
    
    @classmethod
    def _parse_derived_id(cls, problem_id: str, subject: str, parts: List[str]) -> Dict[str, any]:
        """Parse derived problem ID."""
        if len(parts) < 3:
            raise ValueError(f"Invalid derived problem ID format: {problem_id}")
        
        # Parent ID is first two parts
        parent_id = "_".join(parts[:2])
        
        # Derived type is remaining parts
        derived_suffix = "_".join(parts[2:])
        
        # Find matching derived type
        derived_type = None
        for dtype, suffix in cls.DERIVED_TYPE_SUFFIXES.items():
            if suffix == derived_suffix:
                derived_type = dtype
                break
        
        if not derived_type:
            raise ValueError(f"Unknown derived type suffix: {derived_suffix}")
        
        return {
            "type": "derived",
            "subject": subject,
            "base_number": None,
            "parent_id": parent_id,
            "derived_type": derived_type,
            "variant_number": None,
            "variant_strategy": None
        }
    
    @classmethod
    def _parse_variant_id(cls, problem_id: str, subject: str, parts: List[str]) -> Dict[str, any]:
        """Parse variant problem ID."""
        # Find the "var" part
        var_index = parts.index("var")
        if var_index == 0:
            raise ValueError(f"Invalid variant problem ID format: {problem_id}")
        
        # Parent ID is everything before "var"
        parent_id = "_".join(parts[:var_index])
        
        # Parse variant components
        variant_parts = parts[var_index + 1:]  # Everything after "var"
        
        if len(variant_parts) == 1:
            # Simple format: parent_var_001
            try:
                variant_number = int(variant_parts[0])
                variant_strategy = None
            except ValueError:
                raise ValueError(f"Invalid variant number: {variant_parts[0]}")
        elif len(variant_parts) == 2:
            # Strategy format: parent_var_num_001
            strategy_suffix = variant_parts[0]
            
            # Find matching strategy
            variant_strategy = None
            for strategy, suffix in cls.VARIANT_STRATEGY_SUFFIXES.items():
                if suffix == strategy_suffix:
                    variant_strategy = strategy
                    break
            
            if not variant_strategy:
                raise ValueError(f"Unknown variant strategy suffix: {strategy_suffix}")
            
            try:
                variant_number = int(variant_parts[1])
            except ValueError:
                raise ValueError(f"Invalid variant number: {variant_parts[1]}")
        else:
            raise ValueError(f"Invalid variant problem ID format: {problem_id}")
        
        return {
            "type": "variant",
            "subject": subject,
            "base_number": None,
            "parent_id": parent_id,
            "derived_type": None,
            "variant_number": variant_number,
            "variant_strategy": variant_strategy
        }
    
    @classmethod
    def validate_problem_id(cls, problem_id: str) -> bool:
        """
        Validate a problem ID format.
        
        Args:
            problem_id: Problem ID to validate
            
        Returns:
            True if valid
            
        Raises:
            ValueError: If problem ID is invalid
        """
        try:
            cls.parse_problem_id(problem_id)
            return True
        except ValueError:
            raise
    
    @classmethod
    def get_next_canonical_number(cls, repo_root: Path, subject: str) -> int:
        """
        Get the next available sequence number for a canonical problem.
        
        Args:
            repo_root: Root path of the Git repository
            subject: Subject name
            
        Returns:
            Next available sequence number
        """
        canonical_dir = repo_root / GitDirectoryManager.CANONICAL_DIR
        if not canonical_dir.exists():
            return 1
        
        prefix = cls.SUBJECT_PREFIXES.get(subject)
        if not prefix:
            raise ValueError(f"Unknown subject: {subject}")
        
        # Find existing problems for this subject
        existing_numbers = []
        for problem_dir in canonical_dir.iterdir():
            if problem_dir.is_dir() and problem_dir.name.startswith(f"{prefix}_"):
                try:
                    parsed = cls.parse_problem_id(problem_dir.name)
                    if parsed["type"] == "canonical" and parsed["subject"] == subject:
                        existing_numbers.append(parsed["base_number"])
                except ValueError:
                    continue
        
        # Return next available number
        if not existing_numbers:
            return 1
        else:
            return max(existing_numbers) + 1
    
    @classmethod
    def suggest_problem_id(cls, repo_root: Path, subject: str, problem_type: str = "canonical", 
                          parent_id: Optional[str] = None, derived_type: Optional[str] = None,
                          variant_strategy: Optional[str] = None) -> str:
        """
        Suggest a problem ID based on existing problems in the repository.
        
        Args:
            repo_root: Root path of the Git repository
            subject: Subject name
            problem_type: Type of problem ("canonical", "derived", "variant")
            parent_id: Parent problem ID (for derived/variant)
            derived_type: Derived problem type (for derived)
            variant_strategy: Variant strategy (for variant)
            
        Returns:
            Suggested problem ID
            
        Raises:
            ValueError: If parameters are invalid
        """
        if problem_type == "canonical":
            next_number = cls.get_next_canonical_number(repo_root, subject)
            return cls.generate_canonical_id(subject, next_number)
        
        elif problem_type == "derived":
            if not parent_id or not derived_type:
                raise ValueError("parent_id and derived_type required for derived problems")
            return cls.generate_derived_id(parent_id, derived_type)
        
        elif problem_type == "variant":
            if not parent_id:
                raise ValueError("parent_id required for variant problems")
            
            # Find next variant number for this parent
            variants_dir = repo_root / GitDirectoryManager.VARIANTS_DIR
            existing_variants = []
            
            if variants_dir.exists():
                for variant_dir in variants_dir.iterdir():
                    if variant_dir.is_dir():
                        try:
                            parsed = cls.parse_problem_id(variant_dir.name)
                            if (parsed["type"] == "variant" and 
                                parsed["parent_id"] == parent_id and
                                parsed["variant_strategy"] == variant_strategy):
                                existing_variants.append(parsed["variant_number"])
                        except ValueError:
                            continue
            
            next_variant_number = max(existing_variants) + 1 if existing_variants else 1
            return cls.generate_variant_id(parent_id, next_variant_number, variant_strategy)
        
        else:
            raise ValueError(f"Unknown problem type: {problem_type}")
    
    @classmethod
    def normalize_problem_id(cls, problem_id: str) -> str:
        """
        Normalize a problem ID to ensure consistent formatting.
        
        Args:
            problem_id: Problem ID to normalize
            
        Returns:
            Normalized problem ID
            
        Raises:
            ValueError: If problem ID is invalid
        """
        # Parse and regenerate to ensure consistent format
        parsed = cls.parse_problem_id(problem_id)
        
        if parsed["type"] == "canonical":
            return cls.generate_canonical_id(parsed["subject"], parsed["base_number"])
        elif parsed["type"] == "derived":
            return cls.generate_derived_id(parsed["parent_id"], parsed["derived_type"])
        elif parsed["type"] == "variant":
            return cls.generate_variant_id(
                parsed["parent_id"], 
                parsed["variant_number"], 
                parsed["variant_strategy"]
            )
        else:
            raise ValueError(f"Unknown problem type: {parsed['type']}")
    
    @classmethod
    def is_valid_directory_name(cls, directory_name: str) -> bool:
        """
        Check if a directory name follows Maya naming conventions.
        
        Args:
            directory_name: Directory name to check
            
        Returns:
            True if valid directory name
        """
        try:
            cls.validate_problem_id(directory_name)
            return True
        except ValueError:
            return False
    
    @classmethod
    def get_problem_hierarchy(cls, problem_id: str) -> List[str]:
        """
        Get the hierarchy chain for a problem (from root canonical to current).
        
        Args:
            problem_id: Problem ID to analyze
            
        Returns:
            List of problem IDs from canonical root to current problem
            
        Raises:
            ValueError: If problem ID is invalid
        """
        parsed = cls.parse_problem_id(problem_id)
        hierarchy = []
        
        if parsed["type"] == "canonical":
            hierarchy = [problem_id]
        elif parsed["type"] == "derived":
            parent_parsed = cls.parse_problem_id(parsed["parent_id"])
            if parent_parsed["type"] == "canonical":
                hierarchy = [parsed["parent_id"], problem_id]
            else:
                # Recursive case for derived from derived
                hierarchy = cls.get_problem_hierarchy(parsed["parent_id"]) + [problem_id]
        elif parsed["type"] == "variant":
            parent_hierarchy = cls.get_problem_hierarchy(parsed["parent_id"])
            hierarchy = parent_hierarchy + [problem_id]
        
        return hierarchy


class GitDirectoryMaintenance:
    """
    Advanced maintenance and cleanup utilities for Git directory structure.
    """
    
    def __init__(self, repo_root: Path, git_repo: GitRepository):
        """
        Initialize directory maintenance.
        
        Args:
            repo_root: Root path of the Git repository
            git_repo: GitRepository instance
        """
        self.repo_root = Path(repo_root)
        self.git_repo = git_repo
        self.validator = GitDirectoryValidator(repo_root)
    
    def perform_full_cleanup(self, dry_run: bool = True) -> Dict[str, List[str]]:
        """
        Perform comprehensive cleanup of the repository.
        
        Args:
            dry_run: If True, only report what would be cleaned up
            
        Returns:
            Dictionary with cleanup results
        """
        results = {
            "empty_directories": [],
            "orphaned_problems": [],
            "invalid_directories": [],
            "duplicate_problems": [],
            "corrupted_metadata": []
        }
        
        logger.info(f"Starting {'dry run' if dry_run else 'actual'} cleanup of repository")
        
        # Find and handle empty directories
        empty_dirs = self.validator.cleanup_empty_directories()
        if not dry_run:
            results["empty_directories"] = empty_dirs
        else:
            results["empty_directories"] = self._find_empty_directories()
        
        # Find orphaned problems
        orphaned = self.validator.find_orphaned_problems()
        results["orphaned_problems"] = orphaned
        
        if not dry_run and orphaned:
            self._handle_orphaned_problems(orphaned)
        
        # Find invalid directory names
        invalid_dirs = self._find_invalid_directories()
        results["invalid_directories"] = invalid_dirs
        
        # Find duplicate problems
        duplicates = self._find_duplicate_problems()
        results["duplicate_problems"] = duplicates
        
        # Find corrupted metadata
        corrupted = self._find_corrupted_metadata()
        results["corrupted_metadata"] = corrupted
        
        if not dry_run and corrupted:
            self._repair_corrupted_metadata(corrupted)
        
        logger.info(f"Cleanup {'simulation' if dry_run else 'operation'} completed")
        return results
    
    def _find_empty_directories(self) -> List[str]:
        """Find empty directories without removing them."""
        empty_dirs = []
        
        for main_dir in [GitDirectoryManager.CANONICAL_DIR, 
                        GitDirectoryManager.DERIVED_DIR, 
                        GitDirectoryManager.VARIANTS_DIR]:
            dir_path = self.repo_root / main_dir
            if dir_path.exists():
                empty_dirs.extend(self._find_empty_subdirectories(dir_path))
        
        return empty_dirs
    
    def _find_empty_subdirectories(self, parent_dir: Path) -> List[str]:
        """Find empty subdirectories recursively."""
        empty_dirs = []
        
        for item in parent_dir.iterdir():
            if item.is_dir():
                # Check subdirectories first
                empty_dirs.extend(self._find_empty_subdirectories(item))
                
                # Check if directory is empty
                try:
                    if not any(item.iterdir()):
                        empty_dirs.append(str(item))
                except OSError:
                    pass
        
        return empty_dirs
    
    def _find_invalid_directories(self) -> List[str]:
        """Find directories with invalid naming conventions."""
        invalid_dirs = []
        
        for main_dir in [GitDirectoryManager.CANONICAL_DIR, 
                        GitDirectoryManager.DERIVED_DIR, 
                        GitDirectoryManager.VARIANTS_DIR]:
            dir_path = self.repo_root / main_dir
            if dir_path.exists():
                for problem_dir in dir_path.iterdir():
                    if problem_dir.is_dir():
                        if not GitNamingConventions.is_valid_directory_name(problem_dir.name):
                            invalid_dirs.append(str(problem_dir))
        
        return invalid_dirs
    
    def _find_duplicate_problems(self) -> List[Dict[str, List[str]]]:
        """Find problems with duplicate IDs in metadata."""
        duplicates = []
        problem_ids = {}
        
        # Collect all problems and their metadata
        for main_dir in [GitDirectoryManager.CANONICAL_DIR, 
                        GitDirectoryManager.DERIVED_DIR, 
                        GitDirectoryManager.VARIANTS_DIR]:
            dir_path = self.repo_root / main_dir
            if dir_path.exists():
                for problem_dir in dir_path.iterdir():
                    if problem_dir.is_dir():
                        metadata_file = problem_dir / "metadata.yaml"
                        if metadata_file.exists():
                            try:
                                with open(metadata_file, 'r', encoding='utf-8') as f:
                                    from .git_schemas import GitProblemSchema
                                    metadata = GitProblemSchema.deserialize_canonical_metadata(f.read())
                                    problem_id = metadata.problem_id
                                    
                                    if problem_id in problem_ids:
                                        problem_ids[problem_id].append(str(problem_dir))
                                    else:
                                        problem_ids[problem_id] = [str(problem_dir)]
                            except Exception:
                                continue
        
        # Find duplicates
        for problem_id, paths in problem_ids.items():
            if len(paths) > 1:
                duplicates.append({
                    "problem_id": problem_id,
                    "paths": paths
                })
        
        return duplicates
    
    def _find_corrupted_metadata(self) -> List[str]:
        """Find problems with corrupted or invalid metadata."""
        corrupted = []
        
        for main_dir in [GitDirectoryManager.CANONICAL_DIR, 
                        GitDirectoryManager.DERIVED_DIR, 
                        GitDirectoryManager.VARIANTS_DIR]:
            dir_path = self.repo_root / main_dir
            if dir_path.exists():
                for problem_dir in dir_path.iterdir():
                    if problem_dir.is_dir():
                        is_valid, errors = GitProblemValidator.validate_problem_directory(problem_dir)
                        if not is_valid:
                            corrupted.append(str(problem_dir))
        
        return corrupted
    
    def _handle_orphaned_problems(self, orphaned_paths: List[str]) -> None:
        """Handle orphaned problems by moving them to a quarantine directory."""
        if not orphaned_paths:
            return
        
        quarantine_dir = self.repo_root / ".maya" / "quarantine"
        quarantine_dir.mkdir(exist_ok=True)
        
        for orphaned_path in orphaned_paths:
            source_path = Path(orphaned_path)
            target_path = quarantine_dir / source_path.name
            
            try:
                GitDirectoryUtils.move_problem_directory(source_path, target_path)
                logger.info(f"Moved orphaned problem to quarantine: {source_path.name}")
            except OSError as e:
                logger.error(f"Failed to move orphaned problem {source_path}: {e}")
    
    def _repair_corrupted_metadata(self, corrupted_paths: List[str]) -> None:
        """Attempt to repair corrupted metadata files."""
        for corrupted_path in corrupted_paths:
            problem_dir = Path(corrupted_path)
            
            try:
                self._repair_single_metadata(problem_dir)
                logger.info(f"Repaired metadata for: {problem_dir.name}")
            except Exception as e:
                logger.error(f"Failed to repair metadata for {problem_dir}: {e}")
    
    def _repair_single_metadata(self, problem_dir: Path) -> None:
        """Attempt to repair metadata for a single problem."""
        metadata_file = problem_dir / "metadata.yaml"
        
        if not metadata_file.exists():
            # Create minimal metadata from directory name
            problem_id = problem_dir.name
            
            try:
                parsed = GitNamingConventions.parse_problem_id(problem_id)
                
                from .git_schemas import CanonicalProblemMetadata
                from .schemas import Subject
                
                # Map subject string to enum
                subject_map = {
                    "physics": Subject.PHYSICS,
                    "chemistry": Subject.CHEMISTRY,
                    "mathematics": Subject.MATHEMATICS,
                    "biology": Subject.BIOLOGY,
                    "computer_science": Subject.COMPUTER_SCIENCE,
                    "engineering": Subject.ENGINEERING
                }
                
                subject_enum = subject_map.get(parsed["subject"], Subject.PHYSICS)
                
                metadata = CanonicalProblemMetadata(
                    problem_id=problem_id,
                    subject=subject_enum,
                    difficulty=2,  # Default difficulty
                    status=ProblemStatus.DRAFT
                )
                
                from .git_schemas import GitProblemSchema
                yaml_content = GitProblemSchema.serialize_canonical_metadata(metadata)
                
                with open(metadata_file, 'w', encoding='utf-8') as f:
                    f.write(yaml_content)
                
            except Exception as e:
                logger.error(f"Could not create metadata for {problem_dir}: {e}")
                raise
    
    def optimize_repository_structure(self) -> Dict[str, int]:
        """
        Optimize repository structure for better performance.
        
        Returns:
            Dictionary with optimization statistics
        """
        stats = {
            "problems_reorganized": 0,
            "directories_consolidated": 0,
            "assets_optimized": 0
        }
        
        # Reorganize problems by subject for better Git performance
        stats["problems_reorganized"] = self._reorganize_problems_by_subject()
        
        # Consolidate small asset directories
        stats["assets_optimized"] = self._optimize_asset_directories()
        
        logger.info(f"Repository optimization completed: {stats}")
        return stats
    
    def _reorganize_problems_by_subject(self) -> int:
        """Reorganize problems into subject-based subdirectories."""
        reorganized = 0
        
        # This is a placeholder for future optimization
        # Could create subject subdirectories within canonical/derived/variants
        # e.g., canonical/physics/, canonical/chemistry/, etc.
        
        return reorganized
    
    def _optimize_asset_directories(self) -> int:
        """Optimize asset directories by consolidating small files."""
        optimized = 0
        
        # Find all asset directories
        for main_dir in [GitDirectoryManager.CANONICAL_DIR, 
                        GitDirectoryManager.DERIVED_DIR, 
                        GitDirectoryManager.VARIANTS_DIR]:
            dir_path = self.repo_root / main_dir
            if dir_path.exists():
                for problem_dir in dir_path.iterdir():
                    if problem_dir.is_dir():
                        assets_dir = problem_dir / "assets"
                        if assets_dir.exists():
                            # Could implement asset optimization here
                            # e.g., compress images, remove duplicates, etc.
                            pass
        
        return optimized
    
    def generate_repository_report(self) -> Dict[str, any]:
        """
        Generate comprehensive repository health report.
        
        Returns:
            Dictionary with repository statistics and health metrics
        """
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "repository_path": str(self.repo_root),
            "structure_valid": True,
            "problems": {
                "canonical": 0,
                "derived": 0,
                "variants": 0,
                "total": 0
            },
            "subjects": {},
            "validation_errors": {},
            "git_status": {},
            "disk_usage": {},
            "recommendations": []
        }
        
        # Validate repository structure
        is_valid, errors = self.validator.validate_repository_structure()
        report["structure_valid"] = is_valid
        if errors:
            report["structure_errors"] = errors
        
        # Count problems by type
        problems_by_type = GitDirectoryUtils.list_problems_by_type(self.repo_root)
        report["problems"]["canonical"] = len(problems_by_type["canonical"])
        report["problems"]["derived"] = len(problems_by_type["derived"])
        report["problems"]["variants"] = len(problems_by_type["variant"])
        report["problems"]["total"] = sum(report["problems"].values())
        
        # Count problems by subject
        subject_counts = {}
        for problem_path in problems_by_type["canonical"]:
            try:
                parsed = GitNamingConventions.parse_problem_id(problem_path.name)
                subject = parsed["subject"]
                subject_counts[subject] = subject_counts.get(subject, 0) + 1
            except ValueError:
                continue
        report["subjects"] = subject_counts
        
        # Validation errors
        validation_errors = self.validator.validate_problem_directories()
        report["validation_errors"] = {
            "count": len(validation_errors),
            "problems": list(validation_errors.keys())
        }
        
        # Git status
        try:
            git_status = self.git_repo.get_status()
            report["git_status"] = {
                "current_branch": git_status.current_branch,
                "is_clean": git_status.is_clean,
                "modified_files": len(git_status.modified),
                "untracked_files": len(git_status.untracked)
            }
        except Exception as e:
            report["git_status"] = {"error": str(e)}
        
        # Disk usage
        try:
            total_size = sum(f.stat().st_size for f in self.repo_root.rglob('*') if f.is_file())
            report["disk_usage"] = {
                "total_bytes": total_size,
                "total_mb": round(total_size / (1024 * 1024), 2)
            }
        except Exception as e:
            report["disk_usage"] = {"error": str(e)}
        
        # Generate recommendations
        report["recommendations"] = self._generate_recommendations(report)
        
        return report
    
    def _generate_recommendations(self, report: Dict[str, any]) -> List[str]:
        """Generate recommendations based on repository analysis."""
        recommendations = []
        
        # Structure recommendations
        if not report["structure_valid"]:
            recommendations.append("Fix repository structure issues before proceeding")
        
        # Validation recommendations
        if report["validation_errors"]["count"] > 0:
            recommendations.append(f"Fix {report['validation_errors']['count']} validation errors")
        
        # Git recommendations
        git_status = report.get("git_status", {})
        if not git_status.get("is_clean", True):
            recommendations.append("Commit or stash uncommitted changes")
        
        # Size recommendations
        disk_usage = report.get("disk_usage", {})
        if disk_usage.get("total_mb", 0) > 1000:  # > 1GB
            recommendations.append("Consider using Git LFS for large binary files")
        
        # Problem distribution recommendations
        total_problems = report["problems"]["total"]
        if total_problems > 1000:
            recommendations.append("Consider organizing problems into subject subdirectories")
        
        if report["problems"]["variants"] > report["problems"]["canonical"] * 5:
            recommendations.append("High variant-to-canonical ratio - consider cleanup")
        
        return recommendations


class GitRelationshipTracker:
    """
    Tracks and manages relationships between problems through directory structure.
    
    Provides utilities for building relationship graphs, finding related problems,
    and maintaining relationship consistency.
    """
    
    def __init__(self, repo_root: Path):
        """
        Initialize relationship tracker.
        
        Args:
            repo_root: Root path of the Git repository
        """
        self.repo_root = Path(repo_root)
    
    def build_relationship_graph(self) -> Dict[str, Dict[str, any]]:
        """
        Build a complete relationship graph of all problems in the repository.
        
        Returns:
            Dictionary mapping problem IDs to their relationship information:
            {
                "problem_id": {
                    "type": "canonical|derived|variant",
                    "parent_id": "parent_problem_id" or None,
                    "children": {
                        "derived": ["derived_id1", "derived_id2"],
                        "variants": ["variant_id1", "variant_id2"]
                    },
                    "metadata": {...},
                    "path": "/path/to/problem/directory"
                }
            }
        """
        graph = {}
        
        # Process all problem directories
        for main_dir in [GitDirectoryManager.CANONICAL_DIR, 
                        GitDirectoryManager.DERIVED_DIR, 
                        GitDirectoryManager.VARIANTS_DIR]:
            dir_path = self.repo_root / main_dir
            if dir_path.exists():
                for problem_dir in dir_path.iterdir():
                    if problem_dir.is_dir():
                        problem_info = self._extract_problem_info(problem_dir)
                        if problem_info:
                            graph[problem_info["problem_id"]] = problem_info
        
        # Build parent-child relationships
        self._build_parent_child_relationships(graph)
        
        return graph
    
    def _extract_problem_info(self, problem_dir: Path) -> Optional[Dict[str, any]]:
        """Extract problem information from a directory."""
        try:
            # Read metadata
            metadata_file = problem_dir / "metadata.yaml"
            if not metadata_file.exists():
                return None
            
            with open(metadata_file, 'r', encoding='utf-8') as f:
                from .git_schemas import GitProblemSchema
                metadata = GitProblemSchema.deserialize_canonical_metadata(f.read())
            
            # Determine problem type from directory structure
            problem_type = GitDirectoryUtils.get_problem_type_from_path(problem_dir)
            
            # Parse problem ID to get parent information
            parsed_id = GitNamingConventions.parse_problem_id(metadata.problem_id)
            
            # Read parent metadata if it exists
            parent_metadata = None
            parent_file = problem_dir / "parent.yaml"
            if parent_file.exists():
                with open(parent_file, 'r', encoding='utf-8') as f:
                    parent_metadata = GitProblemSchema.deserialize_parent_metadata(f.read())
            
            return {
                "problem_id": metadata.problem_id,
                "type": problem_type,
                "parent_id": parsed_id.get("parent_id"),
                "children": {"derived": [], "variants": []},
                "metadata": metadata,
                "parent_metadata": parent_metadata,
                "path": str(problem_dir),
                "parsed_id": parsed_id
            }
            
        except Exception as e:
            logger.warning(f"Could not extract info from {problem_dir}: {e}")
            return None
    
    def _build_parent_child_relationships(self, graph: Dict[str, Dict[str, any]]) -> None:
        """Build parent-child relationships in the graph."""
        for problem_id, problem_info in graph.items():
            parent_id = problem_info.get("parent_id")
            if parent_id and parent_id in graph:
                # Add this problem as a child of its parent
                problem_type = problem_info["type"]
                if problem_type == "derived":
                    graph[parent_id]["children"]["derived"].append(problem_id)
                elif problem_type == "variant":
                    graph[parent_id]["children"]["variants"].append(problem_id)
    
    def get_problem_lineage(self, problem_id: str) -> List[str]:
        """
        Get the complete lineage of a problem from root canonical to current.
        
        Args:
            problem_id: Problem ID to trace
            
        Returns:
            List of problem IDs from canonical root to current problem
        """
        graph = self.build_relationship_graph()
        
        if problem_id not in graph:
            raise ValueError(f"Problem not found: {problem_id}")
        
        lineage = []
        current_id = problem_id
        
        # Trace back to root
        while current_id:
            lineage.insert(0, current_id)  # Insert at beginning
            problem_info = graph.get(current_id)
            if not problem_info:
                break
            current_id = problem_info.get("parent_id")
        
        return lineage
    
    def get_problem_descendants(self, problem_id: str, include_variants: bool = True) -> Dict[str, List[str]]:
        """
        Get all descendants of a problem.
        
        Args:
            problem_id: Problem ID to find descendants for
            include_variants: Whether to include variant problems
            
        Returns:
            Dictionary with "derived" and "variants" lists
        """
        graph = self.build_relationship_graph()
        
        if problem_id not in graph:
            raise ValueError(f"Problem not found: {problem_id}")
        
        descendants = {"derived": [], "variants": []}
        
        def collect_descendants(current_id: str):
            if current_id not in graph:
                return
            
            problem_info = graph[current_id]
            
            # Add direct children
            descendants["derived"].extend(problem_info["children"]["derived"])
            if include_variants:
                descendants["variants"].extend(problem_info["children"]["variants"])
            
            # Recursively collect from derived children
            for derived_id in problem_info["children"]["derived"]:
                collect_descendants(derived_id)
        
        collect_descendants(problem_id)
        return descendants
    
    def find_related_problems(self, problem_id: str, relationship_types: Optional[List[str]] = None) -> Dict[str, List[str]]:
        """
        Find problems related to the given problem.
        
        Args:
            problem_id: Problem ID to find relations for
            relationship_types: Types of relationships to include 
                               ("parent", "children", "siblings", "cousins")
            
        Returns:
            Dictionary mapping relationship types to lists of problem IDs
        """
        if relationship_types is None:
            relationship_types = ["parent", "children", "siblings"]
        
        graph = self.build_relationship_graph()
        
        if problem_id not in graph:
            raise ValueError(f"Problem not found: {problem_id}")
        
        related = {}
        problem_info = graph[problem_id]
        
        # Parent relationship
        if "parent" in relationship_types:
            parent_id = problem_info.get("parent_id")
            related["parent"] = [parent_id] if parent_id else []
        
        # Children relationships
        if "children" in relationship_types:
            children = problem_info["children"]
            related["children"] = children["derived"] + children["variants"]
        
        # Sibling relationships (same parent)
        if "siblings" in relationship_types:
            siblings = []
            parent_id = problem_info.get("parent_id")
            if parent_id and parent_id in graph:
                parent_children = graph[parent_id]["children"]
                all_siblings = parent_children["derived"] + parent_children["variants"]
                siblings = [s for s in all_siblings if s != problem_id]
            related["siblings"] = siblings
        
        # Cousin relationships (same grandparent)
        if "cousins" in relationship_types:
            cousins = []
            parent_id = problem_info.get("parent_id")
            if parent_id and parent_id in graph:
                grandparent_id = graph[parent_id].get("parent_id")
                if grandparent_id and grandparent_id in graph:
                    # Get all children of grandparent
                    grandparent_children = graph[grandparent_id]["children"]
                    uncle_aunt_ids = grandparent_children["derived"] + grandparent_children["variants"]
                    
                    # Get children of uncles/aunts (excluding our parent)
                    for uncle_aunt_id in uncle_aunt_ids:
                        if uncle_aunt_id != parent_id and uncle_aunt_id in graph:
                            uncle_children = graph[uncle_aunt_id]["children"]
                            cousins.extend(uncle_children["derived"] + uncle_children["variants"])
            
            related["cousins"] = cousins
        
        return related
    
    def validate_relationships(self) -> Dict[str, List[str]]:
        """
        Validate all relationships in the repository.
        
        Returns:
            Dictionary mapping validation issue types to lists of problems
        """
        issues = {
            "orphaned_problems": [],
            "missing_parents": [],
            "circular_references": [],
            "inconsistent_metadata": []
        }
        
        graph = self.build_relationship_graph()
        
        # Check for orphaned problems and missing parents
        for problem_id, problem_info in graph.items():
            parent_id = problem_info.get("parent_id")
            
            if parent_id:
                if parent_id not in graph:
                    issues["missing_parents"].append(problem_id)
                else:
                    # Check if parent actually claims this as a child
                    parent_info = graph[parent_id]
                    problem_type = problem_info["type"]
                    
                    if problem_type == "derived":
                        if problem_id not in parent_info["children"]["derived"]:
                            issues["inconsistent_metadata"].append(problem_id)
                    elif problem_type == "variant":
                        if problem_id not in parent_info["children"]["variants"]:
                            issues["inconsistent_metadata"].append(problem_id)
        
        # Check for circular references
        for problem_id in graph:
            if self._has_circular_reference(problem_id, graph):
                issues["circular_references"].append(problem_id)
        
        return issues
    
    def _has_circular_reference(self, problem_id: str, graph: Dict[str, Dict[str, any]], 
                               visited: Optional[Set[str]] = None) -> bool:
        """Check if a problem has circular references in its lineage."""
        if visited is None:
            visited = set()
        
        if problem_id in visited:
            return True
        
        if problem_id not in graph:
            return False
        
        visited.add(problem_id)
        parent_id = graph[problem_id].get("parent_id")
        
        if parent_id:
            return self._has_circular_reference(parent_id, graph, visited.copy())
        
        return False
    
    def get_relationship_statistics(self) -> Dict[str, any]:
        """
        Get statistics about relationships in the repository.
        
        Returns:
            Dictionary with relationship statistics
        """
        graph = self.build_relationship_graph()
        
        stats = {
            "total_problems": len(graph),
            "canonical_problems": 0,
            "derived_problems": 0,
            "variant_problems": 0,
            "orphaned_problems": 0,
            "max_depth": 0,
            "avg_children_per_problem": 0,
            "problems_with_variants": 0,
            "problems_with_derived": 0
        }
        
        total_children = 0
        problems_with_children = 0
        
        for problem_id, problem_info in graph.items():
            problem_type = problem_info["type"]
            
            if problem_type == "canonical":
                stats["canonical_problems"] += 1
            elif problem_type == "derived":
                stats["derived_problems"] += 1
            elif problem_type == "variant":
                stats["variant_problems"] += 1
            
            # Check if orphaned
            if problem_type != "canonical" and not problem_info.get("parent_id"):
                stats["orphaned_problems"] += 1
            
            # Count children
            children = problem_info["children"]
            child_count = len(children["derived"]) + len(children["variants"])
            
            if child_count > 0:
                total_children += child_count
                problems_with_children += 1
                
                if children["derived"]:
                    stats["problems_with_derived"] += 1
                if children["variants"]:
                    stats["problems_with_variants"] += 1
            
            # Calculate depth
            try:
                lineage = self.get_problem_lineage(problem_id)
                depth = len(lineage) - 1  # Subtract 1 because root has depth 0
                stats["max_depth"] = max(stats["max_depth"], depth)
            except ValueError:
                continue
        
        # Calculate average children per problem
        if problems_with_children > 0:
            stats["avg_children_per_problem"] = round(total_children / problems_with_children, 2)
        
        return stats
    
    def export_relationship_graph(self, format_type: str = "json") -> str:
        """
        Export the relationship graph in various formats.
        
        Args:
            format_type: Export format ("json", "dot", "yaml")
            
        Returns:
            Serialized relationship graph
        """
        graph = self.build_relationship_graph()
        
        if format_type == "json":
            import json
            # Convert metadata objects to dicts for JSON serialization
            json_graph = {}
            for problem_id, info in graph.items():
                json_info = info.copy()
                json_info["metadata"] = info["metadata"].model_dump()
                if info["parent_metadata"]:
                    json_info["parent_metadata"] = info["parent_metadata"].model_dump()
                else:
                    json_info["parent_metadata"] = None
                json_graph[problem_id] = json_info
            
            return json.dumps(json_graph, indent=2, default=str)
        
        elif format_type == "dot":
            # Generate Graphviz DOT format
            lines = ["digraph ProblemRelationships {"]
            lines.append("  rankdir=TB;")
            lines.append("  node [shape=box];")
            
            for problem_id, info in graph.items():
                # Node styling based on type
                if info["type"] == "canonical":
                    style = "filled,fillcolor=lightblue"
                elif info["type"] == "derived":
                    style = "filled,fillcolor=lightgreen"
                else:  # variant
                    style = "filled,fillcolor=lightyellow"
                
                lines.append(f'  "{problem_id}" [style="{style}"];')
                
                # Add edges to children
                for child_id in info["children"]["derived"] + info["children"]["variants"]:
                    lines.append(f'  "{problem_id}" -> "{child_id}";')
            
            lines.append("}")
            return "\n".join(lines)
        
        elif format_type == "yaml":
            import yaml
            # Convert metadata objects to dicts for YAML serialization
            yaml_graph = {}
            for problem_id, info in graph.items():
                yaml_info = info.copy()
                yaml_info["metadata"] = info["metadata"].model_dump()
                if info["parent_metadata"]:
                    yaml_info["parent_metadata"] = info["parent_metadata"].model_dump()
                else:
                    yaml_info["parent_metadata"] = None
                yaml_graph[problem_id] = yaml_info
            
            return yaml.dump(yaml_graph, default_flow_style=False)
        
        else:
            raise ValueError(f"Unsupported format: {format_type}")
    
    def repair_relationships(self, dry_run: bool = True) -> Dict[str, List[str]]:
        """
        Repair broken relationships in the repository.
        
        Args:
            dry_run: If True, only report what would be repaired
            
        Returns:
            Dictionary with repair actions taken
        """
        repairs = {
            "orphans_moved": [],
            "metadata_updated": [],
            "parent_files_created": []
        }
        
        issues = self.validate_relationships()
        
        # Handle orphaned problems
        for orphaned_id in issues["orphaned_problems"]:
            if not dry_run:
                # Move to quarantine
                quarantine_dir = self.repo_root / ".maya" / "quarantine"
                quarantine_dir.mkdir(exist_ok=True)
                
                # Find the problem directory
                graph = self.build_relationship_graph()
                if orphaned_id in graph:
                    problem_path = Path(graph[orphaned_id]["path"])
                    target_path = quarantine_dir / problem_path.name
                    
                    try:
                        GitDirectoryUtils.move_problem_directory(problem_path, target_path)
                        repairs["orphans_moved"].append(orphaned_id)
                    except OSError:
                        pass
            else:
                repairs["orphans_moved"].append(orphaned_id)
        
        # Handle missing parent metadata files
        graph = self.build_relationship_graph()
        for problem_id, problem_info in graph.items():
            if problem_info["type"] in ["derived", "variant"] and not problem_info["parent_metadata"]:
                if not dry_run:
                    self._create_parent_metadata_file(problem_id, problem_info)
                repairs["parent_files_created"].append(problem_id)
        
        return repairs
    
    def _create_parent_metadata_file(self, problem_id: str, problem_info: Dict[str, any]) -> None:
        """Create missing parent metadata file."""
        try:
            from .git_schemas import ParentRelationshipMetadata, RelationshipType
            
            parsed_id = problem_info["parsed_id"]
            
            if problem_info["type"] == "derived":
                parent_metadata = ParentRelationshipMetadata(
                    parent_id=parsed_id["parent_id"],
                    relationship_type=RelationshipType.DERIVED,
                    derived_type=parsed_id["derived_type"]
                )
            else:  # variant
                from .git_schemas import VariantStrategy
                strategy_map = {
                    "numerical": VariantStrategy.NUMERICAL,
                    "conceptual": VariantStrategy.CONCEPTUAL,
                    "context": VariantStrategy.CONTEXT,
                    "calculus": VariantStrategy.CALCULUS,
                    "numerical_context": VariantStrategy.NUMERICAL_CONTEXT
                }
                
                strategy = parsed_id.get("variant_strategy")
                variant_strategy = strategy_map.get(strategy) if strategy else None
                
                parent_metadata = ParentRelationshipMetadata(
                    parent_id=parsed_id["parent_id"],
                    relationship_type=RelationshipType.VARIANT,
                    variant_strategy=variant_strategy,
                    variant_number=parsed_id["variant_number"]
                )
            
            # Write parent.yaml file
            problem_dir = Path(problem_info["path"])
            parent_file = problem_dir / "parent.yaml"
            
            from .git_schemas import GitProblemSchema
            yaml_content = GitProblemSchema.serialize_parent_metadata(parent_metadata)
            
            with open(parent_file, 'w', encoding='utf-8') as f:
                f.write(yaml_content)
            
            logger.info(f"Created parent metadata file for: {problem_id}")
            
        except Exception as e:
            logger.error(f"Failed to create parent metadata for {problem_id}: {e}")