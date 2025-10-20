"""
Performance monitoring and optimization CLI commands.

This module provides CLI commands for monitoring performance, managing caches,
and running benchmarks for Git-based Maya operations.
"""

import click
import json
from pathlib import Path
from typing import Optional

from ..utils import get_console
from ...core.storage.git_cache import get_global_cache, configure_cache
from ...core.analytics.git_metrics import get_global_monitor, configure_monitoring
from ...core.analytics.git_benchmark import GitBenchmark, create_default_benchmark_suite
from ...core.analytics.git_memory_optimizer import MemoryOptimizedGitRepository, MemoryStats


@click.group()
def performance():
    """Performance monitoring and optimization commands."""
    pass


@performance.command()
@click.option('--cache-dir', type=click.Path(), help='Custom cache directory')
@click.option('--cache-size', default=1000, help='Memory cache size')
@click.option('--ttl', default=3600, help='Cache TTL in seconds')
def configure_cache(cache_dir: Optional[str], cache_size: int, ttl: int):
    """Configure caching settings."""
    cache_dir_path = Path(cache_dir) if cache_dir else None
    
    cache = configure_cache(
        cache_dir=cache_dir_path,
        memory_cache_size=cache_size,
        default_ttl=float(ttl)
    )
    
    click.echo(f"✅ Cache configured:")
    click.echo(f"   Directory: {cache.cache_dir}")
    click.echo(f"   Memory cache size: {cache_size}")
    click.echo(f"   Default TTL: {ttl} seconds")


@performance.command()
def cache_stats():
    """Show cache statistics."""
    cache = get_global_cache()
    stats = cache.get_cache_stats()
    
    click.echo("📊 Cache Statistics:")
    click.echo(f"   Hit rate: {stats['hit_rate_percent']:.1f}%")
    click.echo(f"   Total requests: {stats['total_requests']}")
    click.echo(f"   Cache hits: {stats['hits']}")
    click.echo(f"   Cache misses: {stats['misses']}")
    click.echo(f"   Memory cache size: {stats['memory_cache']['size']}/{stats['memory_cache']['max_size']}")
    click.echo(f"   Disk cache files: {stats['disk_cache_files']}")
    click.echo(f"   Disk reads: {stats['disk_reads']}")
    click.echo(f"   Disk writes: {stats['disk_writes']}")


@performance.command()
@click.confirmation_option(prompt='Are you sure you want to clear all caches?')
def clear_cache():
    """Clear all cached data."""
    cache = get_global_cache()
    cache.clear_cache()
    click.echo("✅ All caches cleared")


@performance.command()
@click.option('--memory-tracking/--no-memory-tracking', default=True, help='Enable memory tracking')
@click.option('--cpu-tracking/--no-cpu-tracking', default=True, help='Enable CPU tracking')
@click.option('--max-metrics', default=1000, help='Maximum metrics per operation')
def configure_monitoring(memory_tracking: bool, cpu_tracking: bool, max_metrics: int):
    """Configure performance monitoring."""
    monitor = configure_monitoring(
        max_metrics_per_operation=max_metrics,
        enable_memory_tracking=memory_tracking,
        enable_cpu_tracking=cpu_tracking
    )
    
    click.echo(f"✅ Performance monitoring configured:")
    click.echo(f"   Memory tracking: {'enabled' if memory_tracking else 'disabled'}")
    click.echo(f"   CPU tracking: {'enabled' if cpu_tracking else 'disabled'}")
    click.echo(f"   Max metrics per operation: {max_metrics}")


