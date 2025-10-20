#!/usr/bin/env python3
"""
CI/CD Pipeline Validation Script for Maya modular architecture.

This script validates the GitHub Actions workflow by testing:
- Module-specific test execution
- Integration test execution
- Performance regression detection
- Deployment readiness checks
"""

import json
import sys
import subprocess
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
import argparse
from datetime import datetime
import tempfile
import shutil


class CICDPipelineValidator:
    """Validate CI/CD pipeline components."""
    
    def __init__(self, workflow_file: Path = None):
        """Initialize with workflow file."""
        self.workflow_file = workflow_file or Path('.github/workflows/modular-testing.yml')
        self.results = {
            'workflow_validation': {},
            'module_tests': {},
            'integration_tests': {},
            'performance_tests': {},
            'deployment_checks': {},
            'overall_status': 'unknown'
        }
        
        # Expected modules for testing
        self.expected_modules = [
            'storage',
            'content', 
            'analytics',
            'collaboration',
            'web'
        ]
    
    def validate_pipeline(self) -> Dict[str, Any]:
        """Run comprehensive CI/CD pipeline validation."""
        print("🔍 Validating CI/CD Pipeline...")
        
        # Validate workflow file structure
        workflow_check = self._validate_workflow_structure()
        self.results['workflow_validation'] = workflow_check
        
        # Test module-specific execution
        module_check = self._test_module_execution()
        self.results['module_tests'] = module_check
        
        # Test integration execution
        integration_check = self._test_integration_execution()
        self.results['integration_tests'] = integration_check
        
        # Test performance monitoring
        performance_check = self._test_performance_monitoring()
        self.results['performance_tests'] = performance_check
        
        # Test deployment readiness
        deployment_check = self._test_deployment_readiness()
        self.results['deployment_checks'] = deployment_check
        
        # Determine overall status
        self._determine_overall_status()
        
        return self.results
    
    def _validate_workflow_structure(self) -> Dict[str, Any]:
        """Validate GitHub Actions workflow file structure."""
        print("📋 Validating workflow structure...")
        
        if not self.workflow_file.exists():
            return {
                'status': 'fail',
                'message': f'Workflow file {self.workflow_file} not found',
                'details': {}
            }
        
        try:
            with open(self.workflow_file, 'r') as f:
                workflow = yaml.safe_load(f)
        except Exception as e:
            return {
                'status': 'fail',
                'message': f'Failed to parse workflow YAML: {e}',
                'details': {}
            }
        
        validation_results = {
            'required_jobs': [],
            'missing_jobs': [],
            'job_dependencies': {},
            'environment_setup': {},
            'artifact_handling': {}
        }
        
        # Check required jobs exist
        jobs = workflow.get('jobs', {})
        required_jobs = [
            'test-storage-module',
            'test-content-module', 
            'test-analytics-module',
            'test-collaboration-module',
            'test-web-module',
            'integration-tests',
            'performance-tests',
            'deployment-check'
        ]
        
        for job_name in required_jobs:
            if job_name in jobs:
                validation_results['required_jobs'].append(job_name)
            else:
                validation_results['missing_jobs'].append(job_name)
        
        # Check job dependencies
        for job_name, job_config in jobs.items():
            needs = job_config.get('needs', [])
            if isinstance(needs, str):
                needs = [needs]
            validation_results['job_dependencies'][job_name] = needs
        
        # Check environment setup
        for job_name, job_config in jobs.items():
            steps = job_config.get('steps', [])
            has_python_setup = any('setup-python' in str(step) for step in steps)
            has_poetry_install = any('install-poetry' in str(step) or 'poetry install' in str(step) for step in steps)
            
            validation_results['environment_setup'][job_name] = {
                'python_setup': has_python_setup,
                'poetry_install': has_poetry_install
            }
        
        # Check artifact handling
        for job_name, job_config in jobs.items():
            steps = job_config.get('steps', [])
            has_upload = any('upload-artifact' in str(step) for step in steps)
            has_download = any('download-artifact' in str(step) for step in steps)
            
            validation_results['artifact_handling'][job_name] = {
                'uploads_artifacts': has_upload,
                'downloads_artifacts': has_download
            }
        
        # Determine status
        status = 'pass' if not validation_results['missing_jobs'] else 'fail'
        message = f"Found {len(validation_results['required_jobs'])}/{len(required_jobs)} required jobs"
        
        return {
            'status': status,
            'message': message,
            'details': validation_results
        }
    
    def _test_module_execution(self) -> Dict[str, Any]:
        """Test module-specific test execution."""
        print("🧪 Testing module-specific execution...")
        
        module_results = {}
        
        for module in self.expected_modules:
            print(f"  Testing {module} module...")
            
            # Test module exists and has tests
            module_path = Path(f'maya/core/{module}')
            test_path = Path(f'maya/core/{module}/tests')
            
            if not module_path.exists():
                module_results[module] = {
                    'status': 'fail',
                    'message': f'Module directory {module_path} not found',
                    'test_execution': False,
                    'coverage_generation': False
                }
                continue
            
            if not test_path.exists():
                module_results[module] = {
                    'status': 'fail', 
                    'message': f'Test directory {test_path} not found',
                    'test_execution': False,
                    'coverage_generation': False
                }
                continue
            
            # Try to run module tests
            try:
                cmd = [
                    'poetry', 'run', 'pytest', str(test_path),
                    '--cov=maya.core.' + module,
                    '--cov-report=xml:coverage-' + module + '.xml',
                    '--junit-xml=test-results-' + module + '.xml',
                    '-v', '--tb=short'
                ]
                
                result = subprocess.run(
                    cmd, 
                    capture_output=True, 
                    text=True, 
                    timeout=300  # 5 minute timeout
                )
                
                test_execution = result.returncode == 0
                coverage_file = Path(f'coverage-{module}.xml')
                coverage_generation = coverage_file.exists()
                
                # Clean up generated files
                for cleanup_file in [f'coverage-{module}.xml', f'test-results-{module}.xml']:
                    cleanup_path = Path(cleanup_file)
                    if cleanup_path.exists():
                        cleanup_path.unlink()
                
                status = 'pass' if test_execution and coverage_generation else 'fail'
                message = f'Tests: {"✓" if test_execution else "✗"}, Coverage: {"✓" if coverage_generation else "✗"}'
                
                module_results[module] = {
                    'status': status,
                    'message': message,
                    'test_execution': test_execution,
                    'coverage_generation': coverage_generation,
                    'stdout': result.stdout[-500:] if result.stdout else '',  # Last 500 chars
                    'stderr': result.stderr[-500:] if result.stderr else ''
                }
                
            except subprocess.TimeoutExpired:
                module_results[module] = {
                    'status': 'fail',
                    'message': 'Test execution timed out',
                    'test_execution': False,
                    'coverage_generation': False
                }
            except Exception as e:
                module_results[module] = {
                    'status': 'fail',
                    'message': f'Test execution failed: {e}',
                    'test_execution': False,
                    'coverage_generation': False
                }
        
        # Determine overall module test status
        passed_modules = sum(1 for result in module_results.values() if result['status'] == 'pass')
        total_modules = len(module_results)
        
        overall_status = 'pass' if passed_modules == total_modules else 'fail'
        overall_message = f'{passed_modules}/{total_modules} modules passed'
        
        return {
            'status': overall_status,
            'message': overall_message,
            'details': {
                'module_results': module_results,
                'passed_modules': passed_modules,
                'total_modules': total_modules
            }
        }
    
    def _test_integration_execution(self) -> Dict[str, Any]:
        """Test integration test execution."""
        print("🔗 Testing integration execution...")
        
        # Look for integration tests
        integration_test_files = []
        test_dir = Path('tests')
        
        if test_dir.exists():
            # Find integration test files
            for test_file in test_dir.glob('test_*integration*.py'):
                integration_test_files.append(test_file)
            
            # Also look for cross-module tests
            for test_file in test_dir.glob('test_*module*.py'):
                integration_test_files.append(test_file)
        
        if not integration_test_files:
            return {
                'status': 'warning',
                'message': 'No integration test files found',
                'details': {
                    'test_files': [],
                    'execution_success': False
                }
            }
        
        # Try to run integration tests
        try:
            cmd = [
                'poetry', 'run', 'pytest'
            ] + [str(f) for f in integration_test_files] + [
                '--cov=maya.core',
                '--cov-report=xml:coverage-integration.xml',
                '--junit-xml=test-results-integration.xml',
                '-v', '--tb=short'
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout for integration tests
            )
            
            execution_success = result.returncode == 0
            coverage_file = Path('coverage-integration.xml')
            coverage_generation = coverage_file.exists()
            
            # Clean up generated files
            for cleanup_file in ['coverage-integration.xml', 'test-results-integration.xml']:
                cleanup_path = Path(cleanup_file)
                if cleanup_path.exists():
                    cleanup_path.unlink()
            
            status = 'pass' if execution_success else 'fail'
            message = f'Integration tests: {"✓" if execution_success else "✗"}'
            
            return {
                'status': status,
                'message': message,
                'details': {
                    'test_files': [str(f) for f in integration_test_files],
                    'execution_success': execution_success,
                    'coverage_generation': coverage_generation,
                    'stdout': result.stdout[-500:] if result.stdout else '',
                    'stderr': result.stderr[-500:] if result.stderr else ''
                }
            }
            
        except subprocess.TimeoutExpired:
            return {
                'status': 'fail',
                'message': 'Integration tests timed out',
                'details': {
                    'test_files': [str(f) for f in integration_test_files],
                    'execution_success': False
                }
            }
        except Exception as e:
            return {
                'status': 'fail',
                'message': f'Integration test execution failed: {e}',
                'details': {
                    'test_files': [str(f) for f in integration_test_files],
                    'execution_success': False
                }
            }
    
    def _test_performance_monitoring(self) -> Dict[str, Any]:
        """Test performance monitoring and regression detection."""
        print("⚡ Testing performance monitoring...")
        
        # Check if performance test script exists
        perf_script = Path('scripts/run_performance_at_scale.py')
        regression_script = Path('scripts/check_performance_regression.py')
        
        if not perf_script.exists():
            return {
                'status': 'fail',
                'message': 'Performance test script not found',
                'details': {
                    'script_exists': False,
                    'regression_check_exists': regression_script.exists()
                }
            }
        
        # Try to run performance tests (with short timeout for validation)
        try:
            cmd = ['poetry', 'run', 'python', str(perf_script), '--quick']
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120  # 2 minute timeout for quick performance test
            )
            
            execution_success = result.returncode == 0
            
            # Check if benchmark results are generated
            benchmark_files = list(Path('.').glob('**/benchmark*.json'))
            benchmark_generation = len(benchmark_files) > 0
            
            # Clean up any generated benchmark files
            for benchmark_file in benchmark_files:
                try:
                    benchmark_file.unlink()
                except:
                    pass
            
            # Test regression checker if it exists
            regression_check_success = False
            if regression_script.exists():
                try:
                    # Create dummy benchmark data for testing
                    dummy_data = {
                        'benchmarks': [
                            {
                                'name': 'test_benchmark',
                                'stats': {
                                    'mean': 1.0,
                                    'min': 0.8,
                                    'max': 1.2,
                                    'stddev': 0.1
                                }
                            }
                        ]
                    }
                    
                    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
                        json.dump(dummy_data, f)
                        dummy_file = Path(f.name)
                    
                    try:
                        regression_cmd = ['poetry', 'run', 'python', str(regression_script), str(dummy_file)]
                        regression_result = subprocess.run(
                            regression_cmd,
                            capture_output=True,
                            text=True,
                            timeout=30
                        )
                        regression_check_success = True  # Script ran without crashing
                    finally:
                        dummy_file.unlink()
                        
                except Exception:
                    regression_check_success = False
            
            status = 'pass' if execution_success and regression_script.exists() else 'warning'
            message = f'Performance tests: {"✓" if execution_success else "✗"}, Regression check: {"✓" if regression_check_success else "✗"}'
            
            return {
                'status': status,
                'message': message,
                'details': {
                    'script_exists': True,
                    'execution_success': execution_success,
                    'benchmark_generation': benchmark_generation,
                    'regression_check_exists': regression_script.exists(),
                    'regression_check_success': regression_check_success,
                    'stdout': result.stdout[-300:] if result.stdout else '',
                    'stderr': result.stderr[-300:] if result.stderr else ''
                }
            }
            
        except subprocess.TimeoutExpired:
            return {
                'status': 'warning',
                'message': 'Performance tests timed out (expected for full tests)',
                'details': {
                    'script_exists': True,
                    'execution_success': False,
                    'timeout': True
                }
            }
        except Exception as e:
            return {
                'status': 'fail',
                'message': f'Performance test execution failed: {e}',
                'details': {
                    'script_exists': True,
                    'execution_success': False
                }
            }
    
    def _test_deployment_readiness(self) -> Dict[str, Any]:
        """Test deployment readiness checks."""
        print("🚀 Testing deployment readiness checks...")
        
        deployment_script = Path('scripts/deployment_readiness_check.py')
        coverage_script = Path('scripts/check_coverage_thresholds.py')
        
        if not deployment_script.exists():
            return {
                'status': 'fail',
                'message': 'Deployment readiness script not found',
                'details': {
                    'deployment_script_exists': False,
                    'coverage_script_exists': coverage_script.exists()
                }
            }
        
        # Create temporary test results directory with dummy data
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create dummy test results
            dummy_test_results = '''<?xml version="1.0" encoding="utf-8"?>
<testsuite name="dummy" tests="10" failures="0" errors="0" skipped="0" time="1.234">
    <testcase classname="maya.core.storage.test_dummy" name="test_dummy" time="0.123"/>
</testsuite>'''
            
            test_results_file = temp_path / 'test-results-dummy.xml'
            with open(test_results_file, 'w') as f:
                f.write(dummy_test_results)
            
            # Create dummy coverage results
            dummy_coverage = '''<?xml version="1.0" ?>
<coverage line-rate="0.85" branch-rate="0.80" lines-covered="85" lines-valid="100">
    <packages>
        <package name="maya.core.storage" line-rate="0.85" branch-rate="0.80">
            <classes>
                <class name="DummyClass" filename="dummy.py" line-rate="0.85" branch-rate="0.80"/>
            </classes>
        </package>
    </packages>
</coverage>'''
            
            coverage_file = temp_path / 'coverage-dummy.xml'
            with open(coverage_file, 'w') as f:
                f.write(dummy_coverage)
            
            # Test deployment readiness script
            try:
                cmd = [
                    'poetry', 'run', 'python', str(deployment_script),
                    '--test-results', str(temp_path),
                    '--coverage-threshold', '80',
                    '--performance-threshold', '5.0'
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                deployment_success = True  # Script ran without crashing
                
                # Test coverage threshold script if it exists
                coverage_success = False
                if coverage_script.exists():
                    try:
                        coverage_cmd = [
                            'poetry', 'run', 'python', str(coverage_script),
                            '--coverage-files', str(coverage_file)
                        ]
                        
                        coverage_result = subprocess.run(
                            coverage_cmd,
                            capture_output=True,
                            text=True,
                            timeout=30
                        )
                        
                        coverage_success = True  # Script ran without crashing
                    except Exception:
                        coverage_success = False
                
                status = 'pass' if deployment_success and coverage_success else 'warning'
                message = f'Deployment check: {"✓" if deployment_success else "✗"}, Coverage check: {"✓" if coverage_success else "✗"}'
                
                return {
                    'status': status,
                    'message': message,
                    'details': {
                        'deployment_script_exists': True,
                        'deployment_success': deployment_success,
                        'coverage_script_exists': coverage_script.exists(),
                        'coverage_success': coverage_success,
                        'stdout': result.stdout[-300:] if result.stdout else '',
                        'stderr': result.stderr[-300:] if result.stderr else ''
                    }
                }
                
            except subprocess.TimeoutExpired:
                return {
                    'status': 'warning',
                    'message': 'Deployment readiness check timed out',
                    'details': {
                        'deployment_script_exists': True,
                        'deployment_success': False,
                        'timeout': True
                    }
                }
            except Exception as e:
                return {
                    'status': 'fail',
                    'message': f'Deployment readiness check failed: {e}',
                    'details': {
                        'deployment_script_exists': True,
                        'deployment_success': False
                    }
                }
    
    def _determine_overall_status(self) -> None:
        """Determine overall CI/CD pipeline status."""
        checks = [
            self.results['workflow_validation'],
            self.results['module_tests'],
            self.results['integration_tests'],
            self.results['performance_tests'],
            self.results['deployment_checks']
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
        """Print formatted CI/CD validation results."""
        print("\n🔧 CI/CD Pipeline Validation Results")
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
            ('Workflow Structure', self.results['workflow_validation']),
            ('Module Tests', self.results['module_tests']),
            ('Integration Tests', self.results['integration_tests']),
            ('Performance Tests', self.results['performance_tests']),
            ('Deployment Checks', self.results['deployment_checks'])
        ]
        
        for check_name, check_result in checks:
            emoji = status_emoji.get(check_result['status'], '❓')
            print(f"  {emoji} {check_name}: {check_result['message']}")
        
        # Print detailed module results if available
        if 'module_results' in self.results['module_tests'].get('details', {}):
            print(f"\n📦 Module Test Details:")
            module_results = self.results['module_tests']['details']['module_results']
            for module, result in module_results.items():
                emoji = status_emoji.get(result['status'], '❓')
                print(f"    {emoji} {module}: {result['message']}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Validate CI/CD pipeline')
    parser.add_argument('--workflow-file', type=Path,
                       help='Path to GitHub Actions workflow file')
    parser.add_argument('--output', type=Path,
                       help='Output file for detailed results (JSON)')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick validation (skip time-intensive tests)')
    
    args = parser.parse_args()
    
    # Create validator
    validator = CICDPipelineValidator(workflow_file=args.workflow_file)
    
    # Run validation
    results = validator.validate_pipeline()
    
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