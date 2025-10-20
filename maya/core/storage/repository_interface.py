"""
Abstract repository interface for Maya storage backends.

This module defines the abstract interface that all storage backends
must implement, providing a consistent API for problem management.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from pathlib import Path


class RepositoryInterface(ABC):
    """Abstract interface for problem storage backends."""
    
    @abstractmethod
    def initialize(self, path: Path, **kwargs) -> None:
        """Initialize the repository at the given path."""
        pass
    
    @abstractmethod
    def create_problem(self, problem_data: Dict[str, Any]) -> str:
        """
        Create a new problem and return its ID.
        
        Args:
            problem_data: Dictionary containing problem metadata and content
            
        Returns:
            str: The unique problem ID
            
        Raises:
            StorageError: If problem creation fails
        """
        pass
    
    @abstractmethod
    def get_problem(self, problem_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a problem by ID.
        
        Args:
            problem_id: Unique identifier for the problem
            
        Returns:
            Optional[Dict]: Problem data or None if not found
        """
        pass
    
    @abstractmethod
    def list_problems(self, filters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        List problems with optional filtering.
        
        Args:
            filters: Optional dictionary of filter criteria
            
        Returns:
            List[Dict]: List of problem data dictionaries
        """
        pass
    
    @abstractmethod
    def update_problem(self, problem_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update a problem and return success status.
        
        Args:
            problem_id: Unique identifier for the problem
            updates: Dictionary of fields to update
            
        Returns:
            bool: True if update succeeded, False otherwise
        """
        pass
    
    @abstractmethod
    def delete_problem(self, problem_id: str) -> bool:
        """
        Delete a problem and return success status.
        
        Args:
            problem_id: Unique identifier for the problem
            
        Returns:
            bool: True if deletion succeeded, False otherwise
        """
        pass
    
    @abstractmethod
    def create_derived_problem(self, parent_id: str, derived_data: Dict[str, Any]) -> str:
        """
        Create a derived problem from a parent problem.
        
        Args:
            parent_id: ID of the parent problem
            derived_data: Data for the derived problem
            
        Returns:
            str: The unique derived problem ID
        """
        pass
    
    @abstractmethod
    def create_variant_problem(self, parent_id: str, variant_data: Dict[str, Any]) -> str:
        """
        Create a variant problem from a parent problem.
        
        Args:
            parent_id: ID of the parent problem
            variant_data: Data for the variant problem
            
        Returns:
            str: The unique variant problem ID
        """
        pass
    
    @abstractmethod
    def get_problem_relationships(self, problem_id: str) -> Dict[str, List[str]]:
        """
        Get relationships for a problem (children, variants, etc.).
        
        Args:
            problem_id: Unique identifier for the problem
            
        Returns:
            Dict: Dictionary mapping relationship types to lists of problem IDs
        """
        pass
    
    @abstractmethod
    def search_problems(self, query: str, filters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """
        Search problems by content or metadata.
        
        Args:
            query: Search query string
            filters: Optional additional filters
            
        Returns:
            List[Dict]: List of matching problem data dictionaries
        """
        pass
    
    @abstractmethod
    def get_repository_status(self) -> Dict[str, Any]:
        """
        Get current repository status and statistics.
        
        Returns:
            Dict: Repository status information
        """
        pass


class StorageError(Exception):
    """Base exception for storage-related errors."""
    pass


class ProblemNotFoundError(StorageError):
    """Raised when a requested problem is not found."""
    pass


class ValidationError(StorageError):
    """Raised when problem data fails validation."""
    pass


class RepositoryError(StorageError):
    """Raised when repository operations fail."""
    pass