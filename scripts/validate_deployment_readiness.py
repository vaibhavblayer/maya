#!/usr/bin/env python3
"""
Deployment Readiness Validation Script for Maya modular architecture.

This script validates deployment readiness by testing:
- Multi-criteria deployment checks
- Deployment blocking on failures
- Deployment report generation
- Notification systems
"""

import json
import sys
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Optional
import argparse
import tempfile
from datetime import datetime
import time


class DeploymentReadinessValidator:
    """Validate deployment readiness components."""
    
    def __init__(self):
        """Initialize the deployment readiness validator."""
        self.results = {
            'multi_criteria_checks': {},
            'deployment_blocking': {},
            'report_generation': {},
            'notification_systems': {},
            'overall_status': 'unknown'
        }
        
        # Deployment readiness scripts
        self.scripts = {
            'deployment_checker': Path('scripts/deployment_readiness_check.py'),
            'coverage_checker': Path('scripts/check_coverage_thresholds.py'),
            'performance_checker': Path('scripts/check_performance_regression.py')
        }
    
    def validate_deployment_readiness(self) -> Dict[str, Any]:
        """Run comprehensive deployment readiness validation."""
        print("🚀 Validating Deployment Readiness...")
        
        # Test multi-criteria deployment checks
        criteria_check = self._test_multi_criteria_checks()
        self.results['multi_criteria_checks'] = criteria_check
        
        # Test deployment blocking on failures
        blocking_check = self._test_deployment_blocking()
        self.results['deployment_blocking'] = blocking_check
        
        # Test deployment report generation
        report_check = self._test_report_generation()
        self.results['report_generation'] = report_check
        
        # Test notification systems
        notification_check = self._test_notification_systems()
        self.results['notification_systems'] = notification_check
        
        # Determine overall status
        self._determine_overall_status()
        
        return self.results
    
    def _test_multi_criteria_checks(self) -> Dict[str, Any]:
        """Test multi-criteria deployment checks."""
        print("🔍 Testing multi-criteria deployment checks...")
        
        deployment_script = self.scripts['deployment_checker']
        
        if not deployment_script.exists():
            return {
                'status': 'fail',
                'message': 'Deployment readiness script not found',
                'details': {'script_exists': False}
            }
        
        # Create comprehensive test data for multi-criteria checking
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create test results with various scenarios
            test_scenarios = [
                {
                    'name': 'all_criteria_pass',
                    'test_success_rate': 98.0,
                    'coverage': 85.0,
                    'performance_issues': 0,
                    'security_issues': 0,
                    'expected_ready': True
                },
                {
                    'name': 'low_coverage_fail',
                    'test_success_rate': 95.0,
                    'coverage': 70.0,  # Below threshold
                    'performance_issues': 0,
                    'security_issues': 0,
                    'expected_ready': False
                },
                {
                    'name': 'test_failures_fail',
                    'test_success_rate': 85.0,  # Below threshold
                    'coverage': 85.0,
                    'performance_issues': 0,
                    'security_issues': 0,
                    'expected_ready': False
                }
            ]
            
            scenario_results = {}
            
            for scenario in test_scenarios:
                scenario_dir = temp_path / scenario['name']
                scenario_dir.mkdir()
                
                # Create test results XML
                test_success_rate = scenario['test_success_rate']
                total_tests = 100
                failures = int(total_tests * (100 - test_success_rate) / 100)
                
                test_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<testsuite name="test_suite" tests="{total_tests}" failures="{failures}" errors="0" skipped="0" time="10.0">
    <testcase classname="maya.core.storage.test_example" name="test_example" time="0.1"/>
</testsuite>'''
                
                test_file = scenario_dir / 'test-results.xml'
                with open(test_file, 'w') as f:
                    f.write(test_xml)
                
                # Create coverage XML
                coverage_rate = scenario['coverage'] / 100
                coverage_xml = f'''<?xml version="1.0" ?>
<coverage line-rate="{coverage_rate}" branch-rate="0.75" lines-covered="{int(scenario['coverage'])}" lines-valid="100">
    <packages>
        <package name="maya.core" line-rate="{coverage_rate}" branch-rate="0.75">
            <classes>
                <class name="TestClass" filename="test.py" line-rate="{coverage_rate}" branch-rate="0.75"/>
            </classes>
        </package>
    </packages>
