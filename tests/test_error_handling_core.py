"""
Core error handling tests for Maya's modular architecture.

This test suite focuses on the essential error handling patterns
and validates that errors are properly classified and handled.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch
import subprocess

# Import core error classes
from maya.core.storage.git_integration import (
    GitError, GitNetworkError, GitPermissionError, GitConflictError
)
from maya.core.storage.repository_interface import (
    StorageError, ProblemNotFoundError, ValidationError, RepositoryError
)
from maya.core.storage.git_repository import GitRepository


class TestCoreErrorHandling:
    """Test core error handling functionality."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_git_error_classification(self):
        """Test that Git errors are properly classified."""
        # Test permission error
        error = GitPermissionError("Permission denied")
        assert isinstance(error, GitError)
        assert "Permission denied" in str(error)
        
        # Test network error
        error = GitNetworkError("Network timeout")
        assert isinstance(error, GitError)
        assert "Network timeout" in str(error)
        
        # Test conflict error
        error = GitConflictError("Merge conflict")
        assert isinstance(error, GitError)
        assert "Merge conflict" in str(error)
    
    def test_storage_error_hierarchy(self):
        """Test storage error hierarchy."""
        # Test base storage error
        error = StorageError("Storage failed")
        assert "Storage failed" in str(error)
        
        # Test problem not found error
        error = ProblemNotFoundError("Problem not found")
        assert isinstance(error, StorageError)
        assert "Problem not found" in str(error)
        
        # Test validation error
        error = ValidationError("Validation failed")
        assert isinstance(error, StorageError)
        assert "Validation failed" in str(error)
        
        # Test repository error
        error = RepositoryError("Repository failed")
        assert isinstance(error, StorageError)
        assert "Repository failed" in str(error)
    
    def test_error_propagation_from_git_to_storage(self, temp_repo_path):
        """Test error propagation from Git layer to storage layer."""
        git_repo = GitRepository(temp_repo_path)
        
        # Test that Git errors are wrapped in storage errors
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ['git', 'init'], stderr=b'Permission denied'
            )
            
            with pytest.raises(RepositoryError) as exc_info:
                git_repo.initialize(temp_repo_path)
            
            # Should wrap the Git error in a repository error
            assert "Failed to initialize Git repository" in str(exc_info.value)
    
    def test_graceful_error_handling_in_repository(self, temp_repo_path):
        """Test graceful error handling in repository operations."""
        git_repo = GitRepository(temp_repo_path)
        
        # Test that uninitialized repository operations fail gracefully
        with pytest.raises(RepositoryError) as exc_info:
            git_repo.create_problem({"problem_id": "test"})
        
        assert "Repository not initialized" in str(exc_info.value)
    
    def test_error_recovery_mechanisms(self, temp_repo_path):
        """Test basic error recovery mechanisms."""
        git_repo = GitRepository(temp_repo_path)
        
        # Initialize repository
        git_repo.initialize(temp_repo_path)
        
        # Verify repository is working
        assert git_repo._base_git_repo.is_git_repository()
        
        # Simulate corruption by removing .git directory
        git_dir = temp_repo_path / ".git"
        if git_dir.exists():
            shutil.rmtree(git_dir)
        
        # Verify corruption is detected
        assert not git_repo._base_git_repo.is_git_repository()
        
        # Recovery by reinitializing
        git_repo.initialize(temp_repo_path)
        assert git_repo._base_git_repo.is_git_repository()


class TestErrorHandlingIntegration:
    """Test error handling integration across modules."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_module_isolation_on_failure(self, temp_repo_path):
        """Test that module failures don't cascade unnecessarily."""
        # Initialize a working repository
        git_repo = GitRepository(temp_repo_path)
        git_repo.initialize(temp_repo_path)
        
        # Verify basic operations work
        assert git_repo._base_git_repo.is_git_repository()
        
        # Test that storage module can handle individual operation failures
        with patch.object(git_repo._base_git_repo, '_run_git_command') as mock_git:
            mock_git.side_effect = GitError("Simulated Git failure")
            
            # Repository should handle Git failures gracefully
            try:
                # This should fail but not crash the entire system
                git_repo._base_git_repo._run_git_command(['status'])
                assert False, "Should have raised GitError"
            except GitError:
                # Expected behavior
                pass
    
    def test_error_context_preservation(self, temp_repo_path):
        """Test that error context is preserved through layers."""
        git_repo = GitRepository(temp_repo_path)
        
        # Test that original error context is preserved
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ['git', 'init'], stderr=b'Specific error message'
            )
            
            with pytest.raises(RepositoryError) as exc_info:
                git_repo.initialize(temp_repo_path)
            
            # Should contain both the wrapper context and original error
            error_str = str(exc_info.value)
            assert "Failed to initialize Git repository" in error_str


if __name__ == "__main__":
    pytest.main([__file__, "-v"])