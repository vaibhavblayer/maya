"""
Common test fixtures used across all test categories.
"""

import tempfile
import pytest
from pathlib import Path
from typing import Dict, Any, Generator


@pytest.fixture(scope="session")
def test_config() -> Dict[str, Any]:
    """Provide test configuration for all tests."""
    return {
        'timeout': {
            'unit': 30,      # 30 seconds for unit tests
            'integration': 120,  # 2 minutes for integration tests
            'system': 300,   # 5 minutes for system tests
            'performance': 600   # 10 minutes for performance tests
        },
        'parallel': {
            'unit': True,
            'integration': True,
            'system': False,     # System tests run sequentially
            'performance': False  # Performance tests run sequentially
        },
        'retry': {
            'flaky_tests': 3,    # Retry flaky tests 3 times
            'network_tests': 2   # Retry network-dependent tests 2 times
        }
    }


@pytest.fixture
def temp_directory() -> Generator[Path, None, None]:
    """Provide a temporary directory for tests."""
    temp_dir = Path(tempfile.mkdtemp())
    try:
        yield temp_dir
    finally:
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_maya_config() -> Dict[str, Any]:
    """Provide a mock Maya configuration for testing."""
    return {
        'project': {
            'name': 'test-project',
            'version': '1.0.0',
            'description': 'Test project for Maya'
        },
        'storage': {
            'type': 'git',
            'path': '.',
            'git': {
                'auto_commit': True,
                'commit_message_template': 'Maya: {action} {problem_id}'
            }
        },
        'templates': {
            'canonical': 'canonical_template.tex',
            'derived': {
                'mcq_single': 'mcq_single_template.tex',
                'mcq_multi': 'mcq_multi_template.tex',
                'integer': 'integer_template.tex',
                'subjective': 'subjective_template.tex'
            },
            'variant': 'variant_template.tex'
        },
        'ai': {
            'provider': 'openai',
            'model': 'gpt-4',
            'temperature': 0.7
        }
    }


@pytest.fixture
def mock_git_repo():
    """Provide a common mock Git repository for testing."""
    from unittest.mock import Mock
    
    mock_repo = Mock()
    mock_repo.init_repository.return_value = None
    mock_repo.add_files.return_value = None
    mock_repo.commit.return_value = "abc123def456"
    mock_repo.create_branch.return_value = None
    mock_repo.merge_branch.return_value = None
    mock_repo.push.return_value = None
    mock_repo.pull.return_value = None
    
    # Mock status
    mock_status = Mock()
    mock_status.modified = []
    mock_status.added = []
    mock_status.deleted = []
    mock_status.untracked = []
    mock_status.current_branch = "main"
    mock_status.is_clean = True
    mock_repo.get_status.return_value = mock_status
    
    # Mock history
    mock_repo.get_history.return_value = []
    
    return mock_repo


@pytest.fixture
def mock_git_components():
    """Provide common mock Git integration components."""
    from unittest.mock import patch, Mock
    
    with patch('maya.core.git_integration.GitLFS') as mock_lfs, \
         patch('maya.core.git_integration.GitSparse') as mock_sparse, \
         patch('maya.core.git_integration.GitRepository') as mock_repo_class:
        
        mock_lfs.return_value = Mock()
        mock_sparse.return_value = Mock()
        mock_repo_class.return_value = Mock()
        
        yield {
            'lfs': mock_lfs,
            'sparse': mock_sparse,
            'repository': mock_repo_class
        }