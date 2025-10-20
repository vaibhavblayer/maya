"""
Consolidated test file: test_git_integration_consolidated.py

This file consolidates the following test files:
- test_git_integration.py
- test_git_basic_functionality.py
- test_git_directory_unit.py
- test_git_problem_repository_unit.py
"""

from __future__ import annotations


# === Content from test_git_integration.py ===
Unit tests for Git integration utilities.
Tests the GitRepository class and related data models for Maya's
Git-based local workflow.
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

# === Content from test_git_basic_functionality.py ===
Basic functionality tests for Git integration.
This module provides simple tests to verify that the core Git integration
components work correctly without complex mocking or setup.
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
        problem_content = """\\documentclass{article}
\\begin{document}
Test problem content
\\end{document}
        solution_content = """\\documentclass{article}
\\begin{document}
Test solution content
\\end{document}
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

# === Content from test_git_directory_unit.py ===
Unit tests for Git directory management components.
This module provides comprehensive unit tests for GitDirectoryManager,
GitDirectoryValidator, and GitDirectoryUtils classes.
    GitDirectoryManager,
    GitDirectoryValidator,
    GitDirectoryUtils
)
class TestGitDirectoryManager:
    """Test cases for GitDirectoryManager class."""
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    @pytest.fixture
    def mock_git_repo(self, temp_repo_path):
        """Create a mock GitRepository instance."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'):
            git_repo = GitRepository(temp_repo_path)
            return git_repo
    @pytest.fixture
    def directory_manager(self, mock_git_repo):
        """Create a GitDirectoryManager instance."""
        return GitDirectoryManager(mock_git_repo)
    def test_init_sets_paths_correctly(self, directory_manager, temp_repo_path):
        """Test that GitDirectoryManager initializes paths correctly."""
        assert directory_manager.repo_root == temp_repo_path
        assert directory_manager.git_repo.path == temp_repo_path
    def test_create_repository_structure_success(self, directory_manager, temp_repo_path):
        """Test successful repository structure creation."""
        directory_manager.create_repository_structure()
        # Verify main directories were created
        assert (temp_repo_path / "canonical").exists()
        assert (temp_repo_path / "derived").exists()
        assert (temp_repo_path / "variants").exists()
        assert (temp_repo_path / ".maya").exists()
        # Verify Maya subdirectories were created
        assert (temp_repo_path / ".maya" / "templates").exists()
        assert (temp_repo_path / ".maya" / "hooks").exists()
        # Verify files were created
        assert (temp_repo_path / ".maya" / "config.yaml").exists()
        assert (temp_repo_path / "README.md").exists()
        assert (temp_repo_path / ".gitignore").exists()
    def test_create_repository_structure_idempotent(self, directory_manager, temp_repo_path):
        """Test that creating repository structure multiple times is safe."""
        # Create structure twice
        directory_manager.create_repository_structure()
        directory_manager.create_repository_structure()
        # Should still work and directories should exist
        assert (temp_repo_path / "canonical").exists()
        assert (temp_repo_path / "derived").exists()
        assert (temp_repo_path / "variants").exists()
    def test_create_canonical_problem_directory_success(self, directory_manager, temp_repo_path):
        """Test successful canonical problem directory creation."""
        problem_dir = directory_manager.create_canonical_problem_directory("phy_001")
        expected_path = temp_repo_path / "canonical" / "phy_001"
        assert problem_dir == expected_path
        assert problem_dir.exists()
        assert problem_dir.is_dir()
    def test_create_canonical_problem_directory_already_exists(self, directory_manager, temp_repo_path):
        """Test canonical problem directory creation when directory already exists."""
        # Create directory first
        existing_dir = temp_repo_path / "canonical" / "phy_001"
        existing_dir.mkdir(parents=True)
        # Should not raise error and return existing directory
        problem_dir = directory_manager.create_canonical_problem_directory("phy_001")
        assert problem_dir == existing_dir
        assert problem_dir.exists()
    def test_create_canonical_problem_directory_invalid_id(self, directory_manager):
        """Test canonical problem directory creation with invalid problem ID."""
        with pytest.raises(ValueError) as exc_info:
            directory_manager.create_canonical_problem_directory("")
        assert "Problem ID cannot be empty" in str(exc_info.value)
        with pytest.raises(ValueError) as exc_info:
            directory_manager.create_canonical_problem_directory("invalid-id")
        assert "must include subject prefix" in str(exc_info.value)
        with pytest.raises(ValueError) as exc_info:
            directory_manager.create_canonical_problem_directory("phy@001")
        assert "invalid characters" in str(exc_info.value)
    def test_create_derived_problem_directory_success(self, directory_manager, temp_repo_path):
        """Test successful derived problem directory creation."""
        # Create parent problem first
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        derived_dir = directory_manager.create_derived_problem_directory("phy_001", "mcq_single")
        expected_path = temp_repo_path / "derived" / "phy_001_mcq_single"
        assert derived_dir == expected_path
        assert derived_dir.exists()
        assert derived_dir.is_dir()
    def test_create_derived_problem_directory_parent_not_exists(self, directory_manager):
        """Test derived problem directory creation when parent doesn't exist."""
        with pytest.raises(ValueError) as exc_info:
            directory_manager.create_derived_problem_directory("nonexistent", "mcq_single")
        assert "Parent problem does not exist: nonexistent" in str(exc_info.value)
    def test_create_variant_problem_directory_success(self, directory_manager, temp_repo_path):
        """Test successful variant problem directory creation."""
        # Create parent problem first
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        variant_dir = directory_manager.create_variant_problem_directory("phy_001", 1)
        expected_path = temp_repo_path / "variants" / "phy_001_var_001"
        assert variant_dir == expected_path
        assert variant_dir.exists()
        assert variant_dir.is_dir()
    def test_create_variant_problem_directory_with_derived_parent(self, directory_manager, temp_repo_path):
        """Test variant problem directory creation with derived problem as parent."""
        # Create canonical parent first
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        # Create derived parent
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        # Should work with derived parent
        variant_dir = directory_manager.create_variant_problem_directory("phy_001_mcq_single", 1)
        expected_path = temp_repo_path / "variants" / "phy_001_mcq_single_var_001"
        assert variant_dir == expected_path
        assert variant_dir.exists()
    def test_get_next_variant_number_no_existing_variants(self, directory_manager, temp_repo_path):
        """Test getting next variant number when no variants exist."""
        next_number = directory_manager.get_next_variant_number("phy_001")
        assert next_number == 1
    def test_get_next_variant_number_with_existing_variants(self, directory_manager, temp_repo_path):
        """Test getting next variant number with existing variants."""
        # Create variants directory
        variants_dir = temp_repo_path / "variants"
        variants_dir.mkdir(parents=True)
        # Create existing variants
        (variants_dir / "phy_001_var_001").mkdir()
        (variants_dir / "phy_001_var_003").mkdir()  # Gap in numbering
        next_number = directory_manager.get_next_variant_number("phy_001")
        assert next_number == 4  # Should be max + 1
    def test_get_next_variant_number_no_variants_directory(self, directory_manager):
        """Test getting next variant number when variants directory doesn't exist."""
        next_number = directory_manager.get_next_variant_number("phy_001")
        assert next_number == 1
    def test_validate_problem_id_valid_ids(self, directory_manager):
        """Test problem ID validation with valid IDs."""
        valid_ids = ["phy_001", "chem_123", "math_abc", "bio_test_001"]
        for problem_id in valid_ids:
            # Should not raise exception
            directory_manager._validate_problem_id(problem_id)
    def test_validate_problem_id_invalid_ids(self, directory_manager):
        """Test problem ID validation with invalid IDs."""
        invalid_ids = [
            ("", "cannot be empty"),
            ("invalid", "must include subject prefix"),
            ("phy@001", "invalid characters"),
            ("phy-001", "invalid characters"),
            ("phy 001", "invalid characters")
        ]
        for problem_id, expected_error in invalid_ids:
            with pytest.raises(ValueError) as exc_info:
                directory_manager._validate_problem_id(problem_id)
            assert expected_error in str(exc_info.value)
    def test_validate_parent_exists_canonical_parent(self, directory_manager, temp_repo_path):
        """Test parent validation with canonical parent."""
        # Create canonical parent
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        # Should not raise exception
        directory_manager._validate_parent_exists("phy_001")
    def test_validate_parent_exists_derived_parent(self, directory_manager, temp_repo_path):
        """Test parent validation with derived parent."""
        # Create derived parent
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        # Should not raise exception when check_derived=True
        directory_manager._validate_parent_exists("phy_001_mcq_single", check_derived=True)
    def test_validate_parent_exists_nonexistent_parent(self, directory_manager):
        """Test parent validation with nonexistent parent."""
        with pytest.raises(ValueError) as exc_info:
            directory_manager._validate_parent_exists("nonexistent")
        assert "Parent problem does not exist: nonexistent" in str(exc_info.value)
    def test_create_initial_config_creates_file(self, directory_manager, temp_repo_path):
        """Test that initial config file is created."""
        maya_dir = temp_repo_path / ".maya"
        maya_dir.mkdir(parents=True)
        directory_manager._create_initial_config()
        config_file = maya_dir / "config.yaml"
        assert config_file.exists()
        # Verify content
        content = config_file.read_text()
        assert "repository:" in content
        assert "generation:" in content
        assert "templates:" in content
    def test_create_initial_config_skips_existing_file(self, directory_manager, temp_repo_path):
        """Test that initial config creation skips existing file."""
        maya_dir = temp_repo_path / ".maya"
        maya_dir.mkdir(parents=True)
        config_file = maya_dir / "config.yaml"
        # Create existing config
        existing_content = "existing: config"
        config_file.write_text(existing_content)
        directory_manager._create_initial_config()
        # Should not overwrite existing file
        assert config_file.read_text() == existing_content
    def test_create_initial_readme_creates_file(self, directory_manager, temp_repo_path):
        """Test that initial README file is created."""
        directory_manager._create_initial_readme()
        readme_file = temp_repo_path / "README.md"
        assert readme_file.exists()
        # Verify content
        content = readme_file.read_text()
        assert "Maya Problem Repository" in content
        assert "canonical/" in content
        assert "derived/" in content
    def test_create_initial_gitignore_creates_file(self, directory_manager, temp_repo_path):
        """Test that initial .gitignore file is created."""
        directory_manager._create_initial_gitignore()
        gitignore_file = temp_repo_path / ".gitignore"
        assert gitignore_file.exists()
        # Verify content
        content = gitignore_file.read_text()
        assert "*.pyc" in content
        assert "*.aux" in content
        assert ".maya/cache/" in content
