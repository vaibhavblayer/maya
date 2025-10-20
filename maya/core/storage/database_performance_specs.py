"""
Database Performance Enhancement Specifications and Benchmarks

This module defines performance specifications, benchmarks, and optimization
strategies for the optional database layer in Maya's Git-native storage system.

Key Performance Goals:
1. Sub-second search response times for large repositories
2. Real-time analytics computation and caching
3. Efficient relationship graph traversal
4. Minimal memory footprint and resource usage
5. Graceful performance scaling with repository size
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from enum import Enum
from datetime import datetime, timedelta
import asyncio


class PerformanceCategory(Enum):
    """Categories of performance metrics."""
    SEARCH = "search"
    ANALYTICS = "analytics"
    SYNC = "sync"
    MEMORY = "memory"
    STORAGE = "storage"
    NETWORK = "network"


class PerformanceTier(Enum):
    """Performance tiers based on repository size."""
    SMALL = "small"      # < 100 problems
    MEDIUM = "medium"    # 100-1000 problems
    LARGE = "large"      # 1000-10000 problems
    ENTERPRISE = "enterprise"  # > 10000 problems


@dataclass
class PerformanceTarget:
    """Defines a performance target with acceptable ranges."""
    metric_name: str
    category: PerformanceCategory
    target_value: float
    unit: str
    acceptable_range: tuple  # (min, max) acceptable values
    measurement_method: str
    tier: PerformanceTier = PerformanceTier.MEDIUM


@dataclass
class BenchmarkResult:
    """Result of a performance benchmark test."""
    benchmark_name: str
    category: PerformanceCategory
    measured_value: float
    unit: str
    target_value: float
    meets_target: bool
    timestamp: datetime
    test_conditions: Dict[str, Any] = field(default_factory=dict)
    additional_metrics: Dict[str, float] = field(default_factory=dict)


class DatabasePerformanceSpecs:
    """
    Comprehensive performance specifications for the database layer.
    
    This class defines all performance targets, benchmarks, and optimization
    strategies for the optional database enhancement.
    """
    
    # Search Performance Targets
    SEARCH_TARGETS = [
        PerformanceTarget(
            metric_name="simple_search_response_time",
            category=PerformanceCategory.SEARCH,
            target_value=200,  # milliseconds
            unit="ms",
            acceptable_range=(50, 500),
            measurement_method="average_response_time_over_100_queries",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="complex_search_response_time",
            category=PerformanceCategory.SEARCH,
            target_value=800,  # milliseconds
            unit="ms",
            acceptable_range=(200, 2000),
            measurement_method="average_response_time_complex_queries",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="search_throughput",
            category=PerformanceCategory.SEARCH,
            target_value=100,  # queries per second
            unit="qps",
            acceptable_range=(50, 1000),
            measurement_method="concurrent_search_load_test",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="search_index_build_time",
            category=PerformanceCategory.SEARCH,
            target_value=30,  # seconds per 1000 problems
            unit="s/1k_problems",
            acceptable_range=(10, 120),
            measurement_method="full_index_rebuild_timing",
            tier=PerformanceTier.MEDIUM
        )
    ]
    
    # Analytics Performance Targets
    ANALYTICS_TARGETS = [
        PerformanceTarget(
            metric_name="simple_analytics_query",
            category=PerformanceCategory.ANALYTICS,
            target_value=500,  # milliseconds
            unit="ms",
            acceptable_range=(100, 2000),
            measurement_method="subject_distribution_query_time",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="complex_analytics_query",
            category=PerformanceCategory.ANALYTICS,
            target_value=2000,  # milliseconds
            unit="ms",
            acceptable_range=(500, 10000),
            measurement_method="relationship_analysis_query_time",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="analytics_cache_hit_rate",
            category=PerformanceCategory.ANALYTICS,
            target_value=0.8,  # 80% hit rate
            unit="ratio",
            acceptable_range=(0.6, 1.0),
            measurement_method="cache_hit_rate_over_1000_queries",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="analytics_cache_build_time",
            category=PerformanceCategory.ANALYTICS,
            target_value=60,  # seconds per 1000 problems
            unit="s/1k_problems",
            acceptable_range=(20, 300),
            measurement_method="full_analytics_cache_rebuild",
            tier=PerformanceTier.MEDIUM
        )
    ]
    
    # Sync Performance Targets
    SYNC_TARGETS = [
        PerformanceTarget(
            metric_name="incremental_sync_time",
            category=PerformanceCategory.SYNC,
            target_value=1000,  # milliseconds
            unit="ms",
            acceptable_range=(200, 5000),
            measurement_method="single_problem_sync_time",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="full_sync_time",
            category=PerformanceCategory.SYNC,
            target_value=30,  # seconds per 1000 problems
            unit="s/1k_problems",
            acceptable_range=(10, 120),
            measurement_method="complete_repository_sync_time",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="sync_throughput",
            category=PerformanceCategory.SYNC,
            target_value=50,  # problems per second
            unit="problems/s",
            acceptable_range=(10, 200),
            measurement_method="batch_sync_throughput_test",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="sync_latency",
            category=PerformanceCategory.SYNC,
            target_value=5,  # seconds from Git change to database update
            unit="s",
            acceptable_range=(1, 30),
            measurement_method="git_commit_to_database_latency",
            tier=PerformanceTier.MEDIUM
        )
    ]
    
    # Memory Performance Targets
    MEMORY_TARGETS = [
        PerformanceTarget(
            metric_name="peak_memory_usage",
            category=PerformanceCategory.MEMORY,
            target_value=500,  # MB
            unit="MB",
            acceptable_range=(100, 2000),
            measurement_method="peak_memory_during_operations",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="memory_per_problem",
            category=PerformanceCategory.MEMORY,
            target_value=0.5,  # MB per problem
            unit="MB/problem",
            acceptable_range=(0.1, 2.0),
            measurement_method="memory_usage_scaling_test",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="cache_memory_efficiency",
            category=PerformanceCategory.MEMORY,
            target_value=0.1,  # Cache size as ratio of total data
            unit="ratio",
            acceptable_range=(0.05, 0.3),
            measurement_method="cache_to_data_size_ratio",
            tier=PerformanceTier.MEDIUM
        )
    ]
    
    # Storage Performance Targets
    STORAGE_TARGETS = [
        PerformanceTarget(
            metric_name="database_size_efficiency",
            category=PerformanceCategory.STORAGE,
            target_value=1.5,  # Database size as ratio of Git repository size
            unit="ratio",
            acceptable_range=(1.0, 3.0),
            measurement_method="database_to_git_size_ratio",
            tier=PerformanceTier.MEDIUM
        ),
        PerformanceTarget(
            metric_name="index_size_efficiency",
            category=PerformanceCategory.STORAGE,
            target_value=0.2,  # Index size as ratio of data size
            unit="ratio",
            acceptable_range=(0.1, 0.5),
            measurement_method="index_to_data_size_ratio",
            tier=PerformanceTier.MEDIUM
        )
    ]


class PerformanceBenchmarkSuite:
    """
    Comprehensive benchmark suite for database performance testing.
    
    This class provides methods to run performance benchmarks and
    validate that the database layer meets performance targets.
    """
    
    def __init__(self, database_interface, git_repository_path):
        self.database = database_interface
        self.git_repo_path = git_repository_path
        self.benchmark_results = []
        self.test_data_generator = TestDataGenerator()
    
    async def run_all_benchmarks(self, repository_size: PerformanceTier = PerformanceTier.MEDIUM) -> List[BenchmarkResult]:
        """Run all performance benchmarks for the specified repository size."""
        self.benchmark_results.clear()
        
        # Generate test data appropriate for the repository size
        await self._prepare_test_data(repository_size)
        
        # Run search benchmarks
        await self._run_search_benchmarks()
        
        # Run analytics benchmarks
        await self._run_analytics_benchmarks()
        
        # Run sync benchmarks
        await self._run_sync_benchmarks()
        
        # Run memory benchmarks
        await self._run_memory_benchmarks()
        
        # Run storage benchmarks
        await self._run_storage_benchmarks()
        
        return self.benchmark_results
    
    async def _run_search_benchmarks(self) -> None:
        """Run search performance benchmarks."""
        # Simple search benchmark
        start_time = datetime.now()
        for _ in range(100):
            await self.database.search_problems("physics", {})
        end_time = datetime.now()
        
        avg_response_time = (end_time - start_time).total_seconds() * 1000 / 100
        
        result = BenchmarkResult(
            benchmark_name="simple_search_response_time",
            category=PerformanceCategory.SEARCH,
            measured_value=avg_response_time,
            unit="ms",
            target_value=200,
            meets_target=avg_response_time <= 200,
            timestamp=datetime.now(),
            test_conditions={"query_count": 100, "query_type": "simple"}
        )
        self.benchmark_results.append(result)
        
        # Complex search benchmark
        start_time = datetime.now()
        for _ in range(50):
            await self.database.search_problems(
                "physics mechanics", 
                {"difficulty": 3, "tags": ["conceptual", "derivation"]}
            )
        end_time = datetime.now()
        
        avg_response_time = (end_time - start_time).total_seconds() * 1000 / 50
        
        result = BenchmarkResult(
            benchmark_name="complex_search_response_time",
            category=PerformanceCategory.SEARCH,
            measured_value=avg_response_time,
            unit="ms",
            target_value=800,
            meets_target=avg_response_time <= 800,
            timestamp=datetime.now(),
            test_conditions={"query_count": 50, "query_type": "complex"}
        )
        self.benchmark_results.append(result)
        
        # Search throughput benchmark
        start_time = datetime.now()
        tasks = []
        for _ in range(1000):
            task = asyncio.create_task(self.database.search_problems("test", {}))
            tasks.append(task)
        
        await asyncio.gather(*tasks)
        end_time = datetime.now()
        
        duration_seconds = (end_time - start_time).total_seconds()
        throughput = 1000 / duration_seconds
        
        result = BenchmarkResult(
            benchmark_name="search_throughput",
            category=PerformanceCategory.SEARCH,
            measured_value=throughput,
            unit="qps",
            target_value=100,
            meets_target=throughput >= 100,
            timestamp=datetime.now(),
            test_conditions={"concurrent_queries": 1000}
        )
        self.benchmark_results.append(result)
    
    async def _run_analytics_benchmarks(self) -> None:
        """Run analytics performance benchmarks."""
        # Simple analytics benchmark
        start_time = datetime.now()
        await self.database.get_analytics_data("subject_distribution", {})
        end_time = datetime.now()
        
        response_time = (end_time - start_time).total_seconds() * 1000
        
        result = BenchmarkResult(
            benchmark_name="simple_analytics_query",
            category=PerformanceCategory.ANALYTICS,
            measured_value=response_time,
            unit="ms",
            target_value=500,
            meets_target=response_time <= 500,
            timestamp=datetime.now(),
            test_conditions={"analytics_type": "subject_distribution"}
        )
        self.benchmark_results.append(result)
        
        # Complex analytics benchmark
        start_time = datetime.now()
        await self.database.get_analytics_data("relationship_analysis", {"depth": 3})
        end_time = datetime.now()
        
        response_time = (end_time - start_time).total_seconds() * 1000
        
        result = BenchmarkResult(
            benchmark_name="complex_analytics_query",
            category=PerformanceCategory.ANALYTICS,
            measured_value=response_time,
            unit="ms",
            target_value=2000,
            meets_target=response_time <= 2000,
            timestamp=datetime.now(),
            test_conditions={"analytics_type": "relationship_analysis", "depth": 3}
        )
        self.benchmark_results.append(result)
        
        # Cache hit rate benchmark
        cache_hits = 0
        total_queries = 1000
        
        for i in range(total_queries):
            # Repeat some queries to test cache
            query_id = i % 100  # This will cause cache hits
            result = await self.database.get_analytics_data(f"test_query_{query_id}", {})
            if result.get('from_cache', False):
                cache_hits += 1
        
        hit_rate = cache_hits / total_queries
        
        result = BenchmarkResult(
            benchmark_name="analytics_cache_hit_rate",
            category=PerformanceCategory.ANALYTICS,
            measured_value=hit_rate,
            unit="ratio",
            target_value=0.8,
            meets_target=hit_rate >= 0.8,
            timestamp=datetime.now(),
            test_conditions={"total_queries": total_queries, "unique_queries": 100}
        )
        self.benchmark_results.append(result)
    
    async def _run_sync_benchmarks(self) -> None:
        """Run sync performance benchmarks."""
        # Incremental sync benchmark
        start_time = datetime.now()
        await self.database.sync_from_git(self.git_repo_path, incremental=True)
        end_time = datetime.now()
        
        sync_time = (end_time - start_time).total_seconds() * 1000
        
        result = BenchmarkResult(
            benchmark_name="incremental_sync_time",
            category=PerformanceCategory.SYNC,
            measured_value=sync_time,
            unit="ms",
            target_value=1000,
            meets_target=sync_time <= 1000,
            timestamp=datetime.now(),
            test_conditions={"sync_type": "incremental"}
        )
        self.benchmark_results.append(result)
        
        # Full sync benchmark
        start_time = datetime.now()
        await self.database.sync_from_git(self.git_repo_path, incremental=False)
        end_time = datetime.now()
        
        sync_time = (end_time - start_time).total_seconds()
        problem_count = await self._get_problem_count()
        sync_time_per_1k = (sync_time / max(problem_count, 1)) * 1000
        
        result = BenchmarkResult(
            benchmark_name="full_sync_time",
            category=PerformanceCategory.SYNC,
            measured_value=sync_time_per_1k,
            unit="s/1k_problems",
            target_value=30,
            meets_target=sync_time_per_1k <= 30,
            timestamp=datetime.now(),
            test_conditions={"sync_type": "full", "problem_count": problem_count}
        )
        self.benchmark_results.append(result)
    
    async def _run_memory_benchmarks(self) -> None:
        """Run memory performance benchmarks."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        
        # Measure peak memory during operations
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform memory-intensive operations
        await self.database.search_problems("test", {})
        await self.database.get_analytics_data("subject_distribution", {})
        await self.database.sync_from_git(self.git_repo_path, incremental=True)
        
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_used = peak_memory - initial_memory
        
        result = BenchmarkResult(
            benchmark_name="peak_memory_usage",
            category=PerformanceCategory.MEMORY,
            measured_value=memory_used,
            unit="MB",
            target_value=500,
            meets_target=memory_used <= 500,
            timestamp=datetime.now(),
            test_conditions={"operations": ["search", "analytics", "sync"]}
        )
        self.benchmark_results.append(result)
        
        # Memory per problem
        problem_count = await self._get_problem_count()
        memory_per_problem = memory_used / max(problem_count, 1)
        
        result = BenchmarkResult(
            benchmark_name="memory_per_problem",
            category=PerformanceCategory.MEMORY,
            measured_value=memory_per_problem,
            unit="MB/problem",
            target_value=0.5,
            meets_target=memory_per_problem <= 0.5,
            timestamp=datetime.now(),
            test_conditions={"problem_count": problem_count}
        )
        self.benchmark_results.append(result)
    
    async def _run_storage_benchmarks(self) -> None:
        """Run storage performance benchmarks."""
        # Database size efficiency
        database_size = await self._get_database_size()
        git_repo_size = await self._get_git_repository_size()
        
        size_ratio = database_size / max(git_repo_size, 1)
        
        result = BenchmarkResult(
            benchmark_name="database_size_efficiency",
            category=PerformanceCategory.STORAGE,
            measured_value=size_ratio,
            unit="ratio",
            target_value=1.5,
            meets_target=size_ratio <= 1.5,
            timestamp=datetime.now(),
            test_conditions={
                "database_size_mb": database_size,
                "git_repo_size_mb": git_repo_size
            }
        )
        self.benchmark_results.append(result)
    
    async def _prepare_test_data(self, repository_size: PerformanceTier) -> None:
        """Prepare test data for benchmarks."""
        problem_counts = {
            PerformanceTier.SMALL: 50,
            PerformanceTier.MEDIUM: 500,
            PerformanceTier.LARGE: 5000,
            PerformanceTier.ENTERPRISE: 50000
        }
        
        target_count = problem_counts[repository_size]
        current_count = await self._get_problem_count()
        
        if current_count < target_count:
            await self.test_data_generator.generate_test_problems(
                target_count - current_count
            )
    
    async def _get_problem_count(self) -> int:
        """Get current problem count in database."""
        # Implementation would query database for problem count
        return 1000  # Placeholder
    
    async def _get_database_size(self) -> float:
        """Get database size in MB."""
        # Implementation would get actual database size
        return 100.0  # Placeholder
    
    async def _get_git_repository_size(self) -> float:
        """Get Git repository size in MB."""
        # Implementation would calculate Git repository size
        return 80.0  # Placeholder


