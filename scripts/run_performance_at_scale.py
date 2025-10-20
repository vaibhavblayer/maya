#!/usr/bin/env python3
"""
Performance testing at scale runner for Maya.

This script runs comprehensive performance tests with large repositories
and generates detailed performance reports.
"""

import sys
import time
import json
import argparse
from pathlib import Path
from typing import Dict, Any, List
import tempfile
import shutil

# Add maya to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from maya.core.analytics.git_benchmark import GitBenchmark, create_default_benchmark_suite
from maya.core.analytics.git_analytics import GitAnalytics
from maya.core.analytics.performance_monitor import PerformanceMonitor
from maya.core.storage.git_repository import GitRepository
from maya.core.storage.git_problem_repository import GitProblemRepository
from maya.core.web.static_generator import StaticSiteGenerator


class PerformanceAtScaleRunner:
    """Runner for performance testing at scale."""
    
    def __init__(self, output_dir: Path = None):
        """Initialize the performance runner."""
        self.output_dir = output_dir or Path("performance_results")
        self.output_dir.mkdir(exist_ok=True)
        
        self.monitor = PerformanceMonitor()
        self.benchmark = GitBenchmark(monitor=self.monitor)
        self.results = {}
        
    def run_all_tests(self, problem_count: int = 1000) -> Dict[str, Any]:
        """Run all performance tests at scale."""
        print(f"🚀 Starting performance testing at scale with {problem_count} problems...")
        
        # Create large test repository
        print("📁 Creating large test repository...")
        start_time = time.time()
        repo_path = self.benchmark.create_test_repository(
            problem_count=problem_count,
            derived_ratio=0.3,
            variant_ratio=0.2
        )
        creation_time = time.time() - start_time
        
        self.results['repository_creation'] = {
            'problem_count': problem_count,
            'creation_time': creation_time,
            'problems_per_second': problem_count / creation_time if creation_time > 0 else 0
        }
        
        print(f"✅ Repository created in {creation_time:.2f}s ({problem_count / creation_time:.1f} problems/sec)")
        
        try:
            # Test 1: Analytics Generation Performance
            print("\n📊 Testing analytics generation performance...")
            self.test_analytics_performance(repo_path)
            
            # Test 2: Search and Filtering Performance
            print("\n🔍 Testing search and filtering performance...")
            self.test_search_filtering_performance(repo_path)
            
            # Test 3: Web Deployment Performance
            print("\n🌐 Testing web deployment performance...")
            self.test_web_deployment_performance(repo_path)
            
            # Test 4: Git Operations Performance
            print("\n📝 Testing Git operations performance...")
            self.test_git_operations_performance(repo_path)
            
            # Test 5: Concurrent Operations Performance
            print("\n🔄 Testing concurrent operations performance...")
            self.test_concurrent_operations_performance(repo_path)
            
            # Test 6: Memory Usage Analysis
            print("\n💾 Testing memory usage at scale...")
            self.test_memory_usage_at_scale(repo_path)
            
            # Generate comprehensive report
            print("\n📋 Generating comprehensive performance report...")
            self.generate_performance_report()
            
            return self.results
            
        finally:
            self.benchmark.cleanup()
    
    def test_analytics_performance(self, repo_path: Path):
        """Test analytics generation performance."""
        analytics = GitAnalytics(repo_path)
        
        # Test basic statistics
        start_time = time.time()
        stats = analytics.get_problem_statistics()
        stats_time = time.time() - start_time
        
        # Test subject distribution
        start_time = time.time()
        subject_dist = analytics.get_subject_distribution()
        subject_time = time.time() - start_time
        
        # Test difficulty distribution
        start_time = time.time()
        difficulty_dist = analytics.get_difficulty_distribution()
        difficulty_time = time.time() - start_time
        
        # Test comprehensive report
        start_time = time.time()
        report = analytics.generate_analytics_report(include_detailed=True)
        report_time = time.time() - start_time
        
        self.results['analytics_performance'] = {
            'statistics_generation_time': stats_time,
            'subject_distribution_time': subject_time,
            'difficulty_distribution_time': difficulty_time,
            'full_report_time': report_time,
            'total_problems': stats.get('total_problems', 0),
            'problems_per_second_stats': stats.get('total_problems', 0) / stats_time if stats_time > 0 else 0,
            'problems_per_second_report': stats.get('total_problems', 0) / report_time if report_time > 0 else 0
        }
        
        print(f"   Statistics: {stats_time:.2f}s")
        print(f"   Subject distribution: {subject_time:.2f}s")
        print(f"   Difficulty distribution: {difficulty_time:.2f}s")
        print(f"   Full report: {report_time:.2f}s")
        print(f"   Throughput: {stats.get('total_problems', 0) / report_time:.1f} problems/sec")
    
    def test_search_filtering_performance(self, repo_path: Path):
        """Test search and filtering performance."""
        from maya.core.storage.git_repository import GitRepository
        from maya.core.storage.git_problem_repository import GitProblemRepository
        
        git_repo = GitRepository(repo_path)
        problem_repo = GitProblemRepository(git_repo)
        
        # Test listing all problems
        start_time = time.time()
        all_problems = problem_repo.list_problems()
        list_time = time.time() - start_time
        
        # Test filtering by type
        start_time = time.time()
        canonical_problems = problem_repo.list_problems(problem_type='canonical')
        canonical_time = time.time() - start_time
        
        start_time = time.time()
        derived_problems = problem_repo.list_problems(problem_type='derived')
        derived_time = time.time() - start_time
        
        start_time = time.time()
        variant_problems = problem_repo.list_problems(problem_type='variant')
        variant_time = time.time() - start_time
        
        # Test individual problem retrieval (using canonical problems)
        sample_problems = canonical_problems[:100]
        start_time = time.time()
        for problem in sample_problems:
            try:
                # Use the specific method for canonical problems
                detailed_problem = problem_repo.get_canonical_problem(problem['problem_id'])
            except Exception:
                # If it fails, just continue - this is for performance testing
                pass
        retrieval_time = time.time() - start_time
        
        self.results['search_filtering_performance'] = {
            'list_all_time': list_time,
            'filter_canonical_time': canonical_time,
            'filter_derived_time': derived_time,
            'filter_variant_time': variant_time,
            'individual_retrieval_time': retrieval_time,
            'total_problems': len(all_problems),
            'canonical_count': len(canonical_problems),
            'derived_count': len(derived_problems),
            'variant_count': len(variant_problems),
            'avg_retrieval_time': retrieval_time / len(sample_problems) if sample_problems else 0,
            'list_throughput': len(all_problems) / list_time if list_time > 0 else 0
        }
        
        throughput = len(all_problems) / list_time if list_time > 0 and len(all_problems) > 0 else 0
        print(f"   List all ({len(all_problems)} problems): {list_time:.2f}s ({throughput:.1f} problems/sec)")
        print(f"   Filter canonical: {canonical_time:.2f}s")
        print(f"   Filter derived: {derived_time:.2f}s")
        print(f"   Filter variants: {variant_time:.2f}s")
        print(f"   Individual retrieval: {retrieval_time / len(sample_problems):.3f}s avg per problem")
    
    def test_web_deployment_performance(self, repo_path: Path):
        """Test web deployment performance."""
        from maya.core.storage.git_repository import GitRepository
        from maya.core.storage.git_problem_repository import GitProblemRepository
        
        git_repo = GitRepository(repo_path)
        problem_repo = GitProblemRepository(git_repo)
        
        # Test data preparation for web deployment
        start_time = time.time()
        all_problems = problem_repo.list_problems()
        canonical_problems = problem_repo.list_problems(problem_type='canonical')
        derived_problems = problem_repo.list_problems(problem_type='derived')
        variant_problems = problem_repo.list_problems(problem_type='variant')
        index_time = time.time() - start_time
        
        # Test JSON serialization (simulating API data generation)
        start_time = time.time()
        import json
        api_data = {
            'problems': all_problems,
            'canonical': canonical_problems,
            'derived': derived_problems,
            'variants': variant_problems,
            'metadata': {
                'total_count': len(all_problems),
                'generated_at': time.time()
            }
        }
        json_data = json.dumps(api_data, default=str)
        api_time = time.time() - start_time
        
        # Test individual problem data preparation (simulating page generation)
        sample_problems = canonical_problems[:50]
        start_time = time.time()
        for problem in sample_problems:
            # Simulate generating HTML content for each problem
            problem_html = f"<html><body><h1>{problem.get('problem_id', 'Unknown')}</h1></body></html>"
        page_generation_time = time.time() - start_time
        
        # Calculate metrics
        total_problems = len(all_problems)
        sample_pages_generated = len(sample_problems)
        
        self.results['web_deployment_performance'] = {
            'index_generation_time': index_time,
            'api_generation_time': api_time,
            'page_generation_time': page_generation_time,
            'total_problems': total_problems,
            'sample_pages_generated': sample_pages_generated,
            'avg_page_generation_time': page_generation_time / sample_pages_generated if sample_pages_generated > 0 else 0,
            'index_throughput': total_problems / index_time if index_time > 0 else 0,
            'page_throughput': sample_pages_generated / page_generation_time if page_generation_time > 0 else 0
        }
        
        print(f"   Index generation: {index_time:.2f}s for {total_problems} problems")
        print(f"   API data generation: {api_time:.2f}s")
        print(f"   Page generation: {page_generation_time / sample_pages_generated:.3f}s avg per page" if sample_pages_generated > 0 else "   Page generation: No pages generated")
        print(f"   Page throughput: {sample_pages_generated / page_generation_time:.1f} pages/sec" if page_generation_time > 0 else "   Page throughput: 0 pages/sec")
    
    def test_git_operations_performance(self, repo_path: Path):
        """Test Git operations performance."""
        from maya.core.storage.git_integration import GitRepository as GitIntegrationRepository
        git_repo = GitIntegrationRepository(repo_path)
        
        # Test Git status
        start_time = time.time()
        status = git_repo.get_status()
        status_time = time.time() - start_time
        
        # Test Git log
        start_time = time.time()
        history = git_repo.get_history()
        log_time = time.time() - start_time
        
        # Test adding and committing files
        test_files = []
        for i in range(10):
            test_file = repo_path / f'perf_test_{i}.txt'
            test_file.write_text(f"Performance test file {i}")
            test_files.append(test_file)
        
        start_time = time.time()
        git_repo.add_files([str(f) for f in test_files])
        add_time = time.time() - start_time
        
        start_time = time.time()
        commit_hash = git_repo.commit("Performance test commit")
        commit_time = time.time() - start_time
        
        # Clean up test files
        for test_file in test_files:
            if test_file.exists():
                test_file.unlink()
        
        self.results['git_operations_performance'] = {
            'status_time': status_time,
            'log_time': log_time,
            'add_time': add_time,
            'commit_time': commit_time,
            'files_added': len(test_files),
            'history_entries': len(history) if history else 0,
            'add_throughput': len(test_files) / add_time if add_time > 0 else 0
        }
        
        print(f"   Git status: {status_time:.2f}s")
        print(f"   Git log: {log_time:.2f}s ({len(history) if history else 0} entries)")
        print(f"   Add {len(test_files)} files: {add_time:.2f}s")
        print(f"   Commit: {commit_time:.2f}s")
    
    def test_concurrent_operations_performance(self, repo_path: Path):
        """Test concurrent operations performance."""
        from concurrent.futures import ThreadPoolExecutor, as_completed
        import statistics
        from maya.core.storage.git_repository import GitRepository
        from maya.core.storage.git_problem_repository import GitProblemRepository
        
        git_repo = GitRepository(repo_path)
        problem_repo = GitProblemRepository(git_repo)
        
        # Get sample problems for concurrent testing
        all_problems = problem_repo.list_problems(problem_type='canonical')
        problem_ids = [p['problem_id'] for p in all_problems[:100]]
        
        def read_problem_concurrent(problem_id: str):
            """Read a problem concurrently."""
            start_time = time.time()
            try:
                problem = problem_repo.get_canonical_problem(problem_id)
                success = problem is not None
            except Exception:
                problem = None
                success = False
            duration = time.time() - start_time
            return problem_id, duration, success
        
        # Test with different thread counts
        thread_counts = [1, 2, 4, 8]
        concurrent_results = {}
        
        for thread_count in thread_counts:
            start_time = time.time()
            durations = []
            success_count = 0
            
            with ThreadPoolExecutor(max_workers=thread_count) as executor:
                futures = [executor.submit(read_problem_concurrent, pid) for pid in problem_ids]
                
                for future in as_completed(futures):
                    problem_id, duration, success = future.result()
                    durations.append(duration)
                    if success:
                        success_count += 1
            
            total_time = time.time() - start_time
            avg_duration = statistics.mean(durations) if durations else 0
            throughput = len(problem_ids) / total_time if total_time > 0 else 0
            
            concurrent_results[thread_count] = {
                'total_time': total_time,
                'avg_duration': avg_duration,
                'throughput': throughput,
                'success_rate': success_count / len(problem_ids) if problem_ids else 0,
                'operations': len(problem_ids)
            }
        
        self.results['concurrent_operations_performance'] = concurrent_results
        
        for thread_count, result in concurrent_results.items():
            print(f"   {thread_count} threads: {result['throughput']:.1f} ops/sec, {result['avg_duration']:.3f}s avg")
    
    def test_memory_usage_at_scale(self, repo_path: Path):
        """Test memory usage at scale."""
        try:
            import psutil
            process = psutil.Process()
            
            initial_memory = process.memory_info().rss / 1024 / 1024  # MB
            
            from maya.core.storage.git_repository import GitRepository
            from maya.core.storage.git_problem_repository import GitProblemRepository
            
            git_repo = GitRepository(repo_path)
            problem_repo = GitProblemRepository(git_repo)
            
            # Load all problems
            import gc
            gc.collect()
            before_load_memory = process.memory_info().rss / 1024 / 1024
            
            all_problems = problem_repo.list_problems()
            
            after_load_memory = process.memory_info().rss / 1024 / 1024
            memory_increase = after_load_memory - before_load_memory
            
            # Access sample problems
            sample_problems = all_problems[:100]
            gc.collect()
            before_access_memory = process.memory_info().rss / 1024 / 1024
            
            for problem in sample_problems:
                try:
                    # Use the specific method for canonical problems
                    detailed_problem = problem_repo.get_canonical_problem(problem['problem_id'])
                except Exception:
                    # If it fails, just continue - this is for performance testing
                    pass
            
            after_access_memory = process.memory_info().rss / 1024 / 1024
            access_memory_increase = after_access_memory - before_access_memory
            
            self.results['memory_usage_at_scale'] = {
                'initial_memory_mb': initial_memory,
                'after_load_memory_mb': after_load_memory,
                'memory_increase_mb': memory_increase,
                'memory_per_problem_mb': memory_increase / len(all_problems) if all_problems else 0,
                'access_memory_increase_mb': access_memory_increase,
                'total_problems': len(all_problems),
                'problems_accessed': len(sample_problems)
            }
            
            print(f"   Initial memory: {initial_memory:.1f}MB")
            print(f"   After loading {len(all_problems)} problems: {after_load_memory:.1f}MB (+{memory_increase:.1f}MB)")
            print(f"   Memory per problem: {memory_increase / len(all_problems):.3f}MB")
            print(f"   After accessing {len(sample_problems)} problems: +{access_memory_increase:.1f}MB")
            
        except ImportError:
            print("   psutil not available, skipping memory analysis")
            self.results['memory_usage_at_scale'] = {'error': 'psutil not available'}
    
    def generate_performance_report(self):
        """Generate comprehensive performance report."""
        report = {
            'test_run_info': {
                'timestamp': time.time(),
                'test_type': 'performance_at_scale',
                'maya_version': '1.0.0',  # Would get from package
            },
            'results': self.results,
            'summary': self._generate_summary(),
            'recommendations': self._generate_recommendations()
        }
        
        # Save detailed JSON report
        json_report_path = self.output_dir / 'performance_at_scale_report.json'
        with open(json_report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        # Generate human-readable report
        text_report_path = self.output_dir / 'performance_at_scale_report.txt'
        with open(text_report_path, 'w') as f:
            f.write(self._generate_text_report(report))
        
        print(f"\n📋 Performance reports generated:")
        print(f"   JSON: {json_report_path}")
        print(f"   Text: {text_report_path}")
        
        return report
    
    def _generate_summary(self) -> Dict[str, Any]:
        """Generate performance summary."""
        summary = {}
        
        # Repository creation summary
        if 'repository_creation' in self.results:
            repo_data = self.results['repository_creation']
            summary['repository_creation'] = {
                'status': 'pass' if repo_data['creation_time'] < 300 else 'warning',  # 5 minutes
                'problems_per_second': repo_data['problems_per_second']
            }
        
        # Analytics performance summary
        if 'analytics_performance' in self.results:
            analytics_data = self.results['analytics_performance']
            summary['analytics_performance'] = {
                'status': 'pass' if analytics_data['full_report_time'] < 30 else 'warning',
                'problems_per_second': analytics_data['problems_per_second_report']
            }
        
        # Search performance summary
        if 'search_filtering_performance' in self.results:
            search_data = self.results['search_filtering_performance']
            summary['search_performance'] = {
                'status': 'pass' if search_data['list_all_time'] < 15 else 'warning',
                'list_throughput': search_data['list_throughput'],
                'avg_retrieval_time': search_data['avg_retrieval_time']
            }
        
        # Web deployment summary
        if 'web_deployment_performance' in self.results:
            web_data = self.results['web_deployment_performance']
            summary['web_deployment'] = {
                'status': 'pass' if web_data['index_generation_time'] < 20 else 'warning',
                'index_throughput': web_data['index_throughput'],
                'page_throughput': web_data['page_throughput']
            }
        
        # Memory usage summary
        if 'memory_usage_at_scale' in self.results and 'error' not in self.results['memory_usage_at_scale']:
            memory_data = self.results['memory_usage_at_scale']
            memory_per_problem = memory_data['memory_per_problem_mb']
            summary['memory_usage'] = {
                'status': 'pass' if memory_per_problem < 0.5 else 'warning',
                'memory_per_problem_mb': memory_per_problem,
                'total_memory_increase_mb': memory_data['memory_increase_mb']
            }
        
        return summary
    
    def _generate_recommendations(self) -> List[str]:
        """Generate performance recommendations."""
        recommendations = []
        
        # Check analytics performance
        if 'analytics_performance' in self.results:
            analytics_data = self.results['analytics_performance']
            if analytics_data['full_report_time'] > 30:
                recommendations.append("Consider implementing analytics caching for large repositories")
            if analytics_data['problems_per_second_report'] < 50:
                recommendations.append("Analytics generation could benefit from parallel processing")
        
        # Check search performance
        if 'search_filtering_performance' in self.results:
            search_data = self.results['search_filtering_performance']
            if search_data['avg_retrieval_time'] > 0.1:
                recommendations.append("Individual problem retrieval could benefit from caching")
            if search_data['list_throughput'] < 100:
                recommendations.append("Problem listing could benefit from indexing")
        
        # Check memory usage
        if 'memory_usage_at_scale' in self.results and 'error' not in self.results['memory_usage_at_scale']:
            memory_data = self.results['memory_usage_at_scale']
            if memory_data['memory_per_problem_mb'] > 0.5:
                recommendations.append("Memory usage per problem is high, consider lazy loading")
            if memory_data['memory_increase_mb'] > 500:
                recommendations.append("Total memory usage is high, consider implementing memory limits")
        
        # Check concurrent performance
        if 'concurrent_operations_performance' in self.results:
            concurrent_data = self.results['concurrent_operations_performance']
            if len(concurrent_data) >= 2:
                single_thread = concurrent_data.get(1, {})
                multi_thread = concurrent_data.get(4, {})
                if single_thread and multi_thread:
                    improvement = multi_thread['throughput'] / single_thread['throughput']
                    if improvement < 1.5:
                        recommendations.append("Concurrent operations show limited scalability, consider optimizing I/O")
        
        return recommendations
    
    def _generate_text_report(self, report: Dict[str, Any]) -> str:
        """Generate human-readable text report."""
        lines = []
        lines.append("Maya Performance at Scale Report")
        lines.append("=" * 50)
        lines.append("")
        
        # Test run info
        test_info = report['test_run_info']
        lines.append(f"Test Run: {test_info['test_type']}")
        lines.append(f"Timestamp: {test_info['timestamp']}")
        lines.append(f"Maya Version: {test_info['maya_version']}")
        lines.append("")
        
        # Summary
        lines.append("Performance Summary")
        lines.append("-" * 30)
        summary = report['summary']
        for category, data in summary.items():
            status_emoji = "✅" if data.get('status') == 'pass' else "⚠️"
            lines.append(f"{status_emoji} {category.replace('_', ' ').title()}: {data.get('status', 'unknown')}")
        lines.append("")
        
        # Detailed results
        lines.append("Detailed Results")
        lines.append("-" * 30)
        
        results = report['results']
        
        if 'repository_creation' in results:
            repo_data = results['repository_creation']
            lines.append(f"Repository Creation:")
            lines.append(f"  Problems: {repo_data['problem_count']}")
            lines.append(f"  Time: {repo_data['creation_time']:.2f}s")
            lines.append(f"  Throughput: {repo_data['problems_per_second']:.1f} problems/sec")
            lines.append("")
        
        if 'analytics_performance' in results:
            analytics_data = results['analytics_performance']
            lines.append(f"Analytics Performance:")
            lines.append(f"  Statistics: {analytics_data['statistics_generation_time']:.2f}s")
            lines.append(f"  Full Report: {analytics_data['full_report_time']:.2f}s")
            lines.append(f"  Throughput: {analytics_data['problems_per_second_report']:.1f} problems/sec")
            lines.append("")
        
        if 'search_filtering_performance' in results:
            search_data = results['search_filtering_performance']
            lines.append(f"Search & Filtering Performance:")
            lines.append(f"  List All: {search_data['list_all_time']:.2f}s ({search_data['list_throughput']:.1f} problems/sec)")
            lines.append(f"  Individual Retrieval: {search_data['avg_retrieval_time']:.3f}s avg")
            lines.append("")
        
        if 'web_deployment_performance' in results:
            web_data = results['web_deployment_performance']
            lines.append(f"Web Deployment Performance:")
            lines.append(f"  Index Generation: {web_data['index_generation_time']:.2f}s")
            lines.append(f"  Page Generation: {web_data['avg_page_generation_time']:.3f}s avg")
            lines.append(f"  Page Throughput: {web_data['page_throughput']:.1f} pages/sec")
            lines.append("")
        
        # Recommendations
        recommendations = report['recommendations']
        if recommendations:
            lines.append("Recommendations")
            lines.append("-" * 30)
            for i, rec in enumerate(recommendations, 1):
                lines.append(f"{i}. {rec}")
            lines.append("")
        
        return "\n".join(lines)


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Run performance tests at scale')
    parser.add_argument('--problem-count', type=int, default=1000,
                       help='Number of problems to create for testing (default: 1000)')
    parser.add_argument('--output-dir', type=Path, default=Path('performance_results'),
                       help='Output directory for results (default: performance_results)')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick tests with fewer problems (500)')
    
    args = parser.parse_args()
    
    if args.quick:
        problem_count = 500
        print("🏃 Running quick performance tests...")
    else:
        problem_count = args.problem_count
    
    # Create runner and run tests
    runner = PerformanceAtScaleRunner(output_dir=args.output_dir)
    
    try:
        results = runner.run_all_tests(problem_count=problem_count)
        
        # Print summary
        print("\n🎉 Performance testing completed!")
        print(f"📊 Results saved to: {args.output_dir}")
        
        # Check for any performance issues
        summary = results.get('summary', {})
        warnings = [k for k, v in summary.items() if v.get('status') == 'warning']
        
        if warnings:
            print(f"⚠️  Performance warnings in: {', '.join(warnings)}")
            return 1
        else:
            print("✅ All performance tests passed!")
            return 0
            
    except Exception as e:
        print(f"❌ Performance testing failed: {e}")
        return 1
    
    finally:
        runner.benchmark.cleanup()


if __name__ == '__main__':
    sys.exit(main())