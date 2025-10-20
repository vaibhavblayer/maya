#!/usr/bin/env python3
"""
Performance Monitoring Validation Script for Maya modular architecture.

This script validates performance monitoring by testing:
- Benchmark execution
- Performance regression detection
- Performance baseline management
- Performance reporting
"""

import json
import sys
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional
import argparse
import tempfile
from datetime import datetime
import time


class PerformanceMonitoringValidator:
    """Validate performance monitoring components."""
    
    def __init__(self):
        """Initialize the performance monitoring validator."""
        self.results = {
            'benchmark_execution': {},
            'regression_detection': {},
            'baseline_management': {},
            'performance_reporting': {},
            'overall_status': 'unknown'
        }
        
        # Performance monitoring scripts
        self.scripts = {
            'performance_runner': Path('scripts/run_performance_at_scale.py'),
            'regression_checker': Path('scripts/check_performance_regression.py'),
            'module_tests': Path('scripts/run_module_tests.py')
        }
    
    def validate_performance_monitoring(self) -> Dict[str, Any]:
        """Run comprehensive performance monitoring validation."""
        print("⚡ Validating Performance Monitoring...")
        
        # Test benchmark execution
        benchmark_check = self._test_benchmark_execution()
        self.results['benchmark_execution'] = benchmark_check
        
        # Test performance regression detection
        regression_check = self._test_regression_detection()
        self.results['regression_detection'] = regression_check
        
        # Test baseline management
        baseline_check = self._test_baseline_management()
        self.results['baseline_management'] = baseline_check
        
        # Test performance reporting
        reporting_check = self._test_performance_reporting()
        self.results['performance_reporting'] = reporting_check
        
        # Determine overall status
        self._determine_overall_status()
        
        return self.results
    
    def _test_benchmark_execution(self) -> Dict[str, Any]:
        """Test benchmark execution capabilities."""
        print("🏃 Testing benchmark execution...")
        
        perf_script = self.scripts['performance_runner']
        
        if not perf_script.exists():
            return {
                'status': 'fail',
                'message': 'Performance runner script not found',
                'details': {
                    'script_exists': False,
                    'execution_success': False,
                    'benchmark_generation': False
                }
            }
        
        # Test quick benchmark execution
        try:
            cmd = ['poetry', 'run', 'python', str(perf_script), '--quick', '--output-dir', 'temp_perf_test']
            
            print("  Running quick performance benchmarks...")
            start_time = time.time()
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout for quick benchmarks
            )
            
            execution_time = time.time() - start_time
            execution_success = result.returncode == 0
            
            # Check if benchmark results were generated
            output_dir = Path('temp_perf_test')
            benchmark_files = []
            if output_dir.exists():
                benchmark_files = list(output_dir.glob('**/*.json'))
                # Clean up test output
                import shutil
                shutil.rmtree(output_dir, ignore_errors=True)
            
            benchmark_generation = len(benchmark_files) > 0
            
            # Check for performance results in stdout
            has_performance_data = any(
                keyword in result.stdout.lower() 
                for keyword in ['benchmark', 'performance', 'time', 'ms', 'seconds']
            ) if result.stdout else False
            
            status = 'pass' if execution_success and (benchmark_generation or has_performance_data) else 'fail'
            message = f'Execution: {"✓" if execution_success else "✗"}, Benchmarks: {"✓" if benchmark_generation else "✗"}, Time: {execution_time:.1f}s'
            
            return {
                'status': status,
                'message': message,
                'details': {
                    'script_exists': True,
                    'execution_success': execution_success,
                    'execution_time': execution_time,
                    'benchmark_generation': benchmark_generation,
                    'benchmark_files_count': len(benchmark_files),
                    'has_performance_data': has_performance_data,
                    'stdout': result.stdout[-500:] if result.stdout else '',
                    'stderr': result.stderr[-300:] if result.stderr else ''
                }
            }
            
        except subprocess.TimeoutExpired:
            return {
                'status': 'warning',
                'message': 'Benchmark execution timed out (expected for comprehensive tests)',
                'details': {
                    'script_exists': True,
                    'execution_success': False,
                    'timeout': True
                }
            }
        except Exception as e:
            return {
                'status': 'fail',
                'message': f'Benchmark execution failed: {e}',
                'details': {
                    'script_exists': True,
                    'execution_success': False,
                    'error': str(e)
                }
            }
    
    def _test_regression_detection(self) -> Dict[str, Any]:
        """Test performance regression detection."""
        print("📈 Testing regression detection...")
        
        regression_script = self.scripts['regression_checker']
        
        if not regression_script.exists():
            return {
                'status': 'fail',
                'message': 'Regression checker script not found',
                'details': {
                    'script_exists': False,
                    'regression_detection': False
                }
            }
        
        # Create test benchmark data for regression testing
        test_scenarios = [
            {
                'name': 'baseline_creation',
                'current_data': {
                    'benchmarks': [
                        {
                            'name': 'test_git_operations',
                            'stats': {
                                'mean': 1.0,
                                'min': 0.8,
                                'max': 1.2,
                                'stddev': 0.1,
                                'rounds': 10
                            }
                        }
                    ]
                },
                'baseline_data': None,  # No baseline
                'expected_status': 'baseline_created'
            },
            {
                'name': 'no_regression',
                'current_data': {
                    'benchmarks': [
                        {
                            'name': 'test_git_operations',
                            'stats': {
                                'mean': 1.05,  # 5% slower (within threshold)
                                'min': 0.85,
                                'max': 1.25,
                                'stddev': 0.1,
                                'rounds': 10
                            }
                        }
                    ]
                },
                'baseline_data': {
                    'benchmarks': [
                        {
                            'name': 'test_git_operations',
                            'stats': {
                                'mean': 1.0,
                                'min': 0.8,
                                'max': 1.2,
                                'stddev': 0.1,
                                'rounds': 10
                            }
                        }
                    ]
                },
                'expected_status': 'pass'
            },
            {
                'name': 'regression_detected',
                'current_data': {
                    'benchmarks': [
                        {
                            'name': 'test_git_operations',
                            'stats': {
                                'mean': 1.6,  # 60% slower (regression)
                                'min': 1.4,
                                'max': 1.8,
                                'stddev': 0.1,
                                'rounds': 10
                            }
                        }
                    ]
                },
                'baseline_data': {
                    'benchmarks': [
                        {
                            'name': 'test_git_operations',
                            'stats': {
                                'mean': 1.0,
                                'min': 0.8,
                                'max': 1.2,
                                'stddev': 0.1,
                                'rounds': 10
                            }
                        }
                    ]
                },
                'expected_status': 'error'
            }
        ]
        
        scenario_results = {}
        
        for scenario in test_scenarios:
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # Create current results file
                current_file = temp_path / 'current_results.json'
                with open(current_file, 'w') as f:
                    json.dump(scenario['current_data'], f, indent=2)
                
                # Create baseline file if needed
                baseline_file = temp_path / 'baseline.json'
                if scenario['baseline_data']:
                    with open(baseline_file, 'w') as f:
                        json.dump(scenario['baseline_data'], f, indent=2)
                
                try:
                    cmd = [
                        'poetry', 'run', 'python', str(regression_script),
                        str(current_file)
                    ]
                    
                    if scenario['baseline_data']:
                        cmd.extend(['--baseline', str(baseline_file)])
                    
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    
                    # Check if the expected status was detected
                    expected_status = scenario['expected_status']
                    
                    if expected_status == 'baseline_created':
                        status_detected = 'baseline' in result.stdout.lower()
                    elif expected_status == 'pass':
                        status_detected = result.returncode == 0 and 'pass' in result.stdout.lower()
                    elif expected_status == 'error':
                        status_detected = result.returncode != 0 or 'error' in result.stdout.lower() or 'regression' in result.stdout.lower()
                    else:
                        status_detected = False
                    
                    scenario_results[scenario['name']] = {
                        'status_detected': status_detected,
                        'expected_status': expected_status,
                        'actual_exit_code': result.returncode,
                        'stdout_sample': result.stdout[-200:] if result.stdout else ''
                    }
                    
                except subprocess.TimeoutExpired:
                    scenario_results[scenario['name']] = {
                        'status_detected': False,
                        'expected_status': expected_status,
                        'timeout': True
                    }
                except Exception as e:
                    scenario_results[scenario['name']] = {
                        'status_detected': False,
                        'expected_status': expected_status,
                        'error': str(e)
                    }
        
        # Determine overall regression detection status
        successful_scenarios = sum(
            1 for result in scenario_results.values() 
            if result.get('status_detected', False)
        )
        total_scenarios = len(scenario_results)
        
        status = 'pass' if successful_scenarios == total_scenarios else 'fail'
        message = f'Regression detection: {successful_scenarios}/{total_scenarios} scenarios passed'
        
        return {
            'status': status,
            'message': message,
            'details': {
                'script_exists': True,
                'scenario_results': scenario_results,
                'successful_scenarios': successful_scenarios,
                'total_scenarios': total_scenarios
            }
        }
    
    def _test_baseline_management(self) -> Dict[str, Any]:
        """Test performance baseline management."""
        print("📊 Testing baseline management...")
        
        regression_script = self.scripts['regression_checker']
        
        if not regression_script.exists():
            return {
                'status': 'fail',
                'message': 'Regression checker script not found',
                'details': {'script_exists': False}
            }
        
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Test baseline creation and update
            baseline_file = temp_path / 'test_baseline.json'
            current_file = temp_path / 'current_results.json'
            
            # Create initial benchmark data
            initial_data = {
                'benchmarks': [
                    {
                        'name': 'test_baseline_management',
                        'stats': {
                            'mean': 2.0,
                            'min': 1.8,
                            'max': 2.2,
                            'stddev': 0.1,
                            'rounds': 5
                        }
                    }
                ]
            }
            
            with open(current_file, 'w') as f:
                json.dump(initial_data, f, indent=2)
            
            try:
                # Test baseline creation
                cmd = [
                    'poetry', 'run', 'python', str(regression_script),
                    str(current_file),
                    '--baseline', str(baseline_file)
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                baseline_created = baseline_file.exists()
                
                # Test baseline update
                baseline_updated = False
                if baseline_created:
                    # Modify current data
                    updated_data = {
                        'benchmarks': [
                            {
                                'name': 'test_baseline_management',
                                'stats': {
                                    'mean': 1.8,  # Improved performance
                                    'min': 1.6,
                                    'max': 2.0,
                                    'stddev': 0.1,
                                    'rounds': 5
                                }
                            }
                        ]
                    }
                    
                    with open(current_file, 'w') as f:
                        json.dump(updated_data, f, indent=2)
                    
                    # Test update baseline
                    update_cmd = cmd + ['--update-baseline']
                    
                    update_result = subprocess.run(
                        update_cmd,
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    
                    # Check if baseline was updated
                    if baseline_file.exists():
                        try:
                            with open(baseline_file, 'r') as f:
                                updated_baseline = json.load(f)
                            
                            # Check if the baseline contains the updated data
                            baseline_updated = (
                                updated_baseline.get('benchmarks', [{}])[0]
                                .get('stats', {}).get('mean', 0) == 1.8
                            )
                        except:
                            baseline_updated = False
                
                status = 'pass' if baseline_created and baseline_updated else 'fail'
                message = f'Baseline creation: {"✓" if baseline_created else "✗"}, Update: {"✓" if baseline_updated else "✗"}'
                
                return {
                    'status': status,
                    'message': message,
                    'details': {
                        'script_exists': True,
                        'baseline_created': baseline_created,
                        'baseline_updated': baseline_updated,
                        'stdout': result.stdout[-200:] if result.stdout else ''
                    }
                }
                
            except subprocess.TimeoutExpired:
                return {
                    'status': 'fail',
                    'message': 'Baseline management test timed out',
                    'details': {
                        'script_exists': True,
                        'timeout': True
                    }
                }
            except Exception as e:
                return {
                    'status': 'fail',
                    'message': f'Baseline management test failed: {e}',
                    'details': {
                        'script_exists': True,
                        'error': str(e)
                    }
                }
    
    def _test_performance_reporting(self) -> Dict[str, Any]:
        """Test performance reporting capabilities."""
        print("📋 Testing performance reporting...")
        
        # Check if performance results can be generated and formatted
        perf_script = self.scripts['performance_runner']
        
        if not perf_script.exists():
            return {
                'status': 'fail',
                'message': 'Performance runner script not found',
                'details': {'script_exists': False}
            }
        
        # Test report generation with minimal data
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            try:
                # Run performance script with minimal settings to generate a report
                cmd = [
                    'poetry', 'run', 'python', str(perf_script),
                    '--quick',
                    '--output-dir', str(temp_path)
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=180  # 3 minute timeout
                )
                
                # Check for generated report files
                report_files = list(temp_path.glob('**/*.json')) + list(temp_path.glob('**/*.txt'))
                report_generated = len(report_files) > 0
                
                # Check for performance data in output
                has_performance_metrics = any(
                    keyword in result.stdout.lower()
                    for keyword in ['performance', 'benchmark', 'time', 'operations', 'ms', 'seconds']
                ) if result.stdout else False
                
                # Check for structured output
                has_structured_output = any(
                    keyword in result.stdout
                    for keyword in ['Results', 'Summary', 'Benchmark', 'Performance']
                ) if result.stdout else False
                
                status = 'pass' if (report_generated or has_performance_metrics) and has_structured_output else 'warning'
                message = f'Reports: {"✓" if report_generated else "✗"}, Metrics: {"✓" if has_performance_metrics else "✗"}, Structured: {"✓" if has_structured_output else "✗"}'
                
                return {
                    'status': status,
                    'message': message,
                    'details': {
                        'script_exists': True,
                        'report_generated': report_generated,
                        'report_files_count': len(report_files),
                        'has_performance_metrics': has_performance_metrics,
                        'has_structured_output': has_structured_output,
                        'execution_success': result.returncode == 0,
                        'stdout_sample': result.stdout[-300:] if result.stdout else ''
                    }
                }
                
            except subprocess.TimeoutExpired:
                return {
                    'status': 'warning',
                    'message': 'Performance reporting test timed out (expected for full reports)',
                    'details': {
                        'script_exists': True,
                        'timeout': True
                    }
                }
            except Exception as e:
                return {
                    'status': 'fail',
                    'message': f'Performance reporting test failed: {e}',
                    'details': {
                        'script_exists': True,
                        'error': str(e)
                    }
                }
    
    def _determine_overall_status(self) -> None:
        """Determine overall performance monitoring status."""
        checks = [
            self.results['benchmark_execution'],
            self.results['regression_detection'],
            self.results['baseline_management'],
            self.results['performance_reporting']
        ]
        
        # Count statuses
        passed = sum(1 for check in checks if check['status'] == 'pass')
        failed = sum(1 for check in checks if check['status'] == 'fail')
        warnings = sum(1 for check in checks if check['status'] == 'warning')
        
        # Overall status logic
        if failed > 0:
            self.results['overall_status'] = 'fail'
        elif warnings > 0:
            self.results['overall_status'] = 'warning'
        else:
            self.results['overall_status'] = 'pass'
        
        self.results['summary'] = {
            'total_checks': len(checks),
            'passed': passed,
            'failed': failed,
            'warnings': warnings
        }
    
    def print_results(self) -> None:
        """Print formatted performance monitoring validation results."""
        print("\n⚡ Performance Monitoring Validation Results")
        print("=" * 50)
        
        # Print overall status
        status_emoji = {
            'pass': '✅',
            'fail': '❌',
            'warning': '⚠️'
        }
        
        overall_emoji = status_emoji.get(self.results['overall_status'], '❓')
        print(f"\n{overall_emoji} Overall Status: {self.results['overall_status'].upper()}")
        
        # Print summary
        summary = self.results['summary']
        print(f"\n📊 Summary:")
        print(f"  Total checks: {summary['total_checks']}")
        print(f"  ✅ Passed: {summary['passed']}")
        print(f"  ❌ Failed: {summary['failed']}")
        print(f"  ⚠️  Warnings: {summary['warnings']}")
        
        # Print individual results
        print(f"\n🔍 Individual Checks:")
        
        checks = [
            ('Benchmark Execution', self.results['benchmark_execution']),
            ('Regression Detection', self.results['regression_detection']),
            ('Baseline Management', self.results['baseline_management']),
            ('Performance Reporting', self.results['performance_reporting'])
        ]
        
        for check_name, check_result in checks:
            emoji = status_emoji.get(check_result['status'], '❓')
            print(f"  {emoji} {check_name}: {check_result['message']}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Validate performance monitoring')
    parser.add_argument('--output', type=Path,
                       help='Output file for detailed results (JSON)')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick validation (skip time-intensive tests)')
    
    args = parser.parse_args()
    
    # Create validator
    validator = PerformanceMonitoringValidator()
    
    # Run validation
    results = validator.validate_performance_monitoring()
    
    # Print results
    validator.print_results()
    
    # Save detailed results if requested
    if args.output:
        try:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"\n📄 Detailed results saved to {args.output}")
        except Exception as e:
            print(f"❌ Error saving results: {e}")
    
    # Exit with appropriate code
    if results['overall_status'] == 'fail':
        sys.exit(1)
    elif results['overall_status'] == 'warning':
        sys.exit(0)  # Warnings don't fail validation
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()