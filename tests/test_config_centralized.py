"""
Centralized test configuration and utilities for Maya test suite.

This module provides shared test configuration, fixtures, and utilities
that can be used across all test categories (unit, integration, system).
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Generator
from unittest.mock import Mock, patch

# Test configuration
TEST_CONFIG = {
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


@pytest.fixture(scope="session")
def test_config() -> Dict[str, Any]:
    """Provide test configuration for all tests."""
    return TEST_CONFIG


@pytest.fixture
def temp_directory() -> Generator[Path, None, None]:
    """Provide a temporary directory for tests."""
    temp_dir = Path(tempfile.mkdtemp())
    try:
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_git_repo(temp_directory: Path) -> Path:
    """Create a mock Git repository structure for testing."""
    repo_dir = temp_directory / 'test_repo'
    repo_dir.mkdir()
    
    # Create .git directory
    git_dir = repo_dir / '.git'
    git_dir.mkdir()
    
    # Create Maya directory structure
    maya_dir = repo_dir / '.maya'
    maya_dir.mkdir()
    
    canonical_dir = repo_dir / 'canonical'
    canonical_dir.mkdir()
    
    derived_dir = repo_dir / 'derived'
    derived_dir.mkdir()
    
    variants_dir = repo_dir / 'variants'
    variants_dir.mkdir()
    
    return repo_dir


@pytest.fixture
def sample_problem_data() -> Dict[str, Any]:
    """Provide sample problem data for testing."""
    return {
        'problem_id': 'test_001',
        'subject': 'physics',
        'chapter': 'mechanics',
        'topics': ['kinematics', 'dynamics'],
        'difficulty': 3,
        'tags': ['conceptual'],
        'status': 'draft',
        'created_at': '2024-01-01T00:00:00Z',
        'created_by': 'test_user'
    }


@pytest.fixture
def mock_database_interface():
    """Provide a mock database interface for testing."""
    mock_db = Mock()
    
    # Configure common mock methods
    mock_db.get_problem_data.return_value = None
    mock_db.upsert_problem_metadata.return_value = True
    mock_db.upsert_content_section.return_value = True
    mock_db.upsert_relationship.return_value = True
    mock_db.get_unresolved_conflicts.return_value = []
    mock_db.record_sync_conflict.return_value = True
    mock_db.clear_all_data.return_value = True
    
    return mock_db


class TestCategories:
    """Test category markers for organizing tests."""
    
    UNIT = pytest.mark.unit
    INTEGRATION = pytest.mark.integration
    SYSTEM = pytest.mark.system
    PERFORMANCE = pytest.mark.performance
    SLOW = pytest.mark.slow
    FLAKY = pytest.mark.flaky
    NETWORK = pytest.mark.network


class TestUtils:
    """Utility functions for tests."""
    
    @staticmethod
    def create_test_file(directory: Path, filename: str, content: str) -> Path:
        """Create a test file with specified content."""
        file_path = directory / filename
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w') as f:
            f.write(content)
        return file_path
    
    @staticmethod
    def create_problem_structure(base_dir: Path, problem_id: str, 
                               problem_type: str = 'canonical') -> Path:
        """Create a complete problem directory structure."""
        problem_dir = base_dir / problem_type / problem_id
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Create metadata.yaml
        metadata_content = f"""
problem_id: {problem_id}
subject: physics
chapter: test_chapter
topics: [test_topic]
difficulty: 2
tags: [test]
status: draft
"""
        TestUtils.create_test_file(problem_dir, 'metadata.yaml', metadata_content.strip())
        
        # Create problem.tex
        problem_content = r"""
\documentclass{article}
\begin{document}
Test problem with $E = mc^2$.
\end{document}
"""
        TestUtils.create_test_file(problem_dir, 'problem.tex', problem_content.strip())
        
        # Create solution.tex
        solution_content = r"""