class TestGitDirectoryValidator:
    """Test cases for GitDirectoryValidator class."""
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    @pytest.fixture
    def validator(self, temp_repo_path):
        """Create a GitDirectoryValidator instance."""
        return GitDirectoryValidator(temp_repo_path)
    def test_validate_repository_structure_valid_repo(self, validator, temp_repo_path):
        """Test repository structure validation with valid repository."""
        # Create Git repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / "derived").mkdir()
        (temp_repo_path / "variants").mkdir()
        maya_dir = temp_repo_path / ".maya"
        maya_dir.mkdir()
        (maya_dir / "templates").mkdir()
        (maya_dir / "hooks").mkdir()
        (maya_dir / "config.yaml").write_text("test config")
        is_valid, errors = validator.validate_repository_structure()
        assert is_valid is True
        assert len(errors) == 0
    def test_validate_repository_structure_not_git_repo(self, validator):
        """Test repository structure validation when not a Git repository."""
        is_valid, errors = validator.validate_repository_structure()
        assert is_valid is False
        assert any("Not a Git repository" in error for error in errors)
    def test_validate_repository_structure_missing_directories(self, validator, temp_repo_path):
        """Test repository structure validation with missing directories."""
        # Create only .git directory
        (temp_repo_path / ".git").mkdir()
        is_valid, errors = validator.validate_repository_structure()
        assert is_valid is False
        assert any("Missing required directory: canonical" in error for error in errors)
        assert any("Missing required directory: derived" in error for error in errors)
        assert any("Missing required directory: variants" in error for error in errors)
        assert any("Missing required directory: .maya" in error for error in errors)
    def test_validate_repository_structure_missing_config(self, validator, temp_repo_path):
        """Test repository structure validation with missing config file."""
        # Create all directories but no config file
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / "derived").mkdir()
        (temp_repo_path / "variants").mkdir()
        maya_dir = temp_repo_path / ".maya"
        maya_dir.mkdir()
        (maya_dir / "templates").mkdir()
        (maya_dir / "hooks").mkdir()
        is_valid, errors = validator.validate_repository_structure()
        assert is_valid is False
        assert any("Missing Maya configuration file" in error for error in errors)
    def test_validate_problem_directories_valid_problems(self, validator, temp_repo_path):
        """Test problem directory validation with valid problems."""
        # Create canonical problem
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        (canonical_dir / "metadata.yaml").write_text("problem_id: phy_001")
        (canonical_dir / "problem.tex").write_text("problem content")
        with patch('maya.core.git_schemas.GitProblemValidator.validate_problem_directory') as mock_validate:
            mock_validate.return_value = (True, [])
            validation_results = validator.validate_problem_directories()
            assert len(validation_results) == 0  # No errors
    def test_validate_problem_directories_invalid_problems(self, validator, temp_repo_path):
        """Test problem directory validation with invalid problems."""
        # Create canonical problem
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        with patch('maya.core.git_schemas.GitProblemValidator.validate_problem_directory') as mock_validate:
            mock_validate.return_value = (False, ["Missing metadata.yaml"])
            validation_results = validator.validate_problem_directories()
            assert len(validation_results) == 1
            assert str(canonical_dir) in validation_results
            assert "Missing metadata.yaml" in validation_results[str(canonical_dir)]
    def test_find_orphaned_problems_no_orphans(self, validator, temp_repo_path):
        """Test finding orphaned problems when none exist."""
        # Create canonical problem
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        # Create derived problem with valid parent
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        orphaned = validator.find_orphaned_problems()
        assert len(orphaned) == 0
    def test_find_orphaned_problems_orphaned_derived(self, validator, temp_repo_path):
        """Test finding orphaned derived problems."""
        # Create derived problem without parent
        derived_dir = temp_repo_path / "derived" / "nonexistent_001_mcq_single"
        derived_dir.mkdir(parents=True)
        orphaned = validator.find_orphaned_problems()
        assert len(orphaned) == 1
        assert str(derived_dir) in orphaned
    def test_find_orphaned_problems_orphaned_variant(self, validator, temp_repo_path):
        """Test finding orphaned variant problems."""
        # Create variant problem without parent
        variant_dir = temp_repo_path / "variants" / "nonexistent_001_var_001"
        variant_dir.mkdir(parents=True)
        orphaned = validator.find_orphaned_problems()
        assert len(orphaned) == 1
        assert str(variant_dir) in orphaned
    def test_cleanup_empty_directories_removes_empty_dirs(self, validator, temp_repo_path):
        """Test cleanup of empty directories."""
        # Create empty directories
        empty_canonical = temp_repo_path / "canonical" / "empty_dir"
        empty_canonical.mkdir(parents=True)
        empty_derived = temp_repo_path / "derived" / "empty_dir"
        empty_derived.mkdir(parents=True)
        removed = validator.cleanup_empty_directories()
        assert len(removed) == 2
        assert not empty_canonical.exists()
        assert not empty_derived.exists()
    def test_cleanup_empty_directories_preserves_non_empty(self, validator, temp_repo_path):
        """Test cleanup preserves non-empty directories."""
        # Create non-empty directory
        non_empty_dir = temp_repo_path / "canonical" / "phy_001"
        non_empty_dir.mkdir(parents=True)
        (non_empty_dir / "metadata.yaml").write_text("content")
        removed = validator.cleanup_empty_directories()
        assert str(non_empty_dir) not in removed
        assert non_empty_dir.exists()
