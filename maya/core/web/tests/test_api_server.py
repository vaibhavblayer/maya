"""
Tests for the APIServer class.

This module tests API server capabilities
for Maya web deployment features.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.web.api_server import APIServer, APIServerError


class TestAPIServer:
    """Test cases for APIServer."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture
    def api_server(self, temp_dir):
        """Create APIServer instance for testing."""
        with patch('maya.core.web.rest_api.MayaRESTAPI'):
            return APIServer(repository_path=temp_dir)
    
    def test_initialization(self, temp_dir):
        """Test APIServer initialization."""
        with patch('maya.core.web.rest_api.MayaRESTAPI') as mock_rest_api:
            server = APIServer(repository_path=temp_dir)
            
            assert server.repository_path == temp_dir
            assert server.config == {}
            mock_rest_api.assert_called_once_with(temp_dir)
    
    def test_initialization_with_config(self, temp_dir):
        """Test initialization with custom config."""
        config = {"host": "0.0.0.0", "port": 9000}
        
        with patch('maya.core.web.rest_api.MayaRESTAPI'):
            server = APIServer(repository_path=temp_dir, config=config)
            
            assert server.config == config
    
    def test_start_server_success(self, api_server):
        """Test successful server start."""
        api_server.rest_api.start_server = Mock()
        
        api_server.start_server(host="localhost", port=8080)
        
        api_server.rest_api.start_server.assert_called_once_with(host="localhost", port=8080)
    
    def test_start_server_error(self, api_server):
        """Test server start with error."""
        from maya.core.web.rest_api import RESTAPIError
        api_server.rest_api.start_server = Mock(side_effect=RESTAPIError("Start failed"))
        
        with pytest.raises(APIServerError, match="Failed to start API server"):
            api_server.start_server()
    
    def test_stop_server_success(self, api_server):
        """Test successful server stop."""
        api_server.rest_api.stop_server = Mock()
        
        api_server.stop_server()
        
        api_server.rest_api.stop_server.assert_called_once()
    
    def test_stop_server_error(self, api_server):
        """Test server stop with error."""
        from maya.core.web.rest_api import RESTAPIError
        api_server.rest_api.stop_server = Mock(side_effect=RESTAPIError("Stop failed"))
        
        with pytest.raises(APIServerError, match="Failed to stop API server"):
            api_server.stop_server()
    
    def test_get_server_status_success(self, api_server):
        """Test getting server status."""
        expected_status = {"running": True, "port": 8000}
        api_server.rest_api.get_server_status = Mock(return_value=expected_status)
        
        status = api_server.get_server_status()
        
        assert status == expected_status
        api_server.rest_api.get_server_status.assert_called_once()
    
    def test_get_server_status_error(self, api_server):
        """Test getting server status with error."""
        from maya.core.web.rest_api import RESTAPIError
        api_server.rest_api.get_server_status = Mock(side_effect=RESTAPIError("Status failed"))
        
        with pytest.raises(APIServerError, match="Failed to get server status"):
            api_server.get_server_status()
    
    def test_configure_endpoints_success(self, api_server):
        """Test endpoint configuration."""
        endpoint_config = {"problems": "/api/problems", "subjects": "/api/subjects"}
        api_server.rest_api.configure_endpoints = Mock()
        
        api_server.configure_endpoints(endpoint_config)
        
        api_server.rest_api.configure_endpoints.assert_called_once_with(endpoint_config)
    
    def test_configure_endpoints_error(self, api_server):
        """Test endpoint configuration with error."""
        from maya.core.web.rest_api import RESTAPIError
        api_server.rest_api.configure_endpoints = Mock(side_effect=RESTAPIError("Config failed"))
        
        with pytest.raises(APIServerError, match="Failed to configure endpoints"):
            api_server.configure_endpoints({})
    
    def test_get_api_documentation_success(self, api_server):
        """Test getting API documentation."""
        expected_docs = {"title": "Maya API", "version": "1.0"}
        api_server.rest_api.get_api_documentation = Mock(return_value=expected_docs)
        
        docs = api_server.get_api_documentation()
        
        assert docs == expected_docs
        api_server.rest_api.get_api_documentation.assert_called_once()
    
    def test_get_api_documentation_error(self, api_server):
        """Test getting API documentation with error."""
        api_server.rest_api.get_api_documentation = Mock(side_effect=Exception("Docs failed"))
        
        docs = api_server.get_api_documentation()
        
        # Should return default documentation on error
        assert docs['title'] == 'Maya REST API'
        assert docs['version'] == '1.0'
        assert 'endpoints' in docs
    
    def test_api_server_error_inheritance(self):
        """Test APIServerError inheritance."""
        error = APIServerError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"