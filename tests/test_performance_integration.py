"""
Tests for performance monitoring and caching integration.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.git_cache import GitProblemCache, LRUCache, get_global_cache
from maya.core.git_metrics import PerformanceMonitor, get_global_monitor
from maya.core.git_benchmark import GitBenchmark
from maya.core.git_memory_optimizer import MemoryOptimizedGitRepository, MemoryStats


class TestGitProblemCache:
    """Test Git problem caching functionality."""
    
    def test_lru_cache_basic_operations(self):
        """Test basic LRU cache operations."""
        cache = LRUCache(max_size=3)
        
        # Test put and get
        from maya.core.git_cache import CacheEntry
        entry1 = CacheEntry(data={'test': 'data1'}, timestamp=1.0, access_count=1)
        cache.put('key1', entry1)
        
        retrieved = cache.get('key1')
        assert retrieved is not None
        assert retrieved.data == {'test': 'data1'}
        assert retrieved.access_count == 2  # Incremented on access
    
    def test_lru_cache_eviction(self):
        """Test LRU cache eviction when at capacity."""
        cache = LRUCache(max_size=2)
        
        from maya.core.git_cache import CacheEntry
        entry1 = CacheEntry(data={'test': 'data1'}, timestamp=1.0, access_count=1)
        entry2 = CacheEntry(data={'test': 'data2'}, timestamp=2.0, access_count=1)
        entry3 = CacheEntry(data={'test': 'data3'}, timestamp=3.0, access_count=1)
        
        cache.put('key1', entry1)
        cache.put('key2', entry2)
        cache.put('key3', entry3)  # Should evict key1
        
        assert cache.get('key1') is None
        assert cache.get('key2') is not None
        assert cache.get('key3') is not None
    
    def test_git_problem_cache_initialization(self):
        """Test GitProblemCache initialization."""
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_dir = Path(temp_dir) / 'cache'
            cache = GitProblemCache(
                cache_dir=cache_dir,
                memory_cache_size=100,
                default_ttl=1800.0
            )
            
            assert cache.cache_dir == cache_dir
            assert cache.memory_cache.max_size == 100
            assert cache.default_ttl == 1800.0
            assert cache_dir.exists()


class TestPerformanceMonitor:
    """Test performance monitoring functionality."""
    
    def test_monitor_initialization(self):
        """Test PerformanceMonitor initialization."""
        monitor = PerformanceMonitor(
            max_metrics_per_operation=500,
            enable_memory_tracking=True,
            enable_cpu_tracking=True
        )
        
        assert monitor.max_metrics_per_operation == 500
        assert monitor.enable_memory_tracking is True
        assert monitor.enable_cpu_tracking is True
        assert len(monitor.metrics) == 0
        assert len(monitor.active_operations) == 0
    
    def test_operation_monitoring(self):
        """Test basic operation monitoring."""
        monitor = PerformanceMonitor()
        
        # Start operation
        op_id = monitor.start_operation('test_operation', {'test': 'metadata'})
        assert op_id in monitor.active_operations
        
        # End operation
        metric = monitor.end_operation(op_id, success=True)
        assert metric.operation_name == 'test_operation'
        assert metric.success is True
        assert metric.duration >= 0
        assert op_id not in monitor.active_operations
        
        # Check metrics storage
        metrics = monitor.get_operation_metrics('test_operation')
        assert len(metrics) == 1
        assert metrics[0] == metric
    
    def test_aggregated_metrics(self):
        """Test aggregated metrics calculation."""
        monitor = PerformanceMonitor()
        
        # Add multiple operations
        for i in range(5):
            op_id = monitor.start_operation('test_op')
            monitor.end_operation(op_id, success=i < 4)  # 4 successful, 1 failed
        
        agg_metrics = monitor.get_aggregated_metrics('test_op')
        assert agg_metrics.count == 5
        assert agg_metrics.success_rate == 80.0  # 4/5 * 100
        assert agg_metrics.avg_duration >= 0


class TestGitBenchmark:
    """Test Git benchmarking functionality."""
    
    def test_benchmark_initialization(self):
        """Test GitBenchmark initialization."""
        benchmark = GitBenchmark()
        assert benchmark.monitor is not None
        assert len(benchmark.temp_repos) == 0
    
    def test_synthetic_latex_generation(self):
        """Test synthetic LaTeX content generation."""
        benchmark = GitBenchmark()
        
        latex_content = benchmark._generate_synthetic_latex('test_001')
        assert 'test_001' in latex_content
        assert '\\documentclass{article}' in latex_content
        assert '\\begin{document}' in latex_content
        assert '\\end{document}' in latex_content
    
    def test_synthetic_mcq_generation(self):
        """Test synthetic MCQ LaTeX generation."""
        benchmark = GitBenchmark()
        
        mcq_content = benchmark._generate_synthetic_mcq_latex('mcq_001')
        assert 'mcq_001' in mcq_content
        assert '\\begin{enumerate}' in mcq_content
        assert 'Option A' in mcq_content
        assert 'Answer:' in mcq_content


class TestMemoryOptimizer:
    """Test memory optimization functionality."""
    
    def test_memory_stats(self):
        """Test memory statistics collection."""
        stats = MemoryStats.current()
        
        assert stats.current_mb >= 0
        assert stats.available_mb >= 0
        assert 0 <= stats.percent_used <= 100
    
    def test_lazy_loader(self):
        """Test lazy loading functionality."""
        from maya.core.git_memory_optimizer import LazyLoader
        
        call_count = 0
        
        def expensive_operation():
            nonlocal call_count
            call_count += 1
            return {'expensive': 'data'}
        
        loader = LazyLoader(expensive_operation, cache_result=True)
        
        # Should not be loaded initially
        assert not loader.is_loaded()
        assert call_count == 0
        
        # First call should load
        result1 = loader()
        assert loader.is_loaded()
        assert call_count == 1
        assert result1 == {'expensive': 'data'}
        
        # Second call should use cache
        result2 = loader()
        assert call_count == 1  # Should not increment
        assert result2 == {'expensive': 'data'}
    
    def test_weak_value_cache(self):
        """Test weak reference cache."""
        from maya.core.git_memory_optimizer import WeakValueCache
        
        # Use a class that supports weak references
        class TestData:
            def __init__(self, data):
                self.data = data
            
            def __eq__(self, other):
                return isinstance(other, TestData) and self.data == other.data
        
        cache = WeakValueCache[TestData](max_size=10)
        
        # Create object and cache it
        test_data = TestData({'test': 'data'})
        cache.put('key1', test_data)
        
        # Should be retrievable
        retrieved = cache.get('key1')
        assert retrieved is not None
        assert retrieved == test_data
        
        # Clear reference and force garbage collection
        del test_data
        import gc
        gc.collect()
        
        # May or may not be collected depending on Python implementation
        # This test mainly ensures the cache doesn't crash


class TestGlobalInstances:
    """Test global cache and monitor instances."""
    
    def test_global_cache_singleton(self):
        """Test global cache singleton behavior."""
        cache1 = get_global_cache()
        cache2 = get_global_cache()
        
        assert cache1 is cache2
    
    def test_global_monitor_singleton(self):
        """Test global monitor singleton behavior."""
        monitor1 = get_global_monitor()
        monitor2 = get_global_monitor()
        
        assert monitor1 is monitor2


class TestIntegration:
    """Test integration between components."""
    
    def test_cache_and_monitor_integration(self):
        """Test that cache and monitor work together."""
        cache = get_global_cache()
        monitor = get_global_monitor()
        
        # Clear any existing data
        cache.clear_cache()
        monitor.clear_metrics()
        
        # Simulate some operations
        op_id = monitor.start_operation('cache_test')
        
        # Simulate cache operations
        initial_stats = cache.get_cache_stats()
        
        monitor.end_operation(op_id, success=True)
        
        # Verify both systems recorded the activity
        metrics = monitor.get_operation_metrics('cache_test')
        assert len(metrics) == 1
        
        final_stats = cache.get_cache_stats()
        # Stats structure should be consistent
        assert 'hits' in final_stats
        assert 'misses' in final_stats


if __name__ == '__main__':
    pytest.main([__file__])