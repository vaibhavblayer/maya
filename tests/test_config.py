"""
Test configuration and utilities for Maya testing infrastructure.

This module provides centralized test configuration, performance benchmarks,
and integration testing utilities for the modular architecture.
"""

import pytest
import os
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional
from unittest.mock import Mock, patch
import time
import psutil


class TestConfig:
    """Centralized test configuration."""
    
    # Performance thresholds
    PERFORMANCE_THRESHOLDS = {
        'storage': {
            'create_problem_max_time': 1.0,  # seconds
            'get_problem_max_time': 0.1,
            'list_problems_max_time': 0.5,
            'search_problems_max_time': 2.0
        },
        'content': {
            'template_generation_max_time': 0.5,
            'latex_compilation_max_time': 5.0,
            'template_rendering_max_time': 0.2
        },
        'analytics': {
            'overview_stats_max_time': 2.0,
            'subject_stats_max_time': 1.0,
            'report_generation_max_time': 5.0
        },
        'web': {
            'site_generation_max_time': 10.0,
            'page_generation_max_time': 1.0,
            'asset_optimization_max_time': 3.0
        }
    }
    
    # Memory usage limits (MB)
    MEMORY_LIMITS = {
        'base_memory_limit': 100,
        'peak_memory_limit': 500,
        'memory_per_problem_limit': 5
    }
    
    # Test data sizes
    TEST_DATA_SIZES = {
        'small': 10,
        'medium': 100,
        'large': 1000,
        'xlarge': 5000
    }
    
    # Module test coverage requirements
    COVERAGE_REQUIREMENTS = {
        'storage': 90,
        'content': 85,
        'analytics': 80,
        'collaboration': 75,
        'web': 80
    }


@pytest.fixture(scope="session")
def test_config():
    """Provide test configuration."""
    return TestConfig()


@pytest.fixture
def temp_workspace():
    """Create a temporary workspace for testing."""
    temp_dir = tempfile.mkdtemp(prefix="maya_test_")
    workspace_path = Path(temp_dir)
    
    try:
        # Create basic workspace structure
        (workspace_path / ".maya").mkdir()
        (workspace_path / "canonical").mkdir()
        (workspace_path / "derived").mkdir()
        (workspace_path / "variants").mkdir()
        
        yield workspace_path
    finally:
        shutil.rmtree(temp_dir)


@pytest.fixture
def performance_monitor():
    """Provide performance monitoring utilities."""
    return PerformanceMonitor()


