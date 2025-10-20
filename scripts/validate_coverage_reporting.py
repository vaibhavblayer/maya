#!/usr/bin/env python3
"""
Coverage Reporting Validation Script for Maya modular architecture.

This script validates coverage reporting by testing:
- Per-module coverage calculation
- Combined coverage reporting
- Coverage threshold enforcement
- Coverage badge generation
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


class CoverageReportingValidator:
    """Validate coverage reporting components."""
    
    def __init__(self):
        """Initialize the coverage validator."""
        self.results = {
            'module_coverage': {},
            'combined_coverage': {},
            'threshold_enforcement': {},
            'badge_generation': {},
            'overall_status': 'unknown'
        }
        
        # Expected modules for coverage testing
        self.expected_modules = [
            'storage',
            'content',
            'analytics', 
            'collaboration',
            'web'
        ]
        
        # Coverage thresholds for testing
        self.test_thresholds = {
            'maya.core.storage': 85,
            'maya.core.content': 80,
            'maya.core.analytics': 75,
            'maya.core.collaboration': 70,
            'maya.core.web': 75,
            'overall': 80
        }
    
    def validate_coverage_reporting(self) -> Dict[str, Any]:
        """Run comprehensive coverage reporting validation."""
        print("📊 Validating Coverage Reporting...")
        
        # Test per-module coverage calculation
        module_check = self._test_module_coverage_calculation()
        self.results['module_coverage'] = module_check
        
        # Test combined coverage reporting
        combined_check = self._test_combined_coverage_reporting()
        self.results['combined_coverage'] = combined_check
        
        # Test coverage threshold enforcement
        threshold_check = self._test_coverage_threshold_enforcement()
        self.results['threshold_enforcement'] = threshold_check
        
        # Test coverage badge generation
        badge_check = self._test_coverage_badge_generation()
        self.results['badge_generation'] = badge_check
        
        # Determine overall status
        self._determine_overall_status()
        
        return self.results
    
    def _test_module_coverage_calculation(self) -> Dict[str, Any]:
        """Test per-module coverage calculation."""
        print("📦 Testing per-module coverage calculation...")
        
        module_results = {}
        
        for module in self.expected_modules:
            print(f"  Testing {module} module coverage...")
            
            module_path = Path(f'maya/core/{module}')
            test_path = Path(f'maya/core/{module}/tests')
            
            if not module_path.exists() or not test_path.exists():
                module_results[module] = {
                    'status': 'skip',
                    'message': f'Module or tests not found',
                    'coverage_generated': False,
                    'coverage_parseable': False,
                    'coverage_percentage': 0
                }
                continue
            
            try:
                # Run tests with coverage for this module
                cmd = [
                    'poetry', 'run', 'pytest', str(test_path),
                    '--cov=maya.core.' + module,
                    '--cov-report=xml:coverage-' + module + '-test.xml',
                    '--cov-report=term',
                    '-v', '--tb=short', '-x'  # Stop on first failure for speed
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=180  # 3 minute timeout per module
                )
                
                coverage_file = Path(f'coverage-{module}-test.xml')
                coverage_generated = coverage_file.exists()
                
                coverage_percentage = 0
                coverage_parseable = False
                
                if coverage_generated:
                    try:
                        # Parse coverage XML to extract percentage
                        tree = ET.parse(coverage_file)
                        root = tree.getroot()
                        line_rate = float(root.get('line-rate', 0))
                        coverage_percentage = line_rate * 100
                        coverage_parseable = True
                        
                        # Clean up test file
                        coverage_file.unlink()
                        
                    except Exception as e:
                        print(f"    Warning: Could not parse coverage for {module}: {e}")
                
                # Clean up other generated files
                for cleanup_pattern in [f'test-results-{module}*.xml', '.coverage*']:
                    for cleanup_file in Path('.').glob(cleanup_pattern):
                        try:
                            cleanup_file.unlink()
                        except:
                            pass
                
                status = 'pass' if coverage_generated and coverage_parseable else 'fail'
                message = f'Coverage: {coverage_percentage:.1f}%, Generated: {"✓" if coverage_generated else "✗"}, Parseable: {"✓" if coverage_parseable else "✗"}'
                
                module_results[module] = {
                    'status': status,
                    'message': message,
                    'coverage_generated': coverage_generated,
                    'coverage_parseable': coverage_parseable,
                    'coverage_percentage': coverage_percentage,
                    'test_output': result.stdout[-200:] if result.stdout else ''
                }
                
            except subprocess.TimeoutExpired:
                module_results[module] = {
                    'status': 'fail',
                    'message': 'Coverage test timed out',
                    'coverage_generated': False,
                    'coverage_parseable': False,
                    'coverage_percentage': 0
                }
            except Exception as e:
                module_results[module] = {
                    'status': 'fail',
                    'message': f'Coverage test failed: {e}',
                    'coverage_generated': False,
                    'coverage_parseable': False,
                    'coverage_percentage': 0
                }
        
        # Determine overall module coverage status
        passed_modules = sum(1 for result in module_results.values() if result['status'] == 'pass')
        total_modules = len([r for r in module_results.values() if r['status'] != 'skip'])
        
        overall_status = 'pass' if passed_modules == total_modules and total_modules > 0 else 'fail'
        overall_message = f'{passed_modules}/{total_modules} modules generated valid coverage'
        
        return {
            'status': overall_status,
            'message': overall_message,
            'details': {
                'module_results': module_results,
                'passed_modules': passed_modules,
                'total_modules': total_modules
            }
        }
    
    def _test_combined_coverage_reporting(self) -> Dict[str, Any]:
        """Test combined coverage reporting across modules."""
        print("🔗 Testing combined coverage reporting...")
        
        # Create dummy coverage files for testing
        coverage_files = []
        
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create sample coverage XML files for each module
            for i, module in enumerate(self.expected_modules):
                coverage_data = f'''<?xml version="1.0" ?>
<coverage line-rate="{0.8 + i * 0.02}" branch-rate="0.75" lines-covered="{80 + i * 2}" lines-valid="100">
    <packages>
        <package name="maya.core.{module}" line-rate="{0.8 + i * 0.02}" branch-rate="0.75">
            <classes>
                <class name="TestClass{i}" filename="{module}/test.py" line-rate="{0.8 + i * 0.02}" branch-rate="0.75">
                    <methods/>
                    <lines>
                        <line number="1" hits="1"/>
                        <line number="2" hits="1"/>
                        <line number="3" hits="0"/>
                    </lines>
                </class>
            </classes>
        </package>
    </packages>
</coverage>'''
                
                coverage_file = temp_path / f'coverage-{module}.xml'
                with open(coverage_file, 'w') as f:
                    f.write(coverage_data)
                coverage_files.append(coverage_file)
            
            # Test coverage threshold checker with multiple files
            coverage_script = Path('scripts/check_coverage_thresholds.py')
            
            if not coverage_script.exists():
                return {
                    'status': 'fail',
                    'message': 'Coverage threshold script not found',
                    'details': {
                        'script_exists': False,
                        'combined_processing': False
                    }
                }
            
            try:
                cmd = [
                    'poetry', 'run', 'python', str(coverage_script),
                    '--coverage-files'
                ] + [str(f) for f in coverage_files] + [
                    '--overall-threshold', '75'
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                # Check if script processed multiple files successfully
                combined_processing = 'Module Coverage:' in result.stdout or 'Overall Coverage:' in result.stdout
                script_success = result.returncode in [0, 1]  # 0 = pass, 1 = fail but ran
                
                status = 'pass' if script_success and combined_processing else 'fail'
                message = f'Combined processing: {"✓" if combined_processing else "✗"}, Script execution: {"✓" if script_success else "✗"}'
                
                return {
                    'status': status,
                    'message': message,
                    'details': {
                        'script_exists': True,
                        'combined_processing': combined_processing,
                        'script_success': script_success,
                        'files_processed': len(coverage_files),
                        'stdout': result.stdout[-400:] if result.stdout else '',
                        'stderr': result.stderr[-200:] if result.stderr else ''
                    }
                }
                
            except subprocess.TimeoutExpired:
                return {
                    'status': 'fail',
                    'message': 'Combined coverage processing timed out',
                    'details': {
                        'script_exists': True,
                        'combined_processing': False,
                        'timeout': True
                    }
                }
            except Exception as e:
                return {
                    'status': 'fail',
                    'message': f'Combined coverage processing failed: {e}',
                    'details': {
                        'script_exists': True,
                        'combined_processing': False
                    }
                }
    
    def _test_coverage_threshold_enforcement(self) -> Dict[str, Any]:
        """Test coverage threshold enforcement."""
        print("🎯 Testing coverage threshold enforcement...")
        
        coverage_script = Path('scripts/check_coverage_thresholds.py')
        
        if not coverage_script.exists():
            return {
                'status': 'fail',
                'message': 'Coverage threshold script not found',
                'details': {'script_exists': False}
            }
        
        # Test with different threshold scenarios
        test_scenarios = [
            {
                'name': 'passing_thresholds',
                'coverage': 85,
                'threshold': 80,
                'expected_exit_code': 0
            },
            {
                'name': 'failing_thresholds', 
                'coverage': 75,
                'threshold': 80,
                'expected_exit_code': 1
            }
        ]
        
        scenario_results = {}
        
        for scenario in test_scenarios:
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                
                # Create coverage file with specific coverage percentage
                coverage_rate = scenario['coverage'] / 100
                coverage_data = f'''<?xml version="1.0" ?>
<coverage line-rate="{coverage_rate}" branch-rate="0.75" lines-covered="{scenario['coverage']}" lines-valid="100">
    <packages>
        <package name="maya.core.storage" line-rate="{coverage_rate}" branch-rate="0.75">
            <classes>
                <class name="TestClass" filename="storage/test.py" line-rate="{coverage_rate}" branch-rate="0.75"/>
            </classes>
        </package>
    </packages>
</coverage>'''
                
                coverage_file = temp_path / 'coverage-test.xml'
                with open(coverage_file, 'w') as f:
                    f.write(coverage_data)
                
                try:
                    cmd = [
                        'poetry', 'run', 'python', str(coverage_script),
                        '--coverage-files', str(coverage_file),
                        '--overall-threshold', str(scenario['threshold'])
                    ]
                    
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    
                    correct_exit_code = result.returncode == scenario['expected_exit_code']
                    threshold_mentioned = str(scenario['threshold']) in result.stdout
                    
                    scenario_results[scenario['name']] = {
                        'correct_exit_code': correct_exit_code,
                        'threshold_mentioned': threshold_mentioned,
                        'actual_exit_code': result.returncode,
                        'expected_exit_code': scenario['expected_exit_code']
                    }
                    
                except Exception as e:
                    scenario_results[scenario['name']] = {
                        'correct_exit_code': False,
                        'threshold_mentioned': False,
                        'error': str(e)
                    }
        
        # Determine overall threshold enforcement status
        all_scenarios_passed = all(
            result.get('correct_exit_code', False) 
            for result in scenario_results.values()
        )
        
        status = 'pass' if all_scenarios_passed else 'fail'
        passed_scenarios = sum(1 for r in scenario_results.values() if r.get('correct_exit_code', False))
        total_scenarios = len(scenario_results)
        message = f'Threshold enforcement: {passed_scenarios}/{total_scenarios} scenarios passed'
        
        return {
            'status': status,
            'message': message,
            'details': {
                'script_exists': True,
                'scenario_results': scenario_results,
                'passed_scenarios': passed_scenarios,
                'total_scenarios': total_scenarios
            }
        }
    
    def _test_coverage_badge_generation(self) -> Dict[str, Any]:
        """Test coverage badge generation."""
        print("🏷️ Testing coverage badge generation...")
        
        coverage_script = Path('scripts/check_coverage_thresholds.py')
        
        if not coverage_script.exists():
            return {
                'status': 'fail',
                'message': 'Coverage threshold script not found',
                'details': {'script_exists': False}
            }
        
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Create sample coverage file
            coverage_data = '''<?xml version="1.0" ?>
<coverage line-rate="0.85" branch-rate="0.80" lines-covered="85" lines-valid="100">
    <packages>
        <package name="maya.core" line-rate="0.85" branch-rate="0.80">
            <classes>
                <class name="TestClass" filename="test.py" line-rate="0.85" branch-rate="0.80"/>
            </classes>
        </package>
    </packages>
</coverage>'''
            
            coverage_file = temp_path / 'coverage-badge-test.xml'
            badge_file = temp_path / 'coverage-badge.json'
            
            with open(coverage_file, 'w') as f:
                f.write(coverage_data)
            
            try:
                cmd = [
                    'poetry', 'run', 'python', str(coverage_script),
                    '--coverage-files', str(coverage_file),
                    '--badge-output', str(badge_file)
                ]
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                badge_generated = badge_file.exists()
                badge_valid = False
                badge_content = {}
                
                if badge_generated:
                    try:
                        with open(badge_file, 'r') as f:
                            badge_content = json.load(f)
                        
                        # Check if badge has required fields
                        required_fields = ['schemaVersion', 'label', 'message', 'color']
                        badge_valid = all(field in badge_content for field in required_fields)
                        
                        # Check if coverage percentage is in message
                        if badge_valid and 'message' in badge_content:
                            badge_valid = '%' in badge_content['message']
                        
                    except Exception as e:
                        print(f"    Warning: Could not parse badge JSON: {e}")
                
                status = 'pass' if badge_generated and badge_valid else 'fail'
                message = f'Badge generated: {"✓" if badge_generated else "✗"}, Valid format: {"✓" if badge_valid else "✗"}'
                
                return {
                    'status': status,
                    'message': message,
                    'details': {
                        'script_exists': True,
                        'badge_generated': badge_generated,
                        'badge_valid': badge_valid,
                        'badge_content': badge_content,
                        'stdout': result.stdout[-200:] if result.stdout else ''
                    }
                }
                
            except subprocess.TimeoutExpired:
                return {
                    'status': 'fail',
                    'message': 'Badge generation timed out',
                    'details': {
                        'script_exists': True,
                        'badge_generated': False,
                        'timeout': True
                    }
                }
            except Exception as e:
                return {
                    'status': 'fail',
                    'message': f'Badge generation failed: {e}',
                    'details': {
                        'script_exists': True,
                        'badge_generated': False
                    }
                }
    
    def _determine_overall_status(self) -> None:
        """Determine overall coverage reporting status."""
        checks = [
            self.results['module_coverage'],
            self.results['combined_coverage'],
            self.results['threshold_enforcement'],
            self.results['badge_generation']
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
        """Print formatted coverage validation results."""
        print("\n📊 Coverage Reporting Validation Results")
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
            ('Module Coverage', self.results['module_coverage']),
            ('Combined Coverage', self.results['combined_coverage']),
            ('Threshold Enforcement', self.results['threshold_enforcement']),
            ('Badge Generation', self.results['badge_generation'])
        ]
        
        for check_name, check_result in checks:
            emoji = status_emoji.get(check_result['status'], '❓')
            print(f"  {emoji} {check_name}: {check_result['message']}")
        
        # Print detailed module results if available
        if 'module_results' in self.results['module_coverage'].get('details', {}):
            print(f"\n📦 Module Coverage Details:")
            module_results = self.results['module_coverage']['details']['module_results']
            for module, result in module_results.items():
                if result['status'] != 'skip':
                    emoji = status_emoji.get(result['status'], '❓')
                    print(f"    {emoji} {module}: {result['message']}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Validate coverage reporting')
    parser.add_argument('--output', type=Path,
                       help='Output file for detailed results (JSON)')
    parser.add_argument('--quick', action='store_true',
                       help='Run quick validation (skip time-intensive tests)')
    
    args = parser.parse_args()
    
    # Create validator
    validator = CoverageReportingValidator()
    
    # Run validation
    results = validator.validate_coverage_reporting()
    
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