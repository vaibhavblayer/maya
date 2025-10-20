#!/usr/bin/env python3
"""
Deployment readiness checker for Maya modular architecture.

This script performs comprehensive checks to determine if the codebase
is ready for deployment based on test results, coverage, and performance.
"""

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Optional
import argparse
from datetime import datetime


class DeploymentReadinessChecker:
    """Check deployment readiness based on multiple criteria."""
    
    def __init__(self):
        """Initialize with default criteria."""
        self.criteria = {
            'test_success_rate': 95.0,  # Minimum test success rate (%)
            'coverage_threshold': 80.0,  # Minimum coverage (%)
            'performance_threshold': 5.0,  # Maximum acceptable performance degradation (seconds)
            'max_critical_issues': 0,     # Maximum critical security/quality issues
            'max_high_issues': 2,         # Maximum high-priority issues
            'required_modules': [         # Modules that must have tests
                'maya.core.storage',
                'maya.core.content',
                'maya.core.analytics',
                'maya.core.web'
            ]
        }
        
        self.results = {
            'overall_ready': False,
            'checks': {},
            'summary': {},
            'recommendations': []
        }
    
    def check_deployment_readiness(self, test_results_dir: Path) -> Dict[str, Any]:
        """Perform comprehensive deployment readiness check."""
        print("🔍 Checking deployment readiness...")
        
        # Check test results
        test_check = self._check_test_results(test_results_dir)
        self.results['checks']['tests'] = test_check
        
        # Check coverage
        coverage_check = self._check_coverage(test_results_dir)
        self.results['checks']['coverage'] = coverage_check
        
        # Check performance
        performance_check = self._check_performance(test_results_dir)
        self.results['checks']['performance'] = performance_check
        
        # Check code quality
        quality_check = self._check_code_quality(test_results_dir)
        self.results['checks']['quality'] = quality_check
        
        # Check module completeness
        module_check = self._check_module_completeness(test_results_dir)
        self.results['checks']['modules'] = module_check
        
        # Determine overall readiness
        self._determine_overall_readiness()
        
        return self.results
    
    def _check_test_results(self, test_results_dir: Path) -> Dict[str, Any]:
        """Check test results from JUnit XML files."""
        test_files = list(test_results_dir.glob("**/test-results-*.xml"))
        
        if not test_files:
            return {
                'status': 'fail',
                'message': 'No test result files found',
                'details': {}
            }
        
        total_tests = 0
        total_failures = 0
        total_errors = 0
        total_skipped = 0
        module_results = {}
        
        for test_file in test_files:
            try:
                tree = ET.parse(test_file)
                root = tree.getroot()
                
                # Parse testsuite or testsuites
                testsuites = root.findall('.//testsuite')
                if not testsuites:
                    testsuites = [root] if root.tag == 'testsuite' else []
                
                for testsuite in testsuites:
                    suite_name = testsuite.get('name', test_file.stem)
                    tests = int(testsuite.get('tests', 0))
                    failures = int(testsuite.get('failures', 0))
                    errors = int(testsuite.get('errors', 0))
                    skipped = int(testsuite.get('skipped', 0))
                    
                    total_tests += tests
                    total_failures += failures
                    total_errors += errors
                    total_skipped += skipped
                    
                    success_rate = ((tests - failures - errors) / tests * 100) if tests > 0 else 0
                    
                    module_results[suite_name] = {
                        'tests': tests,
                        'failures': failures,
                        'errors': errors,
                        'skipped': skipped,
                        'success_rate': success_rate
                    }
                    
            except Exception as e:
                print(f"Warning: Could not parse {test_file}: {e}")
        
        if total_tests == 0:
            return {
                'status': 'fail',
                'message': 'No tests found',
                'details': {}
            }
        
        overall_success_rate = ((total_tests - total_failures - total_errors) / total_tests * 100)
        
        status = 'pass' if overall_success_rate >= self.criteria['test_success_rate'] else 'fail'
        
        return {
            'status': status,
            'message': f'Test success rate: {overall_success_rate:.1f}%',
            'details': {
                'total_tests': total_tests,
                'total_failures': total_failures,
                'total_errors': total_errors,
                'total_skipped': total_skipped,
                'success_rate': overall_success_rate,
                'threshold': self.criteria['test_success_rate'],
                'module_results': module_results
            }
        }
    
    def _check_coverage(self, test_results_dir: Path) -> Dict[str, Any]:
        """Check test coverage from coverage files."""
        coverage_files = list(test_results_dir.glob("**/coverage-*.xml"))
        
        if not coverage_files:
            return {
                'status': 'fail',
                'message': 'No coverage files found',
                'details': {}
            }
        
        total_coverage = 0
        module_coverages = {}
        
        for coverage_file in coverage_files:
            try:
                tree = ET.parse(coverage_file)
                root = tree.getroot()
                
                # Get overall coverage
                line_rate = float(root.get('line-rate', 0)) * 100
                
                # Get package-level coverage
                for package in root.findall('.//package'):
                    package_name = package.get('name', '')
                    package_coverage = float(package.get('line-rate', 0)) * 100
                    
                    if package_name:
                        module_coverages[package_name] = package_coverage
                
                if line_rate > total_coverage:
                    total_coverage = line_rate
                    
            except Exception as e:
                print(f"Warning: Could not parse {coverage_file}: {e}")
        
        status = 'pass' if total_coverage >= self.criteria['coverage_threshold'] else 'fail'
        
        return {
            'status': status,
            'message': f'Coverage: {total_coverage:.1f}%',
            'details': {
                'overall_coverage': total_coverage,
                'threshold': self.criteria['coverage_threshold'],
                'module_coverages': module_coverages
            }
        }
    
    def _check_performance(self, test_results_dir: Path) -> Dict[str, Any]:
        """Check performance benchmarks."""
        benchmark_files = list(test_results_dir.glob("**/benchmark-results.json"))
        
        if not benchmark_files:
            return {
                'status': 'warning',
                'message': 'No performance benchmark files found',
                'details': {}
            }
        
        performance_issues = []
        max_duration = 0
        
        for benchmark_file in benchmark_files:
            try:
                with open(benchmark_file, 'r') as f:
                    data = json.load(f)
                
                # Check benchmark results
                benchmarks = data.get('benchmarks', [])
                for benchmark in benchmarks:
                    name = benchmark.get('name', 'unknown')
                    stats = benchmark.get('stats', {})
                    mean_time = stats.get('mean', 0)
                    
                    if mean_time > max_duration:
                        max_duration = mean_time
                    
                    if mean_time > self.criteria['performance_threshold']:
                        performance_issues.append({
                            'benchmark': name,
                            'duration': mean_time,
                            'threshold': self.criteria['performance_threshold']
                        })
                        
            except Exception as e:
                print(f"Warning: Could not parse {benchmark_file}: {e}")
        
        status = 'pass' if not performance_issues else 'fail'
        
        return {
            'status': status,
            'message': f'Max benchmark duration: {max_duration:.3f}s',
            'details': {
                'max_duration': max_duration,
                'threshold': self.criteria['performance_threshold'],
                'issues': performance_issues
            }
        }
    
    def _check_code_quality(self, test_results_dir: Path) -> Dict[str, Any]:
        """Check code quality from static analysis results."""
        quality_files = list(test_results_dir.glob("**/bandit-report.json"))
        
        if not quality_files:
            return {
                'status': 'warning',
                'message': 'No code quality reports found',
                'details': {}
            }
        
        critical_issues = 0
        high_issues = 0
        all_issues = []
        
        for quality_file in quality_files:
            try:
                with open(quality_file, 'r') as f:
                    data = json.load(f)
                
                results = data.get('results', [])
                for issue in results:
                    severity = issue.get('issue_severity', 'LOW').upper()
                    confidence = issue.get('issue_confidence', 'LOW').upper()
                    
                    if severity == 'HIGH' and confidence == 'HIGH':
                        critical_issues += 1
                    elif severity == 'HIGH':
                        high_issues += 1
                    
                    all_issues.append({
                        'severity': severity,
                        'confidence': confidence,
                        'test_name': issue.get('test_name', 'unknown'),
                        'filename': issue.get('filename', 'unknown'),
                        'line_number': issue.get('line_number', 0)
                    })
                    
            except Exception as e:
                print(f"Warning: Could not parse {quality_file}: {e}")
        
        # Determine status based on issue counts
        if critical_issues > self.criteria['max_critical_issues']:
            status = 'fail'
        elif high_issues > self.criteria['max_high_issues']:
            status = 'warning'
        else:
            status = 'pass'
        
        return {
            'status': status,
            'message': f'Critical: {critical_issues}, High: {high_issues}',
            'details': {
                'critical_issues': critical_issues,
                'high_issues': high_issues,
                'total_issues': len(all_issues),
                'max_critical': self.criteria['max_critical_issues'],
                'max_high': self.criteria['max_high_issues'],
                'issues': all_issues
            }
        }
    
    def _check_module_completeness(self, test_results_dir: Path) -> Dict[str, Any]:
        """Check that all required modules have tests."""
        test_files = list(test_results_dir.glob("**/test-results-*.xml"))
        
        tested_modules = set()
        
        for test_file in test_files:
            try:
                tree = ET.parse(test_file)
                root = tree.getroot()
                
                # Extract module names from test cases
                for testcase in root.findall('.//testcase'):
                    classname = testcase.get('classname', '')
                    if classname:
                        # Extract module name from classname
                        parts = classname.split('.')
                        if len(parts) >= 3 and parts[0] == 'maya' and parts[1] == 'core':
                            module = '.'.join(parts[:3])  # maya.core.module
                            tested_modules.add(module)
                            
            except Exception as e:
                print(f"Warning: Could not parse {test_file}: {e}")
        
        missing_modules = []
        for required_module in self.criteria['required_modules']:
            if required_module not in tested_modules:
                missing_modules.append(required_module)
        
        status = 'pass' if not missing_modules else 'fail'
        
        return {
            'status': status,
            'message': f'Tested modules: {len(tested_modules)}/{len(self.criteria["required_modules"])}',
            'details': {
                'tested_modules': list(tested_modules),
                'required_modules': self.criteria['required_modules'],
                'missing_modules': missing_modules
            }
        }
    
    def _determine_overall_readiness(self) -> None:
        """Determine overall deployment readiness."""
        checks = self.results['checks']
        
        # Count pass/fail/warning statuses
        passed = sum(1 for check in checks.values() if check['status'] == 'pass')
        failed = sum(1 for check in checks.values() if check['status'] == 'fail')
        warnings = sum(1 for check in checks.values() if check['status'] == 'warning')
        
        # Deployment is ready if no failures and at least 80% pass rate
        total_checks = len(checks)
        pass_rate = (passed / total_checks * 100) if total_checks > 0 else 0
        
        self.results['overall_ready'] = failed == 0 and pass_rate >= 80
        
        self.results['summary'] = {
            'total_checks': total_checks,
            'passed': passed,
            'failed': failed,
            'warnings': warnings,
            'pass_rate': pass_rate
        }
        
        # Generate recommendations
        self._generate_recommendations()
    
    def _generate_recommendations(self) -> None:
        """Generate deployment recommendations based on check results."""
        recommendations = []
        
        for check_name, check_result in self.results['checks'].items():
            if check_result['status'] == 'fail':
                if check_name == 'tests':
                    details = check_result['details']
                    if details['total_failures'] > 0 or details['total_errors'] > 0:
                        recommendations.append(f"Fix {details['total_failures']} test failures and {details['total_errors']} test errors")
                
                elif check_name == 'coverage':
                    details = check_result['details']
                    needed = details['threshold'] - details['overall_coverage']
                    recommendations.append(f"Increase test coverage by {needed:.1f}% to reach {details['threshold']}%")
                
                elif check_name == 'performance':
                    details = check_result['details']
                    if details['issues']:
                        recommendations.append(f"Optimize {len(details['issues'])} slow benchmarks")
                
                elif check_name == 'quality':
                    details = check_result['details']
                    if details['critical_issues'] > 0:
                        recommendations.append(f"Fix {details['critical_issues']} critical security issues")
                    if details['high_issues'] > details['max_high']:
                        recommendations.append(f"Reduce high-priority issues from {details['high_issues']} to {details['max_high']}")
                
                elif check_name == 'modules':
                    details = check_result['details']
                    if details['missing_modules']:
                        recommendations.append(f"Add tests for modules: {', '.join(details['missing_modules'])}")
        
        if not recommendations:
            recommendations.append("All checks passed! Ready for deployment.")
        
        self.results['recommendations'] = recommendations
    
    def print_results(self) -> None:
        """Print formatted deployment readiness results."""
        print("\n🚀 Deployment Readiness Check Results")
        print("=" * 50)
        
        # Print overall status
        overall_emoji = '✅' if self.results['overall_ready'] else '❌'
        status_text = 'READY' if self.results['overall_ready'] else 'NOT READY'
        print(f"\n{overall_emoji} Overall Status: {status_text}")
        
        # Print summary
        summary = self.results['summary']
        print(f"\n📊 Summary:")
        print(f"  Total checks: {summary['total_checks']}")
        print(f"  ✅ Passed: {summary['passed']}")
        print(f"  ❌ Failed: {summary['failed']}")
        print(f"  ⚠️  Warnings: {summary['warnings']}")
        print(f"  📈 Pass rate: {summary['pass_rate']:.1f}%")
        
        # Print individual check results
        print(f"\n🔍 Individual Checks:")
        status_emoji = {
            'pass': '✅',
            'fail': '❌',
            'warning': '⚠️'
        }
        
        for check_name, check_result in self.results['checks'].items():
            emoji = status_emoji.get(check_result['status'], '❓')
            print(f"  {emoji} {check_name.title()}: {check_result['message']}")
        
        # Print recommendations
        print(f"\n💡 Recommendations:")
        for i, recommendation in enumerate(self.results['recommendations'], 1):
            print(f"  {i}. {recommendation}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Check deployment readiness')
    parser.add_argument('--test-results', type=Path, default=Path('.'),
                       help='Directory containing test results (default: current directory)')
    parser.add_argument('--coverage-threshold', type=float, default=80,
                       help='Coverage threshold percentage (default: 80)')
    parser.add_argument('--performance-threshold', type=float, default=5.0,
                       help='Performance threshold in seconds (default: 5.0)')
    parser.add_argument('--test-success-rate', type=float, default=95,
                       help='Required test success rate percentage (default: 95)')
    parser.add_argument('--output', type=Path,
                       help='Output file for detailed results (JSON)')
    
    args = parser.parse_args()
    
    if not args.test_results.exists():
        print(f"❌ Error: Test results directory {args.test_results} not found")
        sys.exit(1)
    
    # Create checker
    checker = DeploymentReadinessChecker()
    checker.criteria['coverage_threshold'] = args.coverage_threshold
    checker.criteria['performance_threshold'] = args.performance_threshold
    checker.criteria['test_success_rate'] = args.test_success_rate
    
    # Check deployment readiness
    results = checker.check_deployment_readiness(args.test_results)
    
    # Print results
    checker.print_results()
    
    # Save detailed results if requested
    if args.output:
        try:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            print(f"\n📄 Detailed results saved to {args.output}")
        except Exception as e:
            print(f"❌ Error saving results: {e}")
    
    # Exit with appropriate code
    if results['overall_ready']:
        print(f"\n🎉 Deployment is ready!")
        sys.exit(0)
    else:
        print(f"\n🛑 Deployment is not ready. Please address the recommendations above.")
        sys.exit(1)


if __name__ == '__main__':
    main()