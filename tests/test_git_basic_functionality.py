"""
Basic functionality tests for Git integration.

This module provides simple tests to verify that the core Git integration
components work correctly without complex mocking or setup.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, Mock

from maya.core.git_integration import GitRepository, GitStatus, GitCommit
from maya.core.git_problem_repository import GitProblemRepository
from maya.core.schemas import (
    ProblemRecord,
    ProblemFormType,
    Subject,
    ProblemMetadata,
    OriginalProblemForm
)


class TestBasicGitFunctionality:
    """Test basic Git functionality without complex setup."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    def test_git_repository_initialization(self, temp_repo_path):
        """Test that GitRepository can be initialized."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'):
            
            repo = GitRepository(temp_repo_path)
            assert repo.path == temp_repo_path.resolve()
            assert repo.git_dir == temp_repo_path.resolve() / ".git"
    
    def test_git_status_creation(self):
        """Test GitStatus data class creation."""
        status = GitStatus(
            modified=[Path("file1.txt")],
            added=[Path("file2.txt")],
            deleted=[Path("file3.txt")],
            untracked=[Path("file4.txt")],
            current_branch="main",
            is_clean=False,
            ahead=1,
            behind=0
        )
        
        assert len(status.modified) == 1
        assert len(status.added) == 1
        assert len(status.deleted) == 1
        assert len(status.untracked) == 1
        assert status.current_branch == "main"
        assert status.is_clean is False
        assert status.ahead == 1
        assert status.behind == 0
    
    def test_git_commit_creation(self):
        """Test GitCommit data class creation."""
        from datetime import datetime
        
        timestamp = datetime.now()
        commit = GitCommit(
            hash="abc123",
            author="Test User",
            email="test@example.com",
            timestamp=timestamp,
            message="Test commit",
            files_changed=["file1.txt", "file2.txt"]
        )
        
        assert commit.hash == "abc123"
        assert commit.author == "Test User"
        assert commit.email == "test@example.com"
        assert commit.timestamp == timestamp
        assert commit.message == "Test commit"
        assert len(commit.files_changed) == 2
    
    def test_problem_repository_initialization(self, temp_repo_path):
        """Test that GitProblemRepository can be initialized."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'), \
             patch('maya.core.git_problem_repository.GitDirectoryManager'):
            
            # Create .maya/config.yaml to make it look like a Maya repository
            maya_dir = temp_repo_path / ".maya"
            maya_dir.mkdir(exist_ok=True)
            config_file = maya_dir / "config.yaml"
            config_file.write_text("repository:\n  name: test")
            
            git_repo = GitRepository(temp_repo_path)
            problem_repo = GitProblemRepository(git_repo)
            
            assert problem_repo.repo_root.resolve() == temp_repo_path.resolve()
    
    def test_problem_record_creation(self):
        """Test that ProblemRecord can be created with valid data."""
        from datetime import datetime
        
        problem = ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="Test problem about physics",
                created_by="test_user",
                created_at=datetime.now()
            ),
            metadata=ProblemMetadata(
                subject=Subject.PHYSICS,
                difficulty=2
            ),
            version=1
        )
        
        assert problem.problem_id == "phy_001"
        assert problem.metadata.subject == Subject.PHYSICS
        assert problem.metadata.difficulty == 2
        assert problem.original_form.type == ProblemFormType.SUBJECTIVE
    
    def test_directory_structure_creation(self, temp_repo_path):
        """Test that basic directory structure can be created."""
        # Create basic Maya repository structure
        canonical_dir = temp_repo_path / "canonical"
        derived_dir = temp_repo_path / "derived"
        variants_dir = temp_repo_path / "variants"
        maya_dir = temp_repo_path / ".maya"
        
        canonical_dir.mkdir(parents=True)
        derived_dir.mkdir(parents=True)
        variants_dir.mkdir(parents=True)
        maya_dir.mkdir(parents=True)
        
        assert canonical_dir.exists()
        assert derived_dir.exists()
        assert variants_dir.exists()
        assert maya_dir.exists()
    
    def test_problem_file_creation(self, temp_repo_path):
        """Test that problem files can be created in the correct structure."""
        # Create a problem directory
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        problem_dir.mkdir(parents=True)
        
        # Create problem files
        metadata_file = problem_dir / "metadata.yaml"
        problem_file = problem_dir / "problem.tex"
        solution_file = problem_dir / "solution.tex"
        
        metadata_content = """problem_id: phy_001
type: canonical
subject: physics
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
"""
        
        problem_content = """\\documentclass{article}
\\begin{document}
Test problem content
\\end{document}
"""
        
        solution_content = """\\documentclass{article}
\\begin{document}
Test solution content
\\end{document}
"""
        
        metadata_file.write_text(metadata_content)
        problem_file.write_text(problem_content)
        solution_file.write_text(solution_content)
        
        assert metadata_file.exists()
        assert problem_file.exists()
        assert solution_file.exists()
        
        # Verify content
        assert "phy_001" in metadata_file.read_text()
        assert "Test problem content" in problem_file.read_text()
        assert "Test solution content" in solution_file.read_text()