</coverage>'''
                
                coverage_file = scenario_dir / 'coverage.xml'
                with open(coverage_file, 'w') as f:
                    f.write(coverage_xml)
                
                # Create performance results if needed
                if scenario['performance_issues'] > 0:
                    perf_data = {
                        'benchmarks': [
                            {
                                'name': 'slow_benchmark',
                                'stats': {
                                    'mean': 10.0,  # Slow benchmark
                                    'min': 9.0,
                                    'max': 11.0,
                                    'stddev': 0.5
                                }
                            }
                        ]
                    }
                    
                    perf_file = scenario_dir / 'benchmark-results.json'
                    with open(perf_file, 'w') as f:
                        json.dump(perf_data, f, indent=2)
                
                # Create security results if needed
                if scenario['security_issues'] > 0:
                    security_data = {
                        'results': [
                            {
                                'issue_severity': 'HIGH',
                                'issue_confidence': 'HIGH',
                                'test_name': 'hardcoded_password_string',
                                'filename': 'test.py',
                                'line_number': 10
                            }
                        ]
                    }
                    
                    security_file = scenario_dir / 'bandit-report.json'
                    with open(security_file, 'w') as f:
                        json.dump(security_data, f, indent=2)
                
                # Test deployment readiness check
                try:
                    cmd = [
                        'poetry', 'run', 'python', str(deployment_script),
                        '--test-results', str(scenario_dir),
                        '--coverage-threshold', '80',
                        '--performance-threshold', '5.0',
                        '--test-success-rate', '90'
                    ]
                    
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=60
                    )
                    
                    # Check if deployment readiness matches expectation
                    expected_ready = scenario['expected_ready']
                    actual_ready = result.returncode == 0
                    
                    # Check if the script provided detailed feedback
                    has_detailed_output = any(
                        keyword in result.stdout.lower()
                        for keyword in ['coverage', 'tests', 'performance', 'ready', 'not ready']
                    ) if result.stdout else False
                    
                    correct_assessment = (actual_ready == expected_ready)
                    
                    scenario_results[scenario['name']] = {
                        'correct_assessment': correct_assessment,
                        'expected_ready': expected_ready,
                        'actual_ready': actual_ready,
                        'has_detailed_output': has_detailed_output,
                        'exit_code': result.returncode,
                        'stdout_sample': result.stdout[-300:] if result.stdout else ''
                    }
                    
                except subprocess.TimeoutExpired:
                    scenario_results[scenario['name']] = {
                        'correct_assessment': False,
                        'expected_ready': expected_ready,
                        'timeout': True
                    }
                except Exception as e:
                    scenario_results[scenario['name']] = {
                        'correct_assessment': False,
                        'expected_ready': expected_ready,
                        'error': str(e)
                    }
            
            # Determine overall multi-criteria check status
            successful_scenarios = sum(
                1 for result in scenario_results.values()
                if result.get('correct_assessment', False)
            )
            total_scenarios = len(scenario_results)
            
            status = 'pass' if successful_scenarios == total_scenarios else 'fail'
            message = f'Multi-criteria checks: {successful_scenarios}/{total_scenarios} scenarios correct'
            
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
    
    def _test_deployment_blocking(self) -> Dict[str, Any]:
        """Test deployment blocking on failures."""
        print("🛑 Testing deployment blocking on failures...")
        
        deployment_script = self.scripts['deployment_checker']
        
        if not deployment_script.exists():
            return {
                'status': 'fail',
                'message': 'Deployment readiness script not found',
                'details': {'script_exists': False}
            }
        
        # Test scenarios that should block deployment
        blocking_scenarios = [
            {
                'name': 'critical_test_failures',
                'test_failures': 10,
                'test_errors': 5,
                'coverage': 85,
                'should_block': True
            },
            {
                'name': 'insufficient_coverage',
                'test_failures': 0,
                'test_errors': 0,
                'coverage': 60,  # Below threshold
                'should_block': True
            },
            {
                'name': 'all_good',
                'test_failures': 0,
                'test_errors': 0,
                'coverage': 85,
                'should_block': False
            }
        ]
        
        blocking_results = {}
        
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            for scenario in blocking_scenarios:
                scenario_dir = temp_path / scenario['name']
                scenario_dir.mkdir()
                
                # Create test results
                total_tests = 100
                failures = scenario['test_failures']
                errors = scenario['test_errors']
                
                test_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<testsuite name="blocking_test" tests="{total_tests}" failures="{failures}" errors="{errors}" skipped="0" time="5.0">
    <testcase classname="maya.core.test" name="test_blocking" time="0.1"/>
</testsuite>'''
                
                test_file = scenario_dir / 'test-results-blocking.xml'
                with open(test_file, 'w') as f:
                    f.write(test_xml)
                
                # Create coverage results
                coverage_rate = scenario['coverage'] / 100
                coverage_xml = f'''<?xml version="1.0" ?>
<coverage line-rate="{coverage_rate}" branch-rate="0.75">
    <packages>
        <package name="maya.core" line-rate="{coverage_rate}" branch-rate="0.75"/>
    </packages>
</coverage>'''
                
                coverage_file = scenario_dir / 'coverage-blocking.xml'
                with open(coverage_file, 'w') as f:
                    f.write(coverage_xml)
                
                try:
                    cmd = [
                        'poetry', 'run', 'python', str(deployment_script),
                        '--test-results', str(scenario_dir),
                        '--coverage-threshold', '80',
                        '--test-success-rate', '95'
                    ]
                    
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    
                    should_block = scenario['should_block']
                    actually_blocked = result.returncode != 0
                    
                    correct_blocking = (should_block == actually_blocked)
                    
                    # Check for blocking messages
                    has_blocking_message = any(
                        keyword in result.stdout.lower()
                        for keyword in ['not ready', 'failed', 'block', 'error', 'insufficient']
                    ) if result.stdout else False
                    
                    blocking_results[scenario['name']] = {
                        'correct_blocking': correct_blocking,
                        'should_block': should_block,
                        'actually_blocked': actually_blocked,
                        'has_blocking_message': has_blocking_message,
                        'exit_code': result.returncode
                    }
                    
                except Exception as e:
                    blocking_results[scenario['name']] = {
                        'correct_blocking': False,
                        'should_block': should_block,
                        'error': str(e)
                    }
            
            # Determine overall blocking status
            successful_blocking = sum(
                1 for result in blocking_results.values()
                if result.get('correct_blocking', False)
            )
            total_blocking_tests = len(blocking_results)
            
            status = 'pass' if successful_blocking == total_blocking_tests else 'fail'
            message = f'Deployment blocking: {successful_blocking}/{total_blocking_tests} scenarios correct'
            
            return {
                'status': status,
                'message': message,
                'details': {
                    'script_exists': True,
                    'blocking_results': blocking_results,
                    'successful_blocking': successful_blocking,
                    'total_blocking_tests': total_blocking_tests
                }
            }
    
    def _test_report_generation(self) -> Dict[str, Any]:
        """Test deployment report generation."""
        print("📋 Testing deployment report generation...")
        
        deployment_script = self.scripts['deployment_checker']
        
        if not deployment_script.exists():
            return {
                'status': 'fail',
                'message': 'Deployment readiness script not found',
                'details': {'script_exists': False}
            }
        
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create sample test data
            test_xml = '''<?xml version="1.0" encoding="utf-8"?>
<testsuite name="report_test" tests="50" failures="2" errors="1" skipped="0" time="5.0">
    <testcase classname="maya.core.storage.test_report" name="test_report_generation" time="0.1"/>
</testsuite>'''
            
            test_file = temp_path / 'test-results-report.xml'
            with open(test_file, 'w') as f:
                f.write(test_xml)
            
            coverage_xml = '''<?xml version="1.0" ?>
<coverage line-rate="0.82" branch-rate="0.78">
    <packages>
        <package name="maya.core" line-rate="0.82" branch-rate="0.78"/>
    </packages>
</coverage>'''
            
            coverage_file = temp_path / 'coverage-report.xml'
            with open(coverage_file, 'w') as f:
                f.write(coverage_xml)
            
            try:
                # Test basic report generation
                cmd = [
                    'poetry', 'run', 'python', str(deployment_script),
                    '--test-results', str(temp_path),
                    '--coverage-threshold', '80'
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                # Check for comprehensive report content
                report_sections = [
                    'deployment readiness',
                    'summary',
                    'coverage',
                    'test',
                    'recommendation'
                ]
                
                has_comprehensive_report = all(
                    section in result.stdout.lower()
                    for section in report_sections
                ) if result.stdout else False
                
                # Check for structured output
                has_structured_output = any(
                    marker in result.stdout
                    for marker in ['✅', '❌', '⚠️', 'Status:', 'Summary:', 'Results']
                ) if result.stdout else False
                
                # Check for actionable recommendations
                has_recommendations = any(
                    keyword in result.stdout.lower()
                    for keyword in ['recommendation', 'fix', 'increase', 'improve', 'address']
                ) if result.stdout else False
                
                status = 'pass' if has_comprehensive_report and has_structured_output else 'warning'
                message = f'Comprehensive: {"✓" if has_comprehensive_report else "✗"}, Structured: {"✓" if has_structured_output else "✗"}, Recommendations: {"✓" if has_recommendations else "✗"}'
                
                return {
                    'status': status,
                    'message': message,
                    'details': {
                        'script_exists': True,
                        'has_comprehensive_report': has_comprehensive_report,
                        'has_structured_output': has_structured_output,
                        'has_recommendations': has_recommendations,
                        'report_length': len(result.stdout) if result.stdout else 0,
                        'stdout_sample': result.stdout[-400:] if result.stdout else ''
                    }
                }
                
            except subprocess.TimeoutExpired:
                return {
                    'status': 'fail',
                    'message': 'Report generation timed out',
                    'details': {
                        'script_exists': True,
                        'timeout': True
                    }
                }
            except Exception as e:
                return {
                    'status': 'fail',
                    'message': f'Report generation failed: {e}',
                    'details': {
                        'script_exists': True,
                        'error': str(e)
                    }
                }
    
    def _test_notification_systems(self) -> Dict[str, Any]:
        """Test notification systems."""
        print("📢 Testing notification systems...")
        
        # Check GitHub Actions workflow for notification setup
        workflow_file = Path('.github/workflows/modular-testing.yml')
        
        if not workflow_file.exists():
            return {
                'status': 'warning',
                'message': 'GitHub Actions workflow not found',
                'details': {
                    'workflow_exists': False,
                    'has_failure_notifications': False
                }
            }
        
        try:
            with open(workflow_file, 'r') as f:
                workflow_content = f.read()
            
            # Check for notification-related jobs or steps
            notification_indicators = [
                'notify',
                'notification',
                'slack',
                'email',
                'webhook',
                'failure',
                'alert'
            ]
            
            has_notification_setup = any(
                indicator in workflow_content.lower()
                for indicator in notification_indicators
            )
            
            # Check for failure handling
            has_failure_handling = any(
                pattern in workflow_content.lower()
                for pattern in ['if: failure()', 'on failure', 'notify-failure', 'needs:']
            )
            
            # Check for artifact collection on failure
            has_artifact_collection = 'upload-artifact' in workflow_content and 'if: always()' in workflow_content
            
            # Check for status reporting
            has_status_reporting = any(
                pattern in workflow_content
                for pattern in ['github.server_url', 'github.run_id', 'status']
            )
            
            status = 'pass' if has_notification_setup or has_failure_handling else 'warning'
            message = f'Notifications: {"✓" if has_notification_setup else "✗"}, Failure handling: {"✓" if has_failure_handling else "✗"}'
            
            return {
                'status': status,
                'message': message,
                'details': {
                    'workflow_exists': True,
                    'has_notification_setup': has_notification_setup,
                    'has_failure_handling': has_failure_handling,
                    'has_artifact_collection': has_artifact_collection,
                    'has_status_reporting': has_status_reporting,
                    'workflow_size': len(workflow_content)
                }
            }
            
        except Exception as e:
            return {
                'status': 'fail',
                'message': f'Failed to analyze workflow: {e}',
                'details': {
                    'workflow_exists': True,
                    'analysis_error': str(e)
                }
            }
    
    def _determine_overall_status(self) -> None:
        """Determine overall deployment readiness validation status."""
        checks = [
            self.results['multi_criteria_checks'],
            self.results['deployment_blocking'],
            self.results['report_generation'],
            self.results['notification_systems']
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
        """Print formatted deployment readiness validation results."""
        print("\n🚀 Deployment Readiness Validation Results")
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
            ('Multi-Criteria Checks', self.results['multi_criteria_checks']),
            ('Deployment Blocking', self.results['deployment_blocking']),
            ('Report Generation', self.results['report_generation']),
            ('Notification Systems', self.results['notification_systems'])
        ]
        
        for check_name, check_result in checks:
            emoji = status_emoji.get(check_result['status'], '❓')
            print(f"  {emoji} {check_name}: {check_result['message']}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Validate deployment readiness')
    parser.add_argument('--output', type=Path,
                       help='Output file for detailed results (JSON)')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick validation (skip time-intensive tests)')
    
    args = parser.parse_args()
    
    # Create validator
    validator = DeploymentReadinessValidator()
    
    # Run validation
    results = validator.validate_deployment_readiness()
    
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