"""
Tests for the DeploymentManager class.

This module tests deployment management capabilities
for Maya web deployment features.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.web.deployment_manager import DeploymentManager, DeploymentManagerError


class TestDeploymentManager:
    """Test cases for DeploymentManager."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture
    def deployment_manager(self, temp_dir):
        """Create DeploymentManager instance for testing."""
        with patch('maya.core.web.deployment_manager.BaseWebDeploymentManager'):
            return DeploymentManager(repository_path=temp_dir)
    
    def test_initialization(self, temp_dir):
        """Test DeploymentManager initialization."""
        with patch('maya.core.web.deployment_manager.BaseWebDeploymentManager') as mock_base:
            manager = DeploymentManager(repository_path=temp_dir)
            
            assert manager.repository_path == temp_dir
            mock_base.assert_called_once_with(temp_dir)
    
    def test_deploy_to_github_pages_success(self, deployment_manager):
        """Test successful GitHub Pages deployment."""
        config = {"branch": "gh-pages", "domain": "example.com"}
        expected_result = {"status": "success", "url": "https://example.github.io"}
        
        deployment_manager.base_manager.deploy_to_github_pages = Mock(return_value=expected_result)
        
        result = deployment_manager.deploy_to_github_pages(config)
        
        assert result == expected_result
        deployment_manager.base_manager.deploy_to_github_pages.assert_called_once_with(config)
    
    def test_deploy_to_github_pages_error(self, deployment_manager):
        """Test GitHub Pages deployment with error."""
        config = {"branch": "gh-pages"}
        
        deployment_manager.base_manager.deploy_to_github_pages = Mock(
            side_effect=Exception("Deployment failed")
        )
        
        with pytest.raises(DeploymentManagerError, match="Unexpected error deploying to GitHub Pages"):
            deployment_manager.deploy_to_github_pages(config)
    
    def test_deploy_to_gitlab_pages_success(self, deployment_manager):
        """Test successful GitLab Pages deployment."""
        config = {"branch": "pages", "domain": "example.gitlab.io"}
        expected_result = {"status": "success", "url": "https://example.gitlab.io"}
        
        deployment_manager.base_manager.deploy_to_gitlab_pages = Mock(return_value=expected_result)
        
        result = deployment_manager.deploy_to_gitlab_pages(config)
        
        assert result == expected_result
        deployment_manager.base_manager.deploy_to_gitlab_pages.assert_called_once_with(config)
    
    def test_deploy_to_gitlab_pages_error(self, deployment_manager):
        """Test GitLab Pages deployment with error."""
        config = {"branch": "pages"}
        
        deployment_manager.base_manager.deploy_to_gitlab_pages = Mock(
            side_effect=Exception("Deployment failed")
        )
        
        with pytest.raises(DeploymentManagerError, match="Unexpected error deploying to GitLab Pages"):
            deployment_manager.deploy_to_gitlab_pages(config)
    
    def test_deploy_to_custom_server_success(self, deployment_manager):
        """Test successful custom server deployment."""
        config = {"host": "example.com", "path": "/var/www/html"}
        expected_result = {"status": "success", "deployed_files": 25}
        
        deployment_manager.base_manager.deploy_to_custom_server = Mock(return_value=expected_result)
        
        result = deployment_manager.deploy_to_custom_server(config)
        
        assert result == expected_result
        deployment_manager.base_manager.deploy_to_custom_server.assert_called_once_with(config)
    
    def test_deploy_to_custom_server_error(self, deployment_manager):
        """Test custom server deployment with error."""
        config = {"host": "example.com"}
        
        deployment_manager.base_manager.deploy_to_custom_server = Mock(
            side_effect=Exception("Server connection failed")
        )
        
        with pytest.raises(DeploymentManagerError, match="Unexpected error deploying to custom server"):
            deployment_manager.deploy_to_custom_server(config)
    
    def test_get_deployment_status_success(self, deployment_manager):
        """Test getting deployment status."""
        deployment_id = "deploy-123"
        expected_status = {"id": deployment_id, "status": "completed", "progress": 100}
        
        deployment_manager.base_manager.get_deployment_status = Mock(return_value=expected_status)
        
        status = deployment_manager.get_deployment_status(deployment_id)
        
        assert status == expected_status
        deployment_manager.base_manager.get_deployment_status.assert_called_once_with(deployment_id)
    
    def test_get_deployment_status_error(self, deployment_manager):
        """Test getting deployment status with error."""
        deployment_id = "deploy-123"
        
        deployment_manager.base_manager.get_deployment_status = Mock(
            side_effect=Exception("Status not found")
        )
        
        with pytest.raises(DeploymentManagerError, match="Unexpected error getting deployment status"):
            deployment_manager.get_deployment_status(deployment_id)
    
    def test_list_deployments_success(self, deployment_manager):
        """Test listing deployments."""
        expected_deployments = [
            {"id": "deploy-1", "status": "completed"},
            {"id": "deploy-2", "status": "in_progress"}
        ]
        
        deployment_manager.base_manager.list_deployments = Mock(return_value=expected_deployments)
        
        deployments = deployment_manager.list_deployments()
        
        assert deployments == expected_deployments
        deployment_manager.base_manager.list_deployments.assert_called_once()
    
    def test_list_deployments_error(self, deployment_manager):
        """Test listing deployments with error."""
        
        deployment_manager.base_manager.list_deployments = Mock(
            side_effect=Exception("List failed")
        )
        
        with pytest.raises(DeploymentManagerError, match="Unexpected error listing deployments"):
            deployment_manager.list_deployments()
    
    def test_rollback_deployment_success(self, deployment_manager):
        """Test deployment rollback."""
        deployment_id = "deploy-123"
        expected_result = {"status": "rolled_back", "previous_version": "v1.0"}
        
        deployment_manager.base_manager.rollback_deployment = Mock(return_value=expected_result)
        
        result = deployment_manager.rollback_deployment(deployment_id)
        
        assert result == expected_result
        deployment_manager.base_manager.rollback_deployment.assert_called_once_with(deployment_id)
    
    def test_rollback_deployment_error(self, deployment_manager):
        """Test deployment rollback with error."""
        deployment_id = "deploy-123"
        
        deployment_manager.base_manager.rollback_deployment = Mock(
            side_effect=Exception("Rollback failed")
        )
        
        with pytest.raises(DeploymentManagerError, match="Unexpected error rolling back deployment"):
            deployment_manager.rollback_deployment(deployment_id)
    
    def test_validate_deployment_config_success(self, deployment_manager):
        """Test deployment config validation."""
        config = {"platform": "github-pages", "branch": "gh-pages"}
        expected_result = {"valid": True, "errors": []}
        
        deployment_manager.base_manager.validate_deployment_config = Mock(return_value=expected_result)
        
        result = deployment_manager.validate_deployment_config(config)
        
        assert result == expected_result
        deployment_manager.base_manager.validate_deployment_config.assert_called_once_with(config)
    
    def test_validate_deployment_config_error(self, deployment_manager):
        """Test deployment config validation with error."""
        config = {"platform": "invalid"}
        
        deployment_manager.base_manager.validate_deployment_config = Mock(
            side_effect=Exception("Validation error")
        )
        
        result = deployment_manager.validate_deployment_config(config)
        
        assert result['valid'] is False
        assert len(result['errors']) == 1
        assert "Validation error" in result['errors'][0]
    
    def test_deployment_manager_error_inheritance(self):
        """Test DeploymentManagerError inheritance."""
        error = DeploymentManagerError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"
    
    def test_unexpected_error_handling(self, deployment_manager):
        """Test handling of unexpected errors."""
        config = {"platform": "github-pages"}
        
        deployment_manager.base_manager.deploy_to_github_pages = Mock(
            side_effect=RuntimeError("Unexpected error")
        )
        
        with pytest.raises(DeploymentManagerError, match="Unexpected error deploying to GitHub Pages"):
            deployment_manager.deploy_to_github_pages(config)
    
    def test_integration_workflow(self, deployment_manager):
        """Test complete deployment workflow."""
        # Test config validation
        config = {"platform": "github-pages", "branch": "gh-pages"}
        deployment_manager.base_manager.validate_deployment_config = Mock(
            return_value={"valid": True, "errors": []}
        )
        
        validation_result = deployment_manager.validate_deployment_config(config)
        assert validation_result['valid'] is True
        
        # Test deployment
        deployment_manager.base_manager.deploy_to_github_pages = Mock(
            return_value={"status": "success", "deployment_id": "deploy-123"}
        )
        
        deploy_result = deployment_manager.deploy_to_github_pages(config)
        assert deploy_result['status'] == "success"
        
        # Test status check
        deployment_manager.base_manager.get_deployment_status = Mock(
            return_value={"id": "deploy-123", "status": "completed"}
        )
        
        status = deployment_manager.get_deployment_status("deploy-123")
        assert status['status'] == "completed"