class TestGitDirectoryUtils:
    """Test cases for GitDirectoryUtils class."""
    def test_get_problem_type_from_path_canonical(self):
        """Test problem type detection for canonical problems."""
        path = Path("/repo/canonical/phy_001")
        problem_type = GitDirectoryUtils.get_problem_type_from_path(path)
        assert problem_type == "canonical"
    def test_get_problem_type_from_path_derived(self):
        """Test problem type detection for derived problems."""
        path = Path("/repo/derived/phy_001_mcq_single")
        problem_type = GitDirectoryUtils.get_problem_type_from_path(path)
        assert problem_type == "derived"
    def test_get_problem_type_from_path_variant(self):
        """Test problem type detection for variant problems."""
        path = Path("/repo/variants/phy_001_var_001")
        problem_type = GitDirectoryUtils.get_problem_type_from_path(path)
        assert problem_type == "variant"
    def test_get_problem_type_from_path_unknown(self):
        """Test problem type detection for unknown paths."""
        path = Path("/repo/other/phy_001")
        problem_type = GitDirectoryUtils.get_problem_type_from_path(path)
        assert problem_type == "unknown"
    def test_extract_parent_id_from_derived_valid(self):
        """Test parent ID extraction from valid derived problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_derived("phy_001_mcq_single")
        assert parent_id == "phy_001"
    def test_extract_parent_id_from_derived_complex(self):
        """Test parent ID extraction from complex derived problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_derived("phy_complex_001_mcq_single")
        assert parent_id == "phy_complex_001"
    def test_extract_parent_id_from_derived_invalid(self):
        """Test parent ID extraction from invalid derived problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_derived("invalid")
        assert parent_id is None
        parent_id = GitDirectoryUtils.extract_parent_id_from_derived("phy_001")
        assert parent_id is None
    def test_extract_parent_id_from_variant_valid(self):
        """Test parent ID extraction from valid variant problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_variant("phy_001_var_001")
        assert parent_id == "phy_001"
    def test_extract_parent_id_from_variant_complex(self):
        """Test parent ID extraction from complex variant problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_variant("phy_complex_001_mcq_single_var_001")
        assert parent_id == "phy_complex_001_mcq_single"
    def test_extract_parent_id_from_variant_invalid(self):
        """Test parent ID extraction from invalid variant problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_variant("invalid")
        assert parent_id is None
    def test_extract_variant_number_from_name_valid(self):
        """Test variant number extraction from valid variant name."""
        variant_number = GitDirectoryUtils.extract_variant_number_from_name("phy_001_var_001")
        assert variant_number == 1
        variant_number = GitDirectoryUtils.extract_variant_number_from_name("phy_001_var_042")
        assert variant_number == 42
    def test_extract_variant_number_from_name_invalid(self):
        """Test variant number extraction from invalid variant name."""
        variant_number = GitDirectoryUtils.extract_variant_number_from_name("invalid")
        assert variant_number is None
        variant_number = GitDirectoryUtils.extract_variant_number_from_name("phy_001_var_abc")
        assert variant_number is None
    def test_list_problems_by_type(self, temp_repo_path):
        """Test listing problems organized by type."""
        # Create problem directories
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        variant_dir = temp_repo_path / "variants" / "phy_001_var_001"
        variant_dir.mkdir(parents=True)
        problems = GitDirectoryUtils.list_problems_by_type(temp_repo_path)
        assert len(problems["canonical"]) == 1
        assert len(problems["derived"]) == 1
        assert len(problems["variant"]) == 1
        assert canonical_dir in problems["canonical"]
        assert derived_dir in problems["derived"]
        assert variant_dir in problems["variant"]
    def test_get_problem_relationships(self, temp_repo_path):
        """Test building problem relationship map."""
        # Create canonical problem
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        # Create derived problem
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        # Create variant problem
        variant_dir = temp_repo_path / "variants" / "phy_001_var_001"
        variant_dir.mkdir(parents=True)
        relationships = GitDirectoryUtils.get_problem_relationships(temp_repo_path)
        assert "phy_001" in relationships
        assert "phy_001_mcq_single" in relationships["phy_001"]["derived"]
        assert "phy_001_var_001" in relationships["phy_001"]["variants"]
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    def test_move_problem_directory(self, temp_repo_path):
        """Test moving problem directory to new location."""
        # Create source directory with content
        source_dir = temp_repo_path / "source" / "phy_001"
        source_dir.mkdir(parents=True)
        (source_dir / "metadata.yaml").write_text("test content")
        # Create target parent directory
        target_parent = temp_repo_path / "target"
        target_parent.mkdir()
        target_dir = target_parent / "phy_001"
        GitDirectoryUtils.move_problem_directory(source_dir, target_dir)
        # Verify move
        assert not source_dir.exists()
        assert target_dir.exists()
        assert (target_dir / "metadata.yaml").exists()
        assert (target_dir / "metadata.yaml").read_text() == "test content"

