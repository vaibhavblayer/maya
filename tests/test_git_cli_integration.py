"""
Integration tests for Git-based CLI commands.

This module provides integration tests for Maya CLI commands that work
with Git-based storage, testing complete command workflows.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, Mock, MagicMock
from click.testing import CliRunner

from maya.cli.commands.local import local
from maya.cli.main import cli
from maya.core.git_integration import GitRepository
from maya.core.git_problem_repository import GitProblemRepository


class TestGitCLIIntegration:
    """Integration tests for Git-based CLI commands."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def runner(self):
        """Create a Click CLI runner."""
        return CliRunner()
    
    @pytest.fixture
    def mock_git_components(self):
        """Mock Git integration components."""
        with patch('maya.core.git_integration.GitLFS') as mock_lfs, \
             patch('maya.core.git_integration.GitSparse') as mock_sparse, \
             patch('maya.core.git_integration.GitSearchIndex') as mock_search, \
             patch('maya.core.git_integration.GitPerformanceOptimizer') as mock_perf:
            
            mock_lfs.return_value.is_lfs_available.return_value = False
            mock_lfs.return_value.auto_setup_for_maya = Mock()
            mock_sparse.return_value.get_sparse_status.return_value = {}
            mock_search.return_value.get_index_stats.return_value = {}
            mock_perf.return_value._apply_git_config_optimizations = Mock()
            
            yield {
                'lfs': mock_lfs,
                'sparse': mock_sparse,
                'search': mock_search,
                'performance': mock_perf
            }
    
    def test_maya_local_init_command(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local init' command."""
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.return_value = Mock(returncode=0, stdout="")
            
            result = runner.invoke(local, ['init'])
            
            assert result.exit_code == 0
            assert "Initialized Maya Git repository" in result.output
            
            # Verify directory structure was created
            assert (temp_repo_path / "canonical").exists()
            assert (temp_repo_path / "derived").exists()
            assert (temp_repo_path / "variants").exists()
            assert (temp_repo_path / ".maya").exists()
    
    def test_maya_local_init_with_remote(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local init' command with remote URL."""
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.return_value = Mock(returncode=0, stdout="")
            
            result = runner.invoke(local, ['init', '--remote', 'https://github.com/user/repo.git'])
            
            assert result.exit_code == 0
            assert "Initialized Maya Git repository" in result.output
            assert "Added remote origin" in result.output
    
    def test_maya_local_status_command(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local status' command."""
        # Create a basic repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            # Mock Git status output
            mock_run.side_effect = [
                Mock(stdout=" M canonical/phy_001/metadata.yaml\n?? canonical/phy_002/", returncode=0),  # status
                Mock(stdout="main", returncode=0),  # current branch
                Mock(stdout="1\t0", returncode=0)  # ahead/behind
            ]
            
            result = runner.invoke(local, ['status'])
            
            assert result.exit_code == 0
            assert "Git Status:" in result.output
            assert "Current branch: main" in result.output
            assert "Modified files: 1" in result.output
            assert "Untracked files: 1" in result.output
    
    def test_maya_local_status_clean_repo(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local status' command with clean repository."""
        # Create a basic repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            # Mock clean Git status
            mock_run.side_effect = [
                Mock(stdout="", returncode=0),  # status (clean)
                Mock(stdout="main", returncode=0),  # current branch
                Mock(stdout="0\t0", returncode=0)  # ahead/behind
            ]
            
            result = runner.invoke(local, ['status'])
            
            assert result.exit_code == 0
            assert "Repository is clean" in result.output
    
    def test_maya_local_commit_command(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local commit' command."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.side_effect = [
                Mock(returncode=0),  # commit
                Mock(stdout="abc123def456", returncode=0)  # rev-parse for commit hash
            ]
            
            result = runner.invoke(local, ['commit', '-m', 'Add new problems'])
            
            assert result.exit_code == 0
            assert "Committed changes" in result.output
            assert "abc123def456" in result.output
    
    def test_maya_local_commit_with_files(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local commit' command with specific files."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.side_effect = [
                Mock(returncode=0),  # add files
                Mock(returncode=0),  # commit
                Mock(stdout="abc123def456", returncode=0)  # rev-parse
            ]
            
            result = runner.invoke(local, ['commit', '-m', 'Add specific problem', '--files', 'canonical/phy_001/'])
            
            assert result.exit_code == 0
            assert "Added files to staging" in result.output
            assert "Committed changes" in result.output
    
    def test_maya_local_sync_command(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local sync' command."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.side_effect = [
                Mock(returncode=0),  # pull
                Mock(returncode=0)   # push
            ]
            
            result = runner.invoke(local, ['sync'])
            
            assert result.exit_code == 0
            assert "Pulled changes from origin" in result.output
            assert "Pushed changes to origin" in result.output
    
    def test_maya_local_sync_pull_only(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local sync' command with pull only."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.return_value = Mock(returncode=0)
            
            result = runner.invoke(local, ['sync', '--pull-only'])
            
            assert result.exit_code == 0
            assert "Pulled changes from origin" in result.output
            assert "Pushed changes" not in result.output
    
    def test_maya_local_branch_command(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local branch' command."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.return_value = Mock(returncode=0)
            
            result = runner.invoke(local, ['branch', 'feature/new-problems'])
            
            assert result.exit_code == 0
            assert "Created branch: feature/new-problems" in result.output
    
    def test_maya_local_branch_with_checkout(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local branch' command with checkout."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.return_value = Mock(returncode=0)
            
            result = runner.invoke(local, ['branch', 'feature/new-problems', '--checkout'])
            
            assert result.exit_code == 0
            assert "Created and checked out branch: feature/new-problems" in result.output
    
    def test_maya_local_merge_command(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local merge' command."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.return_value = Mock(returncode=0)
            
            result = runner.invoke(local, ['merge', 'feature/new-problems'])
            
            assert result.exit_code == 0
            assert "Merged branch: feature/new-problems" in result.output
    
    def test_maya_local_diff_command(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local diff' command."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            diff_output = """diff --git a/canonical/phy_001/problem.tex b/canonical/phy_001/problem.tex
index abc123..def456 100644
--- a/canonical/phy_001/problem.tex
+++ b/canonical/phy_001/problem.tex
@@ -1,3 +1,3 @@
 \\documentclass{article}
 \\begin{document}
-Old problem text
+New problem text
 \\end{document}"""
            
            mock_run.return_value = Mock(stdout=diff_output, returncode=0)
            
            result = runner.invoke(local, ['diff'])
            
            assert result.exit_code == 0
            assert "Old problem text" in result.output
            assert "New problem text" in result.output
    
    def test_maya_local_log_command(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local log' command."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            log_output = ("abc123|John Doe|john@example.com|1640995200|Add new physics problems\n"
                         "canonical/phy_001/metadata.yaml\n"
                         "canonical/phy_001/problem.tex\n\n"
                         "def456|Jane Smith|jane@example.com|1640995100|Initial commit\n"
                         "README.md\n"
                         ".maya/config.yaml")
            
            mock_run.return_value = Mock(stdout=log_output, returncode=0)
            
            result = runner.invoke(local, ['log'])
            
            assert result.exit_code == 0
            assert "abc123" in result.output
            assert "John Doe" in result.output
            assert "Add new physics problems" in result.output
            assert "def456" in result.output
            assert "Jane Smith" in result.output
    
    def test_maya_local_log_with_limit(self, runner, temp_repo_path, mock_git_components):
        """Test 'maya local log' command with limit."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            log_output = "abc123|John Doe|john@example.com|1640995200|Recent commit\nfile.txt"
            mock_run.return_value = Mock(stdout=log_output, returncode=0)
            
            result = runner.invoke(local, ['log', '--limit', '1'])
            
            assert result.exit_code == 0
            assert "abc123" in result.output
            assert "Recent commit" in result.output
    
    def test_error_handling_not_git_repo(self, runner, temp_repo_path, mock_git_components):
        """Test error handling when not in a Git repository."""
        with patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            result = runner.invoke(local, ['status'])
            
            assert result.exit_code != 0
            assert "Not a Maya Git repository" in result.output
    
    def test_error_handling_git_command_failure(self, runner, temp_repo_path, mock_git_components):
        """Test error handling when Git commands fail."""
        # Create repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            # Mock Git command failure
            import subprocess
            mock_run.side_effect = subprocess.CalledProcessError(1, ["git", "status"], stderr="fatal: not a git repository")
            
            result = runner.invoke(local, ['status'])
            
            assert result.exit_code != 0
            assert "Error" in result.output
    
    def test_integration_with_problem_management(self, runner, temp_repo_path, mock_git_components):
        """Test integration between CLI commands and problem management."""
        # Initialize repository
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            mock_run.return_value = Mock(returncode=0, stdout="")
            
            # Initialize repository
            result = runner.invoke(local, ['init'])
            assert result.exit_code == 0
            
            # Create a problem manually (simulating ingestion)
            canonical_dir = temp_repo_path / "canonical" / "phy_001"
            canonical_dir.mkdir(parents=True)
            
            metadata_content = """problem_id: phy_001
type: canonical
subject: physics
chapter: "Mechanics"
difficulty: 3
created_at: "2024-01-01T12:00:00"
version: 1
"""
            (canonical_dir / "metadata.yaml").write_text(metadata_content)
            (canonical_dir / "problem.tex").write_text("\\documentclass{article}\\begin{document}Test problem\\end{document}")
            
            # Check status (should show untracked files)
            mock_run.side_effect = [
                Mock(stdout="?? canonical/phy_001/", returncode=0),  # status
                Mock(stdout="main", returncode=0),  # branch
                Mock(stdout="0\t0", returncode=0)  # ahead/behind
            ]
            
            result = runner.invoke(local, ['status'])
            assert result.exit_code == 0
            assert "Untracked files: 1" in result.output
            
            # Commit the problem
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="abc123", returncode=0)  # rev-parse
            ]
            
            result = runner.invoke(local, ['commit', '-m', 'Add physics problem', '--files', 'canonical/phy_001/'])
            assert result.exit_code == 0
            assert "Committed changes" in result.output


class TestGitCLIWorkflows:
    """Test complete CLI workflows."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def runner(self):
        """Create a Click CLI runner."""
        return CliRunner()
    
    @pytest.fixture
    def mock_git_components(self):
        """Mock Git integration components."""
        with patch('maya.core.git_integration.GitLFS') as mock_lfs, \
             patch('maya.core.git_integration.GitSparse') as mock_sparse, \
             patch('maya.core.git_integration.GitSearchIndex') as mock_search, \
             patch('maya.core.git_integration.GitPerformanceOptimizer') as mock_perf:
            
            mock_lfs.return_value.is_lfs_available.return_value = False
            mock_lfs.return_value.auto_setup_for_maya = Mock()
            mock_sparse.return_value.get_sparse_status.return_value = {}
            mock_search.return_value.get_index_stats.return_value = {}
            mock_perf.return_value._apply_git_config_optimizations = Mock()
            
            yield
    
    def test_complete_development_workflow(self, runner, temp_repo_path, mock_git_components):
        """Test complete development workflow from init to deployment."""
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            # Step 1: Initialize repository
            mock_run.return_value = Mock(returncode=0, stdout="")
            result = runner.invoke(local, ['init', '--remote', 'https://github.com/user/problems.git'])
            assert result.exit_code == 0
            
            # Step 2: Create feature branch
            mock_run.return_value = Mock(returncode=0)
            result = runner.invoke(local, ['branch', 'feature/physics-problems', '--checkout'])
            assert result.exit_code == 0
            
            # Step 3: Add problems (simulate by creating files)
            canonical_dir = temp_repo_path / "canonical" / "phy_001"
            canonical_dir.mkdir(parents=True)
            (canonical_dir / "metadata.yaml").write_text("problem_id: phy_001\nsubject: physics")
            (canonical_dir / "problem.tex").write_text("Problem content")
            
            # Step 4: Check status
            mock_run.side_effect = [
                Mock(stdout="?? canonical/phy_001/", returncode=0),
                Mock(stdout="feature/physics-problems", returncode=0),
                Mock(stdout="0\t0", returncode=0)
            ]
            result = runner.invoke(local, ['status'])
            assert result.exit_code == 0
            assert "Untracked files: 1" in result.output
            
            # Step 5: Commit changes
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="abc123", returncode=0)  # rev-parse
            ]
            result = runner.invoke(local, ['commit', '-m', 'Add physics problems'])
            assert result.exit_code == 0
            
            # Step 6: Switch to main and merge
            mock_run.return_value = Mock(returncode=0)
            result = runner.invoke(local, ['branch', 'main', '--checkout'])
            assert result.exit_code == 0
            
            result = runner.invoke(local, ['merge', 'feature/physics-problems'])
            assert result.exit_code == 0
            
            # Step 7: Sync with remote
            mock_run.side_effect = [
                Mock(returncode=0),  # pull
                Mock(returncode=0)   # push
            ]
            result = runner.invoke(local, ['sync'])
            assert result.exit_code == 0
    
    def test_collaboration_workflow(self, runner, temp_repo_path, mock_git_components):
        """Test collaboration workflow with multiple contributors."""
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            # Initialize repository
            mock_run.return_value = Mock(returncode=0, stdout="")
            result = runner.invoke(local, ['init'])
            assert result.exit_code == 0
            
            # Simulate first contributor's work
            canonical_dir = temp_repo_path / "canonical" / "phy_001"
            canonical_dir.mkdir(parents=True)
            (canonical_dir / "metadata.yaml").write_text("problem_id: phy_001\ncreated_by: contributor1")
            (canonical_dir / "problem.tex").write_text("Physics problem by contributor 1")
            
            # Commit first contributor's work
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="commit1", returncode=0)  # rev-parse
            ]
            result = runner.invoke(local, ['commit', '-m', 'Add problem by contributor 1'])
            assert result.exit_code == 0
            
            # Simulate pulling changes from remote (second contributor's work)
            chem_dir = temp_repo_path / "canonical" / "chem_001"
            chem_dir.mkdir(parents=True)
            (chem_dir / "metadata.yaml").write_text("problem_id: chem_001\ncreated_by: contributor2")
            (chem_dir / "problem.tex").write_text("Chemistry problem by contributor 2")
            
            # Pull changes
            mock_run.return_value = Mock(returncode=0)
            result = runner.invoke(local, ['sync', '--pull-only'])
            assert result.exit_code == 0
            
            # Check log shows both contributors
            log_output = ("commit2|Contributor 2|contrib2@example.com|1640995200|Add chemistry problem\n"
                         "canonical/chem_001/metadata.yaml\n\n"
                         "commit1|Contributor 1|contrib1@example.com|1640995100|Add problem by contributor 1\n"
                         "canonical/phy_001/metadata.yaml")
            mock_run.return_value = Mock(stdout=log_output, returncode=0)
            
            result = runner.invoke(local, ['log', '--limit', '2'])
            assert result.exit_code == 0
            assert "Contributor 1" in result.output
            assert "Contributor 2" in result.output
    
    def test_conflict_resolution_workflow(self, runner, temp_repo_path, mock_git_components):
        """Test workflow with merge conflicts."""
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            # Initialize repository
            mock_run.return_value = Mock(returncode=0, stdout="")
            result = runner.invoke(local, ['init'])
            assert result.exit_code == 0
            
            # Create feature branch
            mock_run.return_value = Mock(returncode=0)
            result = runner.invoke(local, ['branch', 'feature/updates', '--checkout'])
            assert result.exit_code == 0
            
            # Make changes on feature branch
            problem_dir = temp_repo_path / "canonical" / "phy_001"
            problem_dir.mkdir(parents=True)
            (problem_dir / "problem.tex").write_text("Updated problem content")
            
            # Commit on feature branch
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="feature_commit", returncode=0)  # rev-parse
            ]
            result = runner.invoke(local, ['commit', '-m', 'Update problem on feature branch'])
            assert result.exit_code == 0
            
            # Switch to main
            mock_run.return_value = Mock(returncode=0)
            result = runner.invoke(local, ['branch', 'main', '--checkout'])
            assert result.exit_code == 0
            
            # Simulate merge conflict
            import subprocess
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "merge"], stderr="CONFLICT (content): Merge conflict in canonical/phy_001/problem.tex"
            )
            
            result = runner.invoke(local, ['merge', 'feature/updates'])
            assert result.exit_code != 0
            assert "merge conflict" in result.output.lower()
    
    def test_repository_maintenance_workflow(self, runner, temp_repo_path, mock_git_components):
        """Test repository maintenance and cleanup workflow."""
        with patch('subprocess.run') as mock_run, \
             patch('maya.cli.commands.local.Path.cwd', return_value=temp_repo_path):
            
            # Initialize repository
            mock_run.return_value = Mock(returncode=0, stdout="")
            result = runner.invoke(local, ['init'])
            assert result.exit_code == 0
            
            # Create some problems
            for i in range(3):
                problem_dir = temp_repo_path / "canonical" / f"phy_{i:03d}"
                problem_dir.mkdir(parents=True)
                (problem_dir / "metadata.yaml").write_text(f"problem_id: phy_{i:03d}")
                (problem_dir / "problem.tex").write_text(f"Problem {i}")
            
            # Check status (should show untracked files)
            mock_run.side_effect = [
                Mock(stdout="?? canonical/phy_000/\n?? canonical/phy_001/\n?? canonical/phy_002/", returncode=0),
                Mock(stdout="main", returncode=0),
                Mock(stdout="0\t0", returncode=0)
            ]
            result = runner.invoke(local, ['status'])
            assert result.exit_code == 0
            assert "Untracked files: 3" in result.output
            
            # Commit all problems
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="bulk_commit", returncode=0)  # rev-parse
            ]
            result = runner.invoke(local, ['commit', '-m', 'Add multiple problems'])
            assert result.exit_code == 0
            
            # Check clean status
            mock_run.side_effect = [
                Mock(stdout="", returncode=0),  # status (clean)
                Mock(stdout="main", returncode=0),
                Mock(stdout="0\t0", returncode=0)
            ]
            result = runner.invoke(local, ['status'])
            assert result.exit_code == 0
            assert "Repository is clean" in result.output
            
            # View history
            log_output = "bulk_commit|User|user@example.com|1640995200|Add multiple problems\ncanonical/phy_000/metadata.yaml\ncanonical/phy_001/metadata.yaml\ncanonical/phy_002/metadata.yaml"
            mock_run.return_value = Mock(stdout=log_output, returncode=0)
            
            result = runner.invoke(local, ['log', '--limit', '1'])
            assert result.exit_code == 0
            assert "Add multiple problems" in result.output
            assert "3 files changed" in result.output or "canonical/phy_" in result.output