class TestDataGenerator:
    """Generates test data for performance benchmarks."""
    
    async def generate_test_problems(self, count: int) -> None:
        """Generate test problems for benchmarking."""
        # Implementation would create test problems
        pass


class PerformanceOptimizer:
    """
    Automatic performance optimization system.
    
    This class monitors performance metrics and automatically applies
    optimizations to maintain target performance levels.
    """
    
    def __init__(self, database_interface):
        self.database = database_interface
        self.optimization_history = []
        self.performance_thresholds = {
            'search_response_time_ms': 500,
            'analytics_response_time_ms': 2000,
            'sync_time_ms': 5000,
            'memory_usage_mb': 1000
        }
    
    async def monitor_and_optimize(self) -> Dict[str, Any]:
        """Monitor performance and apply optimizations as needed."""
        current_metrics = await self._collect_current_metrics()
        optimizations_applied = []
        
        # Check each performance threshold
        for metric, threshold in self.performance_thresholds.items():
            current_value = current_metrics.get(metric, 0)
            
            if current_value > threshold:
                optimization = await self._apply_optimization(metric, current_value, threshold)
                if optimization:
                    optimizations_applied.append(optimization)
        
        return {
            'timestamp': datetime.now(),
            'current_metrics': current_metrics,
            'optimizations_applied': optimizations_applied,
            'performance_status': 'optimal' if not optimizations_applied else 'optimized'
        }
    
    async def _collect_current_metrics(self) -> Dict[str, float]:
        """Collect current performance metrics."""
        # Implementation would collect real metrics
        return {
            'search_response_time_ms': 300,
            'analytics_response_time_ms': 1500,
            'sync_time_ms': 2000,
            'memory_usage_mb': 400
        }
    
    async def _apply_optimization(self, metric: str, current_value: float, threshold: float) -> Optional[Dict[str, Any]]:
        """Apply optimization for a specific metric."""
        optimization_strategies = {
            'search_response_time_ms': self._optimize_search_performance,
            'analytics_response_time_ms': self._optimize_analytics_performance,
            'sync_time_ms': self._optimize_sync_performance,
            'memory_usage_mb': self._optimize_memory_usage
        }
        
        strategy = optimization_strategies.get(metric)
        if strategy:
            return await strategy(current_value, threshold)
        
        return None
    
    async def _optimize_search_performance(self, current_value: float, threshold: float) -> Dict[str, Any]:
        """Optimize search performance."""
        # Implementation would apply search optimizations
        return {
            'optimization_type': 'search_index_rebuild',
            'metric': 'search_response_time_ms',
            'before_value': current_value,
            'target_value': threshold,
            'applied_at': datetime.now()
        }
    
    async def _optimize_analytics_performance(self, current_value: float, threshold: float) -> Dict[str, Any]:
        """Optimize analytics performance."""
        # Implementation would apply analytics optimizations
        return {
            'optimization_type': 'analytics_cache_refresh',
            'metric': 'analytics_response_time_ms',
            'before_value': current_value,
            'target_value': threshold,
            'applied_at': datetime.now()
        }
    
    async def _optimize_sync_performance(self, current_value: float, threshold: float) -> Dict[str, Any]:
        """Optimize sync performance."""
        # Implementation would apply sync optimizations
        return {
            'optimization_type': 'sync_batch_size_adjustment',
            'metric': 'sync_time_ms',
            'before_value': current_value,
            'target_value': threshold,
            'applied_at': datetime.now()
        }
    
    async def _optimize_memory_usage(self, current_value: float, threshold: float) -> Dict[str, Any]:
        """Optimize memory usage."""
        # Implementation would apply memory optimizations
        return {
            'optimization_type': 'cache_size_reduction',
            'metric': 'memory_usage_mb',
            'before_value': current_value,
            'target_value': threshold,
            'applied_at': datetime.now()
        }