# === Content from test_git_problem_repository_unit.py ===
Unit tests for GitProblemRepository class.
This module provides comprehensive unit tests for the GitProblemRepository
class and its problem management functionality.
    GitProblemRepository,
    GitProblemNotFoundError
)
    ProblemRecord,
    DerivedProblemRecord,
    ProblemFormType,
    Subject,
    ProblemMetadata,
    OriginalProblemForm,
    DerivedProblemPayload,
    DerivedProblemStatus
)
    CanonicalProblemMetadata,
    ParentRelationshipMetadata,
    ProblemStatus,
    RelationshipType,
    VariantStrategy
)
class TestGitProblemRepository:
    """Test cases for GitProblemRepository class."""
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    @pytest.fixture
    def mock_git_repo(self, temp_repo_path):
        """Create a mock GitRepository instance."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'):
            git_repo = GitRepository(temp_repo_path)
            return git_repo
    @pytest.fixture
    def mock_problem_repo(self, mock_git_repo, temp_repo_path):
        """Create a GitProblemRepository instance with mocked dependencies."""
        with patch('maya.core.git_problem_repository.GitDirectoryManager') as mock_dir_manager:
            mock_dir_manager.return_value.create_repository_structure = Mock()
            # Create .maya/config.yaml to make it look like a Maya repository
            maya_dir = temp_repo_path / ".maya"
            maya_dir.mkdir(exist_ok=True)
            config_file = maya_dir / "config.yaml"
            config_file.write_text("repository:\n  name: test")
            repo = GitProblemRepository(mock_git_repo)
            return repo
    @pytest.fixture
    def sample_problem_record(self):
        """Create a sample ProblemRecord for testing."""
        return ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                exam_tags=["JEE", "NEET"],
                problem_text="A particle moves in a circle. Find its acceleration.",
                solution_text="The acceleration is centripetal: a = v²/r",
                created_by="test_user",
                created_at=datetime(2024, 1, 1, 12, 0, 0)
            ),
            metadata=ProblemMetadata(
                subject=Subject.PHYSICS,
                chapter="Circular Motion",
                topics=["Centripetal Force", "Acceleration"],
                difficulty=3,
                tags=["mechanics", "circular"]
            ),
            concepts_used=["Newton's Laws", "Kinematics"],
            version=1
        )
    @pytest.fixture
    def sample_derived_record(self):
        """Create a sample DerivedProblemRecord for testing."""
        payload = DerivedProblemPayload(
            stem="Which of the following represents centripetal acceleration?",
            solution="Option A is correct because a = v²/r",
            options={
                "A": "a = v²/r",
                "B": "a = vr",
                "C": "a = v/r",
                "D": "a = r/v"
            },
            metadata={"correct_answer": "A"}
        )
        return DerivedProblemRecord(
            derived_type=ProblemFormType.MCQ_SINGLE,
            status=DerivedProblemStatus.ACCEPTED,
            version=1,
            prompt_version="v2.1",
            payload=payload,
            review_notes="Good quality MCQ"
        )
    def test_init_creates_repository_structure(self, mock_git_repo, temp_repo_path):
        """Test that GitProblemRepository creates repository structure when needed."""
        with patch('maya.core.git_problem_repository.GitDirectoryManager') as mock_dir_manager:
            mock_dir_manager.return_value.create_repository_structure = Mock()
            # No .maya directory exists
            repo = GitProblemRepository(mock_git_repo)
            # Should create repository structure
            mock_dir_manager.return_value.create_repository_structure.assert_called_once()
    def test_init_skips_structure_creation_for_existing_repo(self, mock_git_repo, temp_repo_path):
        """Test that GitProblemRepository skips structure creation for existing Maya repo."""
        with patch('maya.core.git_problem_repository.GitDirectoryManager') as mock_dir_manager:
            mock_dir_manager.return_value.create_repository_structure = Mock()
            # Create .maya/config.yaml to simulate existing repo
            maya_dir = temp_repo_path / ".maya"
            maya_dir.mkdir()
            config_file = maya_dir / "config.yaml"
            config_file.write_text("test config")
            repo = GitProblemRepository(mock_git_repo)
            # Should not create repository structure
            mock_dir_manager.return_value.create_repository_structure.assert_not_called()
    def test_create_canonical_problem_success(self, mock_problem_repo, sample_problem_record, temp_repo_path):
        """Test successful canonical problem creation."""
        # Mock directory manager
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        mock_problem_repo.directory_manager.create_canonical_problem_directory = Mock(return_value=problem_dir)
        # Create the directory structure
        problem_dir.mkdir(parents=True)
        result_path = mock_problem_repo.create_canonical_problem(sample_problem_record)
        assert result_path == problem_dir
        # Verify files were created
        assert (problem_dir / "metadata.yaml").exists()
        assert (problem_dir / "problem.tex").exists()
        assert (problem_dir / "solution.tex").exists()
        assert (problem_dir / "assets").exists()
        assert (problem_dir / "assets").is_dir()
        # Verify directory manager was called
        mock_problem_repo.directory_manager.create_canonical_problem_directory.assert_called_once_with("phy_001")
    def test_create_canonical_problem_without_solution(self, mock_problem_repo, sample_problem_record, temp_repo_path):
        """Test canonical problem creation without solution."""
        # Remove solution from problem record
        sample_problem_record.original_form.solution_text = None
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        mock_problem_repo.directory_manager.create_canonical_problem_directory = Mock(return_value=problem_dir)
        problem_dir.mkdir(parents=True)
        mock_problem_repo.create_canonical_problem(sample_problem_record)
        # Verify solution.tex was not created
        assert not (problem_dir / "solution.tex").exists()
        assert (problem_dir / "problem.tex").exists()
        assert (problem_dir / "metadata.yaml").exists()
    def test_get_canonical_problem_success(self, mock_problem_repo, temp_repo_path):
        """Test successful canonical problem retrieval."""
        # Create problem directory and files
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        problem_dir.mkdir(parents=True)
        # Create metadata.yaml
        metadata_content = """problem_id: phy_001
