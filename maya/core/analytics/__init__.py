"""
Analytics module for Maya - Pure Git-based analytics and metrics.

This module provides analytics capabilities using Git history analysis,
performance metrics collection, and caching for efficient computation.
"""

# Analytics engines
from .git_analytics import GitAnalytics, GitAnalyticsError
from .metrics_collector import MetricsCollector, MetricsCollectorError, PerformanceMetric
from .cache_manager import AnalyticsCacheManager, AnalyticsCacheManagerError

# Analytics utilities
from .report_generator import ReportGenerator, ReportGeneratorError
from .performance_monitor import PerformanceMonitor, PerformanceMonitorError, PerformanceAlert

# Existing analytics functionality
from .analytics import (
    AnalyticsEngine,
    AnalyticsTimeframe,
    AnalyticsMetric,
    DifficultyStats
)
from .git_metrics import GitOperationProfiler
from .git_benchmark import GitBenchmark, BenchmarkResult
from .git_memory_optimizer import MemoryOptimizedGitRepository

__all__ = [
    # New modular interfaces
    'GitAnalytics',
    'MetricsCollector',
    'AnalyticsCacheManager',
    'ReportGenerator',
    'PerformanceMonitor',
    
    # Data structures
    'PerformanceMetric',
    'PerformanceAlert',
    
    # Exceptions
    'GitAnalyticsError',
    'MetricsCollectorError',
    'AnalyticsCacheManagerError',
    'ReportGeneratorError',
    'PerformanceMonitorError',
    
    # Existing functionality
    'AnalyticsEngine',
    'AnalyticsTimeframe',
    'AnalyticsMetric',
    'DifficultyStats',
    'GitOperationProfiler',
    'GitBenchmark',
    'BenchmarkResult',
    'MemoryOptimizedGitRepository'
]