# Performance Monitoring and Reporting

class PerformanceReporter:
    """
    Generates performance reports and dashboards.
    
    This class provides comprehensive reporting on database performance
    metrics, trends, and optimization recommendations.
    """
    
    def __init__(self, benchmark_suite: PerformanceBenchmarkSuite):
        self.benchmark_suite = benchmark_suite
        self.report_templates = {
            'summary': self._generate_summary_report,
            'detailed': self._generate_detailed_report,
            'trends': self._generate_trends_report,
            'recommendations': self._generate_recommendations_report
        }
    
    async def generate_report(self, report_type: str = 'summary') -> Dict[str, Any]:
        """Generate a performance report of the specified type."""
        generator = self.report_templates.get(report_type, self._generate_summary_report)
        return await generator()
    
    async def _generate_summary_report(self) -> Dict[str, Any]:
        """Generate a summary performance report."""
        results = self.benchmark_suite.benchmark_results
        
        if not results:
            return {'message': 'No benchmark results available'}
        
        total_benchmarks = len(results)
        passed_benchmarks = len([r for r in results if r.meets_target])
        
        category_performance = {}
        for category in PerformanceCategory:
            category_results = [r for r in results if r.category == category]
            if category_results:
                category_passed = len([r for r in category_results if r.meets_target])
                category_performance[category.value] = {
                    'total': len(category_results),
                    'passed': category_passed,
                    'pass_rate': category_passed / len(category_results)
                }
        
        return {
            'report_type': 'summary',
            'generated_at': datetime.now(),
            'overall_performance': {
                'total_benchmarks': total_benchmarks,
                'passed_benchmarks': passed_benchmarks,
                'overall_pass_rate': passed_benchmarks / total_benchmarks,
                'performance_grade': self._calculate_performance_grade(passed_benchmarks / total_benchmarks)
            },
            'category_performance': category_performance,
            'recommendations': await self._get_top_recommendations()
        }
    
    async def _generate_detailed_report(self) -> Dict[str, Any]:
        """Generate a detailed performance report."""
        results = self.benchmark_suite.benchmark_results
        
        detailed_results = []
        for result in results:
            detailed_results.append({
                'benchmark_name': result.benchmark_name,
                'category': result.category.value,
                'measured_value': result.measured_value,
                'target_value': result.target_value,
                'unit': result.unit,
                'meets_target': result.meets_target,
                'performance_ratio': result.measured_value / result.target_value,
                'test_conditions': result.test_conditions,
                'additional_metrics': result.additional_metrics
            })
        
        return {
            'report_type': 'detailed',
            'generated_at': datetime.now(),
            'detailed_results': detailed_results,
            'performance_analysis': await self._analyze_performance_patterns()
        }
    
    async def _generate_trends_report(self) -> Dict[str, Any]:
        """Generate a performance trends report."""
        # Implementation would analyze historical performance data
        return {
            'report_type': 'trends',
            'generated_at': datetime.now(),
            'message': 'Trends analysis requires historical data'
        }
    
    async def _generate_recommendations_report(self) -> Dict[str, Any]:
        """Generate a performance recommendations report."""
        recommendations = await self._get_detailed_recommendations()
        
        return {
            'report_type': 'recommendations',
            'generated_at': datetime.now(),
            'recommendations': recommendations,
            'priority_actions': [r for r in recommendations if r.get('priority') == 'high']
        }
    
    def _calculate_performance_grade(self, pass_rate: float) -> str:
        """Calculate performance grade based on pass rate."""
        if pass_rate >= 0.95:
            return 'A'
        elif pass_rate >= 0.85:
            return 'B'
        elif pass_rate >= 0.70:
            return 'C'
        elif pass_rate >= 0.50:
            return 'D'
        else:
            return 'F'
    
    async def _get_top_recommendations(self) -> List[str]:
        """Get top performance recommendations."""
        return [
            "Consider enabling database layer for repositories with >1000 problems",
            "Implement search result caching for frequently accessed queries",
            "Enable analytics pre-computation for complex relationship queries"
        ]
    
    async def _get_detailed_recommendations(self) -> List[Dict[str, Any]]:
        """Get detailed performance recommendations."""
        return [
            {
                'category': 'search',
                'priority': 'high',
                'recommendation': 'Rebuild search index to improve query performance',
                'expected_improvement': '30-50% faster search queries',
                'implementation_effort': 'low'
            },
            {
                'category': 'analytics',
                'priority': 'medium',
                'recommendation': 'Enable analytics result caching',
                'expected_improvement': '80% reduction in analytics query time',
                'implementation_effort': 'medium'
            }
        ]
    
    async def _analyze_performance_patterns(self) -> Dict[str, Any]:
        """Analyze performance patterns in benchmark results."""
        results = self.benchmark_suite.benchmark_results
        
        # Find bottlenecks
        bottlenecks = [r for r in results if not r.meets_target]
        
        # Analyze by category
        category_analysis = {}
        for category in PerformanceCategory:
            category_results = [r for r in results if r.category == category]
            if category_results:
                avg_performance_ratio = sum(
                    r.measured_value / r.target_value for r in category_results
                ) / len(category_results)
                
                category_analysis[category.value] = {
                    'average_performance_ratio': avg_performance_ratio,
                    'status': 'good' if avg_performance_ratio <= 1.0 else 'needs_improvement',
                    'bottleneck_count': len([r for r in category_results if not r.meets_target])
                }
        
        return {
            'bottlenecks': [
                {
                    'benchmark': b.benchmark_name,
                    'category': b.category.value,
                    'performance_gap': (b.measured_value / b.target_value - 1) * 100
                }
                for b in bottlenecks
            ],
            'category_analysis': category_analysis,
            'overall_health': 'good' if len(bottlenecks) == 0 else 'needs_attention'
        }