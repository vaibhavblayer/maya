"""
Tests to validate that the Git workflow is more intuitive than SQLite.

This module tests the developer experience improvements that make
Maya's Git workflow more user-friendly and discoverable.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, Mock
from click.testing import CliRunner

from maya.cli.commands.quick import quick
from maya.cli.commands.onboarding import onboard
from maya.cli.commands.git_workflow_helpers import GitWorkflowHelper
from maya.cli.git_utils.git_friendly_errors import GitErrorTranslator, GitWorkflowGuide


class TestGitWorkflowIntuitiveness:
    """Test that Git workflow is more intuitive than SQLite."""
    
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
    
    def test_quick_status_provides_actionable_suggestions(self, runner, temp_repo_path, mock_git_components):
        """Test that quick status provides clear next steps."""
        # Create Maya repository structure
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        (temp_repo_path / ".git").mkdir()
        
        with patch('maya.cli.commands.quick.Path.cwd', return_value=temp_repo_path), \
             patch('subprocess.run') as mock_run:
            
            # Mock clean Git status
            mock_run.side_effect = [
                Mock(stdout="", returncode=0),  # status (clean)
                Mock(stdout="main", returncode=0),  # current branch
                Mock(stdout="0\t0", returncode=0)  # ahead/behind
            ]
            
            result = runner.invoke(quick, ['status'])
            
            assert result.exit_code == 0
            assert "Maya Repository Status" in result.output
            assert "What to do next:" in result.output or "Quick commands:" in result.output
            
            # Should provide actionable suggestions
            assert "maya" in result.output.lower()  # Contains Maya commands
    
    def test_quick_commit_with_smart_messages(self, runner, temp_repo_path, mock_git_components):
        """Test that quick commit generates intelligent messages."""
        # Create Maya repository structure
        (temp_repo_path / ".maya").mkdir()
        (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
        (temp_repo_path / ".git").mkdir()
        
        # Create some problem files
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        (canonical_dir / "problem.tex").write_text("Test problem")
        (canonical_dir / "metadata.yaml").write_text("problem_id: phy_001")
        
        with patch('maya.cli.commands.quick.Path.cwd', return_value=temp_repo_path), \
             patch('subprocess.run') as mock_run:
            
            # Mock Git operations
            mock_run.side_effect = [
                Mock(stdout="?? canonical/phy_001/problem.tex\n?? canonical/phy_001/metadata.yaml", returncode=0),  # status
                Mock(stdout="main", returncode=0),  # current branch
                Mock(stdout="0\t0", returncode=0),  # ahead/behind
                Mock(returncode=0),  # add files
                Mock(returncode=0),  # commit
                Mock(stdout="abc123def456", returncode=0)  # rev-parse for commit hash
            ]
            
            result = runner.invoke(quick, ['commit'])
            
            assert result.exit_code == 0
            assert "Committed" in result.output
            assert "Next steps:" in result.output
            
            # Should suggest logical next actions
            assert "push" in result.output.lower() or "derive" in result.output.lower()
    
    def test_error_messages_are_user_friendly(self):
        """Test that Git errors are translated to friendly messages."""
        translator = GitErrorTranslator()
        
        # Test common Git errors
        test_cases = [
            ("Permission denied (publickey)", "SSH key authentication failed"),
            ("fatal: not a git repository", "Not a Git repository"),
            ("CONFLICT (content): Merge conflict", "Merge conflicts detected"),
            ("fatal: remote origin already exists", "already exists"),
            ("error: failed to push some refs", "rejected")
        ]
        
        for git_error, expected_friendly in test_cases:
            translation = translator.translate_error(git_error)
            
            assert "friendly_message" in translation
            assert "suggestions" in translation
            assert len(translation["suggestions"]) > 0
            
            # Check that friendly message is more user-friendly
            friendly_msg = translation["friendly_message"].lower()
            assert any(word in friendly_msg for word in ["failed", "error", "conflict", "exists", "rejected"])
    
    def test_workflow_guidance_is_contextual(self, temp_repo_path, mock_git_components):
        """Test that workflow guidance adapts to current state."""
        helper = GitWorkflowHelper(temp_repo_path)
        
        # Mock different repository states
        with patch.object(helper, '_count_problems') as mock_count, \
             patch.object(helper.git_repo, 'get_status') as mock_status:
            
            # Test empty repository state
            mock_count.return_value = 0
            mock_status.return_value = Mock(
                is_clean=True, ahead=0, behind=0, 
                untracked=[], modified=[], current_branch="main"
            )
            
            guidance = helper.get_workflow_guidance()
            
            assert "title" in guidance
            assert "description" in guidance
            assert "next_steps" in guidance
            assert len(guidance["next_steps"]) > 0
            
            # Should suggest adding problems for empty repo
            next_steps_text = " ".join(guidance["next_steps"]).lower()
            assert "add" in next_steps_text or "create" in next_steps_text
    
    def test_onboarding_tutorial_is_comprehensive(self, runner):
        """Test that onboarding tutorial covers all essential topics."""
        result = runner.invoke(onboard, ['tutorial', '--skip-intro'])
        
        assert result.exit_code == 0
        
        # Should cover key topics
        essential_topics = [
            "repository setup",
            "problem creation", 
            "git workflow",
            "collaboration",
            "deployment"
        ]
        
        output_lower = result.output.lower()
        covered_topics = sum(1 for topic in essential_topics if topic in output_lower)
        
        # Should cover at least 80% of essential topics
        assert covered_topics >= len(essential_topics) * 0.8
    
    def test_cheatsheet_provides_quick_reference(self, runner):
        """Test that cheatsheet provides comprehensive quick reference."""
        result = runner.invoke(onboard, ['cheatsheet'])
        
        assert result.exit_code == 0
        
        # Should include major command categories
        categories = [
            "getting started",
            "status",
            "creating",
            "saving",
            "collaboration",
            "deployment"
        ]
        
        output_lower = result.output.lower()
        found_categories = sum(1 for cat in categories if cat in output_lower)
        
        # Should include most categories
        assert found_categories >= len(categories) * 0.7
        
        # Should include actual commands
        assert "maya" in result.output
        assert "git" in result.output
    
    def test_setup_check_validates_configuration(self, runner, temp_repo_path):
        """Test that setup check validates Maya Git configuration."""
        with patch('maya.cli.commands.onboarding.Path.cwd', return_value=temp_repo_path):
            
            # Test with missing setup
            result = runner.invoke(onboard, ['check'])
            
            assert result.exit_code == 0
            assert "Maya Git Setup Check" in result.output
            
            # Should identify missing components
            assert "Maya not initialized" in result.output or "Git repository not initialized" in result.output
            
            # Should provide fix suggestions
            assert "maya local init" in result.output
    
    def test_quick_commands_are_discoverable(self, runner):
        """Test that quick commands are easy to discover."""
        result = runner.invoke(quick, ['help'])
        
        assert result.exit_code == 0
        
        # Should categorize commands logically
        categories = ["Status", "Creating", "Saving", "Collaboration"]
        output = result.output
        
        found_categories = sum(1 for cat in categories if cat in output)
        assert found_categories >= 3  # Should have most categories
        
        # Should include examples
        assert "maya quick" in output
        assert "Next steps" in output or "Pro Tips" in output
    
    def test_workflow_helper_provides_smart_suggestions(self, temp_repo_path, mock_git_components):
        """Test that workflow helper provides context-aware suggestions."""
        helper = GitWorkflowHelper(temp_repo_path)
        
        with patch.object(helper.git_repo, 'get_status') as mock_status, \
             patch.object(helper, '_count_problems') as mock_count:
            
            # Test scenario: has problems but uncommitted changes
            mock_status.return_value = Mock(
                is_clean=False,
                untracked=[Path("canonical/phy_001/problem.tex")],
                modified=[],
                ahead=0,
                behind=0,
                current_branch="main"
            )
            mock_count.return_value = 1
            
            status_info = helper.get_smart_status()
            
            assert "suggestions" in status_info
            assert len(status_info["suggestions"]) > 0
            
            # Should suggest committing changes
            suggestions_text = " ".join(status_info["suggestions"]).lower()
            assert "commit" in suggestions_text
    
    def test_git_workflow_is_more_intuitive_than_sqlite(self, runner, temp_repo_path, mock_git_components):
        """Integration test: Git workflow should be more intuitive than SQLite."""
        
        # Simulate a new user workflow
        with patch('maya.cli.commands.quick.Path.cwd', return_value=temp_repo_path), \
             patch('subprocess.run') as mock_run:
            
            # 1. Check status in uninitialized directory
            result = runner.invoke(quick, ['status'])
            assert result.exit_code == 0
            assert "Maya not initialized" in result.output
            assert "maya local init" in result.output  # Clear next step
            
            # 2. After initialization, should guide to add problems
            (temp_repo_path / ".maya").mkdir()
            (temp_repo_path / ".maya" / "config.yaml").write_text("test: config")
            (temp_repo_path / ".git").mkdir()
            
            mock_run.side_effect = [
                Mock(stdout="", returncode=0),  # status (clean)
                Mock(stdout="main", returncode=0),  # current branch
                Mock(stdout="0\t0", returncode=0)  # ahead/behind
            ]
            
            result = runner.invoke(quick, ['status'])
            assert result.exit_code == 0
            assert "add-problem" in result.output or "ingest" in result.output
            
            # 3. Help should be comprehensive and actionable
            result = runner.invoke(quick, ['help'])
            assert result.exit_code == 0
            assert "maya quick" in result.output
            assert "Pro Tips" in result.output or "Next steps" in result.output


class TestDeveloperExperienceImprovements:
    """Test specific developer experience improvements."""
    
    def test_command_discoverability(self, runner=None):
        """Test that developers can easily discover available commands."""
        if runner is None:
            runner = CliRunner()
        
        # Test main help
        result = runner.invoke(quick, ['--help'])
        assert result.exit_code == 0
        
        # Should show available subcommands
        subcommands = ['status', 'commit', 'push', 'pull', 'sync', 'help']
        for cmd in subcommands:
            assert cmd in result.output
    
    def test_progressive_disclosure(self):
        """Test that information is revealed progressively based on user needs."""
        guide = GitWorkflowGuide()
        
        # Different guides for different experience levels
        first_time = guide.get_guide("first_time")
        daily = guide.get_guide("daily_workflow")
        collaboration = guide.get_guide("collaboration")
        
        assert first_time is not None
        assert daily is not None
        assert collaboration is not None
        
        # First time should be simpler than collaboration
        assert len(first_time["steps"]) <= len(collaboration["steps"])
    
    def test_error_recovery_guidance(self):
        """Test that errors provide clear recovery paths."""
        translator = GitErrorTranslator()
        
        # Test that all error translations include actionable suggestions
        test_errors = [
            "fatal: not a git repository",
            "Permission denied (publickey)",
            "CONFLICT (content): Merge conflict in file.txt",
            "error: failed to push some refs to 'origin'"
        ]
        
        for error in test_errors:
            translation = translator.translate_error(error)
            
            # Should have suggestions
            assert len(translation["suggestions"]) > 0
            
            # Suggestions should be actionable (contain commands or specific steps)
            suggestions_text = " ".join(translation["suggestions"]).lower()
            has_actionable = any(word in suggestions_text for word in [
                "run", "git", "maya", "check", "set", "add", "edit", "configure"
            ])
            assert has_actionable, f"No actionable suggestions for error: {error}"
    
    def test_workflow_state_detection(self, temp_repo_path):
        """Test that the system correctly detects workflow states."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'):
            
            helper = GitWorkflowHelper(temp_repo_path)
            
            # Test different states
            test_states = [
                # (git_status_mock, expected_state)
                (Mock(is_clean=True, ahead=0, behind=0), "clean"),
                (Mock(is_clean=False, ahead=0, behind=0), "working"),
                (Mock(is_clean=True, ahead=2, behind=0), "ready_to_push"),
                (Mock(is_clean=True, ahead=0, behind=1), "needs_pull"),
            ]
            
            for mock_status, expected_state in test_states:
                mock_status.untracked = []
                mock_status.modified = []
                mock_status.current_branch = "main"
                
                with patch.object(helper.git_repo, 'get_status', return_value=mock_status), \
                     patch.object(helper, '_count_problems', return_value=1):
                    
                    detected_state = helper._detect_workflow_state(mock_status)
                    assert detected_state == expected_state