type: canonical
subject: physics
chapter: "Circular Motion"
topics:
  - "Centripetal Force"
difficulty: 3
tags:
  - "mechanics"
created_at: "2024-01-01T12:00:00"
created_by: "test_user"
version: 1
        (problem_dir / "metadata.yaml").write_text(metadata_content)
        # Create problem.tex
        problem_tex = "\\documentclass{article}\\begin{document}Problem content\\end{document}"
        (problem_dir / "problem.tex").write_text(problem_tex)
        # Create solution.tex
        solution_tex = "\\documentclass{article}\\begin{document}Solution content\\end{document}"
        (problem_dir / "solution.tex").write_text(solution_tex)
        problem = mock_problem_repo.get_canonical_problem("phy_001")
        assert isinstance(problem, ProblemRecord)
        assert problem.problem_id == "phy_001"
        assert problem.metadata.subject == Subject.PHYSICS
        assert problem.metadata.chapter == "Circular Motion"
        assert problem.metadata.difficulty == 3
    def test_get_canonical_problem_not_found(self, mock_problem_repo):
        """Test canonical problem retrieval when problem doesn't exist."""
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.get_canonical_problem("nonexistent")
        assert "Canonical problem not found: nonexistent" in str(exc_info.value)
    def test_get_canonical_problem_missing_metadata(self, mock_problem_repo, temp_repo_path):
        """Test canonical problem retrieval when metadata is missing."""
        # Create problem directory without metadata
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        problem_dir.mkdir(parents=True)
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.get_canonical_problem("phy_001")
        assert "Metadata file missing for problem: phy_001" in str(exc_info.value)
    def test_list_canonical_problems_success(self, mock_problem_repo, temp_repo_path):
        """Test successful canonical problems listing."""
        # Create canonical directory
        canonical_dir = temp_repo_path / "canonical"
        canonical_dir.mkdir(parents=True)
        # Create two problems
        for problem_id in ["phy_001", "phy_002"]:
            problem_dir = canonical_dir / problem_id
            problem_dir.mkdir()
            metadata_content = f"""problem_id: {problem_id}
type: canonical
subject: physics
chapter: "Test Chapter"
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
            (problem_dir / "metadata.yaml").write_text(metadata_content)
            (problem_dir / "problem.tex").write_text("Problem content")
        problems = mock_problem_repo.list_canonical_problems()
        assert len(problems) == 2
        problem_ids = [p.problem_id for p in problems]
        assert "phy_001" in problem_ids
        assert "phy_002" in problem_ids
    def test_list_canonical_problems_with_filters(self, mock_problem_repo, temp_repo_path):
        """Test canonical problems listing with filters."""
        canonical_dir = temp_repo_path / "canonical"
        canonical_dir.mkdir(parents=True)
        # Create problems with different subjects
        subjects = [("phy_001", "physics"), ("chem_001", "chemistry")]
        for problem_id, subject in subjects:
            problem_dir = canonical_dir / problem_id
            problem_dir.mkdir()
            metadata_content = f"""problem_id: {problem_id}
