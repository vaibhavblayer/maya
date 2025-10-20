"""
Integration tests for Maya collaboration features.

This module tests the complete collaboration workflow including CLI commands,
conflict resolution, team workflows, and Git integration.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, Mock
import subprocess
from click.testing import CliRunner

from maya.cli.commands.collaboration import collaboration
from maya.core.git_integration import GitRepository
from maya.core.conflict_resolution import ConflictResolutionManager
from maya.core.team_workflows import TeamWorkflowManager
from maya.core.pr_templates import PRTemplateManager
from maya.core.git_hooks import GitHookManager


class TestCollaborationIntegration:
    """Test integration of all collaboration features."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repo(self, temp_repo_path):
        """Create a GitRepository instance."""
        with patch('maya.core.git_integration.GitLFS') as mock_lfs, \
             patch('maya.core.git_integration.GitSparse') as mock_sparse, \
             patch('maya.core.git_integration.GitSearchIndex') as mock_search, \
             patch('maya.core.git_integration.GitPerformanceOptimizer') as mock_perf:
            
            mock_lfs.return_value.is_lfs_available.return_value = False
            mock_sparse.return_value.get_sparse_status.return_value = {}
            mock_search.return_value.get_index_stats.return_value = {}
            mock_perf.return_value._apply_git_config_optimizations = Mock()
            
            repo = GitRepository(temp_repo_path)
            return repo
    
    def test_setup_team_command_full_setup(self, temp_repo_path, git_repo):
        """Test the setup-team command with full setup."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create .git directory to simulate real Git repo
        git_repo.git_dir.mkdir()
        
        runner = CliRunner()
        
        # Change to temp directory
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Run setup-team command
            result = runner.invoke(collaboration, ['setup-team'])
            
            assert result.exit_code == 0
            assert "Setting up team collaboration features" in result.output
            assert "Team collaboration setup complete" in result.output
            
            # Verify GitHub templates were created
            github_dir = temp_repo_path / ".github" / "pull_request_template"
            assert github_dir.exists()
            assert (github_dir / "problem_review.md").exists()
            assert (github_dir / "new_canonical.md").exists()
            
            # Verify Git hooks were installed
            hooks_dir = temp_repo_path / ".git" / "hooks"
            assert (hooks_dir / "pre-commit").exists()
            assert (hooks_dir / "commit-msg").exists()
            
            # Verify team documentation was created
            docs_dir = temp_repo_path / "docs" / "workflows"
            assert docs_dir.exists()
            assert (docs_dir / "team_workflow_guide.md").exists()
    
    def test_setup_team_command_selective_setup(self, temp_repo_path, git_repo):
        """Test the setup-team command with selective setup."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        git_repo.git_dir.mkdir()
        
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Run setup-team command with only GitHub templates
            result = runner.invoke(collaboration, ['setup-team', '--github'])
            
            assert result.exit_code == 0
            assert "Creating GitHub PR templates" in result.output
            
            # Verify only GitHub templates were created
            github_dir = temp_repo_path / ".github" / "pull_request_template"
            assert github_dir.exists()
            
            gitlab_dir = temp_repo_path / ".gitlab" / "merge_request_templates"
            assert not gitlab_dir.exists()
    
    def test_resolve_conflicts_command_no_conflicts(self, temp_repo_path, git_repo):
        """Test resolve-conflicts command when no conflicts exist."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        git_repo.git_dir.mkdir()
        
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Mock no conflicted files
            with patch('maya.core.conflict_resolution.ConflictResolutionManager.find_conflicted_files') as mock_find:
                mock_find.return_value = []
                
                result = runner.invoke(collaboration, ['resolve-conflicts'])
                
                assert result.exit_code == 0
                assert "No merge conflicts found" in result.output
    
    def test_resolve_conflicts_command_with_conflicts(self, temp_repo_path, git_repo):
        """Test resolve-conflicts command with actual conflicts."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        git_repo.git_dir.mkdir()
        
        # Create a conflicted file
        conflicted_file = temp_repo_path / "test_conflict.tex"
        conflict_content = """\\documentclass{article}
\\begin{document}

<<<<<<< HEAD
This is the original content.
=======
This is the modified content.
>>>>>>> feature-branch

\\end{document}"""
        conflicted_file.write_text(conflict_content)
        
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Mock conflicted files and resolution
            with patch('maya.core.conflict_resolution.ConflictResolutionManager.find_conflicted_files') as mock_find, \
                 patch('maya.core.conflict_resolution.ConflictResolutionManager.resolve_all_conflicts') as mock_resolve, \
                 patch('maya.core.conflict_resolution.ConflictResolutionManager.generate_conflict_report') as mock_report:
                
                mock_find.return_value = [conflicted_file]
                mock_resolve.return_value = {
                    str(conflicted_file): [Mock(confidence=0.9, manual_review_needed=False)]
                }
                mock_report.return_value = "Mock conflict report"
                
                result = runner.invoke(collaboration, ['resolve-conflicts', '--auto'])
                
                assert result.exit_code == 0
                assert "Found 1 conflicted files" in result.output
                assert "Resolving conflicts" in result.output
    
    def test_validate_hooks_command(self, temp_repo_path, git_repo):
        """Test validate-hooks command."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        git_repo.git_dir.mkdir()
        
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            result = runner.invoke(collaboration, ['validate-hooks'])
            
            assert result.exit_code == 0
            assert "Git Hook Status" in result.output
            assert "Pre-commit hook" in result.output
            assert "Commit-msg hook" in result.output
    
    def test_team_status_command(self, temp_repo_path, git_repo):
        """Test team-status command."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        git_repo.git_dir.mkdir()
        
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Mock Git status
            with patch('maya.core.git_integration.GitRepository.get_status') as mock_status:
                mock_status.return_value = Mock(
                    current_branch="main",
                    is_clean=True,
                    modified=[],
                    added=[],
                    untracked=[]
                )
                
                result = runner.invoke(collaboration, ['team-status'])
                
                assert result.exit_code == 0
                assert "Team Collaboration Status" in result.output
                assert "Collaboration Features" in result.output
                assert "Repository Status" in result.output
    
    def test_sync_team_command_clean_sync(self, temp_repo_path, git_repo):
        """Test sync-team command with clean sync."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        git_repo.git_dir.mkdir()
        
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Mock Git operations
            with patch('maya.core.git_integration.GitRepository.get_status') as mock_status, \
                 patch('maya.core.git_integration.GitRepository.pull') as mock_pull, \
                 patch('maya.core.git_integration.GitRepository.push') as mock_push:
                
                mock_status.return_value = Mock(
                    current_branch="main",
                    is_clean=True,
                    modified=[],
                    added=[],
                    untracked=[]
                )
                
                result = runner.invoke(collaboration, ['sync-team'])
                
                assert result.exit_code == 0
                assert "Synchronizing with team repository" in result.output
                assert "Team sync complete" in result.output
                
                # Verify Git operations were called
                mock_pull.assert_called_once()
                mock_push.assert_called_once()
    
    def test_sync_team_command_pull_only(self, temp_repo_path, git_repo):
        """Test sync-team command with pull-only option."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        git_repo.git_dir.mkdir()
        
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Mock Git operations
            with patch('maya.core.git_integration.GitRepository.get_status') as mock_status, \
                 patch('maya.core.git_integration.GitRepository.pull') as mock_pull, \
                 patch('maya.core.git_integration.GitRepository.push') as mock_push:
                
                mock_status.return_value = Mock(
                    current_branch="main",
                    is_clean=True,
                    modified=[],
                    added=[],
                    untracked=[]
                )
                
                result = runner.invoke(collaboration, ['sync-team', '--pull-only'])
                
                assert result.exit_code == 0
                assert "Synchronizing with team repository" in result.output
                
                # Verify only pull was called, not push
                mock_pull.assert_called_once()
                mock_push.assert_not_called()
    
    def test_collaboration_workflow_integration(self, temp_repo_path, git_repo):
        """Test complete collaboration workflow integration."""
        # Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        git_repo.git_dir.mkdir()
        
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Step 1: Set up team collaboration
            result = runner.invoke(collaboration, ['setup-team', '--github', '--hooks'])
            assert result.exit_code == 0
            
            # Step 2: Check team status
            with patch('maya.core.git_integration.GitRepository.get_status') as mock_status:
                mock_status.return_value = Mock(
                    current_branch="main",
                    is_clean=True,
                    modified=[],
                    added=[],
                    untracked=[]
                )
                
                result = runner.invoke(collaboration, ['team-status'])
                assert result.exit_code == 0
                assert "GitHub PR templates: ✅ Configured" in result.output
                assert "Git hooks: ✅ Installed" in result.output
            
            # Step 3: Validate hooks
            result = runner.invoke(collaboration, ['validate-hooks'])
            assert result.exit_code == 0
            assert "✅ Installed" in result.output
            
            # Step 4: Test sync (with mocked Git operations)
            with patch('maya.core.git_integration.GitRepository.get_status') as mock_status, \
                 patch('maya.core.git_integration.GitRepository.pull') as mock_pull, \
                 patch('maya.core.git_integration.GitRepository.push') as mock_push:
                
                mock_status.return_value = Mock(
                    current_branch="main",
                    is_clean=True,
                    modified=[],
                    added=[],
                    untracked=[]
                )
                
                result = runner.invoke(collaboration, ['sync-team'])
                assert result.exit_code == 0
                assert "Team sync complete" in result.output
    
    def test_error_handling_not_git_repo(self, temp_repo_path):
        """Test error handling when not in a Git repository."""
        runner = CliRunner()
        
        with runner.isolated_filesystem(temp_dir=str(temp_repo_path)):
            # Try to run collaboration commands without Git repo
            result = runner.invoke(collaboration, ['team-status'])
            assert result.exit_code == 0
            assert "Not a Git repository" in result.output
            
            result = runner.invoke(collaboration, ['resolve-conflicts'])
            assert result.exit_code == 0
            assert "Not a Git repository" in result.output
    
    def test_conflict_resolution_manager_integration(self, temp_repo_path):
        """Test integration with ConflictResolutionManager."""
        # Create a mock Git repository structure
        git_dir = temp_repo_path / ".git"
        git_dir.mkdir()
        
        # Create conflicted files
        conflicted_file = temp_repo_path / "canonical" / "test_001" / "problem.tex"
        conflicted_file.parent.mkdir(parents=True)
        
        conflict_content = """\\documentclass{article}
\\begin{document}

<<<<<<< HEAD
Original LaTeX content with equation:
$E = mc^2$
=======
Modified LaTeX content with equation:
$E = m c^{2}$
>>>>>>> feature-branch

\\end{document}"""
        conflicted_file.write_text(conflict_content)
        
        # Test conflict resolution manager
        manager = ConflictResolutionManager(temp_repo_path)
        
        # Mock Git command to return conflicted files
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                returncode=0,
                stdout=str(conflicted_file.relative_to(temp_repo_path))
            )
            
            conflicted_files = manager.find_conflicted_files()
            assert len(conflicted_files) == 1
            assert conflicted_files[0].name == "problem.tex"
        
        # Test conflict resolution
        resolutions = manager.resolve_file_conflicts(conflicted_file)
        assert len(resolutions) > 0
        
        # Verify resolution has appropriate confidence
        resolution = resolutions[0]
        assert hasattr(resolution, 'confidence')
        assert hasattr(resolution, 'resolved_content')
    
    def test_team_workflow_manager_integration(self, temp_repo_path):
        """Test integration with TeamWorkflowManager."""
        manager = TeamWorkflowManager(temp_repo_path)
        
        # Test documentation creation
        manager.create_all_documentation()
        
        # Verify documentation files were created
        docs_dir = temp_repo_path / "docs" / "workflows"
        assert docs_dir.exists()
        assert (docs_dir / "team_workflow_guide.md").exists()
        assert (docs_dir / "collaboration_guide.md").exists()
        assert (docs_dir / "review_guidelines.md").exists()
        assert (docs_dir / "conflict_resolution_guide.md").exists()
        
        # Verify examples were created
        examples_dir = temp_repo_path / "examples" / "workflows"
        assert examples_dir.exists()
        assert (examples_dir / "01_new_canonical_problem" / "README.md").exists()
        assert (examples_dir / "02_collaborative_development" / "README.md").exists()
        assert (examples_dir / "03_conflict_resolution" / "README.md").exists()
    
    def test_pr_template_manager_integration(self, temp_repo_path):
        """Test integration with PRTemplateManager."""
        manager = PRTemplateManager(temp_repo_path)
        
        # Test GitHub template creation
        manager.create_github_templates()
        
        github_dir = temp_repo_path / ".github" / "pull_request_template"
        assert github_dir.exists()
        assert (github_dir / "problem_review.md").exists()
        assert (github_dir / "new_canonical.md").exists()
        assert (github_dir / "derived_problem.md").exists()
        assert (github_dir / "variant_problem.md").exists()
        assert (github_dir / "bulk_changes.md").exists()
        
        # Test GitLab template creation
        manager.create_gitlab_templates()
        
        gitlab_dir = temp_repo_path / ".gitlab" / "merge_request_templates"
        assert gitlab_dir.exists()
        assert (gitlab_dir / "Problem_Review.md").exists()
        assert (gitlab_dir / "New_Canonical.md").exists()
        assert (gitlab_dir / "Derived_Problem.md").exists()
        assert (gitlab_dir / "Variant_Problem.md").exists()
        assert (gitlab_dir / "Bulk_Changes.md").exists()
    
    def test_git_hooks_manager_integration(self, temp_repo_path):
        """Test integration with GitHookManager."""
        # Create Git directory
        git_dir = temp_repo_path / ".git"
        git_dir.mkdir()
        
        manager = GitHookManager(temp_repo_path)
        
        # Test hook installation
        manager.install_hooks()
        
        hooks_dir = git_dir / "hooks"
        assert (hooks_dir / "pre-commit").exists()
        assert (hooks_dir / "commit-msg").exists()
        
        # Verify hooks are executable
        pre_commit_hook = hooks_dir / "pre-commit"
        assert pre_commit_hook.stat().st_mode & 0o111  # Check executable bits
        
        # Test hook validation
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            
            is_valid, errors = manager.validate_staged_files()
            assert is_valid
            assert len(errors) == 0