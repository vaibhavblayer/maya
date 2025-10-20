#!/usr/bin/env python3
"""
Module-level test runner for Maya modular architecture.

This script executes tests for individual modules and provides
detailed reporting on test results and coverage.
"""

import subprocess
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import argparse


class ModuleTestRunner:
    """Run tests for individual Maya modules."""
    
    def __init__(self):
        """Initialize the test runner."""
        self.modules = {
            'storage': {
                'path': 'maya/core/storage/tests/',
                'coverage_target': 'maya.core.storage',
                'threshold': 90
            },
            'content': {
                'path': 'maya/core/content/tests/',
                'coverage_target': 'maya.core.content',
                'threshold': 85
            },
            'analytics': {
                'path': 'maya/core/analytics/tests/',
                'coverage_target': 'maya.core.analytics',
                'threshold': 80
            },
            'collaboration': {
                'path': 'maya/core/collaboration/tests/',
                'coverage_target': 'maya.core.collaboration',
                'threshold': 75
            },
            'web': {
                'path': 'maya/core/web/tests/',
                'coverage_target': 'maya.core.web',
                'threshold': 80
            }
        }
        
        self.results = {}
    
    def run_module_tests(self, module_name: str, verbose: bool = False) -> Dict[str, Any]:
        """Run tests for a specific module."""
        if module_name not in self.modules:
            raise ValueError(f"Unknown module: {module_name}")
        
        module_config = self.modules[module_name]
        test_path = Path(module_config['path'])
        
        if not test_path.exists():
            return {
                'module': module_name,
                'status': 'error',
                'message': f'Test directory not found: {test_path}',
                'tests_run': 0,
                'tests_passed': 0,
                'coverage': 0.0
            }
        
        print(f"\n🧪 Running tests for {module_name} module...")
        print(f"📁 Test path: {test_path}")
        
        # Prepare pytest command
        cmd = [
            'python', '-m', 'pytest',
            str(test_path),
            f'--cov={module_config["coverage_target"]}',
            '--cov-report=term-missing',
            f'--cov-report=xml:coverage-{module_name}.xml',
            f'--junit-xml=test-results-{module_name}.xml',
            '--tb=short'
        ]
        
        if verbose:
            cmd.append('-v')
        else:
            cmd.append('-q')
        
        # Run tests
        start_time = time.time()
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            # Parse results
            test_result = self._parse_test_output(result, module_name, duration)
            
            if verbose:
                print(f"📊 Test output:\n{result.stdout}")
                if result.stderr:
                    print(f"⚠️  Stderr:\n{result.stderr}")
            
            return test_result
            
        except subprocess.TimeoutExpired:
            return {
                'module': module_name,
                'status': 'timeout',
                'message': 'Tests timed out after 5 minutes',
                'tests_run': 0,
                'tests_passed': 0,
                'coverage': 0.0,
                'duration': 300
            }
        
        except Exception as e:
            return {
                'module': module_name,
                'status': 'error',
                'message': f'Test execution failed: {e}',
                'tests_run': 0,
                'tests_passed': 0,
                'coverage': 0.0,
                'duration': 0
            }
    
    def _parse_test_output(self, result: subprocess.CompletedProcess, 
                          module_name: str, duration: float) -> Dict[str, Any]:
        """Parse pytest output to extract test results."""
        output = result.stdout
        stderr = result.stderr
        
        # Initialize result
        test_result = {
            'module': module_name,
            'status': 'unknown',
            'message': '',
            'tests_run': 0,
            'tests_passed': 0,
            'tests_failed': 0,
            'tests_skipped': 0,
            'coverage': 0.0,
            'duration': duration,
            'return_code': result.returncode
        }
        
        # Parse test counts from output
        import re
        
        # Look for test summary line like "5 passed, 2 failed, 1 skipped in 2.34s"
        summary_pattern = r'(\d+) passed(?:, (\d+) failed)?(?:, (\d+) skipped)?'
        summary_match = re.search(summary_pattern, output)
        
        if summary_match:
            test_result['tests_passed'] = int(summary_match.group(1) or 0)
            test_result['tests_failed'] = int(summary_match.group(2) or 0)
            test_result['tests_skipped'] = int(summary_match.group(3) or 0)
            test_result['tests_run'] = (test_result['tests_passed'] + 
                                      test_result['tests_failed'] + 
                                      test_result['tests_skipped'])
        
        # Parse coverage percentage
        coverage_pattern = r'TOTAL\s+\d+\s+\d+\s+(\d+)%'
        coverage_match = re.search(coverage_pattern, output)
        
        if coverage_match:
            test_result['coverage'] = float(coverage_match.group(1))
        
        # Determine status
        if result.returncode == 0:
            if test_result['tests_failed'] == 0:
                test_result['status'] = 'passed'
                test_result['message'] = f"All {test_result['tests_passed']} tests passed"
            else:
                test_result['status'] = 'failed'
                test_result['message'] = f"{test_result['tests_failed']} tests failed"
        else:
            test_result['status'] = 'failed'
            test_result['message'] = f"Test execution failed (exit code: {result.returncode})"
        
        # Check coverage threshold
        module_config = self.modules[module_name]
        if test_result['coverage'] < module_config['threshold']:
            if test_result['status'] == 'passed':
                test_result['status'] = 'warning'
            test_result['message'] += f" (Coverage {test_result['coverage']:.1f}% below threshold {module_config['threshold']}%)"
        
        return test_result
    
    def run_all_modules(self, verbose: bool = False, 
                       stop_on_failure: bool = False) -> Dict[str, Dict[str, Any]]:
        """Run tests for all modules."""
        print("🚀 Starting module-level testing for Maya modular architecture")
        print("=" * 70)
        
        all_results = {}
        
        for module_name in self.modules.keys():
            result = self.run_module_tests(module_name, verbose)
            all_results[module_name] = result
            
            # Print immediate result
            self._print_module_result(result)
            
            # Stop on failure if requested
            if stop_on_failure and result['status'] in ['failed', 'error', 'timeout']:
                print(f"\n🛑 Stopping due to failure in {module_name} module")
                break
        
        return all_results
    
    def _print_module_result(self, result: Dict[str, Any]) -> None:
        """Print result for a single module."""
        module = result['module']
        status = result['status']
        
        status_emoji = {
            'passed': '✅',
            'failed': '❌',
            'warning': '⚠️',
            'error': '💥',
            'timeout': '⏰',
            'unknown': '❓'
        }
        
        emoji = status_emoji.get(status, '❓')
        
        print(f"\n{emoji} {module.title()} Module: {status.upper()}")
        print(f"   Tests: {result['tests_passed']}/{result['tests_run']} passed")
        print(f"   Coverage: {result['coverage']:.1f}%")
        print(f"   Duration: {result['duration']:.2f}s")
        
        if result['message']:
            print(f"   Message: {result['message']}")
    
    def generate_summary_report(self, results: Dict[str, Dict[str, Any]]) -> None:
        """Generate and print summary report."""
        print("\n" + "=" * 70)
        print("📊 MODULE TESTING SUMMARY REPORT")
        print("=" * 70)
        
        total_modules = len(results)
        passed_modules = len([r for r in results.values() if r['status'] == 'passed'])
        failed_modules = len([r for r in results.values() if r['status'] in ['failed', 'error']])
        warning_modules = len([r for r in results.values() if r['status'] == 'warning'])
        
        total_tests = sum(r['tests_run'] for r in results.values())
        total_passed = sum(r['tests_passed'] for r in results.values())
        total_failed = sum(r['tests_failed'] for r in results.values())
        
        avg_coverage = sum(r['coverage'] for r in results.values()) / len(results) if results else 0
        total_duration = sum(r['duration'] for r in results.values())
        
        print(f"📦 Modules: {total_modules} total")
        print(f"   ✅ Passed: {passed_modules}")
        print(f"   ❌ Failed: {failed_modules}")
        print(f"   ⚠️  Warnings: {warning_modules}")
        
        print(f"\n🧪 Tests: {total_tests} total")
        print(f"   ✅ Passed: {total_passed}")
        print(f"   ❌ Failed: {total_failed}")
        print(f"   📈 Success Rate: {(total_passed/total_tests*100):.1f}%" if total_tests > 0 else "   📈 Success Rate: N/A")
        
        print(f"\n📊 Coverage: {avg_coverage:.1f}% average")
        print(f"⏱️  Duration: {total_duration:.2f}s total")
        
        # Module-specific details
        print(f"\n📋 Module Details:")
        for module_name, result in results.items():
            emoji = '✅' if result['status'] == 'passed' else '❌' if result['status'] in ['failed', 'error'] else '⚠️'
            threshold = self.modules[module_name]['threshold']
            coverage_status = '✅' if result['coverage'] >= threshold else '❌'
            
            print(f"   {emoji} {module_name.title()}: "
                  f"{result['tests_passed']}/{result['tests_run']} tests, "
                  f"{coverage_status} {result['coverage']:.1f}%/{threshold}% coverage")
        
        # Overall status
        overall_success = failed_modules == 0
        overall_emoji = '🎉' if overall_success else '🚨'
        overall_status = 'SUCCESS' if overall_success else 'FAILURE'
        
        print(f"\n{overall_emoji} OVERALL STATUS: {overall_status}")
        
        if not overall_success:
            print("\n💡 Next Steps:")
            for module_name, result in results.items():
                if result['status'] in ['failed', 'error']:
                    print(f"   • Fix issues in {module_name} module: {result['message']}")
                elif result['status'] == 'warning':
                    print(f"   • Improve coverage in {module_name} module: {result['message']}")
    
    def save_results(self, results: Dict[str, Dict[str, Any]], 
                    output_file: Path) -> None:
        """Save results to JSON file."""
        try:
            with open(output_file, 'w') as f:
                json.dump(results, f, indent=2)
            print(f"\n💾 Results saved to {output_file}")
        except Exception as e:
            print(f"\n❌ Failed to save results: {e}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Run module-level tests for Maya')
    parser.add_argument('--module', choices=['storage', 'content', 'analytics', 'collaboration', 'web'],
                       help='Run tests for specific module only')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')
    parser.add_argument('--stop-on-failure', action='store_true',
                       help='Stop testing on first module failure')
    parser.add_argument('--output', type=Path, default=Path('module-test-results.json'),
                       help='Output file for results (default: module-test-results.json)')
    
    args = parser.parse_args()
    
    runner = ModuleTestRunner()
    
    try:
        if args.module:
            # Run single module
            result = runner.run_module_tests(args.module, args.verbose)
            results = {args.module: result}
            runner._print_module_result(result)
        else:
            # Run all modules
            results = runner.run_all_modules(args.verbose, args.stop_on_failure)
        
        # Generate summary
        runner.generate_summary_report(results)
        
        # Save results
        runner.save_results(results, args.output)
        
        # Exit with appropriate code
        failed_modules = [r for r in results.values() if r['status'] in ['failed', 'error']]
        sys.exit(1 if failed_modules else 0)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Testing interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()