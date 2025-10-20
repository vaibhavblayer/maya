"""
Performance testing at scale for Maya Git-native operations.

This module tests Maya's performance with large repositories (1000+ problems)
and validates analytics generation, search/filtering, and web deployment performance.
"""

import pytest
import tempfile
import shutil
import time
import json
import statistics
from pathlib import Path
from typing import Dict, List, Any, Tuple
from unittest.mock import Mock, patch
import yaml
import random
import string

from maya.core.storage.git_repository import GitRepository
from maya.core.storage.git_problem_repository import GitProblemRepository
from maya.core.analytics.git_benchmark import GitBenchmark, BenchmarkResult
from maya.core.analytics.git_analytics import GitAnalytics
from maya.core.analytics.performance_monitor import PerformanceMonitor
from maya.core.web.static_generator import StaticSiteGenerator
from maya.core.web.api_server import APIServer
from maya.core.schemas import ProblemRecord, DerivedProblemRecord, VariantRecord


class TestPerformanceAtScale:
    """Test performance with large-scale repositories."""
    
    @pytest.fixture
    def large_repository(self):
        """Create a large test repository with 1000+ problems."""
        temp_dir = Path(tempfile.mkdtemp(prefix="maya_scale_test_"))
        
        try:
            # Create benchmark tool to generate large repository
            benchmark = GitBenchmark()
            repo_path = benchmark.create_test_repository(
                problem_count=1000,
                derived_ratio=0.3,
                variant_ratio=0.2
            )
            
            # Move to our temp directory
            if temp_dir.exists():
                shutil.rmtree(temp_dir)
            shutil.move(str(repo_path), str(temp_dir))
            
            yield temp_dir
            
        finally:
            if temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.fixture
    def performance_monitor(self):
        """Create performance monitor for testing."""
        monitor = PerformanceMonitor()
        yield monitor
        monitor.stop_monitoring()
    
    def test_large_repository_creation(self, performance_monitor):
        """Test creating a large repository with 1000+ problems."""
        start_time = time.time()
        
        benchmark = GitBenchmark()
        
        try:
            # Create repository with 1000 problems
            repo_path = benchmark.create_test_repository(
                problem_count=1000,
                derived_ratio=0.3,
                variant_ratio=0.2
            )
            
            creation_time = time.time() - start_time
            
            # Verify repository structure
            assert repo_path.exists()
            assert (repo_path / '.git').exists()
            assert (repo_path / 'canonical').exists()
            assert (repo_path / 'derived').exists()
            assert (repo_path / 'variants').exists()
            
            # Count problems
            canonical_problems = list((repo_path / 'canonical').iterdir())
            derived_problems = list((repo_path / 'derived').iterdir())
            variant_problems = list((repo_path / 'variants').iterdir())
            
            assert len(canonical_problems) == 1000
            assert len(derived_problems) == 300  # 30% of canonical
            assert len(variant_problems) == 200  # 20% of canonical
            
            # Performance assertions
            assert creation_time < 120, f"Repository creation took {creation_time:.2f}s, should be under 2 minutes"
            
            print(f"✅ Created large repository with 1500 total problems in {creation_time:.2f}s")
            
        finally:
            benchmark.cleanup()
    
    def test_analytics_generation_performance(self, large_repository, performance_monitor):
        """Test analytics generation performance with large repository."""
        analytics = GitAnalytics(large_repository)
        
        # Test basic statistics generation
        start_time = time.time()
        stats = analytics.get_problem_statistics()
        stats_time = time.time() - start_time
        
        assert stats is not None
        assert stats.get('total_problems', 0) > 1000
        assert stats_time < 10, f"Statistics generation took {stats_time:.2f}s, should be under 10s"
        
        # Test subject distribution
        start_time = time.time()
        subject_dist = analytics.get_subject_distribution()
        subject_time = time.time() - start_time
        
        assert subject_dist is not None
        assert len(subject_dist) > 0
        assert subject_time < 5, f"Subject distribution took {subject_time:.2f}s, should be under 5s"
        
        # Test difficulty distribution
        start_time = time.time()
        difficulty_dist = analytics.get_difficulty_distribution()
        difficulty_time = time.time() - start_time
        
        assert difficulty_dist is not None
        assert len(difficulty_dist) > 0
        assert difficulty_time < 5, f"Difficulty distribution took {difficulty_time:.2f}s, should be under 5s"
        
        # Test comprehensive report generation
        start_time = time.time()
        report = analytics.generate_analytics_report(include_detailed=True)
        report_time = time.time() - start_time
        
        assert report is not None
        assert 'problem_statistics' in report
        assert 'subject_distribution' in report
        assert 'difficulty_distribution' in report
        assert report_time < 30, f"Full report generation took {report_time:.2f}s, should be under 30s"
        
        print(f"✅ Analytics generation completed in {report_time:.2f}s for {stats['total_problems']} problems")
    
    def test_search_and_filtering_performance(self, large_repository, performance_monitor):
        """Test search and filtering performance with large repository."""
        git_repo = GitRepository(large_repository)
        problem_repo = GitProblemRepository(git_repo)
        
        # Test listing all problems
        start_time = time.time()
        all_problems = problem_repo.list_problems()
        list_time = time.time() - start_time
        
        assert len(all_problems) > 1000
        assert list_time < 15, f"Listing all problems took {list_time:.2f}s, should be under 15s"
        
        # Test filtering by type
        start_time = time.time()
        canonical_problems = problem_repo.list_problems(problem_type='canonical')
        canonical_time = time.time() - start_time
        
        assert len(canonical_problems) == 1000
        assert canonical_time < 10, f"Filtering canonical problems took {canonical_time:.2f}s, should be under 10s"
        
        # Test filtering derived problems
        start_time = time.time()
        derived_problems = problem_repo.list_problems(problem_type='derived')
        derived_time = time.time() - start_time
        
        assert len(derived_problems) > 0
        assert derived_time < 10, f"Filtering derived problems took {derived_time:.2f}s, should be under 10s"
        
        # Test filtering variant problems
        start_time = time.time()
        variant_problems = problem_repo.list_problems(problem_type='variant')
        variant_time = time.time() - start_time
        
        assert len(variant_problems) > 0
        assert variant_time < 10, f"Filtering variant problems took {variant_time:.2f}s, should be under 10s"
        
        # Test random problem retrieval (simulating search)
        problem_ids = [p.problem_id for p in canonical_problems[:100]]  # Test with 100 random problems
        
        start_time = time.time()
        for problem_id in problem_ids:
            problem = problem_repo.get_problem(problem_id)
            assert problem is not None
        retrieval_time = time.time() - start_time
        
        avg_retrieval_time = retrieval_time / len(problem_ids)
        assert avg_retrieval_time < 0.1, f"Average problem retrieval took {avg_retrieval_time:.3f}s, should be under 0.1s"
        
        print(f"✅ Search and filtering completed: {len(all_problems)} problems listed in {list_time:.2f}s")
        print(f"✅ Average problem retrieval: {avg_retrieval_time:.3f}s per problem")
    
    def test_web_deployment_performance(self, large_repository, performance_monitor):
        """Test web deployment performance with large repository."""
        git_repo = GitRepository(large_repository)
        problem_repo = GitProblemRepository(git_repo)
        
        # Create output directory for static site
        output_dir = large_repository / 'web_output'
        output_dir.mkdir(exist_ok=True)
        
        try:
            # Test static site generation
            static_generator = StaticSiteGenerator(problem_repo)
            
            start_time = time.time()
            
            # Generate index page
            index_data = static_generator.generate_index_data()
            generation_time = time.time() - start_time
            
            assert index_data is not None
            assert 'problems' in index_data
            assert len(index_data['problems']) > 1000
            assert generation_time < 20, f"Index generation took {generation_time:.2f}s, should be under 20s"
            
            # Test API data generation
            start_time = time.time()
            api_data = static_generator.generate_api_data()
            api_time = time.time() - start_time
            
            assert api_data is not None
            assert 'problems' in api_data
            assert api_time < 15, f"API data generation took {api_time:.2f}s, should be under 15s"
            
            # Test problem page generation (sample of 50 problems)
            sample_problems = list(problem_repo.list_problems(problem_type='canonical'))[:50]
            
            start_time = time.time()
            for problem in sample_problems:
                problem_html = static_generator.generate_problem_page(problem.problem_id)
                assert problem_html is not None
                assert len(problem_html) > 0
            page_generation_time = time.time() - start_time
            
            avg_page_time = page_generation_time / len(sample_problems)
            assert avg_page_time < 0.5, f"Average page generation took {avg_page_time:.3f}s, should be under 0.5s"
            
            print(f"✅ Web deployment performance:")
            print(f"   Index generation: {generation_time:.2f}s for {len(index_data['problems'])} problems")
            print(f"   API data generation: {api_time:.2f}s")
            print(f"   Average page generation: {avg_page_time:.3f}s per problem")
            
        finally:
            if output_dir.exists():
                shutil.rmtree(output_dir, ignore_errors=True)
    
    def test_git_operations_performance(self, large_repository, performance_monitor):
        """Test Git operations performance with large repository."""
        git_repo = GitRepository(large_repository)
        
        # Test Git status
        start_time = time.time()
        status = git_repo.get_status()
        status_time = time.time() - start_time
        
        assert status is not None
        assert status_time < 5, f"Git status took {status_time:.2f}s, should be under 5s"
        
        # Test Git log
        start_time = time.time()
        history = git_repo.get_history()
        log_time = time.time() - start_time
        
        assert history is not None
        assert len(history) > 0
        assert log_time < 10, f"Git log took {log_time:.2f}s, should be under 10s"
        
        # Test adding and committing new files
        test_files = []
        for i in range(10):
            test_file = large_repository / f'test_performance_{i}.txt'
            test_file.write_text(f"Performance test file {i}")
            test_files.append(test_file)
        
        start_time = time.time()
        git_repo.add_files([str(f) for f in test_files])
        add_time = time.time() - start_time
        
        assert add_time < 5, f"Adding 10 files took {add_time:.2f}s, should be under 5s"
        
        start_time = time.time()
        commit_hash = git_repo.commit("Performance test commit")
        commit_time = time.time() - start_time
        
        assert commit_hash is not None
        assert commit_time < 10, f"Committing 10 files took {commit_time:.2f}s, should be under 10s"
        
        # Clean up test files
        for test_file in test_files:
            if test_file.exists():
                test_file.unlink()
        
        print(f"✅ Git operations performance:")
        print(f"   Status: {status_time:.2f}s")
        print(f"   Log: {log_time:.2f}s")
        print(f"   Add 10 files: {add_time:.2f}s")
        print(f"   Commit: {commit_time:.2f}s")
    
    def test_concurrent_operations_performance(self, large_repository, performance_monitor):
        """Test concurrent operations performance."""
        import threading
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        git_repo = GitRepository(large_repository)
        problem_repo = GitProblemRepository(git_repo)
        
        # Get list of problems for concurrent access
        all_problems = problem_repo.list_problems(problem_type='canonical')
        problem_ids = [p.problem_id for p in all_problems[:100]]  # Test with 100 problems
        
        def read_problem_concurrent(problem_id: str) -> Tuple[str, float]:
            """Read a problem and return timing."""
            start_time = time.time()
            problem = problem_repo.get_problem(problem_id)
            duration = time.time() - start_time
            return problem_id, duration
        
        # Test with different thread counts
        thread_counts = [1, 2, 4, 8]
        results = {}
        
        for thread_count in thread_counts:
            start_time = time.time()
            durations = []
            
            with ThreadPoolExecutor(max_workers=thread_count) as executor:
                futures = [executor.submit(read_problem_concurrent, pid) for pid in problem_ids]
                
                for future in as_completed(futures):
                    problem_id, duration = future.result()
                    durations.append(duration)
            
            total_time = time.time() - start_time
            avg_duration = statistics.mean(durations)
            throughput = len(problem_ids) / total_time
            
            results[thread_count] = {
                'total_time': total_time,
                'avg_duration': avg_duration,
                'throughput': throughput,
                'operations': len(problem_ids)
            }
            
            print(f"✅ {thread_count} threads: {throughput:.1f} ops/sec, avg {avg_duration:.3f}s per operation")
        
        # Verify that concurrency improves performance (up to a point)
        single_thread_throughput = results[1]['throughput']
        multi_thread_throughput = results[4]['throughput']
        
        # Multi-threading should provide some improvement for I/O operations
        improvement_ratio = multi_thread_throughput / single_thread_throughput
        assert improvement_ratio > 1.2, f"Multi-threading should improve throughput by at least 20%, got {improvement_ratio:.2f}x"
        
        print(f"✅ Concurrent operations: {improvement_ratio:.2f}x improvement with 4 threads")
    
    def test_memory_usage_at_scale(self, large_repository, performance_monitor):
        """Test memory usage with large repository."""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        git_repo = GitRepository(large_repository)
        problem_repo = GitProblemRepository(git_repo)
        
        # Load all problems and measure memory
        gc.collect()  # Clean up before measurement
        before_load_memory = process.memory_info().rss / 1024 / 1024
        
        all_problems = problem_repo.list_problems()
        
        after_load_memory = process.memory_info().rss / 1024 / 1024
        memory_increase = after_load_memory - before_load_memory
        
        # Memory usage should be reasonable for 1500 problems
        memory_per_problem = memory_increase / len(all_problems)
        
        assert memory_increase < 500, f"Memory increase of {memory_increase:.1f}MB is too high for {len(all_problems)} problems"
        assert memory_per_problem < 0.5, f"Memory per problem of {memory_per_problem:.3f}MB is too high"
        
        # Test memory usage when accessing individual problems
        sample_problems = all_problems[:100]
        
        gc.collect()
        before_access_memory = process.memory_info().rss / 1024 / 1024
        
        for problem in sample_problems:
            detailed_problem = problem_repo.get_problem(problem.problem_id)
            assert detailed_problem is not None
        
        after_access_memory = process.memory_info().rss / 1024 / 1024
        access_memory_increase = after_access_memory - before_access_memory
        
        assert access_memory_increase < 100, f"Memory increase during access of {access_memory_increase:.1f}MB is too high"
        
        print(f"✅ Memory usage at scale:")
        print(f"   Initial memory: {initial_memory:.1f}MB")
        print(f"   After loading {len(all_problems)} problems: {after_load_memory:.1f}MB (+{memory_increase:.1f}MB)")
        print(f"   Memory per problem: {memory_per_problem:.3f}MB")
        print(f"   After accessing 100 problems: +{access_memory_increase:.1f}MB")
    
    def test_benchmark_suite_performance(self, performance_monitor):
        """Test comprehensive benchmark suite performance."""
        benchmark = GitBenchmark(monitor=performance_monitor)
        
        try:
            # Create test repository
            repo_path = benchmark.create_test_repository(
                problem_count=500,  # Smaller for benchmark testing
                derived_ratio=0.3,
                variant_ratio=0.2
            )
            
            # Run Git operations benchmark
            git_results = benchmark.benchmark_git_operations(
                repo_path,
                ['status', 'log'],
                iterations=50
            )
            
            assert 'status' in git_results
            assert 'log' in git_results
            
            status_result = git_results['status']
            assert status_result.success_rate > 95, f"Git status success rate {status_result.success_rate}% too low"
            assert status_result.avg_duration < 1.0, f"Git status avg duration {status_result.avg_duration:.3f}s too high"
            
            log_result = git_results['log']
            assert log_result.success_rate > 95, f"Git log success rate {log_result.success_rate}% too low"
            assert log_result.avg_duration < 2.0, f"Git log avg duration {log_result.avg_duration:.3f}s too high"
            
            # Run problem operations benchmark
            problem_results = benchmark.benchmark_problem_operations(
                repo_path,
                ['read_metadata', 'read_latex', 'list_problems'],
                iterations=30
            )
            
            assert 'read_metadata' in problem_results
            assert 'read_latex' in problem_results
            assert 'list_problems' in problem_results
            
            for operation, result in problem_results.items():
                assert result.success_rate > 95, f"{operation} success rate {result.success_rate}% too low"
                assert result.avg_duration < 0.1, f"{operation} avg duration {result.avg_duration:.3f}s too high"
            
            print(f"✅ Benchmark suite performance:")
            print(f"   Git status: {status_result.avg_duration:.3f}s avg, {status_result.throughput_ops_per_sec:.1f} ops/sec")
            print(f"   Git log: {log_result.avg_duration:.3f}s avg, {log_result.throughput_ops_per_sec:.1f} ops/sec")
            
            for operation, result in problem_results.items():
                print(f"   {operation}: {result.avg_duration:.3f}s avg, {result.throughput_ops_per_sec:.1f} ops/sec")
            
        finally:
            benchmark.cleanup()
    
    def test_performance_regression_detection(self, large_repository, performance_monitor):
        """Test performance regression detection capabilities."""
        from scripts.check_performance_regression import PerformanceRegressionChecker
        
        # Create baseline performance data
        baseline_data = {
            'performance_results': {
                'git_status': {
                    'mean': 0.5,
                    'min': 0.1,
                    'max': 1.0,
                    'stddev': 0.2
                },
                'problem_read': {
                    'mean': 0.05,
                    'min': 0.01,
                    'max': 0.1,
                    'stddev': 0.02
                }
            }
        }
        
        # Create current performance data (simulating regression)
        current_data = {
            'performance_results': {
                'git_status': {
                    'mean': 0.8,  # 60% slower - should trigger warning
                    'min': 0.2,
                    'max': 1.5,
                    'stddev': 0.3
                },
                'problem_read': {
                    'mean': 0.04,  # 20% faster - should show improvement
                    'min': 0.01,
                    'max': 0.08,
                    'stddev': 0.015
                }
            }
        }
        
        # Create temporary files for testing
        baseline_file = large_repository / 'baseline.json'
        current_file = large_repository / 'current.json'
        
        with open(baseline_file, 'w') as f:
            json.dump(baseline_data, f)
        
        with open(current_file, 'w') as f:
            json.dump(current_data, f)
        
        try:
            # Test regression checker
            checker = PerformanceRegressionChecker(baseline_file)
            results = checker.check_benchmark_results(current_file)
            
            assert 'comparisons' in results
            assert 'summary' in results
            
            # Check that regression was detected
            comparisons = results['comparisons']
            git_status_comparison = next((c for c in comparisons if c['benchmark'] == 'git_status'), None)
            problem_read_comparison = next((c for c in comparisons if c['benchmark'] == 'problem_read'), None)
            
            assert git_status_comparison is not None
            assert git_status_comparison['status'] == 'warning'  # 60% slower should trigger warning
            
            assert problem_read_comparison is not None
            assert problem_read_comparison['status'] == 'improvement'  # 20% faster should show improvement
            
            summary = results['summary']
            assert summary['warnings'] >= 1
            assert summary['improvements'] >= 1
            
            print(f"✅ Performance regression detection:")
            print(f"   Detected {summary['warnings']} warnings")
            print(f"   Detected {summary['improvements']} improvements")
            print(f"   Overall status: {results.get('overall_status', 'unknown')}")
            
        finally:
            # Clean up temporary files
            if baseline_file.exists():
                baseline_file.unlink()
            if current_file.exists():
                current_file.unlink()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])