class PerformanceMonitor:
    """Performance monitoring utilities for tests."""
    
    def __init__(self):
        self.measurements = []
    
    def time_operation(self, operation, *args, **kwargs):
        """Time an operation and record the measurement."""
        start_time = time.time()
        start_memory = self._get_memory_usage()
        
        try:
            result = operation(*args, **kwargs)
            success = True
            error = None
        except Exception as e:
            result = None
            success = False
            error = str(e)
        
        end_time = time.time()
        end_memory = self._get_memory_usage()
        
        measurement = {
            'operation': operation.__name__ if hasattr(operation, '__name__') else str(operation),
            'duration': end_time - start_time,
            'start_memory_mb': start_memory,
            'end_memory_mb': end_memory,
            'memory_delta_mb': end_memory - start_memory,
            'success': success,
            'error': error,
            'result': result
        }
        
        self.measurements.append(measurement)
        return measurement
    
    def benchmark_operation(self, operation, iterations: int = 10, *args, **kwargs):
        """Benchmark an operation over multiple iterations."""
        measurements = []
        
        for i in range(iterations):
            measurement = self.time_operation(operation, *args, **kwargs)
            measurements.append(measurement)
        
        durations = [m['duration'] for m in measurements if m['success']]
        memory_deltas = [m['memory_delta_mb'] for m in measurements if m['success']]
        
        if not durations:
            return {'error': 'All iterations failed'}
        
        return {
            'iterations': iterations,
            'successful_iterations': len(durations),
            'min_duration': min(durations),
            'max_duration': max(durations),
            'avg_duration': sum(durations) / len(durations),
            'total_duration': sum(durations),
            'min_memory_delta': min(memory_deltas) if memory_deltas else 0,
            'max_memory_delta': max(memory_deltas) if memory_deltas else 0,
            'avg_memory_delta': sum(memory_deltas) / len(memory_deltas) if memory_deltas else 0,
            'measurements': measurements
        }
    
    def assert_performance_threshold(self, measurement: Dict[str, Any], 
                                   max_duration: float, max_memory_mb: float = None):
        """Assert that a measurement meets performance thresholds."""
        assert measurement['success'], f"Operation failed: {measurement.get('error')}"
        assert measurement['duration'] <= max_duration, \
            f"Operation took {measurement['duration']:.3f}s, expected <= {max_duration}s"
        
        if max_memory_mb is not None:
            assert measurement['memory_delta_mb'] <= max_memory_mb, \
                f"Memory usage {measurement['memory_delta_mb']:.1f}MB, expected <= {max_memory_mb}MB"
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of all measurements."""
        if not self.measurements:
            return {'total_measurements': 0}
        
        successful = [m for m in self.measurements if m['success']]
        failed = [m for m in self.measurements if not m['success']]
        
        durations = [m['duration'] for m in successful]
        memory_deltas = [m['memory_delta_mb'] for m in successful]
        
        return {
            'total_measurements': len(self.measurements),
            'successful': len(successful),
            'failed': len(failed),
            'total_duration': sum(durations),
            'avg_duration': sum(durations) / len(durations) if durations else 0,
            'max_duration': max(durations) if durations else 0,
            'total_memory_delta': sum(memory_deltas),
            'avg_memory_delta': sum(memory_deltas) / len(memory_deltas) if memory_deltas else 0,
            'max_memory_delta': max(memory_deltas) if memory_deltas else 0
        }
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        try:
            process = psutil.Process()
            return process.memory_info().rss / 1024 / 1024
        except:
            return 0.0


class IntegrationTestUtils:
    """Utilities for integration testing across modules."""
    
    @staticmethod
    def create_full_problem_workflow(repository, template_engine, analytics):
        """Create a complete problem workflow for integration testing."""
        workflow_results = {}
        
        # Step 1: Create canonical problem
        problem_data = {
            'problem_id': 'integration_test_001',
            'subject': 'physics',
            'chapter': 'Mechanics',
            'topics': ['Kinematics'],
            'difficulty': 2,
            'tags': ['integration', 'test'],
            'latex_content': r'\begin{problem}Test problem\end{problem}'
        }
        
        canonical_id = repository.create_problem(problem_data)
        workflow_results['canonical_id'] = canonical_id
        
        # Step 2: Generate templates
        mcq_template = template_engine.generate_derived_template(canonical_id, 'mcq_single')
        workflow_results['mcq_template'] = mcq_template
        
        # Step 3: Create derived problem
        derived_data = {
            'form_type': 'mcq_single',
            'subject': 'physics',
            'latex_content': mcq_template
        }
        derived_id = repository.create_derived_problem(canonical_id, derived_data)
        workflow_results['derived_id'] = derived_id
        
        # Step 4: Create variant
        variant_data = {'strategy': 'numerical'}
        variant_id = repository.create_variant_problem(canonical_id, variant_data)
        workflow_results['variant_id'] = variant_id
        
        # Step 5: Generate analytics
        stats = analytics.get_problem_statistics()
        workflow_results['analytics'] = stats
        
        return workflow_results
    
    @staticmethod
    def validate_module_integration(storage_module, content_module, 
                                  analytics_module, web_module):
        """Validate integration between all modules."""
        integration_results = {
            'storage_content': False,
            'storage_analytics': False,
            'storage_web': False,
            'content_web': False,
            'analytics_web': False
        }
        
        try:
            # Test storage-content integration
            problem_data = {'problem_id': 'test', 'latex_content': 'test'}
            problem_id = storage_module.create_problem(problem_data)
            template = content_module.generate_canonical_template(problem_id)
            integration_results['storage_content'] = bool(template)
        except:
            pass
        
        try:
            # Test storage-analytics integration
            stats = analytics_module.get_problem_statistics()
            integration_results['storage_analytics'] = bool(stats)
        except:
            pass
        
        try:
            # Test storage-web integration
            site_result = web_module.generate_site()
            integration_results['storage_web'] = bool(site_result)
        except:
            pass
        
        return integration_results


@pytest.fixture
def integration_test_utils():
    """Provide integration test utilities."""
    return IntegrationTestUtils()


class MockFactory:
    """Factory for creating consistent mocks across modules."""
    
    @staticmethod
    def create_mock_repository():
        """Create a mock repository with standard behavior."""
        mock_repo = Mock()
        mock_repo.initialize.return_value = None
        mock_repo.create_problem.return_value = "test_problem_001"
        mock_repo.get_problem.return_value = {
            'problem_id': 'test_problem_001',
            'subject': 'physics',
            'latex_content': 'Test content'
        }
        mock_repo.list_problems.return_value = [
            {'problem_id': 'test_001', 'subject': 'physics'},
            {'problem_id': 'test_002', 'subject': 'mathematics'}
        ]
        mock_repo.update_problem.return_value = True
        mock_repo.delete_problem.return_value = True
        mock_repo.create_derived_problem.return_value = "test_problem_001_mcq"
        mock_repo.create_variant_problem.return_value = "test_problem_001_var_001"
        mock_repo.get_problem_relationships.return_value = {
            'derived': [], 'variants': [], 'parent': []
        }
        mock_repo.search_problems.return_value = []
        mock_repo.get_repository_status.return_value = {
            'initialized': True, 'problem_count': 2
        }
        return mock_repo
    
    @staticmethod
    def create_mock_template_engine():
        """Create a mock template engine with standard behavior."""
        mock_engine = Mock()
        mock_engine.generate_canonical_template.return_value = "Canonical template"
        mock_engine.generate_derived_template.return_value = "Derived template"
        mock_engine.generate_variant_template.return_value = "Variant template"
        mock_engine.render_template.return_value = "Rendered template"
        mock_engine.validate_template.return_value = {'valid': True, 'errors': []}
        mock_engine.get_available_templates.return_value = ['canonical', 'mcq', 'integer']
        return mock_engine
    
    @staticmethod
    def create_mock_analytics():
        """Create a mock analytics engine with standard behavior."""
        mock_analytics = Mock()
        mock_analytics.get_problem_statistics.return_value = {
            'total_problems': 100, 'canonical_problems': 60
        }
        mock_analytics.get_subject_distribution.return_value = {
            'physics': 45, 'mathematics': 35, 'chemistry': 20
        }
        mock_analytics.get_difficulty_distribution.return_value = {
            1: 20, 2: 40, 3: 30, 4: 10
        }
        mock_analytics.generate_analytics_report.return_value = {
            'generated_at': '2024-01-15T10:00:00Z',
            'problem_statistics': {'total_problems': 100}
        }
        return mock_analytics
    
    @staticmethod
    def create_mock_web_generator():
        """Create a mock web generator with standard behavior."""
        mock_generator = Mock()
        mock_generator.generate_site.return_value = True
        mock_generator.set_output_path.return_value = None
        mock_generator.get_site_statistics.return_value = {
            'total_problems': 100, 'total_files': 250
        }
        return mock_generator


@pytest.fixture
def mock_factory():
    """Provide mock factory."""
    return MockFactory()


class TestDataManager:
    """Manager for test data creation and cleanup."""
    
    def __init__(self):
        self.created_files = []
        self.created_directories = []
    
    def create_test_file(self, path: Path, content: str = "test content"):
        """Create a test file and track it for cleanup."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
        self.created_files.append(path)
        return path
    
    def create_test_directory(self, path: Path):
        """Create a test directory and track it for cleanup."""
        path.mkdir(parents=True, exist_ok=True)
        self.created_directories.append(path)
        return path
    
    def cleanup(self):
        """Clean up all created test files and directories."""
        for file_path in self.created_files:
            try:
                if file_path.exists():
                    file_path.unlink()
            except:
                pass
        
        for dir_path in sorted(self.created_directories, key=lambda p: len(str(p)), reverse=True):
            try:
                if dir_path.exists() and dir_path.is_dir():
                    dir_path.rmdir()
            except:
                pass
        
        self.created_files.clear()
        self.created_directories.clear()


