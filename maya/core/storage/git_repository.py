"""
Git-based repository implementation for Maya storage.

This module provides the GitRepository class that implements the RepositoryInterface
using Git as the storage backend, integrating with existing Git functionality.
"""

import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from .repository_interface import (
    RepositoryInterface, 
    StorageError, 
    ProblemNotFoundError, 
    ValidationError,
    RepositoryError
)

# Import existing Git functionality
from .git_integration import GitRepository as BaseGitRepository, GitError
from .git_problem_repository import GitProblemRepository, GitProblemNotFoundError
from .git_directory import GitDirectoryManager
from maya.core.schemas import ProblemRecord, DerivedProblemRecord

logger = logging.getLogger(__name__)


class GitRepository(RepositoryInterface):
    """
    Git-based implementation of the RepositoryInterface.
    
    This class wraps the existing GitProblemRepository and provides
    a clean interface that conforms to the storage abstraction.
    """
    
    def __init__(self, path: Path):
        """
        Initialize GitRepository instance.
        
        Args:
            path: Path to the Git repository directory
        """
        self.path = Path(path).resolve()
        self._base_git_repo = BaseGitRepository(self.path)
        self._problem_repo = None
        self._directory_manager = None
        
    def initialize(self, path: Path, **kwargs) -> None:
        """
        Initialize the repository at the given path.
        
        Args:
            path: Path where repository should be initialized
            **kwargs: Additional initialization options
        """
        try:
            self.path = Path(path).resolve()
            self._base_git_repo = BaseGitRepository(self.path)
            
            # Initialize Git repository if it doesn't exist
            if not self._base_git_repo.is_git_repository():
                enable_lfs = kwargs.get('enable_lfs', True)
                self._base_git_repo.init_repository(enable_lfs=enable_lfs)
            
            # Initialize Maya directory structure
            self._directory_manager = GitDirectoryManager(self._base_git_repo)
            self._directory_manager.create_repository_structure()
            
            # Initialize problem repository
            self._problem_repo = GitProblemRepository(self._base_git_repo)
            
        except GitError as e:
            raise RepositoryError(f"Failed to initialize Git repository: {e}")
        except Exception as e:
            raise RepositoryError(f"Repository initialization failed: {e}")
    
    def _ensure_initialized(self) -> None:
        """Ensure the repository is properly initialized."""
        if self._problem_repo is None:
            if not self._base_git_repo.is_git_repository():
                raise RepositoryError("Repository not initialized. Call initialize() first.")
            
            self._directory_manager = GitDirectoryManager(self._base_git_repo)
            self._problem_repo = GitProblemRepository(self._base_git_repo)
    
    def create_problem(self, problem_data: Dict[str, Any]) -> str:
        """
        Create a new canonical problem and return its ID.
        
        Args:
            problem_data: Dictionary containing problem metadata and content
            
        Returns:
            str: The unique problem ID
            
        Raises:
            StorageError: If problem creation fails
        """
        self._ensure_initialized()
        
        try:
            # Convert dict to ProblemRecord
            problem_record = self._dict_to_problem_record(problem_data)
            
            # Create the problem using existing implementation
            problem_path = self._problem_repo.create_canonical_problem(problem_record)
            
            # Extract problem ID from path
            problem_id = problem_path.name
            
            logger.info(f"Created canonical problem: {problem_id}")
            return problem_id
            
        except GitProblemNotFoundError as e:
            raise ProblemNotFoundError(str(e))
        except GitError as e:
            raise StorageError(f"Failed to create problem: {e}")
        except Exception as e:
            raise StorageError(f"Problem creation failed: {e}")
    
    def get_problem(self, problem_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a problem by ID.
        
        Args:
            problem_id: Unique identifier for the problem
            
        Returns:
            Optional[Dict]: Problem data or None if not found
        """
        self._ensure_initialized()
        
        try:
            problem_record = self._problem_repo.get_problem(problem_id)
            if problem_record is None:
                return None
            
            return self._problem_record_to_dict(problem_record)
            
        except GitProblemNotFoundError:
            return None
        except GitError as e:
            raise StorageError(f"Failed to retrieve problem {problem_id}: {e}")
        except Exception as e:
            raise StorageError(f"Problem retrieval failed: {e}")
    
    def list_problems(self, filters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        List problems with optional filtering.
        
        Args:
            filters: Optional dictionary of filter criteria
            
        Returns:
            List[Dict]: List of problem data dictionaries
        """
        self._ensure_initialized()
        
        try:
            # Get problem type filter if specified
            problem_type = filters.get('type') if filters else None
            
            problem_records = self._problem_repo.list_problems(problem_type=problem_type)
            
            # Convert to dictionaries
            problems = [self._problem_record_to_dict(record) for record in problem_records]
            
            # Apply additional filters if specified
            if filters:
                problems = self._apply_filters(problems, filters)
            
            return problems
            
        except GitError as e:
            raise StorageError(f"Failed to list problems: {e}")
        except Exception as e:
            raise StorageError(f"Problem listing failed: {e}")
    
    def update_problem(self, problem_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update a problem and return success status.
        
        Args:
            problem_id: Unique identifier for the problem
            updates: Dictionary of fields to update
            
        Returns:
            bool: True if update succeeded, False otherwise
        """
        self._ensure_initialized()
        
        try:
            # Get existing problem
            existing_problem = self._problem_repo.get_problem(problem_id)
            if existing_problem is None:
                return False
            
            # Apply updates (this would need to be implemented in GitProblemRepository)
            # For now, we'll raise an error indicating this needs implementation
            raise NotImplementedError("Problem updates not yet implemented in GitProblemRepository")
            
        except GitProblemNotFoundError:
            return False
        except GitError as e:
            raise StorageError(f"Failed to update problem {problem_id}: {e}")
        except Exception as e:
            raise StorageError(f"Problem update failed: {e}")
    
    def delete_problem(self, problem_id: str) -> bool:
        """
        Delete a problem and return success status.
        
        Args:
            problem_id: Unique identifier for the problem
            
        Returns:
            bool: True if deletion succeeded, False otherwise
        """
        self._ensure_initialized()
        
        try:
            # This would need to be implemented in GitProblemRepository
            raise NotImplementedError("Problem deletion not yet implemented in GitProblemRepository")
            
        except GitProblemNotFoundError:
            return False
        except GitError as e:
            raise StorageError(f"Failed to delete problem {problem_id}: {e}")
        except Exception as e:
            raise StorageError(f"Problem deletion failed: {e}")
    
    def create_derived_problem(self, parent_id: str, derived_data: Dict[str, Any]) -> str:
        """
        Create a derived problem from a parent problem.
        
        Args:
            parent_id: ID of the parent problem
            derived_data: Data for the derived problem
            
        Returns:
            str: The unique derived problem ID
        """
        self._ensure_initialized()
        
        try:
            # Convert dict to DerivedProblemRecord
            derived_record = self._dict_to_derived_problem_record(derived_data)
            
            # Create the derived problem
            problem_path = self._problem_repo.create_derived_problem(parent_id, derived_record)
            
            # Extract problem ID from path
            problem_id = problem_path.name
            
            logger.info(f"Created derived problem: {problem_id} from parent: {parent_id}")
            return problem_id
            
        except GitProblemNotFoundError as e:
            raise ProblemNotFoundError(str(e))
        except GitError as e:
            raise StorageError(f"Failed to create derived problem: {e}")
        except Exception as e:
            raise StorageError(f"Derived problem creation failed: {e}")
    
    def create_variant_problem(self, parent_id: str, variant_data: Dict[str, Any]) -> str:
        """
        Create a variant problem from a parent problem.
        
        Args:
            parent_id: ID of the parent problem
            variant_data: Data for the variant problem
            
        Returns:
            str: The unique variant problem ID
        """
        self._ensure_initialized()
        
        try:
            # Convert dict to variant record (would need VariantRecord class)
            # For now, use the existing create_variant_problem method
            strategy = variant_data.get('strategy', 'numerical')
            
            problem_path = self._problem_repo.create_variant_problem(parent_id, strategy)
            
            # Extract problem ID from path
            problem_id = problem_path.name
            
            logger.info(f"Created variant problem: {problem_id} from parent: {parent_id}")
            return problem_id
            
        except GitProblemNotFoundError as e:
            raise ProblemNotFoundError(str(e))
        except GitError as e:
            raise StorageError(f"Failed to create variant problem: {e}")
        except Exception as e:
            raise StorageError(f"Variant problem creation failed: {e}")
    
    def get_problem_relationships(self, problem_id: str) -> Dict[str, List[str]]:
        """
        Get relationships for a problem (children, variants, etc.).
        
        Args:
            problem_id: Unique identifier for the problem
            
        Returns:
            Dict: Dictionary mapping relationship types to lists of problem IDs
        """
        self._ensure_initialized()
        
        try:
            relationships = self._problem_repo.get_problem_relationships(problem_id)
            
            # Convert to the expected format
            result = {
                'derived': [],
                'variants': [],
                'parent': []
            }
            
            # Process relationships (this depends on the actual implementation)
            # For now, return empty relationships
            return result
            
        except GitProblemNotFoundError as e:
            raise ProblemNotFoundError(str(e))
        except GitError as e:
            raise StorageError(f"Failed to get relationships for {problem_id}: {e}")
        except Exception as e:
            raise StorageError(f"Relationship retrieval failed: {e}")
    
    def search_problems(self, query: str, filters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search problems by content or metadata.
        
        Args:
            query: Search query string
            filters: Optional additional filters
            
        Returns:
            List[Dict]: List of matching problem data dictionaries
        """
        self._ensure_initialized()
        
        try:
            # Use the Git search functionality
            search_results = self._base_git_repo.search_index.search_problems(query)
            
            # Convert search results to problem dictionaries
            problems = []
            for result in search_results:
                problem_id = result.problem_id
                problem_data = self.get_problem(problem_id)
                if problem_data:
                    problems.append(problem_data)
            
            # Apply additional filters if specified
            if filters:
                problems = self._apply_filters(problems, filters)
            
            return problems
            
        except Exception as e:
            raise StorageError(f"Search failed: {e}")
    
    def get_repository_status(self) -> Dict[str, Any]:
        """
        Get current repository status and statistics.
        
        Returns:
            Dict: Repository status information
        """
        self._ensure_initialized()
        
        try:
            git_status = self._base_git_repo.get_status()
            
            # Get problem counts
            all_problems = self.list_problems()
            canonical_count = len([p for p in all_problems if p.get('type') == 'canonical'])
            derived_count = len([p for p in all_problems if p.get('type') == 'derived'])
            variant_count = len([p for p in all_problems if p.get('type') == 'variant'])
            
            return {
                'git_status': {
                    'current_branch': git_status.current_branch,
                    'is_clean': git_status.is_clean,
                    'modified_files': len(git_status.modified),
                    'untracked_files': len(git_status.untracked)
                },
                'problem_counts': {
                    'canonical': canonical_count,
                    'derived': derived_count,
                    'variants': variant_count,
                    'total': len(all_problems)
                },
                'repository_path': str(self.path)
            }
            
        except GitError as e:
            raise StorageError(f"Failed to get repository status: {e}")
        except Exception as e:
            raise StorageError(f"Status retrieval failed: {e}")
    
    def _dict_to_problem_record(self, problem_data: Dict[str, Any]) -> ProblemRecord:
        """Convert dictionary to ProblemRecord."""
        from maya.core.schemas import OriginalProblemForm, ProblemMetadata
        
        # Handle nested structure
        original_form_data = problem_data.get('original_form', {})
        metadata_data = problem_data.get('metadata', {})
        
        # Create nested objects
        original_form = OriginalProblemForm(**original_form_data)
        metadata = ProblemMetadata(**metadata_data)
        
        return ProblemRecord(
            problem_id=problem_data.get('problem_id', ''),
            original_form=original_form,
            metadata=metadata
        )
    
    def _dict_to_derived_problem_record(self, derived_data: Dict[str, Any]) -> DerivedProblemRecord:
        """Convert dictionary to DerivedProblemRecord."""
        # This is a simplified conversion - would need proper implementation
        return DerivedProblemRecord(
            problem_id=derived_data.get('problem_id', ''),
            parent_id=derived_data.get('parent_id', ''),
            form_type=derived_data.get('form_type', 'mcq_single'),
            subject=derived_data.get('subject', 'physics'),
            chapter=derived_data.get('chapter', ''),
            topics=derived_data.get('topics', []),
            difficulty=derived_data.get('difficulty', 1),
            tags=derived_data.get('tags', []),
            latex_content=derived_data.get('latex_content', ''),
            solution_latex=derived_data.get('solution_latex'),
            metadata=derived_data.get('metadata', {})
        )
    
    def _problem_record_to_dict(self, problem_record: ProblemRecord) -> Dict[str, Any]:
        """Convert ProblemRecord to dictionary."""
        return {
            'problem_id': problem_record.problem_id,
            'subject': problem_record.subject,
            'chapter': problem_record.chapter,
            'topics': problem_record.topics,
            'difficulty': problem_record.difficulty,
            'tags': problem_record.tags,
            'source_file': problem_record.source_file,
            'latex_content': problem_record.latex_content,
            'solution_latex': problem_record.solution_latex,
            'metadata': problem_record.metadata,
            'type': getattr(problem_record, 'type', 'canonical')
        }
    
    def _apply_filters(self, problems: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply filters to a list of problems."""
        filtered_problems = problems
        
        # Apply subject filter
        if 'subject' in filters:
            subject = filters['subject']
            filtered_problems = [p for p in filtered_problems if p.get('subject') == subject]
        
        # Apply difficulty filter
        if 'difficulty' in filters:
            difficulty = filters['difficulty']
            filtered_problems = [p for p in filtered_problems if p.get('difficulty') == difficulty]
        
        # Apply tags filter
        if 'tags' in filters:
            required_tags = filters['tags']
            if isinstance(required_tags, str):
                required_tags = [required_tags]
            filtered_problems = [
                p for p in filtered_problems 
                if any(tag in p.get('tags', []) for tag in required_tags)
            ]
        
        return filtered_problems