\documentclass{article}
\begin{document}
Test solution with $F = ma$.
\end{document}
"""
        TestUtils.create_test_file(problem_dir, 'solution.tex', solution_content.strip())
        
        return problem_dir
    
    @staticmethod
    def assert_file_exists(file_path: Path, message: str = None):
        """Assert that a file exists with optional custom message."""
        if message is None:
            message = f"Expected file to exist: {file_path}"
        assert file_path.exists(), message
    
    @staticmethod
    def assert_directory_structure(base_dir: Path, expected_structure: Dict[str, Any]):
        """Assert that directory structure matches expected structure."""
        for name, content in expected_structure.items():
            path = base_dir / name
            
            if isinstance(content, dict):
                # It's a directory
                assert path.is_dir(), f"Expected directory: {path}"
                TestUtils.assert_directory_structure(path, content)
            else:
                # It's a file
                assert path.is_file(), f"Expected file: {path}"
                if content is not None:
                    # Check file content
                    with open(path, 'r') as f:
                        actual_content = f.read()
                    assert content in actual_content, f"Expected content not found in {path}"


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests")
    config.addinivalue_line("markers", "system: System/E2E tests")
    config.addinivalue_line("markers", "performance: Performance tests")
    config.addinivalue_line("markers", "slow: Slow tests (may be skipped)")
    config.addinivalue_line("markers", "flaky: Flaky tests (may be retried)")
    config.addinivalue_line("markers", "network: Tests requiring network access")


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on file paths."""
    for item in items:
        # Add markers based on test file location
        test_file = Path(item.fspath)
        
        # Add category markers based on file name patterns
        if 'unit' in test_file.name or test_file.parent.name == 'tests':
            item.add_marker(pytest.mark.unit)
        elif 'integration' in test_file.name:
            item.add_marker(pytest.mark.integration)
        elif 'system' in test_file.name or 'e2e' in test_file.name:
            item.add_marker(pytest.mark.system)
        elif 'performance' in test_file.name:
            item.add_marker(pytest.mark.performance)
        
        # Add slow marker for known slow tests
        if any(pattern in test_file.name for pattern in ['full_system', 'performance', 'e2e']):
            item.add_marker(pytest.mark.slow)
        
        # Add network marker for tests that require network
        if any(pattern in test_file.name for pattern in ['web_deployment', 'collaboration']):
            item.add_marker(pytest.mark.network)


# Test execution hooks
@pytest.fixture(autouse=True)
def test_execution_timer(request):
    """Automatically time all tests and warn about slow ones."""
    import time
    
    start_time = time.time()
    yield
    duration = time.time() - start_time
    
    # Get test category
    markers = [mark.name for mark in request.node.iter_markers()]
    
    # Check against thresholds
    thresholds = TEST_CONFIG['timeout']
    
    if 'unit' in markers and duration > thresholds['unit']:
        pytest.warns(UserWarning, f"Unit test took {duration:.2f}s (threshold: {thresholds['unit']}s)")
    elif 'integration' in markers and duration > thresholds['integration']:
        pytest.warns(UserWarning, f"Integration test took {duration:.2f}s (threshold: {thresholds['integration']}s)")


# Custom assertions
def assert_test_passes(test_function, *args, **kwargs):
    """Assert that a test function passes without raising exceptions."""
    try:
        result = test_function(*args, **kwargs)
        return result
    except Exception as e:
        pytest.fail(f"Test function {test_function.__name__} failed: {e}")


def assert_async_test_passes(async_test_function, *args, **kwargs):
    """Assert that an async test function passes without raising exceptions."""
    import asyncio
    
    try:
        if asyncio.iscoroutinefunction(async_test_function):
            result = asyncio.run(async_test_function(*args, **kwargs))
        else:
            result = async_test_function(*args, **kwargs)
        return result
    except Exception as e:
        pytest.fail(f"Async test function {async_test_function.__name__} failed: {e}")


# Export commonly used items
__all__ = [
    'TEST_CONFIG',
    'TestCategories',
    'TestUtils',
    'assert_test_passes',
    'assert_async_test_passes'
]