class TestGitIntegrationBasics:
    """Test basic Git integration without subprocess calls."""
    
    def test_git_error_handling(self):
        """Test that Git errors are properly defined."""
        from maya.core.git_integration import (
            GitError, GitNetworkError, GitPermissionError, GitConflictError
        )
        
        # Test error inheritance
        assert issubclass(GitNetworkError, GitError)
        assert issubclass(GitPermissionError, GitError)
        assert issubclass(GitConflictError, GitError)
        
        # Test error creation
        network_error = GitNetworkError("Network timeout")
        permission_error = GitPermissionError("Access denied")
        conflict_error = GitConflictError("Merge conflict")
        
        assert str(network_error) == "Network timeout"
        assert str(permission_error) == "Access denied"
        assert str(conflict_error) == "Merge conflict"
    
    def test_git_repository_path_handling(self):
        """Test that GitRepository handles paths correctly."""
        import tempfile
        
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            with patch('maya.core.git_integration.GitLFS'), \
                 patch('maya.core.git_integration.GitSparse'), \
                 patch('maya.core.git_integration.GitSearchIndex'), \
                 patch('maya.core.git_integration.GitPerformanceOptimizer'):
                
                repo = GitRepository(temp_path)
                
                # Test path resolution
                assert repo.path == temp_path.resolve()
                assert repo.git_dir == temp_path.resolve() / ".git"
    
    def test_git_repository_detection(self):
        """Test Git repository detection logic."""
        import tempfile
        
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            with patch('maya.core.git_integration.GitLFS'), \
                 patch('maya.core.git_integration.GitSparse'), \
                 patch('maya.core.git_integration.GitSearchIndex'), \
                 patch('maya.core.git_integration.GitPerformanceOptimizer'):
                
                repo = GitRepository(temp_path)
                
                # Should not be a Git repository initially
                assert repo.is_git_repository() is False
                
                # Create .git directory
                git_dir = temp_path / ".git"
                git_dir.mkdir()
                
                # Should now be detected as a Git repository
                assert repo.is_git_repository() is True


class TestProblemSchemaValidation:
    """Test problem schema validation without Git operations."""
    
    def test_valid_problem_id_formats(self):
        """Test that valid problem IDs are accepted."""
        from datetime import datetime
        
        valid_ids = ["phy_001", "mat_123", "bio_abc"]
        
        for problem_id in valid_ids:
            problem = ProblemRecord(
                problem_id=problem_id,
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text="Test problem",
                    created_by="test_user",
                    created_at=datetime.now()
                ),
                metadata=ProblemMetadata(
                    subject=Subject.PHYSICS,
                    difficulty=2
                ),
                version=1
            )
            
            assert problem.problem_id == problem_id
    
    def test_invalid_problem_id_formats(self):
        """Test that invalid problem IDs are rejected."""
        from datetime import datetime
        import pytest
        
        invalid_ids = ["", "invalid", "phy@001", "123_phy"]
        
        for problem_id in invalid_ids:
            with pytest.raises(Exception):  # Should raise validation error
                ProblemRecord(
                    problem_id=problem_id,
                    original_form=OriginalProblemForm(
                        type=ProblemFormType.SUBJECTIVE,
                        problem_text="Test problem",
                        created_by="test_user",
                        created_at=datetime.now()
                    ),
                    metadata=ProblemMetadata(
                        subject=Subject.PHYSICS,
                        difficulty=2
                    ),
                    version=1
                )
    
    def test_subject_validation(self):
        """Test that subject validation works correctly."""
        from datetime import datetime
        
        # Test valid subjects
        valid_subjects = [Subject.PHYSICS, Subject.MATH, Subject.BIOLOGY]
        
        for subject in valid_subjects:
            problem = ProblemRecord(
                problem_id="phy_001",
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text="Test problem",
                    created_by="test_user",
                    created_at=datetime.now()
                ),
                metadata=ProblemMetadata(
                    subject=subject,
                    difficulty=2
                ),
                version=1
            )
            
            assert problem.metadata.subject == subject
    
    def test_difficulty_validation(self):
        """Test that difficulty validation works correctly."""
        from datetime import datetime
        
        # Test valid difficulties (1-3)
        valid_difficulties = [1, 2, 3]
        
        for difficulty in valid_difficulties:
            problem = ProblemRecord(
                problem_id="phy_001",
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text="Test problem",
                    created_by="test_user",
                    created_at=datetime.now()
                ),
                metadata=ProblemMetadata(
                    subject=Subject.PHYSICS,
                    difficulty=difficulty
                ),
                version=1
            )
            
            assert problem.metadata.difficulty == difficulty