type: canonical
subject: {subject}
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
            (problem_dir / "metadata.yaml").write_text(metadata_content)
            (problem_dir / "problem.tex").write_text("Problem content")
        # Filter by physics subject
        physics_problems = mock_problem_repo.list_canonical_problems(subject=Subject.PHYSICS)
        assert len(physics_problems) == 1
        assert physics_problems[0].problem_id == "phy_001"
    def test_list_canonical_problems_with_limit(self, mock_problem_repo, temp_repo_path):
        """Test canonical problems listing with limit."""
        canonical_dir = temp_repo_path / "canonical"
        canonical_dir.mkdir(parents=True)
        # Create three problems
        for i in range(1, 4):
            problem_id = f"phy_{i:03d}"
            problem_dir = canonical_dir / problem_id
            problem_dir.mkdir()
            metadata_content = f"""problem_id: {problem_id}
type: canonical
subject: physics
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
            (problem_dir / "metadata.yaml").write_text(metadata_content)
            (problem_dir / "problem.tex").write_text("Problem content")
        # Limit to 2 problems
        problems = mock_problem_repo.list_canonical_problems(limit=2)
        assert len(problems) == 2
    def test_list_canonical_problems_empty_directory(self, mock_problem_repo, temp_repo_path):
        """Test canonical problems listing with empty directory."""
        problems = mock_problem_repo.list_canonical_problems()
        assert problems == []
    def test_create_derived_problem_success(self, mock_problem_repo, sample_derived_record, temp_repo_path):
        """Test successful derived problem creation."""
        # Create parent problem first
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        parent_metadata = """problem_id: phy_001
type: canonical
subject: physics
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
        (parent_dir / "metadata.yaml").write_text(parent_metadata)
        # Mock directory manager
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        mock_problem_repo.directory_manager.create_derived_problem_directory = Mock(return_value=derived_dir)
        # Mock _problem_exists to return True
        mock_problem_repo._problem_exists = Mock(return_value=True)
        derived_dir.mkdir(parents=True)
        result_path = mock_problem_repo.create_derived_problem("phy_001", sample_derived_record)
        assert result_path == derived_dir
        # Verify files were created
        assert (derived_dir / "parent.yaml").exists()
        assert (derived_dir / "metadata.yaml").exists()
        assert (derived_dir / "problem.tex").exists()
        assert (derived_dir / "solution.tex").exists()
        assert (derived_dir / "assets").exists()
    def test_create_derived_problem_parent_not_found(self, mock_problem_repo, sample_derived_record):
        """Test derived problem creation when parent doesn't exist."""
        # Mock _problem_exists to return False
        mock_problem_repo._problem_exists = Mock(return_value=False)
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.create_derived_problem("nonexistent", sample_derived_record)
        assert "Parent problem not found: nonexistent" in str(exc_info.value)
    def test_get_derived_problem_success(self, mock_problem_repo, temp_repo_path):
        """Test successful derived problem retrieval."""
        # Create derived problem directory and files
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        # Create parent.yaml
        parent_content = """parent_id: phy_001
relationship_type: derived
derived_type: mcq_single
status: approved
generation_prompt_version: "v2.1"
        (derived_dir / "parent.yaml").write_text(parent_content)
        # Create problem.tex
        (derived_dir / "problem.tex").write_text("MCQ problem content")
        # Create solution.tex
        (derived_dir / "solution.tex").write_text("MCQ solution content")
        derived_problem = mock_problem_repo.get_derived_problem("phy_001", ProblemFormType.MCQ_SINGLE)
        assert isinstance(derived_problem, DerivedProblemRecord)
        assert derived_problem.derived_type == ProblemFormType.MCQ_SINGLE
        assert derived_problem.status == DerivedProblemStatus.ACCEPTED
        assert derived_problem.prompt_version == "v2.1"
    def test_get_derived_problem_not_found(self, mock_problem_repo):
        """Test derived problem retrieval when problem doesn't exist."""
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.get_derived_problem("nonexistent", ProblemFormType.MCQ_SINGLE)
        assert "Derived problem not found: nonexistent_mcq_single" in str(exc_info.value)
    def test_list_derived_problems_success(self, mock_problem_repo, temp_repo_path):
        """Test successful derived problems listing."""
        # Create derived directory
        derived_dir = temp_repo_path / "derived"
        derived_dir.mkdir(parents=True)
        # Create derived problems for phy_001
        derived_types = ["mcq_single", "integer_type"]
        for derived_type in derived_types:
            problem_dir = derived_dir / f"phy_001_{derived_type}"
            problem_dir.mkdir()
            parent_content = f"""parent_id: phy_001
relationship_type: derived
derived_type: {derived_type}
status: draft
generation_prompt_version: "v2.1"
            (problem_dir / "parent.yaml").write_text(parent_content)
            (problem_dir / "problem.tex").write_text("Problem content")
        derived_problems = mock_problem_repo.list_derived_problems("phy_001")
        assert len(derived_problems) == 2
        derived_types_found = [p.derived_type.value for p in derived_problems]
        assert "mcq_single" in derived_types_found
        assert "integer_type" in derived_types_found
    def test_list_derived_problems_empty(self, mock_problem_repo):
        """Test derived problems listing with no derived problems."""
        derived_problems = mock_problem_repo.list_derived_problems("phy_001")
        assert derived_problems == []
    def test_create_variant_problem_success(self, mock_problem_repo, temp_repo_path):
        """Test successful variant problem creation."""
        # Create parent problem
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        # Mock directory manager methods
        mock_problem_repo.directory_manager.get_next_variant_number = Mock(return_value=1)
        variant_dir = temp_repo_path / "variants" / "phy_001_var_001"
        mock_problem_repo.directory_manager.create_variant_problem_directory = Mock(return_value=variant_dir)
        # Mock _problem_exists to return True
        mock_problem_repo._problem_exists = Mock(return_value=True)
        variant_dir.mkdir(parents=True)
        variant_data = {
            "problem_text": "Modified problem with different values",
            "solution": "Modified solution",
            "generation_model": "gpt-4",
            "prompt_version": "v2.1"
        }
        result_path = mock_problem_repo.create_variant_problem(
            "phy_001", VariantStrategy.NUMERICAL, variant_data
        )
        assert result_path == variant_dir
        # Verify files were created
        assert (variant_dir / "parent.yaml").exists()
        assert (variant_dir / "metadata.yaml").exists()
        assert (variant_dir / "problem.tex").exists()
        assert (variant_dir / "solution.tex").exists()
        assert (variant_dir / "assets").exists()
    def test_create_variant_problem_parent_not_found(self, mock_problem_repo):
        """Test variant problem creation when parent doesn't exist."""
        # Mock _problem_exists to return False
        mock_problem_repo._problem_exists = Mock(return_value=False)
        variant_data = {"problem_text": "Test variant"}
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.create_variant_problem(
                "nonexistent", VariantStrategy.NUMERICAL, variant_data
            )
        assert "Parent problem not found: nonexistent" in str(exc_info.value)
    def test_get_variant_problem_success(self, mock_problem_repo, temp_repo_path):
        """Test successful variant problem retrieval."""
        # Create variant problem directory and files
        variant_dir = temp_repo_path / "variants" / "phy_001_var_001"
        variant_dir.mkdir(parents=True)
        # Create parent.yaml
        parent_content = """parent_id: phy_001
relationship_type: variant
variant_strategy: numerical
variant_number: 1
status: draft
        (variant_dir / "parent.yaml").write_text(parent_content)
        # Create metadata.yaml
        metadata_content = """problem_id: phy_001_var_001
