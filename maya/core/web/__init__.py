"""
Web module for Maya - Web deployment and API services.

This module handles static site generation, REST API servers,
web templates, and deployment tools for Maya repositories.
"""

# Web deployment
from .static_generator import StaticSiteGenerator, StaticSiteGeneratorError
from .api_server import APIServer, APIServerError
from .deployment_manager import DeploymentManager, DeploymentManagerError

# Web utilities
from .template_manager import WebTemplateManager, WebTemplateManagerError
from .asset_optimizer import WebAssetOptimizer, WebAssetOptimizerError

# Existing web functionality
from .web_deployment import WebDeploymentManager
from .rest_api import MayaRestAPI

__all__ = [
    # New modular interfaces
    'StaticSiteGenerator',
    'APIServer',
    'DeploymentManager',
    'WebTemplateManager',
    'WebAssetOptimizer',
    
    # Exceptions
    'StaticSiteGeneratorError',
    'APIServerError',
    'DeploymentManagerError',
    'WebTemplateManagerError',
    'WebAssetOptimizerError',
    
    # Existing functionality
    'WebDeploymentManager',
    'MayaRESTAPI',
    
    # Existing exceptions
    'WebDeploymentError',
    'RESTAPIError'
]