@performance.command()
@click.option('--operation', help='Show metrics for specific operation')
@click.option('--export', type=click.Path(), help='Export metrics to JSON file')
def metrics(operation: Optional[str], export: Optional[str]):
    """Show performance metrics."""
    monitor = get_global_monitor()
    
    if operation:
        # Show metrics for specific operation
        agg_metrics = monitor.get_aggregated_metrics(operation)
        
        click.echo(f"📈 Metrics for {operation}:")
        click.echo(f"   Operations: {agg_metrics.count}")
        click.echo(f"   Average duration: {agg_metrics.avg_duration:.3f}s")
        click.echo(f"   Min duration: {agg_metrics.min_duration:.3f}s")
        click.echo(f"   Max duration: {agg_metrics.max_duration:.3f}s")
        click.echo(f"   Median duration: {agg_metrics.median_duration:.3f}s")
        click.echo(f"   95th percentile: {agg_metrics.p95_duration:.3f}s")
        click.echo(f"   Success rate: {agg_metrics.success_rate:.1f}%")
        click.echo(f"   Average memory delta: {agg_metrics.avg_memory_delta:.1f} MB")
        click.echo(f"   Average CPU: {agg_metrics.avg_cpu_percent:.1f}%")
    else:
        # Show all metrics
        all_metrics = monitor.get_all_aggregated_metrics()
        
        if not all_metrics:
            click.echo("No performance metrics available")
            return
        
        click.echo("📈 Performance Metrics Summary:")
        for op_name, agg_metrics in all_metrics.items():
            click.echo(f"\n{op_name}:")
            click.echo(f"   Operations: {agg_metrics.count}")
            click.echo(f"   Avg duration: {agg_metrics.avg_duration:.3f}s")
            click.echo(f"   Success rate: {agg_metrics.success_rate:.1f}%")
    
    # Export if requested
    if export:
        export_path = Path(export)
        monitor.export_metrics(export_path, operation)
        click.echo(f"✅ Metrics exported to {export_path}")


@performance.command()
@click.option('--threshold', default=5.0, help='Slow operation threshold in seconds')
def slow_operations(threshold: float):
    """Show slow operations."""
    monitor = get_global_monitor()
    slow_ops = monitor.get_slow_operations(threshold)
    
    if not slow_ops:
        click.echo(f"No operations slower than {threshold}s found")
        return
    
    click.echo(f"🐌 Operations slower than {threshold}s:")
    for op in slow_ops[:10]:  # Show top 10
        click.echo(f"   {op.operation_name}: {op.duration:.3f}s")
        if op.error_message:
            click.echo(f"      Error: {op.error_message}")


@performance.command()
def memory_stats():
    """Show current memory usage."""
    stats = MemoryStats.current()
    
    click.echo("💾 Memory Statistics:")
    click.echo(f"   Current usage: {stats.current_mb:.1f} MB")
    click.echo(f"   Peak usage: {stats.peak_mb:.1f} MB")
    click.echo(f"   Available: {stats.available_mb:.1f} MB")
    click.echo(f"   System usage: {stats.percent_used:.1f}%")


@performance.command()
@click.option('--problem-count', default=100, help='Number of test problems to create')
@click.option('--iterations', default=50, help='Number of iterations per test')
@click.option('--output', type=click.Path(), help='Output file for results')
def benchmark(problem_count: int, iterations: int, output: Optional[str]):
    """Run performance benchmarks."""
    click.echo(f"🏃 Running benchmarks with {problem_count} problems, {iterations} iterations...")
    
    benchmark_tool = GitBenchmark()
    
    try:
        # Create test repository
        with click.progressbar(length=1, label='Creating test repository') as bar:
            repo_path = benchmark_tool.create_test_repository(problem_count)
            bar.update(1)
        
        # Run Git operation benchmarks
        with click.progressbar(length=1, label='Benchmarking Git operations') as bar:
            git_results = benchmark_tool.benchmark_git_operations(
                repo_path,
                ['status', 'log'],
                iterations
            )
            bar.update(1)
        
        # Run problem operation benchmarks
        with click.progressbar(length=1, label='Benchmarking problem operations') as bar:
            problem_results = benchmark_tool.benchmark_problem_operations(
                repo_path,
                ['read_metadata', 'read_latex', 'list_problems'],
                iterations
            )
            bar.update(1)
        
        # Display results
        click.echo("\n📊 Benchmark Results:")
        
        click.echo("\nGit Operations:")
        for op_name, result in git_results.items():
            click.echo(f"   {op_name}:")
            click.echo(f"      Avg duration: {result.avg_duration:.3f}s")
            click.echo(f"      Throughput: {result.throughput_ops_per_sec:.1f} ops/sec")
            click.echo(f"      Success rate: {result.success_rate:.1f}%")
        
        click.echo("\nProblem Operations:")
        for op_name, result in problem_results.items():
            click.echo(f"   {op_name}:")
            click.echo(f"      Avg duration: {result.avg_duration:.3f}s")
            click.echo(f"      Throughput: {result.throughput_ops_per_sec:.1f} ops/sec")
            click.echo(f"      Success rate: {result.success_rate:.1f}%")
        
        # Export results if requested
        if output:
            output_path = Path(output)
            all_results = {
                'git_operations': git_results,
                'problem_operations': problem_results,
                'test_config': {
                    'problem_count': problem_count,
                    'iterations': iterations
                }
            }
            benchmark_tool.export_benchmark_results(all_results, output_path)
            click.echo(f"\n✅ Results exported to {output_path}")
    
    finally:
        # Cleanup
        benchmark_tool.cleanup()


