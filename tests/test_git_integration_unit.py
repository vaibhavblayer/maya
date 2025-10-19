"""
Unit tests for Git integration components.

This module provides comprehensive unit tests for all Git integration classes
including GitRepository, GitStatus, GitCommit, and related utilities.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
import subprocess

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
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_git_repo(self, temp_repo_path):
        """Create a GitRepository instance with mocked dependencies."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'):
            repo = GitRepository(temp_repo_path)
            return repo
    
    def test_init_repository_path_resolution(self, temp_repo_path):
        """Test that repository path is properly resolved."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'):
            repo = GitRepository(temp_repo_path)
            assert repo.path == temp_repo_path.resolve()
            assert repo.git_dir == temp_repo_path.resolve() / ".git"
    
    def test_is_git_repository_true(self, mock_git_repo, temp_repo_path):
        """Test is_git_repository returns True when .git directory exists."""
        git_dir = temp_repo_path / ".git"
        git_dir.mkdir()
        
        assert mock_git_repo.is_git_repository() is True
    
    def test_is_git_repository_false(self, mock_git_repo):
        """Test is_git_repository returns False when .git directory doesn't exist."""
        assert mock_git_repo.is_git_repository() is False
    
    @patch('subprocess.run')
    def test_run_git_command_success(self, mock_run, mock_git_repo):
        """Test successful Git command execution."""
        mock_run.return_value = Mock(stdout="success", returncode=0)
        
        result = mock_git_repo._run_git_command(["status"], check_output=True)
        
        assert result == "success"
        mock_run.assert_called_once()
        args, kwargs = mock_run.call_args
        assert args[0] == ["git", "status"]
        assert kwargs["cwd"] == mock_git_repo.path
        assert kwargs["check"] is True
    
    @patch('subprocess.run')
    def test_run_git_command_permission_error(self, mock_run, mock_git_repo):
        """Test Git command with permission error."""
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["git", "status"], stderr="Permission denied"
        )
        
        with pytest.raises(GitPermissionError) as exc_info:
            mock_git_repo._run_git_command(["status"])
        
        assert "Git permission error" in str(exc_info.value)
    
    @patch('subprocess.run')
    def test_run_git_command_network_error(self, mock_run, mock_git_repo):
        """Test Git command with network error."""
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["git", "push"], stderr="network timeout"
        )
        
        with pytest.raises(GitNetworkError) as exc_info:
            mock_git_repo._run_git_command(["push"])
        
        assert "Git network error" in str(exc_info.value)
    
    @patch('subprocess.run')
    def test_run_git_command_conflict_error(self, mock_run, mock_git_repo):
        """Test Git command with merge conflict."""
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["git", "merge"], stderr="merge conflict in file.txt"
        )
        
        with pytest.raises(GitConflictError) as exc_info:
            mock_git_repo._run_git_command(["merge", "branch"])
        
        assert "Git merge conflict" in str(exc_info.value)
    
    @patch('subprocess.run')
    def test_run_git_command_file_not_found(self, mock_run, mock_git_repo):
        """Test Git command when git is not installed."""
        mock_run.side_effect = FileNotFoundError()
        
        with pytest.raises(GitError) as exc_info:
            mock_git_repo._run_git_command(["status"])
        
        assert "Git is not installed" in str(exc_info.value)
    
    @patch('subprocess.run')
    def test_init_repository_success(self, mock_run, mock_git_repo, temp_repo_path):
        """Test successful repository initialization."""
        mock_run.return_value = Mock(returncode=0)
        
        # Mock LFS and performance optimizer methods
        mock_git_repo.lfs.auto_setup_for_maya = Mock()
        mock_git_repo.performance._apply_git_config_optimizations = Mock()
        
        mock_git_repo.init_repository()
        
        # Verify directory was created
        assert temp_repo_path.exists()
        
        # Verify git init was called
        init_call = None
        for call in mock_run.call_args_list:
            if call[0][0] == ["git", "init"]:
                init_call = call
                break
        assert init_call is not None
    
    @patch('subprocess.run')
    def test_init_repository_with_lfs_disabled(self, mock_run, mock_git_repo):
        """Test repository initialization with LFS disabled."""
        mock_run.return_value = Mock(returncode=0)
        mock_git_repo.lfs.auto_setup_for_maya = Mock()
        mock_git_repo.performance._apply_git_config_optimizations = Mock()
        
        mock_git_repo.init_repository(enable_lfs=False)
        
        # Verify LFS setup was not called
        mock_git_repo.lfs.auto_setup_for_maya.assert_not_called()
    
    @patch('subprocess.run')
    def test_add_files_success(self, mock_run, mock_git_repo):
        """Test successful file addition."""
        mock_run.return_value = Mock(returncode=0)
        mock_git_repo.git_dir.mkdir()  # Make it a git repo
        mock_git_repo.lfs.is_lfs_available = Mock(return_value=False)
        
        # Mock GitPerformanceError for batch operation failure
        from maya.core.git_performance import GitPerformanceError
        mock_git_repo.performance.batch_add_files = Mock(side_effect=GitPerformanceError("Batch failed"))
        
        mock_git_repo.add_files(["file1.txt", "file2.txt"])
        
        # Verify git add was called for each file (falls back to individual adds)
        add_calls = [call for call in mock_run.call_args_list 
                    if len(call[0]) > 0 and len(call[0][0]) >= 2 and call[0][0][:2] == ["git", "add"]]
        assert len(add_calls) == 2
    
    def test_add_files_not_git_repo(self, mock_git_repo):
        """Test add_files raises error when not in git repository."""
        with pytest.raises(GitError) as exc_info:
            mock_git_repo.add_files(["file.txt"])
        
        assert "Not a Git repository" in str(exc_info.value)
    
    @patch('subprocess.run')
    def test_commit_success(self, mock_run, mock_git_repo):
        """Test successful commit creation."""
        mock_git_repo.git_dir.mkdir()  # Make it a git repo
        mock_run.side_effect = [
            Mock(returncode=0),  # commit command
            Mock(stdout="abc123", returncode=0)  # rev-parse command
        ]
        
        commit_hash = mock_git_repo.commit("Test commit message")
        
        assert commit_hash == "abc123"
        
        # Verify commit command was called
        commit_call = None
        for call in mock_run.call_args_list:
            if "commit" in call[0][0]:
                commit_call = call
                break
        assert commit_call is not None
        assert "-m" in commit_call[0][0]
        assert "Test commit message" in commit_call[0][0]
    
    @patch('subprocess.run')
    def test_commit_with_author(self, mock_run, mock_git_repo):
        """Test commit with custom author."""
        mock_git_repo.git_dir.mkdir()
        mock_run.side_effect = [
            Mock(returncode=0),
            Mock(stdout="abc123", returncode=0)
        ]
        
        mock_git_repo.commit("Test commit", author="John Doe <john@example.com>")
        
        # Verify author was included
        commit_call = mock_run.call_args_list[0]
        assert "--author" in commit_call[0][0]
        assert "John Doe <john@example.com>" in commit_call[0][0]
    
    @patch('subprocess.run')
    def test_get_status_clean_repo(self, mock_run, mock_git_repo):
        """Test get_status with clean repository."""
        mock_git_repo.git_dir.mkdir()
        mock_run.side_effect = [
            Mock(stdout="", returncode=0),  # status --porcelain
            Mock(stdout="main", returncode=0),  # branch --show-current
            Mock(stdout="0\t0", returncode=0)  # rev-list for ahead/behind
        ]
        
        status = mock_git_repo.get_status()
        
        assert isinstance(status, GitStatus)
        assert status.is_clean is True
        assert status.current_branch == "main"
        assert len(status.modified) == 0
        assert len(status.added) == 0
        assert len(status.deleted) == 0
        assert len(status.untracked) == 0
        assert status.ahead == 0
        assert status.behind == 0
    
    @patch('subprocess.run')
    def test_get_status_with_changes(self, mock_run, mock_git_repo):
        """Test get_status with various file changes."""
        mock_git_repo.git_dir.mkdir()
        status_output = " M modified.txt\nA  added.txt\n D deleted.txt\n?? untracked.txt"
        mock_run.side_effect = [
            Mock(stdout=status_output, returncode=0),
            Mock(stdout="main", returncode=0),
            Mock(stdout="2\t1", returncode=0)  # 2 ahead, 1 behind
        ]
        
        status = mock_git_repo.get_status()
        
        assert status.is_clean is False
        assert len(status.modified) == 1
        assert len(status.added) == 1
        assert len(status.deleted) == 1
        assert len(status.untracked) == 1
        assert status.ahead == 2
        assert status.behind == 1
    
    @patch('subprocess.run')
    def test_get_history_success(self, mock_run, mock_git_repo):
        """Test successful history retrieval."""
        mock_git_repo.git_dir.mkdir()
        log_output = "abc123|John Doe|john@example.com|1640995200|Initial commit\nfile1.txt\nfile2.txt"
        mock_run.return_value = Mock(stdout=log_output, returncode=0)
        
        history = mock_git_repo.get_history(limit=10)
        
        assert len(history) == 1
        commit = history[0]
        assert isinstance(commit, GitCommit)
        assert commit.hash == "abc123"
        assert commit.author == "John Doe"
        assert commit.email == "john@example.com"
        assert commit.message == "Initial commit"
        assert len(commit.files_changed) == 2
    
    @patch('subprocess.run')
    def test_get_history_no_commits(self, mock_run, mock_git_repo):
        """Test history retrieval with no commits."""
        mock_git_repo.git_dir.mkdir()
        mock_run.side_effect = subprocess.CalledProcessError(1, ["git", "log"])
        
        history = mock_git_repo.get_history()
        
        assert history == []
    
    @patch('subprocess.run')
    def test_create_branch_success(self, mock_run, mock_git_repo):
        """Test successful branch creation."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.create_branch("feature-branch")
        
        # Verify branch command was called
        branch_call = mock_run.call_args_list[0]
        assert branch_call[0][0] == ["git", "branch", "feature-branch"]
    
    @patch('subprocess.run')
    def test_create_branch_with_checkout(self, mock_run, mock_git_repo):
        """Test branch creation with checkout."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.create_branch("feature-branch", checkout=True)
        
        # Verify both branch and checkout commands were called
        assert len(mock_run.call_args_list) == 2
        assert mock_run.call_args_list[0][0][0] == ["git", "branch", "feature-branch"]
        assert mock_run.call_args_list[1][0][0] == ["git", "checkout", "feature-branch"]
    
    @patch('subprocess.run')
    def test_checkout_branch_success(self, mock_run, mock_git_repo):
        """Test successful branch checkout."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.checkout_branch("main")
        
        checkout_call = mock_run.call_args_list[0]
        assert checkout_call[0][0] == ["git", "checkout", "main"]
    
    @patch('subprocess.run')
    def test_merge_branch_success(self, mock_run, mock_git_repo):
        """Test successful branch merge."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.merge_branch("feature-branch")
        
        merge_call = mock_run.call_args_list[0]
        assert merge_call[0][0] == ["git", "merge", "feature-branch"]
    
    @patch('subprocess.run')
    def test_merge_branch_with_message(self, mock_run, mock_git_repo):
        """Test branch merge with custom message."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.merge_branch("feature-branch", message="Custom merge message")
        
        merge_call = mock_run.call_args_list[0]
        assert "-m" in merge_call[0][0]
        assert "Custom merge message" in merge_call[0][0]
    
    @patch('subprocess.run')
    def test_push_success(self, mock_run, mock_git_repo):
        """Test successful push to remote."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.push()
        
        push_call = mock_run.call_args_list[0]
        assert push_call[0][0] == ["git", "push", "origin"]
    
    @patch('subprocess.run')
    def test_push_with_branch(self, mock_run, mock_git_repo):
        """Test push with specific branch."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.push(branch="feature-branch")
        
        push_call = mock_run.call_args_list[0]
        assert push_call[0][0] == ["git", "push", "origin", "feature-branch"]
    
    @patch('subprocess.run')
    def test_pull_success(self, mock_run, mock_git_repo):
        """Test successful pull from remote."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.pull()
        
        pull_call = mock_run.call_args_list[0]
        assert pull_call[0][0] == ["git", "pull", "origin"]
    
    @patch('subprocess.run')
    def test_add_remote_success(self, mock_run, mock_git_repo):
        """Test successful remote addition."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.add_remote("upstream", "https://github.com/user/repo.git")
        
        remote_call = mock_run.call_args_list[0]
        assert remote_call[0][0] == ["git", "remote", "add", "upstream", "https://github.com/user/repo.git"]
    
    @patch('subprocess.run')
    def test_get_remotes_success(self, mock_run, mock_git_repo):
        """Test successful remote listing."""
        mock_git_repo.git_dir.mkdir()
        remote_output = "origin\thttps://github.com/user/repo.git (fetch)\norigin\thttps://github.com/user/repo.git (push)"
        mock_run.return_value = Mock(stdout=remote_output, returncode=0)
        
        remotes = mock_git_repo.get_remotes()
        
        assert remotes == {"origin": "https://github.com/user/repo.git"}
    
    @patch('subprocess.run')
    def test_get_remotes_no_remotes(self, mock_run, mock_git_repo):
        """Test remote listing with no remotes."""
        mock_git_repo.git_dir.mkdir()
        mock_run.side_effect = subprocess.CalledProcessError(1, ["git", "remote"])
        
        remotes = mock_git_repo.get_remotes()
        
        assert remotes == {}
    
    @patch('subprocess.run')
    def test_has_uncommitted_changes_true(self, mock_run, mock_git_repo):
        """Test has_uncommitted_changes returns True when there are changes."""
        mock_git_repo.git_dir.mkdir()
        mock_run.side_effect = [
            Mock(stdout=" M file.txt", returncode=0),  # status --porcelain
            Mock(stdout="main", returncode=0),  # branch --show-current
            Mock(stdout="0\t0", returncode=0)  # rev-list
        ]
        
        has_changes = mock_git_repo.has_uncommitted_changes()
        
        assert has_changes is True
    
    @patch('subprocess.run')
    def test_has_uncommitted_changes_false(self, mock_run, mock_git_repo):
        """Test has_uncommitted_changes returns False when clean."""
        mock_git_repo.git_dir.mkdir()
        mock_run.side_effect = [
            Mock(stdout="", returncode=0),  # status --porcelain
            Mock(stdout="main", returncode=0),  # branch --show-current
            Mock(stdout="0\t0", returncode=0)  # rev-list
        ]
        
        has_changes = mock_git_repo.has_uncommitted_changes()
        
        assert has_changes is False
    
    def test_has_uncommitted_changes_not_git_repo(self, mock_git_repo):
        """Test has_uncommitted_changes returns False when not a git repo."""
        has_changes = mock_git_repo.has_uncommitted_changes()
        
        assert has_changes is False
    
    @patch('subprocess.run')
    def test_get_current_branch_success(self, mock_run, mock_git_repo):
        """Test successful current branch retrieval."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(stdout="feature-branch", returncode=0)
        
        branch = mock_git_repo.get_current_branch()
        
        assert branch == "feature-branch"
    
    @patch('subprocess.run')
    def test_get_current_branch_new_repo(self, mock_run, mock_git_repo):
        """Test current branch retrieval in new repository."""
        mock_git_repo.git_dir.mkdir()
        mock_run.side_effect = subprocess.CalledProcessError(1, ["git", "branch"])
        
        branch = mock_git_repo.get_current_branch()
        
        assert branch == "main"  # Default for new repositories
    
    @patch('subprocess.run')
    def test_get_branches_success(self, mock_run, mock_git_repo):
        """Test successful branch listing."""
        mock_git_repo.git_dir.mkdir()
        branch_output = "* main\n  feature-branch\n  develop"
        mock_run.return_value = Mock(stdout=branch_output, returncode=0)
        
        branches = mock_git_repo.get_branches()
        
        assert branches == ["main", "feature-branch", "develop"]
    
    @patch('subprocess.run')
    def test_get_branches_no_branches(self, mock_run, mock_git_repo):
        """Test branch listing with no branches."""
        mock_git_repo.git_dir.mkdir()
        mock_run.side_effect = subprocess.CalledProcessError(1, ["git", "branch"])
        
        branches = mock_git_repo.get_branches()
        
        assert branches == []
    
    @patch('subprocess.run')
    def test_delete_branch_success(self, mock_run, mock_git_repo):
        """Test successful branch deletion."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.delete_branch("feature-branch")
        
        delete_call = mock_run.call_args_list[0]
        assert delete_call[0][0] == ["git", "branch", "-d", "feature-branch"]
    
    @patch('subprocess.run')
    def test_delete_branch_force(self, mock_run, mock_git_repo):
        """Test force branch deletion."""
        mock_git_repo.git_dir.mkdir()
        mock_run.return_value = Mock(returncode=0)
        
        mock_git_repo.delete_branch("feature-branch", force=True)
        
        delete_call = mock_run.call_args_list[0]
        assert delete_call[0][0] == ["git", "branch", "-D", "feature-branch"]


class TestGitStatus:
    """Test cases for GitStatus dataclass."""
    
    def test_git_status_creation(self):
        """Test GitStatus object creation."""
        status = GitStatus(
            modified=[Path("file1.txt")],
            added=[Path("file2.txt")],
            deleted=[Path("file3.txt")],
            untracked=[Path("file4.txt")],
            current_branch="main",
            is_clean=False,
            ahead=2,
            behind=1
        )
        
        assert len(status.modified) == 1
        assert len(status.added) == 1
        assert len(status.deleted) == 1
        assert len(status.untracked) == 1
        assert status.current_branch == "main"
        assert status.is_clean is False
        assert status.ahead == 2
        assert status.behind == 1
    
    def test_git_status_defaults(self):
        """Test GitStatus with default values."""
        status = GitStatus(
            modified=[],
            added=[],
            deleted=[],
            untracked=[],
            current_branch="main",
            is_clean=True
        )
        
        assert status.ahead == 0  # Default value
        assert status.behind == 0  # Default value


class TestGitCommit:
    """Test cases for GitCommit dataclass."""
    
    def test_git_commit_creation(self):
        """Test GitCommit object creation."""
        timestamp = datetime.now()
        commit = GitCommit(
            hash="abc123",
            author="John Doe",
            email="john@example.com",
            timestamp=timestamp,
            message="Initial commit",
            files_changed=["file1.txt", "file2.txt"]
        )
        
        assert commit.hash == "abc123"
        assert commit.author == "John Doe"
        assert commit.email == "john@example.com"
        assert commit.timestamp == timestamp
        assert commit.message == "Initial commit"
        assert len(commit.files_changed) == 2


class TestGitErrors:
    """Test cases for Git exception classes."""
    
    def test_git_error_inheritance(self):
        """Test that all Git errors inherit from GitError."""
        assert issubclass(GitNetworkError, GitError)
        assert issubclass(GitPermissionError, GitError)
        assert issubclass(GitConflictError, GitError)
    
    def test_git_error_messages(self):
        """Test Git error message handling."""
        network_error = GitNetworkError("Network timeout")
        permission_error = GitPermissionError("Access denied")
        conflict_error = GitConflictError("Merge conflict")
        
        assert str(network_error) == "Network timeout"
        assert str(permission_error) == "Access denied"
        assert str(conflict_error) == "Merge conflict"