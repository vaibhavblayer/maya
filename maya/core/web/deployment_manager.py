"""
Deployment manager for Maya web module.

This module provides deployment management capabilities,
coordinating web deployment processes.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

# Import existing web deployment functionality
from .web_deployment import WebDeploymentManager as BaseWebDeploymentManager

logger = logging.getLogger(__name__)


class DeploymentManagerError(Exception):
    """Exception for deployment manager operations."""
    pass


class DeploymentManager:
    """
    Deployment manager for Maya web operations.
    
    Provides coordination and management of web deployment processes,
    wrapping the existing web deployment functionality.
    """
    
    def __init__(self, repository_path: Path):
        """
        Initialize deployment manager.
        
        Args:
            repository_path: Path to the Maya repository
        """
        self.repository_path = Path(repository_path)
        self.base_manager = BaseWebDeploymentManager(repository_path)
    
    def deploy_to_github_pages(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deploy to GitHub Pages.
        
        Args:
            config: Deployment configuration
            
        Returns:
            Dict: Deployment results
        """
        try:
            return self.base_manager.deploy_to_github_pages(config)
            
        except Exception as e:
            raise DeploymentManagerError(f"Unexpected error deploying to GitHub Pages: {e}")
    
    def deploy_to_gitlab_pages(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deploy to GitLab Pages.
        
        Args:
            config: Deployment configuration
            
        Returns:
            Dict: Deployment results
        """
        try:
            return self.base_manager.deploy_to_gitlab_pages(config)
            
        except Exception as e:
            raise DeploymentManagerError(f"Unexpected error deploying to GitLab Pages: {e}")
    
    def deploy_to_custom_server(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deploy to custom server.
        
        Args:
            config: Deployment configuration
            
        Returns:
            Dict: Deployment results
        """
        try:
            return self.base_manager.deploy_to_custom_server(config)
            
        except Exception as e:
            raise DeploymentManagerError(f"Unexpected error deploying to custom server: {e}")
    
    def get_deployment_status(self, deployment_id: str) -> Dict[str, Any]:
        """
        Get deployment status.
        
        Args:
            deployment_id: Deployment identifier
            
        Returns:
            Dict: Deployment status
        """
        try:
            return self.base_manager.get_deployment_status(deployment_id)
            
        except Exception as e:
            raise DeploymentManagerError(f"Unexpected error getting deployment status: {e}")
    
    def list_deployments(self) -> List[Dict[str, Any]]:
        """
        List all deployments.
        
        Returns:
            List[Dict]: Deployment information
        """
        try:
            return self.base_manager.list_deployments()
            
        except Exception as e:
            raise DeploymentManagerError(f"Unexpected error listing deployments: {e}")
    
    def rollback_deployment(self, deployment_id: str) -> Dict[str, Any]:
        """
        Rollback a deployment.
        
        Args:
            deployment_id: Deployment identifier
            
        Returns:
            Dict: Rollback results
        """
        try:
            return self.base_manager.rollback_deployment(deployment_id)
            
        except Exception as e:
            raise DeploymentManagerError(f"Unexpected error rolling back deployment: {e}")
    
    def validate_deployment_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate deployment configuration.
        
        Args:
            config: Deployment configuration to validate
            
        Returns:
            Dict: Validation results
        """
        try:
            return self.base_manager.validate_deployment_config(config)
            
        except Exception as e:
            logger.warning(f"Failed to validate deployment config: {e}")
            return {
                'valid': False,
                'errors': [str(e)]
            }