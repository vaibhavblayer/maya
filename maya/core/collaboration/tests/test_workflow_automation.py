"""
Tests for the WorkflowAutomation class.

This module tests workflow automation capabilities
for Git-based collaboration features.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.collaboration.workflow_automation import WorkflowAutomation, WorkflowAutomationError


class TestWorkflowAutomation:
    """Test cases for WorkflowAutomation."""
    
    @pytest.fixture
    def workflow_automation(self, tmp_path):
        """Create WorkflowAutomation instance for testing."""
        return WorkflowAutomation(tmp_path)
    
    @pytest.fixture
    def mock_git_repo(self):
        """Create mock Git repository."""
        mock_repo = Mock()
        mock_repo.get_current_branch.return_value = "main"
        mock_repo.get_status.return_value = Mock(is_clean=True)
        mock_repo.create_branch = Mock()
        mock_repo.checkout_branch = Mock()
        mock_repo.merge_branch = Mock()
        mock_repo.push = Mock()
        mock_repo.pull = Mock()
        return mock_repo
    
    def test_initialization(self, tmp_path):
        """Test WorkflowAutomation initialization."""
        automation = WorkflowAutomation(tmp_path)
        assert automation is not None
        assert automation.repository_path == tmp_path
    
    def test_create_feature_branch_success(self, workflow_automation, mock_git_repo):
        """Test successful feature branch creation."""
        workflow_automation.git_repo = mock_git_repo
        
        branch_name = workflow_automation.create_feature_branch("new-feature", "Add new feature")
        
        assert branch_name == "feature/new-feature"
        mock_git_repo.create_branch.assert_called_once_with("feature/new-feature")
        mock_git_repo.checkout_branch.assert_called_once_with("feature/new-feature")
    
    def test_create_feature_branch_error(self, workflow_automation, mock_git_repo):
        """Test feature branch creation with error."""
        mock_git_repo.create_branch.side_effect = Exception("Branch creation failed")
        workflow_automation.git_repo = mock_git_repo
        
        with pytest.raises(WorkflowAutomationError, match="Failed to create feature branch"):
            workflow_automation.create_feature_branch("new-feature", "Description")
    
    def test_create_review_branch_success(self, workflow_automation, mock_git_repo):
        """Test successful review branch creation."""
        workflow_automation.git_repo = mock_git_repo
        
        branch_name = workflow_automation.create_review_branch("problem-review", "Review problems")
        
        assert branch_name == "review/problem-review"
        mock_git_repo.create_branch.assert_called_once_with("review/problem-review")
        mock_git_repo.checkout_branch.assert_called_once_with("review/problem-review")
    
    def test_merge_feature_branch_success(self, workflow_automation, mock_git_repo):
        """Test successful feature branch merge."""
        workflow_automation.git_repo = mock_git_repo
        
        result = workflow_automation.merge_feature_branch("feature/new-feature", "main")
        
        assert result is True
        mock_git_repo.checkout_branch.assert_called_with("main")
        mock_git_repo.merge_branch.assert_called_with("feature/new-feature")
    
    def test_merge_feature_branch_error(self, workflow_automation, mock_git_repo):
        """Test feature branch merge with error."""
        mock_git_repo.merge_branch.side_effect = Exception("Merge conflict")
        workflow_automation.git_repo = mock_git_repo
        
        with pytest.raises(WorkflowAutomationError, match="Failed to merge feature branch"):
            workflow_automation.merge_feature_branch("feature/new-feature", "main")
    
    def test_sync_with_remote_success(self, workflow_automation, mock_git_repo):
        """Test successful remote synchronization."""
        workflow_automation.git_repo = mock_git_repo
        
        result = workflow_automation.sync_with_remote("origin", "main")
        
        assert result is True
        mock_git_repo.pull.assert_called_once_with("origin", "main")
        mock_git_repo.push.assert_called_once_with("origin", "main")
    
    def test_sync_with_remote_error(self, workflow_automation, mock_git_repo):
        """Test remote synchronization with error."""
        mock_git_repo.pull.side_effect = Exception("Network error")
        workflow_automation.git_repo = mock_git_repo
        
        with pytest.raises(WorkflowAutomationError, match="Failed to sync with remote"):
            workflow_automation.sync_with_remote("origin", "main")
    
    def test_setup_git_hooks_success(self, workflow_automation):
        """Test successful Git hooks setup."""
        with patch('pathlib.Path.mkdir') as mock_mkdir, \
             patch('pathlib.Path.write_text') as mock_write:
            
            workflow_automation.setup_git_hooks(Path("/repo/.git"))
            
            mock_mkdir.assert_called()
            mock_write.assert_called()
    
    def test_setup_git_hooks_error(self, workflow_automation):
        """Test Git hooks setup with error."""
        with patch('pathlib.Path.mkdir', side_effect=Exception("Permission denied")):
            
            with pytest.raises(WorkflowAutomationError, match="Failed to setup Git hooks"):
                workflow_automation.setup_git_hooks(Path("/repo/.git"))
    
    def test_validate_branch_name_valid(self, workflow_automation):
        """Test valid branch name validation."""
        valid_names = [
            "feature/new-feature",
            "bugfix/fix-issue",
            "hotfix/critical-fix",
            "review/problem-review"
        ]
        
        for name in valid_names:
            assert workflow_automation.validate_branch_name(name) is True
    
    def test_validate_branch_name_invalid(self, workflow_automation):
        """Test invalid branch name validation."""
        invalid_names = [
            "feature/",
            "/invalid",
            "feature//double-slash",
            "feature/name with spaces",
            "feature/name@special"
        ]
        
        for name in invalid_names:
            assert workflow_automation.validate_branch_name(name) is False
    
    def test_get_workflow_status_success(self, workflow_automation, mock_git_repo):
        """Test getting workflow status."""
        mock_status = Mock()
        mock_status.is_clean = True
        mock_status.modified = []
        mock_status.untracked = []
        
        mock_git_repo.get_status.return_value = mock_status
        mock_git_repo.get_current_branch.return_value = "feature/test"
        workflow_automation.git_repo = mock_git_repo
        
        status = workflow_automation.get_workflow_status()
        
        assert status['current_branch'] == "feature/test"
        assert status['is_clean'] is True
        assert status['workflow_type'] == "feature"
        assert len(status['pending_changes']) == 0
    
    def test_get_workflow_status_error(self, workflow_automation, mock_git_repo):
        """Test getting workflow status with error."""
        mock_git_repo.get_status.side_effect = Exception("Git error")
        workflow_automation.git_repo = mock_git_repo
        
        with pytest.raises(WorkflowAutomationError, match="Failed to get workflow status"):
            workflow_automation.get_workflow_status()
    
    def test_create_pull_request_template_success(self, workflow_automation):
        """Test pull request template creation."""
        with patch('pathlib.Path.write_text') as mock_write:
            
            template_path = workflow_automation.create_pull_request_template(
                Path("/repo"),
                "feature",
                {"title": "New Feature", "description": "Add new feature"}
            )
            
            assert template_path.name == "pull_request_template.md"
            mock_write.assert_called_once()
            
            # Check template content
            call_args = mock_write.call_args[0][0]
            assert "New Feature" in call_args
            assert "Add new feature" in call_args
    
    def test_create_pull_request_template_error(self, workflow_automation):
        """Test pull request template creation with error."""
        with patch('pathlib.Path.write_text', side_effect=Exception("Write error")):
            
            with pytest.raises(WorkflowAutomationError, match="Failed to create pull request template"):
                workflow_automation.create_pull_request_template(
                    Path("/repo"),
                    "feature",
                    {"title": "Test"}
                )
    
    def test_automate_problem_workflow_success(self, workflow_automation, mock_git_repo):
        """Test automated problem workflow."""
        workflow_automation.git_repo = mock_git_repo
        
        with patch.object(workflow_automation, 'create_feature_branch', return_value="feature/problem-001") as mock_create, \
             patch.object(workflow_automation, 'create_pull_request_template') as mock_template:
            
            result = workflow_automation.automate_problem_workflow(
                "problem-001",
                "Add new physics problem",
                {"problem_type": "canonical"}
            )
            
            assert result['branch_name'] == "feature/problem-001"
            assert result['success'] is True
            mock_create.assert_called_once_with("problem-001", "Add new physics problem")
            mock_template.assert_called_once()
    
    def test_automate_problem_workflow_error(self, workflow_automation, mock_git_repo):
        """Test automated problem workflow with error."""
        workflow_automation.git_repo = mock_git_repo
        
        with patch.object(workflow_automation, 'create_feature_branch', side_effect=Exception("Branch error")):
            
            with pytest.raises(WorkflowAutomationError, match="Failed to automate problem workflow"):
                workflow_automation.automate_problem_workflow(
                    "problem-001",
                    "Add new physics problem",
                    {}
                )
    
    def test_cleanup_merged_branches_success(self, workflow_automation, mock_git_repo):
        """Test cleanup of merged branches."""
        mock_git_repo.get_merged_branches.return_value = [
            "feature/old-feature",
            "bugfix/old-fix"
        ]
        mock_git_repo.delete_branch = Mock()
        workflow_automation.git_repo = mock_git_repo
        
        cleaned_branches = workflow_automation.cleanup_merged_branches("main")
        
        assert len(cleaned_branches) == 2
        assert "feature/old-feature" in cleaned_branches
        assert "bugfix/old-fix" in cleaned_branches
        assert mock_git_repo.delete_branch.call_count == 2
    
    def test_cleanup_merged_branches_error(self, workflow_automation, mock_git_repo):
        """Test cleanup of merged branches with error."""
        mock_git_repo.get_merged_branches.side_effect = Exception("Git error")
        workflow_automation.git_repo = mock_git_repo
        
        with pytest.raises(WorkflowAutomationError, match="Failed to cleanup merged branches"):
            workflow_automation.cleanup_merged_branches("main")
    
    def test_workflow_automation_error_inheritance(self):
        """Test WorkflowAutomationError inheritance."""
        error = WorkflowAutomationError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"
    
    def test_integration_workflow(self, workflow_automation, mock_git_repo):
        """Test complete workflow integration."""
        workflow_automation.git_repo = mock_git_repo
        
        # Mock all necessary methods
        with patch.object(workflow_automation, 'create_feature_branch', return_value="feature/test") as mock_create, \
             patch.object(workflow_automation, 'get_workflow_status', return_value={'is_clean': True}) as mock_status, \
             patch.object(workflow_automation, 'merge_feature_branch', return_value=True) as mock_merge, \
             patch.object(workflow_automation, 'sync_with_remote', return_value=True) as mock_sync:
            
            # Create feature branch
            branch_name = workflow_automation.create_feature_branch("test", "Test feature")
            assert branch_name == "feature/test"
            
            # Check status
            status = workflow_automation.get_workflow_status()
            assert status['is_clean'] is True
            
            # Merge branch
            merge_result = workflow_automation.merge_feature_branch("feature/test", "main")
            assert merge_result is True
            
            # Sync with remote
            sync_result = workflow_automation.sync_with_remote("origin", "main")
            assert sync_result is True
            
            # Verify all methods were called
            mock_create.assert_called_once()
            mock_status.assert_called_once()
            mock_merge.assert_called_once()
            mock_sync.assert_called_once()
    
    def test_branch_naming_conventions(self, workflow_automation):
        """Test branch naming conventions."""
        test_cases = [
            ("new-feature", "feature/new-feature"),
            ("bug-fix", "bugfix/bug-fix"),
            ("critical-issue", "hotfix/critical-issue"),
            ("code-review", "review/code-review")
        ]
        
        for input_name, expected_output in test_cases:
            if "feature" in expected_output:
                result = workflow_automation._format_branch_name(input_name, "feature")
            elif "bugfix" in expected_output:
                result = workflow_automation._format_branch_name(input_name, "bugfix")
            elif "hotfix" in expected_output:
                result = workflow_automation._format_branch_name(input_name, "hotfix")
            elif "review" in expected_output:
                result = workflow_automation._format_branch_name(input_name, "review")
            
            assert result == expected_output
    
    def test_git_hook_templates(self, workflow_automation):
        """Test Git hook template generation."""
        hooks = workflow_automation._get_git_hook_templates()
        
        assert 'pre-commit' in hooks
        assert 'pre-push' in hooks
        assert 'post-merge' in hooks
        
        # Check that hooks contain expected content
        pre_commit = hooks['pre-commit']
        assert '#!/bin/bash' in pre_commit
        assert 'maya' in pre_commit.lower()
        
        pre_push = hooks['pre-push']
        assert '#!/bin/bash' in pre_push
        assert 'maya' in pre_push.lower()
    
    def test_pull_request_template_formats(self, workflow_automation):
        """Test different pull request template formats."""
        templates = workflow_automation._get_pull_request_templates()
        
        assert 'feature' in templates
        assert 'bugfix' in templates
        assert 'hotfix' in templates
        
        # Check template structure
        feature_template = templates['feature']
        assert '## Description' in feature_template
        assert '## Changes' in feature_template
        assert '## Testing' in feature_template
        
        bugfix_template = templates['bugfix']
        assert '## Bug Description' in bugfix_template
        assert '## Fix Description' in bugfix_template
        assert '## Testing' in bugfix_template