"""
Static site generator for Maya web module.

This module provides static site generation capabilities,
wrapping existing web deployment functionality.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

# Import existing web deployment functionality
from .web_deployment import WebDeploymentManager

logger = logging.getLogger(__name__)


class StaticSiteGeneratorError(Exception):
    """Exception for static site generator operations."""
    pass


class StaticSiteGenerator:
    """
    Static site generator for Maya web operations.
    
    Provides generation of static websites from Maya repositories,
    wrapping the existing web deployment functionality.
    """
    
    def __init__(self, repository_path: Path):
        """
        Initialize static site generator.
        
        Args:
            repository_path: Path to the Maya repository
        """
        self.repository_path = Path(repository_path)
        self.deployment_manager = WebDeploymentManager(repository_path)
    
    def generate_site(self, output_path: Path, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Generate static site from repository.
        
        Args:
            output_path: Output directory for generated site
            config: Optional configuration for site generation
            
        Returns:
            Dict: Generation results
        """
        try:
            return self.deployment_manager.generate_static_site(output_path, config)
            
        except Exception as e:
            raise StaticSiteGeneratorError(f"Unexpected error generating static site: {e}")
    
    def generate_problem_pages(self, output_path: Path, 
                             problem_filter: Optional[Dict[str, Any]] = None) -> List[Path]:
        """
        Generate individual problem pages.
        
        Args:
            output_path: Output directory for problem pages
            problem_filter: Optional filter for problems to include
            
        Returns:
            List[Path]: Generated page paths
        """
        try:
            return self.deployment_manager.generate_problem_pages(output_path, problem_filter)
            
        except Exception as e:
            raise StaticSiteGeneratorError(f"Unexpected error generating problem pages: {e}")
    
    def generate_index_page(self, output_path: Path, 
                          template_config: Optional[Dict[str, Any]] = None) -> Path:
        """
        Generate main index page.
        
        Args:
            output_path: Output directory
            template_config: Optional template configuration
            
        Returns:
            Path: Generated index page path
        """
        try:
            return self.deployment_manager.generate_index_page(output_path, template_config)
            
        except Exception as e:
            raise StaticSiteGeneratorError(f"Unexpected error generating index page: {e}")
    
    def generate_api_data(self, output_path: Path) -> Dict[str, Path]:
        """
        Generate API data files for the static site.
        
        Args:
            output_path: Output directory for API data
            
        Returns:
            Dict[str, Path]: Generated API file paths
        """
        try:
            return self.deployment_manager.generate_api_data(output_path)
            
        except Exception as e:
            raise StaticSiteGeneratorError(f"Unexpected error generating API data: {e}")
    
    def optimize_assets(self, site_path: Path) -> Dict[str, Any]:
        """
        Optimize assets in the generated site.
        
        Args:
            site_path: Path to generated site
            
        Returns:
            Dict: Optimization results
        """
        try:
            return self.deployment_manager.optimize_assets(site_path)
            
        except Exception as e:
            raise StaticSiteGeneratorError(f"Unexpected error optimizing assets: {e}")
    
    def validate_site(self, site_path: Path) -> Dict[str, Any]:
        """
        Validate the generated static site.
        
        Args:
            site_path: Path to generated site
            
        Returns:
            Dict: Validation results
        """
        try:
            return self.deployment_manager.validate_site(site_path)
            
        except Exception as e:
            raise StaticSiteGeneratorError(f"Unexpected error validating site: {e}")
    
    def get_generation_config(self) -> Dict[str, Any]:
        """
        Get default configuration for site generation.
        
        Returns:
            Dict: Default configuration
        """
        try:
            return self.deployment_manager.get_default_config()
            
        except Exception as e:
            logger.warning(f"Failed to get generation config: {e}")
            return {
                'theme': 'default',
                'include_solutions': False,
                'enable_search': True,
                'generate_api': True
            }