#!/usr/bin/env python3
"""
Performance regression checker for Maya modular architecture.

This script analyzes benchmark results and checks for performance regressions
compared to baseline measurements.
"""

import json
import sys
from pathlib import Path
from typing import Dict, Any, List
import argparse


class PerformanceRegressionChecker:
    """Check for performance regressions in benchmark results."""
    
    def __init__(self, baseline_file: Path = None):
        """Initialize with optional baseline file."""
        self.baseline_file = baseline_file or Path("performance_baseline.json")
        self.baseline_data = self._load_baseline()
        
        # Performance thresholds (percentage increase that triggers warning/error)
        self.warning_threshold = 20  # 20% slower triggers warning
        self.error_threshold = 50    # 50% slower triggers error
        
        # Memory thresholds (MB increase)
        self.memory_warning_threshold = 50   # 50MB increase triggers warning
        self.memory_error_threshold = 100    # 100MB increase triggers error
    
    def _load_baseline(self) -> Dict[str, Any]:
        """Load baseline performance data."""
        if not self.baseline_file.exists():
            print(f"Warning: Baseline file {self.baseline_file} not found. Creating new baseline.")
            return {}
        
        try:
            with open(self.baseline_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading baseline: {e}")
            return {}
    
    def _save_baseline(self, data: Dict[str, Any]) -> None:
        """Save new baseline data."""
        try:
            with open(self.baseline_file, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"Saved new baseline to {self.baseline_file}")
        except Exception as e:
            print(f"Error saving baseline: {e}")
    
    def check_benchmark_results(self, results_file: Path) -> Dict[str, Any]:
        """Check benchmark results for regressions."""
        try:
            with open(results_file, 'r') as f:
                current_data = json.load(f)
        except Exception as e:
            print(f"Error loading benchmark results: {e}")
            return {'error': str(e)}
        
        if not self.baseline_data:
            # No baseline exists, save current as baseline
            self._save_baseline(current_data)
            return {
                'status': 'baseline_created',
                'message': 'No baseline found. Current results saved as new baseline.'
            }
        
        # Compare current results with baseline
        comparison_results = self._compare_results(current_data, self.baseline_data)
        
        # Determine overall status
        has_errors = any(r.get('status') == 'error' for r in comparison_results['comparisons'])
        has_warnings = any(r.get('status') == 'warning' for r in comparison_results['comparisons'])
        
        if has_errors:
            comparison_results['overall_status'] = 'error'
        elif has_warnings:
            comparison_results['overall_status'] = 'warning'
        else:
            comparison_results['overall_status'] = 'pass'
        
        return comparison_results
    
    def _compare_results(self, current: Dict[str, Any], baseline: Dict[str, Any]) -> Dict[str, Any]:
        """Compare current results with baseline."""
        comparisons = []
        
        # Extract benchmarks from both datasets
        current_benchmarks = self._extract_benchmarks(current)
        baseline_benchmarks = self._extract_benchmarks(baseline)
        
        for benchmark_name, current_stats in current_benchmarks.items():
            if benchmark_name not in baseline_benchmarks:
                comparisons.append({
                    'benchmark': benchmark_name,
                    'status': 'new',
                    'message': 'New benchmark (no baseline for comparison)'
                })
                continue
            
            baseline_stats = baseline_benchmarks[benchmark_name]
            comparison = self._compare_benchmark(benchmark_name, current_stats, baseline_stats)
            comparisons.append(comparison)
        
        # Check for removed benchmarks
        for benchmark_name in baseline_benchmarks:
            if benchmark_name not in current_benchmarks:
                comparisons.append({
                    'benchmark': benchmark_name,
                    'status': 'removed',
                    'message': 'Benchmark removed from current run'
                })
        
        return {
            'comparisons': comparisons,
            'summary': self._generate_summary(comparisons)
        }
    
    def _extract_benchmarks(self, data: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """Extract benchmark data from results."""
        benchmarks = {}
        
        # Handle pytest-benchmark format
        if 'benchmarks' in data:
            for benchmark in data['benchmarks']:
                name = benchmark.get('name', 'unknown')
                stats = benchmark.get('stats', {})
                benchmarks[name] = {
                    'mean': stats.get('mean', 0),
                    'min': stats.get('min', 0),
                    'max': stats.get('max', 0),
                    'stddev': stats.get('stddev', 0),
                    'rounds': stats.get('rounds', 0)
                }
        
        # Handle custom format
        elif 'performance_results' in data:
            for name, stats in data['performance_results'].items():
                benchmarks[name] = stats
        
        return benchmarks
    
    def _compare_benchmark(self, name: str, current: Dict[str, Any], baseline: Dict[str, Any]) -> Dict[str, Any]:
        """Compare a single benchmark with its baseline."""
        current_mean = current.get('mean', 0)
        baseline_mean = baseline.get('mean', 0)
        
        if baseline_mean == 0:
            return {
                'benchmark': name,
                'status': 'error',
                'message': 'Baseline mean is zero, cannot compare'
            }
        
        # Calculate percentage change
        percent_change = ((current_mean - baseline_mean) / baseline_mean) * 100
        
        # Determine status based on thresholds
        if percent_change > self.error_threshold:
            status = 'error'
            message = f'Performance regression: {percent_change:.1f}% slower than baseline'
        elif percent_change > self.warning_threshold:
            status = 'warning'
            message = f'Performance degradation: {percent_change:.1f}% slower than baseline'
        elif percent_change < -10:  # Significant improvement
            status = 'improvement'
            message = f'Performance improvement: {abs(percent_change):.1f}% faster than baseline'
        else:
            status = 'pass'
            message = f'Performance within acceptable range: {percent_change:.1f}% change'
        
        return {
            'benchmark': name,
            'status': status,
            'message': message,
            'current_mean': current_mean,
            'baseline_mean': baseline_mean,
            'percent_change': percent_change,
            'details': {
                'current': current,
                'baseline': baseline
            }
        }
    
    def _generate_summary(self, comparisons: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate summary of comparison results."""
        total = len(comparisons)
        passed = len([c for c in comparisons if c['status'] == 'pass'])
        warnings = len([c for c in comparisons if c['status'] == 'warning'])
        errors = len([c for c in comparisons if c['status'] == 'error'])
        improvements = len([c for c in comparisons if c['status'] == 'improvement'])
        new = len([c for c in comparisons if c['status'] == 'new'])
        removed = len([c for c in comparisons if c['status'] == 'removed'])
        
        return {
            'total_benchmarks': total,
            'passed': passed,
            'warnings': warnings,
            'errors': errors,
            'improvements': improvements,
            'new_benchmarks': new,
            'removed_benchmarks': removed
        }
    
    def print_results(self, results: Dict[str, Any]) -> None:
        """Print formatted results."""
        if 'error' in results:
            print(f"❌ Error: {results['error']}")
            return
        
        if results.get('status') == 'baseline_created':
            print(f"ℹ️  {results['message']}")
            return
        
        summary = results.get('summary', {})
        overall_status = results.get('overall_status', 'unknown')
        
        # Print summary
        print("\n📊 Performance Regression Check Results")
        print("=" * 50)
        print(f"Total benchmarks: {summary.get('total_benchmarks', 0)}")
        print(f"✅ Passed: {summary.get('passed', 0)}")
        print(f"⚠️  Warnings: {summary.get('warnings', 0)}")
        print(f"❌ Errors: {summary.get('errors', 0)}")
        print(f"🚀 Improvements: {summary.get('improvements', 0)}")
        print(f"🆕 New: {summary.get('new_benchmarks', 0)}")
        print(f"🗑️  Removed: {summary.get('removed_benchmarks', 0)}")
        
        # Print overall status
        status_emoji = {
            'pass': '✅',
            'warning': '⚠️',
            'error': '❌'
        }
        print(f"\n{status_emoji.get(overall_status, '❓')} Overall Status: {overall_status.upper()}")
        
        # Print detailed results
        comparisons = results.get('comparisons', [])
        
        # Group by status
        for status in ['error', 'warning', 'improvement', 'new', 'removed']:
            status_comparisons = [c for c in comparisons if c['status'] == status]
            if status_comparisons:
                print(f"\n{status_emoji.get(status, '📋')} {status.title()} ({len(status_comparisons)}):")
                for comp in status_comparisons:
                    print(f"  • {comp['benchmark']}: {comp['message']}")
                    if 'current_mean' in comp and 'baseline_mean' in comp:
                        print(f"    Current: {comp['current_mean']:.4f}s, Baseline: {comp['baseline_mean']:.4f}s")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Check for performance regressions')
    parser.add_argument('results_file', type=Path, help='Benchmark results file (JSON)')
    parser.add_argument('--baseline', type=Path, help='Baseline file (default: performance_baseline.json)')
    parser.add_argument('--warning-threshold', type=float, default=20, 
                       help='Warning threshold percentage (default: 20)')
    parser.add_argument('--error-threshold', type=float, default=50,
                       help='Error threshold percentage (default: 50)')
    parser.add_argument('--update-baseline', action='store_true',
                       help='Update baseline with current results')
    
    args = parser.parse_args()
    
    if not args.results_file.exists():
        print(f"❌ Error: Results file {args.results_file} not found")
        sys.exit(1)
    
    # Create checker
    checker = PerformanceRegressionChecker(baseline_file=args.baseline)
    checker.warning_threshold = args.warning_threshold
    checker.error_threshold = args.error_threshold
    
    # Check results
    results = checker.check_benchmark_results(args.results_file)
    
    # Print results
    checker.print_results(results)
    
    # Update baseline if requested
    if args.update_baseline and 'error' not in results:
        try:
            with open(args.results_file, 'r') as f:
                current_data = json.load(f)
            checker._save_baseline(current_data)
        except Exception as e:
            print(f"❌ Error updating baseline: {e}")
    
    # Exit with appropriate code
    if 'error' in results:
        sys.exit(1)
    
    overall_status = results.get('overall_status', 'pass')
    if overall_status == 'error':
        sys.exit(1)
    elif overall_status == 'warning':
        sys.exit(0)  # Warnings don't fail CI by default
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()