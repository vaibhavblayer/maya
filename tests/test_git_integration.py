"""
Unit tests for Git integration utilities.

Tests the GitRepository class and related data models for Maya's
Git-based local workflow.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock
import subprocess
from datetime import datetime

from maya.core.git_integration import (
    GitRepository,
    GitStatus,
    GitCommit,
    GitError,
    GitNetworkError,
    GitPermissionError,
    GitConflictError
)


class TestGitRepository:
    """Test cases for GitRepository class."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for testing."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path)
    
    @pytest.fixture
    def git_repo(self, temp_dir):
        """Create a GitRepository instance for testing."""
        return GitRepository(temp_dir)
    
    def test_init_repository_creates_git_dir(self, git_repo, temp_dir):
        """Test that init_repository creates .git directory."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            git_repo.init_repository()
            
            # Verify git init was called
            mock_git.assert_any_call(["init"])
    
    def test_is_git_repository_false_when_no_git_dir(self, git_repo):
        """Test is_git_repository returns False when no .git directory."""
        assert not git_repo.is_git_repository()
    
    def test_is_git_repository_true_when_git_dir_exists(self, git_repo, temp_dir):
        """Test is_git_repository returns True when .git directory exists."""
        (temp_dir / ".git").mkdir()
        assert git_repo.is_git_repository()
    
    def test_add_files_calls_git_add(self, git_repo):
        """Test that add_files calls git add for each pattern."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.add_files(["*.py", "README.md"])
                
                mock_git.assert_any_call(["add", "*.py"])
                mock_git.assert_any_call(["add", "README.md"])
    
    def test_add_files_raises_error_when_not_git_repo(self, git_repo):
        """Test that add_files raises error when not a Git repository."""
        with pytest.raises(GitError, match="Not a Git repository"):
            git_repo.add_files(["*.py"])
    
    def test_commit_creates_commit_with_message(self, git_repo):
        """Test that commit creates a commit with the specified message."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_git.return_value = "abc123"
                
                result = git_repo.commit("Test commit message")
                
                mock_git.assert_any_call(["commit", "-m", "Test commit message"])
                mock_git.assert_any_call(["rev-parse", "HEAD"], check_output=True)
                assert result == "abc123"
    
    def test_commit_with_author(self, git_repo):
        """Test that commit includes author when specified."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_git.return_value = "abc123"
                
                git_repo.commit("Test commit", author="John Doe <john@example.com>")
                
                mock_git.assert_any_call([
                    "commit", "-m", "Test commit", 
                    "--author", "John Doe <john@example.com>"
                ])
    
    def test_get_status_parses_git_status_output(self, git_repo):
        """Test that get_status correctly parses git status output."""
        status_output = "M  modified.py\nA  added.py\nD  deleted.py\n?? untracked.py"
        branch_output = "main"
        
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_git.side_effect = [status_output, branch_output, GitError()]
                
                status = git_repo.get_status()
                
                assert len(status.modified) == 1
                assert status.modified[0] == Path("modified.py")
                assert len(status.added) == 1
                assert status.added[0] == Path("added.py")
                assert len(status.deleted) == 1
                assert status.deleted[0] == Path("deleted.py")
                assert len(status.untracked) == 1
                assert status.untracked[0] == Path("untracked.py")
                assert status.current_branch == "main"
                assert not status.is_clean
    
    def test_get_status_clean_repository(self, git_repo):
        """Test get_status with clean repository."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_git.side_effect = ["", "main", GitError()]
                
                status = git_repo.get_status()
                
                assert len(status.modified) == 0
                assert len(status.added) == 0
                assert len(status.deleted) == 0
                assert len(status.untracked) == 0
                assert status.is_clean
    
    def test_get_history_returns_commit_list(self, git_repo):
        """Test that get_history returns list of GitCommit objects."""
        log_output = "abc123|John Doe|john@example.com|1640995200|Initial commit\nfile1.py\nfile2.py"
        
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_git.return_value = log_output
                
                commits = git_repo.get_history()
                
                assert len(commits) == 1
                commit = commits[0]
                assert commit.hash == "abc123"
                assert commit.author == "John Doe"
                assert commit.email == "john@example.com"
                assert commit.message == "Initial commit"
                assert commit.files_changed == ["file1.py", "file2.py"]
    
    def test_get_history_with_path_filter(self, git_repo):
        """Test get_history with path filter."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_git.return_value = ""
                
                git_repo.get_history(path="specific/path")
                
                mock_git.assert_called_with([
                    "log", "--max-count=50", 
                    "--pretty=format:%H|%an|%ae|%at|%s", 
                    "--name-only", "specific/path"
                ], check_output=True)
    
    def test_create_branch(self, git_repo):
        """Test branch creation."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.create_branch("feature-branch")
                
                mock_git.assert_called_with(["branch", "feature-branch"])
    
    def test_create_branch_with_checkout(self, git_repo):
        """Test branch creation with checkout."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.create_branch("feature-branch", checkout=True)
                
                mock_git.assert_any_call(["branch", "feature-branch"])
                mock_git.assert_any_call(["checkout", "feature-branch"])
    
    def test_merge_branch(self, git_repo):
        """Test branch merging."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.merge_branch("feature-branch")
                
                mock_git.assert_called_with(["merge", "feature-branch"])
    
    def test_merge_branch_with_message(self, git_repo):
        """Test branch merging with custom message."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.merge_branch("feature-branch", message="Custom merge message")
                
                mock_git.assert_called_with([
                    "merge", "feature-branch", "-m", "Custom merge message"
                ])
    
    def test_push_to_remote(self, git_repo):
        """Test pushing to remote repository."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.push()
                
                mock_git.assert_called_with(["push", "origin"])
    
    def test_push_specific_branch(self, git_repo):
        """Test pushing specific branch to remote."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.push(remote="upstream", branch="main")
                
                mock_git.assert_called_with(["push", "upstream", "main"])
    
    def test_pull_from_remote(self, git_repo):
        """Test pulling from remote repository."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.pull()
                
                mock_git.assert_called_with(["pull", "origin"])
    
    def test_add_remote(self, git_repo):
        """Test adding remote repository."""
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                git_repo.add_remote("upstream", "https://github.com/user/repo.git")
                
                mock_git.assert_called_with([
                    "remote", "add", "upstream", "https://github.com/user/repo.git"
                ])
    
    def test_get_remotes(self, git_repo):
        """Test getting list of remotes."""
        remote_output = "origin\thttps://github.com/user/repo.git (fetch)\norigin\thttps://github.com/user/repo.git (push)"
        
        with patch.object(git_repo, '_run_git_command') as mock_git:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_git.return_value = remote_output
                
                remotes = git_repo.get_remotes()
                
                assert remotes == {"origin": "https://github.com/user/repo.git"}
    
    def test_has_uncommitted_changes_true(self, git_repo):
        """Test has_uncommitted_changes returns True when changes exist."""
        with patch.object(git_repo, 'get_status') as mock_status:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_status.return_value = GitStatus(
                    modified=[Path("test.py")],
                    added=[],
                    deleted=[],
                    untracked=[],
                    current_branch="main",
                    is_clean=False
                )
                
                assert git_repo.has_uncommitted_changes()
    
    def test_has_uncommitted_changes_false(self, git_repo):
        """Test has_uncommitted_changes returns False when clean."""
        with patch.object(git_repo, 'get_status') as mock_status:
            with patch.object(git_repo, 'is_git_repository', return_value=True):
                mock_status.return_value = GitStatus(
                    modified=[],
                    added=[],
                    deleted=[],
                    untracked=[],
                    current_branch="main",
                    is_clean=True
                )
                
                assert not git_repo.has_uncommitted_changes()


class TestGitErrorHandling:
    """Test cases for Git error handling."""
    
    @pytest.fixture
    def git_repo(self):
        """Create a GitRepository instance for testing."""
        return GitRepository(Path("/tmp/test"))
    
    def test_permission_error_classification(self, git_repo):
        """Test that permission errors are properly classified."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git"], stderr="Permission denied"
            )
            
            with pytest.raises(GitPermissionError):
                git_repo._run_git_command(["status"])
    
    def test_network_error_classification(self, git_repo):
        """Test that network errors are properly classified."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git"], stderr="network timeout"
            )
            
            with pytest.raises(GitNetworkError):
                git_repo._run_git_command(["push"])
    
    def test_conflict_error_classification(self, git_repo):
        """Test that merge conflicts are properly classified."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git"], stderr="merge conflict in file.py"
            )
            
            with pytest.raises(GitConflictError):
                git_repo._run_git_command(["merge", "branch"])
    
    def test_generic_git_error(self, git_repo):
        """Test that other errors are classified as generic GitError."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git"], stderr="unknown error"
            )
            
            with pytest.raises(GitError, match="Git command failed"):
                git_repo._run_git_command(["status"])
    
    def test_git_not_found_error(self, git_repo):
        """Test error when Git is not installed."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = FileNotFoundError()
            
            with pytest.raises(GitError, match="Git is not installed"):
                git_repo._run_git_command(["status"])


class TestGitDataModels:
    """Test cases for Git data models."""
    
    def test_git_status_creation(self):
        """Test GitStatus data model creation."""
        status = GitStatus(
            modified=[Path("file1.py")],
            added=[Path("file2.py")],
            deleted=[Path("file3.py")],
            untracked=[Path("file4.py")],
            current_branch="main",
            is_clean=False,
            ahead=2,
            behind=1
        )
        
        assert len(status.modified) == 1
        assert status.modified[0] == Path("file1.py")
        assert status.current_branch == "main"
        assert not status.is_clean
        assert status.ahead == 2
        assert status.behind == 1
    
    def test_git_commit_creation(self):
        """Test GitCommit data model creation."""
        timestamp = datetime.now()
        commit = GitCommit(
            hash="abc123",
            author="John Doe",
            email="john@example.com",
            timestamp=timestamp,
            message="Test commit",
            files_changed=["file1.py", "file2.py"]
        )
        
        assert commit.hash == "abc123"
        assert commit.author == "John Doe"
        assert commit.email == "john@example.com"
        assert commit.timestamp == timestamp
        assert commit.message == "Test commit"
        assert len(commit.files_changed) == 2