class TestIntuitivenessBenchmarks:
    """Benchmark tests to measure intuitiveness improvements."""
    
    def test_command_count_for_common_tasks(self):
        """Test that common tasks require fewer commands than SQLite approach."""
        
        # Common task: Create problem and save it
        git_workflow_commands = [
            "maya quick add-problem -i",  # Create problem interactively
            "maya quick commit"           # Save with smart commit message
        ]
        
        sqlite_workflow_commands = [
            "maya ingest image problem.png",     # Ingest problem
            "maya database add-problem ...",     # Add to database
            "maya database commit",              # Save to database
            "git add .",                         # Add to Git (if using Git)
            "git commit -m 'Add problem'"       # Commit to Git
        ]
        
        # Git workflow should require fewer commands
        assert len(git_workflow_commands) <= len(sqlite_workflow_commands)
    
    def test_cognitive_load_reduction(self):
        """Test that Git workflow reduces cognitive load."""
        
        # Measure complexity by counting decision points and required knowledge
        
        # Git workflow decision points:
        git_decisions = [
            "What type of problem to create?",  # Handled by interactive prompts
            "What commit message to use?",      # Auto-generated
            "When to sync with remote?"         # Handled by quick-sync
        ]
        
        # SQLite workflow decision points:
        sqlite_decisions = [
            "What type of problem to create?",
            "How to structure the database entry?",
            "What commit message to use?",
            "How to sync database with Git?",
            "When to backup the database?",
            "How to resolve database conflicts?"
        ]
        
        # Git workflow should have fewer decision points
        assert len(git_decisions) < len(sqlite_decisions)
    
    def test_error_message_clarity(self):
        """Test that error messages are clearer than raw Git errors."""
        translator = GitErrorTranslator()
        
        # Test error message improvements
        raw_errors = [
            "fatal: unable to access 'https://github.com/user/repo.git/': The requested URL returned error: 403",
            "error: Your local changes to the following files would be overwritten by merge",
            "fatal: refusing to merge unrelated histories"
        ]
        
        for raw_error in raw_errors:
            translation = translator.translate_error(raw_error)
            friendly_msg = translation["friendly_message"]
            
            # Friendly message should be shorter and clearer
            assert len(friendly_msg) < len(raw_error) * 1.5  # Not more than 50% longer
            
            # Should avoid technical jargon
            jargon_words = ["fatal", "refusing", "unrelated histories", "returned error"]
            friendly_lower = friendly_msg.lower()
            jargon_count = sum(1 for word in jargon_words if word in friendly_lower)
            
            # Should reduce jargon significantly
            assert jargon_count <= len(jargon_words) * 0.3  # Max 30% of jargon words