@performance.command()
@click.argument('project_path', type=click.Path(exists=True))
@click.option('--memory-limit', default=1000, help='Memory limit in MB')
def optimize_memory(project_path: str, memory_limit: int):
    """Optimize memory usage for a Maya project."""
    project_path = Path(project_path)
    
    # Simple validation - check if it's a directory with .maya or .git
    if not (project_path.is_dir() and ((project_path / '.maya').exists() or (project_path / '.git').exists())):
        click.echo("❌ Not a valid Maya project (missing .maya or .git directory)")
        return
    
    click.echo(f"🔧 Optimizing memory for project: {project_path}")
    
    # Create memory-optimized repository
    repo = MemoryOptimizedGitRepository(
        project_path,
        {'memory_limit_mb': memory_limit}
    )
    
    # Show initial memory stats
    initial_stats = repo.get_memory_stats()
    click.echo(f"Initial memory usage: {initial_stats['system_memory']['current_mb']:.1f} MB")
    
    # Perform optimization
    optimization_result = repo.optimize_memory()
    
    click.echo(f"✅ Memory optimization completed:")
    click.echo(f"   Memory freed: {optimization_result['memory_freed_mb']:.1f} MB")
    click.echo(f"   Final memory usage: {optimization_result['final_memory_mb']:.1f} MB")
    
    if optimization_result['optimization_successful']:
        click.echo("   Optimization successful! 🎉")
    else:
        click.echo("   No memory was freed during optimization")


@performance.command()
@click.argument('project_path', type=click.Path(exists=True))
def project_stats(project_path: str):
    """Show performance statistics for a Maya project."""
    project_path = Path(project_path)
    
    # Simple validation - check if it's a directory with .maya or .git
    if not (project_path.is_dir() and ((project_path / '.maya').exists() or (project_path / '.git').exists())):
        click.echo("❌ Not a valid Maya project (missing .maya or .git directory)")
        return
    
    # Create memory-optimized repository
    repo = MemoryOptimizedGitRepository(project_path)
    
    # Get project statistics
    problems = repo.list_problems()
    canonical_problems = repo.list_problems(problem_type='canonical')
    derived_problems = repo.list_problems(problem_type='derived')
    variant_problems = repo.list_problems(problem_type='variant')
    
    memory_stats = repo.get_memory_stats()
    
    click.echo(f"📊 Project Statistics for {project_path.name}:")
    click.echo(f"   Total problems: {len(problems)}")
    click.echo(f"   Canonical problems: {len(canonical_problems)}")
    click.echo(f"   Derived problems: {len(derived_problems)}")
    click.echo(f"   Variant problems: {len(variant_problems)}")
    
    click.echo(f"\n💾 Memory Usage:")
    click.echo(f"   Current system memory: {memory_stats['system_memory']['current_mb']:.1f} MB")
    click.echo(f"   Available memory: {memory_stats['system_memory']['available_mb']:.1f} MB")
    click.echo(f"   Problem cache size: {memory_stats['loader_memory']['problem_cache_size']}")
    click.echo(f"   Metadata cache size: {memory_stats['loader_memory']['metadata_cache_size']}")
    click.echo(f"   Index loaded: {'Yes' if memory_stats['loader_memory']['index_loaded'] else 'No'}")
    
    if memory_stats['loader_memory']['index_loaded']:
        click.echo(f"   Indexed problems: {memory_stats['loader_memory']['index_size']}")


if __name__ == '__main__':
    performance()