@pytest.fixture
def test_data_manager():
    """Provide test data manager with automatic cleanup."""
    manager = TestDataManager()
    yield manager
    manager.cleanup()


# Performance test markers
pytest.mark.performance = pytest.mark.mark("performance")
pytest.mark.integration = pytest.mark.mark("integration")
pytest.mark.slow = pytest.mark.mark("slow")

# Module-specific markers
pytest.mark.storage = pytest.mark.mark("storage")
pytest.mark.content = pytest.mark.mark("content")
pytest.mark.analytics = pytest.mark.mark("analytics")
pytest.mark.collaboration = pytest.mark.mark("collaboration")
pytest.mark.web = pytest.mark.mark("web")


def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "performance: mark test as performance test")
    config.addinivalue_line("markers", "integration: mark test as integration test")
    config.addinivalue_line("markers", "slow: mark test as slow running")
    config.addinivalue_line("markers", "storage: mark test as storage module test")
    config.addinivalue_line("markers", "content: mark test as content module test")
    config.addinivalue_line("markers", "analytics: mark test as analytics module test")
    config.addinivalue_line("markers", "collaboration: mark test as collaboration module test")
    config.addinivalue_line("markers", "web: mark test as web module test")


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers based on test location."""
    for item in items:
        # Add module markers based on test file location
        if "storage" in str(item.fspath):
            item.add_marker(pytest.mark.storage)
        elif "content" in str(item.fspath):
            item.add_marker(pytest.mark.content)
        elif "analytics" in str(item.fspath):
            item.add_marker(pytest.mark.analytics)
        elif "collaboration" in str(item.fspath):
            item.add_marker(pytest.mark.collaboration)
        elif "web" in str(item.fspath):
            item.add_marker(pytest.mark.web)
        
        # Add performance marker for performance tests
        if "performance" in item.name.lower() or "benchmark" in item.name.lower():
            item.add_marker(pytest.mark.performance)
        
        # Add integration marker for integration tests
        if "integration" in item.name.lower():
            item.add_marker(pytest.mark.integration)
        
        # Add slow marker for tests that might take longer
        if any(keyword in item.name.lower() for keyword in ["large", "stress", "load"]):
            item.add_marker(pytest.mark.slow)