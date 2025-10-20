"""
API server for Maya web module.

This module provides REST API server capabilities,
wrapping existing REST API functionality.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional

# Import existing REST API functionality
from .rest_api import MayaRestAPI

logger = logging.getLogger(__name__)


class APIServerError(Exception):
    """Exception for API server operations."""
    pass


class APIServer:
    """
    API server for Maya web operations.
    
    Provides REST API server functionality for Maya repositories,
    wrapping the existing REST API implementation.
    """
    
    def __init__(self, repository_path: Path, config: Optional[Dict[str, Any]] = None):
        """
        Initialize API server.
        
        Args:
            repository_path: Path to the Maya repository
            config: Optional server configuration
        """
        self.repository_path = Path(repository_path)
        self.config = config or {}
        self.rest_api = MayaRESTAPI(repository_path)
        self.server = None
    
    def start_server(self, host: str = "localhost", port: int = 8000) -> None:
        """
        Start the API server.
        
        Args:
            host: Server host
            port: Server port
        """
        try:
            self.rest_api.start_server(host=host, port=port)
            logger.info(f"API server started on {host}:{port}")
            
        except RESTAPIError as e:
            raise APIServerError(f"Failed to start API server: {e}")
        except Exception as e:
            raise APIServerError(f"Unexpected error starting API server: {e}")
    
    def stop_server(self) -> None:
        """Stop the API server."""
        try:
            self.rest_api.stop_server()
            logger.info("API server stopped")
            
        except RESTAPIError as e:
            raise APIServerError(f"Failed to stop API server: {e}")
        except Exception as e:
            raise APIServerError(f"Unexpected error stopping API server: {e}")
    
    def get_server_status(self) -> Dict[str, Any]:
        """
        Get API server status.
        
        Returns:
            Dict: Server status information
        """
        try:
            return self.rest_api.get_server_status()
            
        except RESTAPIError as e:
            raise APIServerError(f"Failed to get server status: {e}")
        except Exception as e:
            raise APIServerError(f"Unexpected error getting server status: {e}")
    
    def configure_endpoints(self, endpoint_config: Dict[str, Any]) -> None:
        """
        Configure API endpoints.
        
        Args:
            endpoint_config: Endpoint configuration
        """
        try:
            self.rest_api.configure_endpoints(endpoint_config)
            logger.info("API endpoints configured")
            
        except RESTAPIError as e:
            raise APIServerError(f"Failed to configure endpoints: {e}")
        except Exception as e:
            raise APIServerError(f"Unexpected error configuring endpoints: {e}")
    
    def get_api_documentation(self) -> Dict[str, Any]:
        """
        Get API documentation.
        
        Returns:
            Dict: API documentation
        """
        try:
            return self.rest_api.get_api_documentation()
            
        except Exception as e:
            logger.warning(f"Failed to get API documentation: {e}")
            return {
                'title': 'Maya REST API',
                'version': '1.0',
                'description': 'REST API for Maya problem repository',
                'endpoints': []
            }