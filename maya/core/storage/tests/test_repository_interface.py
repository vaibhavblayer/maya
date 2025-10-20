"""
Tests for the RepositoryInterface abstract base class.

This module tests the abstract interface definition and ensures
proper exception handling for storage operations.
"""

import pytest
from abc import ABC
from typing import Dict, Any, List, Optional
from pathlib import Path

from maya.core.storage.repository_interface import (
    RepositoryInterface,
    StorageError,
    ProblemNotFoundError,
    ValidationError,
    RepositoryError
)


class MockRepository(RepositoryInterface):
    """Mock implementation of RepositoryInterface for testing."""
    
    def __init__(self):
        self.problems = {}
        self.initialized = False
    
    def initialize(self, path: Path, **kwargs) -> None:
        self.initialized = True
    
    def create_problem(self, problem_data: Dict[str, Any]) -> str:
        if not self.initialized:
            raise RepositoryError("Repository not initialized")
        
        problem_id = problem_data.get('problem_id', 'test_problem')
        self.problems[problem_id] = problem_data
        return problem_id
    
    def get_problem(self, problem_id: str) -> Optional[Dict[str, Any]]:
        return self.problems.get(problem_id)
    
    def list_problems(self, filters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        problems = list(self.problems.values())
        if filters:
            # Simple filtering for testing
            if 'subject' in filters:
                problems = [p for p in problems if p.get('subject') == filters['subject']]
        return problems
    
    def update_problem(self, problem_id: str, updates: Dict[str, Any]) -> bool:
        if problem_id not in self.problems:
            return False
        self.problems[problem_id].update(updates)
        return True
    
    def delete_problem(self, problem_id: str) -> bool:
        if problem_id not in self.problems:
            return False
        del self.problems[problem_id]
        return True
    
    def create_derived_problem(self, parent_id: str, derived_data: Dict[str, Any]) -> str:
        if parent_id not in self.problems:
            raise ProblemNotFoundError(f"Parent problem {parent_id} not found")
        
        derived_id = f"{parent_id}_derived"
        derived_data['parent_id'] = parent_id
        self.problems[derived_id] = derived_data
        return derived_id
    
    def create_variant_problem(self, parent_id: str, variant_data: Dict[str, Any]) -> str:
        if parent_id not in self.problems:
            raise ProblemNotFoundError(f"Parent problem {parent_id} not found")
        
        variant_id = f"{parent_id}_variant"
        variant_data['parent_id'] = parent_id
        self.problems[variant_id] = variant_data
        return variant_id
    
    def get_problem_relationships(self, problem_id: str) -> Dict[str, List[str]]:
        if problem_id not in self.problems:
            raise ProblemNotFoundError(f"Problem {problem_id} not found")
        
        # Find related problems
        derived = [pid for pid, p in self.problems.items() 
                  if p.get('parent_id') == problem_id and 'derived' in pid]
        variants = [pid for pid, p in self.problems.items() 
                   if p.get('parent_id') == problem_id and 'variant' in pid]
        
        return {
            'derived': derived,
            'variants': variants,
            'parent': [self.problems[problem_id].get('parent_id')] if self.problems[problem_id].get('parent_id') else []
        }
    
    def search_problems(self, query: str, filters: Optional[Dict] = None) -> List[Dict[str, Any]]:
        # Simple search implementation for testing
        results = []
        for problem in self.problems.values():
            if query.lower() in str(problem).lower():
                results.append(problem)
        return results
    
    def get_repository_status(self) -> Dict[str, Any]:
        return {
            'initialized': self.initialized,
            'problem_count': len(self.problems),
            'problems': list(self.problems.keys())
        }


class TestRepositoryInterface:
    """Test cases for RepositoryInterface."""
    
    def test_interface_is_abstract(self):
        """Test that RepositoryInterface is abstract and cannot be instantiated."""
        with pytest.raises(TypeError):
            RepositoryInterface()
    
    def test_interface_inheritance(self):
        """Test that RepositoryInterface inherits from ABC."""
        assert issubclass(RepositoryInterface, ABC)
    
    def test_required_methods_exist(self):
        """Test that all required abstract methods are defined."""
        required_methods = [
            'initialize',
            'create_problem',
            'get_problem',
            'list_problems',
            'update_problem',
            'delete_problem',
            'create_derived_problem',
            'create_variant_problem',
            'get_problem_relationships',
            'search_problems',
            'get_repository_status'
        ]
        
        for method_name in required_methods:
            assert hasattr(RepositoryInterface, method_name)
            method = getattr(RepositoryInterface, method_name)
            assert getattr(method, '__isabstractmethod__', False)


class TestMockRepository:
    """Test cases for MockRepository implementation."""
    
    @pytest.fixture
    def mock_repo(self):
        """Create a mock repository for testing."""
        return MockRepository()
    
    def test_initialization(self, mock_repo):
        """Test repository initialization."""
        assert not mock_repo.initialized
        
        mock_repo.initialize(Path("/tmp/test"))
        assert mock_repo.initialized
    
    def test_create_problem(self, mock_repo):
        """Test problem creation."""
        mock_repo.initialize(Path("/tmp/test"))
        
        problem_data = {
            'problem_id': 'test_001',
            'subject': 'physics',
            'content': 'Test problem content'
        }
        
        problem_id = mock_repo.create_problem(problem_data)
        assert problem_id == 'test_001'
        assert 'test_001' in mock_repo.problems
    
    def test_create_problem_without_initialization(self, mock_repo):
        """Test that creating problem without initialization raises error."""
        problem_data = {'problem_id': 'test_001'}
        
        with pytest.raises(RepositoryError):
            mock_repo.create_problem(problem_data)
    
    def test_get_problem(self, mock_repo):
        """Test problem retrieval."""
        mock_repo.initialize(Path("/tmp/test"))
        
        problem_data = {
            'problem_id': 'test_001',
            'subject': 'physics'
        }
        
        mock_repo.create_problem(problem_data)
        retrieved = mock_repo.get_problem('test_001')
        
        assert retrieved is not None
        assert retrieved['problem_id'] == 'test_001'
        assert retrieved['subject'] == 'physics'
    
    def test_get_nonexistent_problem(self, mock_repo):
        """Test retrieving non-existent problem returns None."""
        mock_repo.initialize(Path("/tmp/test"))
        
        result = mock_repo.get_problem('nonexistent')
        assert result is None
    
    def test_list_problems(self, mock_repo):
        """Test listing problems."""
        mock_repo.initialize(Path("/tmp/test"))
        
        # Create test problems
        problems = [
            {'problem_id': 'phy_001', 'subject': 'physics'},
            {'problem_id': 'math_001', 'subject': 'mathematics'},
            {'problem_id': 'phy_002', 'subject': 'physics'}
        ]
        
        for problem in problems:
            mock_repo.create_problem(problem)
        
        # Test listing all problems
        all_problems = mock_repo.list_problems()
        assert len(all_problems) == 3
        
        # Test filtering by subject
        physics_problems = mock_repo.list_problems({'subject': 'physics'})
        assert len(physics_problems) == 2
        
        math_problems = mock_repo.list_problems({'subject': 'mathematics'})
        assert len(math_problems) == 1
    
    def test_update_problem(self, mock_repo):
        """Test problem updates."""
        mock_repo.initialize(Path("/tmp/test"))
        
        problem_data = {
            'problem_id': 'test_001',
            'subject': 'physics',
            'difficulty': 1
        }
        
        mock_repo.create_problem(problem_data)
        
        # Test successful update
        success = mock_repo.update_problem('test_001', {'difficulty': 2})
        assert success
        
        updated = mock_repo.get_problem('test_001')
        assert updated['difficulty'] == 2
        
        # Test updating non-existent problem
        success = mock_repo.update_problem('nonexistent', {'difficulty': 3})
        assert not success
    
    def test_delete_problem(self, mock_repo):
        """Test problem deletion."""
        mock_repo.initialize(Path("/tmp/test"))
        
        problem_data = {'problem_id': 'test_001'}
        mock_repo.create_problem(problem_data)
        
        # Test successful deletion
        success = mock_repo.delete_problem('test_001')
        assert success
        assert mock_repo.get_problem('test_001') is None
        
        # Test deleting non-existent problem
        success = mock_repo.delete_problem('nonexistent')
        assert not success
    
    def test_create_derived_problem(self, mock_repo):
        """Test derived problem creation."""
        mock_repo.initialize(Path("/tmp/test"))
        
        # Create parent problem
        parent_data = {'problem_id': 'parent_001', 'subject': 'physics'}
        mock_repo.create_problem(parent_data)
        
        # Create derived problem
        derived_data = {'subject': 'physics', 'type': 'mcq'}
        derived_id = mock_repo.create_derived_problem('parent_001', derived_data)
        
        assert derived_id == 'parent_001_derived'
        derived = mock_repo.get_problem(derived_id)
        assert derived['parent_id'] == 'parent_001'
        assert derived['type'] == 'mcq'
    
    def test_create_derived_problem_missing_parent(self, mock_repo):
        """Test creating derived problem with missing parent."""
        mock_repo.initialize(Path("/tmp/test"))
        
        derived_data = {'subject': 'physics'}
        
        with pytest.raises(ProblemNotFoundError):
            mock_repo.create_derived_problem('nonexistent', derived_data)
    
    def test_create_variant_problem(self, mock_repo):
        """Test variant problem creation."""
        mock_repo.initialize(Path("/tmp/test"))
        
        # Create parent problem
        parent_data = {'problem_id': 'parent_001', 'subject': 'physics'}
        mock_repo.create_problem(parent_data)
        
        # Create variant problem
        variant_data = {'subject': 'physics', 'strategy': 'numerical'}
        variant_id = mock_repo.create_variant_problem('parent_001', variant_data)
        
        assert variant_id == 'parent_001_variant'
        variant = mock_repo.get_problem(variant_id)
        assert variant['parent_id'] == 'parent_001'
        assert variant['strategy'] == 'numerical'
    
    def test_get_problem_relationships(self, mock_repo):
        """Test getting problem relationships."""
        mock_repo.initialize(Path("/tmp/test"))
        
        # Create parent problem
        parent_data = {'problem_id': 'parent_001'}
        mock_repo.create_problem(parent_data)
        
        # Create derived and variant problems
        mock_repo.create_derived_problem('parent_001', {'type': 'mcq'})
        mock_repo.create_variant_problem('parent_001', {'strategy': 'numerical'})
        
        relationships = mock_repo.get_problem_relationships('parent_001')
        
        assert len(relationships['derived']) == 1
        assert len(relationships['variants']) == 1
        assert len(relationships['parent']) == 0
        assert 'parent_001_derived' in relationships['derived']
        assert 'parent_001_variant' in relationships['variants']
    
    def test_search_problems(self, mock_repo):
        """Test problem search."""
        mock_repo.initialize(Path("/tmp/test"))
        
        problems = [
            {'problem_id': 'phy_001', 'subject': 'physics', 'content': 'mechanics'},
            {'problem_id': 'phy_002', 'subject': 'physics', 'content': 'thermodynamics'},
            {'problem_id': 'math_001', 'subject': 'mathematics', 'content': 'calculus'}
        ]
        
        for problem in problems:
            mock_repo.create_problem(problem)
        
        # Search for physics problems
        results = mock_repo.search_problems('physics')
        assert len(results) == 2
        
        # Search for specific content
        results = mock_repo.search_problems('mechanics')
        assert len(results) == 1
        assert results[0]['problem_id'] == 'phy_001'
    
    def test_get_repository_status(self, mock_repo):
        """Test getting repository status."""
        status = mock_repo.get_repository_status()
        assert not status['initialized']
        assert status['problem_count'] == 0
        
        mock_repo.initialize(Path("/tmp/test"))
        mock_repo.create_problem({'problem_id': 'test_001'})
        
        status = mock_repo.get_repository_status()
        assert status['initialized']
        assert status['problem_count'] == 1
        assert 'test_001' in status['problems']


class TestStorageExceptions:
    """Test cases for storage exception classes."""
    
    def test_storage_error_inheritance(self):
        """Test StorageError inheritance."""
        error = StorageError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"
    
    def test_problem_not_found_error(self):
        """Test ProblemNotFoundError."""
        error = ProblemNotFoundError("Problem not found")
        assert isinstance(error, StorageError)
        assert isinstance(error, Exception)
        assert str(error) == "Problem not found"
    
    def test_validation_error(self):
        """Test ValidationError."""
        error = ValidationError("Validation failed")
        assert isinstance(error, StorageError)
        assert str(error) == "Validation failed"
    
    def test_repository_error(self):
        """Test RepositoryError."""
        error = RepositoryError("Repository error")
        assert isinstance(error, StorageError)
        assert str(error) == "Repository error"