type: variant
subject: physics
difficulty: 3
created_at: "2024-01-01T12:00:00"
version: 1
        (variant_dir / "metadata.yaml").write_text(metadata_content)
        # Create problem.tex
        (variant_dir / "problem.tex").write_text("Variant problem content")
        # Create solution.tex
        (variant_dir / "solution.tex").write_text("Variant solution content")
        variant_problem = mock_problem_repo.get_variant_problem("phy_001", 1)
        assert variant_problem["variant_id"] == "phy_001_var_001"
        assert variant_problem["parent_id"] == "phy_001"
        assert variant_problem["variant_number"] == 1
        assert variant_problem["strategy"] == VariantStrategy.NUMERICAL
        assert variant_problem["status"] == ProblemStatus.DRAFT
    def test_get_variant_problem_not_found(self, mock_problem_repo):
        """Test variant problem retrieval when problem doesn't exist."""
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.get_variant_problem("nonexistent", 1)
        assert "Variant problem not found: nonexistent_var_001" in str(exc_info.value)
    def test_list_variant_problems_success(self, mock_problem_repo, temp_repo_path):
        """Test successful variant problems listing."""
        # Create variants directory
        variants_dir = temp_repo_path / "variants"
        variants_dir.mkdir(parents=True)
        # Create variant problems for phy_001
        for i in range(1, 3):
            variant_dir = variants_dir / f"phy_001_var_{i:03d}"
            variant_dir.mkdir()
            parent_content = f"""parent_id: phy_001
relationship_type: variant
variant_strategy: numerical
variant_number: {i}
status: draft
            (variant_dir / "parent.yaml").write_text(parent_content)
            (variant_dir / "problem.tex").write_text("Variant content")
        variant_problems = mock_problem_repo.list_variant_problems("phy_001")
        assert len(variant_problems) == 2
        variant_numbers = [p["variant_number"] for p in variant_problems]
        assert 1 in variant_numbers
        assert 2 in variant_numbers
    def test_list_variant_problems_empty(self, mock_problem_repo):
        """Test variant problems listing with no variants."""
        variant_problems = mock_problem_repo.list_variant_problems("phy_001")
        assert variant_problems == []
    def test_create_canonical_metadata_from_record(self, mock_problem_repo, sample_problem_record):
        """Test conversion from ProblemRecord to CanonicalProblemMetadata."""
        metadata = mock_problem_repo._create_canonical_metadata_from_record(sample_problem_record)
        assert isinstance(metadata, CanonicalProblemMetadata)
        assert metadata.problem_id == "phy_001"
        assert metadata.subject == Subject.PHYSICS
        assert metadata.chapter == "Circular Motion"
        assert metadata.difficulty == 3
        assert "mechanics" in metadata.tags
        assert "circular" in metadata.tags
    def test_create_problem_record_from_metadata(self, mock_problem_repo):
        """Test conversion from CanonicalProblemMetadata to ProblemRecord."""
        metadata = CanonicalProblemMetadata(
            problem_id="phy_001",
            subject=Subject.PHYSICS,
            chapter="Test Chapter",
            difficulty=2,
            created_at=datetime(2024, 1, 1, 12, 0, 0),
            version=1
        )
        problem_text = "Test problem text"
        solution_text = "Test solution text"
        problem_record = mock_problem_repo._create_problem_record_from_metadata(
            metadata, problem_text, solution_text
        )
        assert isinstance(problem_record, ProblemRecord)
        assert problem_record.problem_id == "phy_001"
        assert problem_record.metadata.subject == Subject.PHYSICS
        assert problem_record.metadata.chapter == "Test Chapter"
        assert problem_record.original_form.problem_text == problem_text
        assert problem_record.original_form.solution_text == solution_text
    def test_generate_canonical_latex(self, mock_problem_repo, sample_problem_record):
        """Test LaTeX generation for canonical problems."""
        latex_content = mock_problem_repo._generate_canonical_latex(sample_problem_record)
        assert "\\documentclass" in latex_content
        assert "phy_001" in latex_content
        assert "physics" in latex_content
        assert "Circular Motion" in latex_content
        assert sample_problem_record.original_form.problem_text in latex_content
    def test_generate_solution_latex(self, mock_problem_repo, sample_problem_record):
        """Test LaTeX generation for solutions."""
        latex_content = mock_problem_repo._generate_solution_latex(sample_problem_record)
        assert "\\documentclass" in latex_content
        assert "phy_001" in latex_content
        assert sample_problem_record.original_form.solution_text in latex_content
    def test_generate_derived_latex(self, mock_problem_repo, sample_derived_record):
        """Test LaTeX generation for derived problems."""
        latex_content = mock_problem_repo._generate_derived_latex("phy_001", sample_derived_record)
        assert "\\documentclass" in latex_content
        assert "phy_001_mcq_single" in latex_content
        assert "mcq_single" in latex_content
        assert sample_derived_record.payload.stem in latex_content
        assert "\\begin{enumerate}" in latex_content  # MCQ options
    def test_generate_variant_latex(self, mock_problem_repo):
        """Test LaTeX generation for variant problems."""
        variant_data = {
            "problem_text": "Modified problem with different values",
            "solution": "Modified solution"
        }
        latex_content = mock_problem_repo._generate_variant_latex(
            "phy_001", "phy_001_var_001", VariantStrategy.NUMERICAL, variant_data
        )
        assert "\\documentclass" in latex_content
        assert "phy_001_var_001" in latex_content
        assert "numerical" in latex_content
        assert variant_data["problem_text"] in latex_content
