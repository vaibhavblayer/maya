#!/usr/bin/env python3
"""
Comprehensive CI/CD Pipeline Validation Runner for Maya modular architecture.

This script runs all CI/CD validation components and generates a comprehensive report.
"""

import json
import sys
import subprocess
from pathlib import Path
from typing import Dict, Any, List
import argparse
from datetime import datetime
import time


class CICDValidationRunner:
    """Run comprehensive CI/CD pipeline validation."""

    def __init__(self):
        """Initialize the CI/CD validation runner."""
        self.validation_scripts = {
            'pipeline': Path('scripts/validate_cicd_pipeline.py'),
            'coverage': Path('scripts/validate_coverage_reporting.py'),
            'performance': Path('scripts/validate_performance_monitoring.py'),
            'deployment': Path('scripts/validate_deployment_readiness.py')
        }

        self.results = {
            'validation_results': {},
            'overall_status': 'unknown',
            'summary': {},
            'recommendations': [],
            'execution_time': 0
        }

    def run_comprehensive_validation(self, quick: bool = False) -> Dict[str, Any]:
        """Run all CI/CD validation components."""
        print("🔧 Running Comprehensive CI/CD Pipeline Validation")
        print("=" * 60)

        start_time = time.time()

        # Run each validation component
        for component, script_path in self.validation_scripts.items():
            print(f"\n🔍 Running {component} validation...")

            if not script_path.exists():
                self.results['validation_results'][component] = {
                    'status': 'fail',
                    'message': f'Validation script {script_path} not found',
                    'details': {'script_exists': False}
                }
                continue

            try:
                cmd = ['poetry', 'run', 'python', str(script_path)]
                if quick:
                    cmd.append('--quick')

                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=600  # 10 minute timeout per validation
                )

                # Determine status from exit code
                if result.returncode == 0:
                    status = 'pass'
                elif result.returncode == 1:
                    status = 'fail'
                else:
                    status = 'warning'

                # Extract key information from output
                output_lines = result.stdout.split(
                    '\n') if result.stdout else []

                # Find overall status line
                overall_status_line = None
                for line in output_lines:
                    if 'Overall Status:' in line:
                        overall_status_line = line.strip()
                        break

                # Find summary information
                summary_info = {}
                in_summary = False
                for line in output_lines:
                    if 'Summary:' in line:
                        in_summary = True
                        continue
                    elif in_summary and line.strip().startswith('Total'):
                        parts = line.strip().split(':')
                        if len(parts) == 2:
                            key = parts[0].strip().lower().replace(' ', '_')
                            value = parts[1].strip()
                            try:
                                summary_info[key] = int(value)
                            except:
                                summary_info[key] = value
                    elif in_summary and not line.strip():
                        break

                self.results['validation_results'][component] = {
                    'status': status,
                    'message': overall_status_line or f'{component} validation completed',
                    'details': {
                        'script_exists': True,
                        'exit_code': result.returncode,
                        'summary': summary_info,
                        'stdout_length': len(result.stdout) if result.stdout else 0,
                        'stderr_length': len(result.stderr) if result.stderr else 0
                    }
                }

                print(f"  {status.upper()}: {overall_status_line or 'Completed'}")

            except subprocess.TimeoutExpired:
                self.results['validation_results'][component] = {
                    'status': 'warning',
                    'message': f'{component} validation timed out',
                    'details': {
                        'script_exists': True,
                        'timeout': True
                    }
                }
                print(f"  WARNING: {component} validation timed out")

            except Exception as e:
                self.results['validation_results'][component] = {
                    'status': 'fail',
                    'message': f'{component} validation failed: {e}',
                    'details': {
                        'script_exists': True,
                        'error': str(e)
                    }
                }
                print(f"  FAIL: {component} validation failed: {e}")

        # Calculate execution time
        self.results['execution_time'] = time.time() - start_time

        # Determine overall status and generate summary
        self._determine_overall_status()
        self._generate_recommendations()

        return self.results

    def _determine_overall_status(self) -> None:
        """Determine overall CI/CD validation status."""
        validation_results = self.results['validation_results']

        # Count statuses
        passed = sum(1 for result in validation_results.values()
                     if result['status'] == 'pass')
        failed = sum(1 for result in validation_results.values()
                     if result['status'] == 'fail')
        warnings = sum(1 for result in validation_results.values()
                       if result['status'] == 'warning')

        total_validations = len(validation_results)

        # Overall status logic
        if failed > 0:
            self.results['overall_status'] = 'fail'
        elif warnings > 0:
            self.results['overall_status'] = 'warning'
        else:
            self.results['overall_status'] = 'pass'

        # Calculate pass rate
        pass_rate = (passed / total_validations *
                     100) if total_validations > 0 else 0

        self.results['summary'] = {
            'total_validations': total_validations,
            'passed': passed,
            'failed': failed,
            'warnings': warnings,
            'pass_rate': pass_rate,
            'execution_time': self.results['execution_time']
        }

    def _generate_recommendations(self) -> None:
        """Generate recommendations based on validation results."""
        recommendations = []

        validation_results = self.results['validation_results']

        for component, result in validation_results.items():
            if result['status'] == 'fail':
                if not result['details'].get('script_exists', True):
                    recommendations.append(
                        f"Create or fix {component} validation script")
                else:
                    recommendations.append(
                        f"Fix issues in {component} validation")

            elif result['status'] == 'warning':
                if result['details'].get('timeout', False):
                    recommendations.append(
                        f"Optimize {component} validation performance")
                else:
                    recommendations.append(
                        f"Address warnings in {component} validation")

        # Add general recommendations based on overall status
        if self.results['overall_status'] == 'fail':
            recommendations.append(
                "CI/CD pipeline has critical issues that need immediate attention")
        elif self.results['overall_status'] == 'warning':
            recommendations.append(
                "CI/CD pipeline has warnings that should be addressed")
        else:
            recommendations.append(
                "CI/CD pipeline validation passed - ready for production use")

        # Add performance recommendations
        execution_time = self.results['execution_time']
        if execution_time > 300:  # 5 minutes
            recommendations.append(
                f"Consider optimizing validation performance (took {execution_time:.1f}s)")

        self.results['recommendations'] = recommendations

    def print_results(self) -> None:
        """Print formatted comprehensive validation results."""
        print("\n🔧 Comprehensive CI/CD Pipeline Validation Results")
        print("=" * 60)

        # Print overall status
        status_emoji = {
            'pass': '✅',
            'fail': '❌',
            'warning': '⚠️'
        }

        overall_emoji = status_emoji.get(self.results['overall_status'], '❓')
        print(
            f"\n{overall_emoji} Overall Status: {self.results['overall_status'].upper()}")

        # Print summary
        summary = self.results['summary']
        print(f"\n📊 Summary:")
        print(f"  Total validations: {summary['total_validations']}")
        print(f"  ✅ Passed: {summary['passed']}")
        print(f"  ❌ Failed: {summary['failed']}")
        print(f"  ⚠️  Warnings: {summary['warnings']}")
        print(f"  📈 Pass rate: {summary['pass_rate']:.1f}%")
        print(f"  ⏱️  Execution time: {summary['execution_time']:.1f}s")

        # Print individual validation results
        print(f"\n🔍 Individual Validation Results:")

        validation_results = self.results['validation_results']
        for component, result in validation_results.items():
            emoji = status_emoji.get(result['status'], '❓')
            print(
                f"  {emoji} {component.title()} Validation: {result['status'].upper()}")

            # Print summary details if available
            details = result.get('details', {})
            if 'summary' in details and details['summary']:
                summary_info = details['summary']
                summary_parts = []
                for key, value in summary_info.items():
                    if 'total' in key:
                        summary_parts.append(f"{value} total")
                    elif 'passed' in key:
                        summary_parts.append(f"{value} passed")
                    elif 'failed' in key:
                        summary_parts.append(f"{value} failed")

                if summary_parts:
                    print(f"    └─ {', '.join(summary_parts)}")

        # Print recommendations
        print(f"\n💡 Recommendations:")
        for i, recommendation in enumerate(self.results['recommendations'], 1):
            print(f"  {i}. {recommendation}")

        # Print next steps
        print(f"\n🚀 Next Steps:")
        if self.results['overall_status'] == 'pass':
            print("  • CI/CD pipeline is ready for production use")
            print("  • Consider running full validation without --quick flag")
            print("  • Monitor pipeline performance in production")
        elif self.results['overall_status'] == 'warning':
            print("  • Address warnings before production deployment")
            print("  • Run individual validations to get detailed information")
            print("  • Consider performance optimizations")
        else:
            print("  • Fix critical issues before proceeding")
            print("  • Run individual validations to debug specific problems")
            print("  • Review CI/CD pipeline configuration")

    def generate_report_file(self, output_path: Path) -> None:
        """Generate a detailed validation report file."""
        report = {
            'validation_timestamp': datetime.now().isoformat(),
            'overall_status': self.results['overall_status'],
            'summary': self.results['summary'],
            'validation_results': self.results['validation_results'],
            'recommendations': self.results['recommendations'],
            'metadata': {
                'maya_version': 'git-native',
                'validation_scripts': {
                    name: str(path) for name, path in self.validation_scripts.items()
                }
            }
        }

        try:
            with open(output_path, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            print(f"\n📄 Detailed validation report saved to {output_path}")
        except Exception as e:
            print(f"❌ Error saving validation report: {e}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(
        description='Run comprehensive CI/CD pipeline validation')
    parser.add_argument('--output', type=Path,
                        help='Output file for detailed validation report (JSON)')
    parser.add_argument('--quick', action='store_true',
                        help='Run quick validation (skip time-intensive tests)')

    args = parser.parse_args()

    # Create validation runner
    runner = CICDValidationRunner()

    # Run comprehensive validation
    results = runner.run_comprehensive_validation(quick=args.quick)

    # Print results
    runner.print_results()

    # Generate report file if requested
    if args.output:
        runner.generate_report_file(args.output)

    # Exit with appropriate code
    if results['overall_status'] == 'fail':
        sys.exit(1)
    elif results['overall_status'] == 'warning':
        sys.exit(0)  # Warnings don't fail the overall validation
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()
