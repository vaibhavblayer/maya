#!/usr/bin/env python3
"""
Coverage threshold checker for Maya modular architecture.

This script checks that test coverage meets the required thresholds
for each module and overall codebase.
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List
import argparse


class CoverageThresholdChecker:
    """Check coverage thresholds for modular architecture."""
    
    def __init__(self):
        """Initialize with default thresholds."""
        self.module_thresholds = {
            'maya.core.storage': 90,
            'maya.core.content': 85,
            'maya.core.analytics': 80,
            'maya.core.collaboration': 75,
            'maya.core.web': 80,
            'maya.core': 80  # Overall core module threshold
        }
        
        self.overall_threshold = 80
    
    def check_coverage_xml(self, coverage_files: List[Path]) -> Dict[str, Any]:
        """Check coverage from XML files."""
        all_coverage = {}
        
        for coverage_file in coverage_files:
            if not coverage_file.exists():
                print(f"Warning: Coverage file {coverage_file} not found")
                continue
            
            try:
                coverage_data = self._parse_coverage_xml(coverage_file)
                all_coverage.update(coverage_data)
            except Exception as e:
                print(f"Error parsing {coverage_file}: {e}")
        
        return self._check_thresholds(all_coverage)
    
    def _parse_coverage_xml(self, coverage_file: Path) -> Dict[str, float]:
        """Parse coverage XML file and extract coverage percentages."""
        tree = ET.parse(coverage_file)
        root = tree.getroot()
        
        coverage_data = {}
        
        # Parse coverage.py XML format
        for package in root.findall('.//package'):
            package_name = package.get('name', '')
            
            # Calculate package coverage
            line_rate = float(package.get('line-rate', 0)) * 100
            branch_rate = float(package.get('branch-rate', 0)) * 100
            
            # Use line coverage as primary metric
            coverage_data[package_name] = line_rate
            
            # Also store individual class coverage
            for class_elem in package.findall('.//class'):
                class_name = class_elem.get('name', '')
                class_line_rate = float(class_elem.get('line-rate', 0)) * 100
                
                if package_name:
                    full_class_name = f"{package_name}.{class_name}"
                else:
                    full_class_name = class_name
                
                coverage_data[full_class_name] = class_line_rate
        
        # If no packages found, try to get overall coverage
        if not coverage_data:
            line_rate = float(root.get('line-rate', 0)) * 100
            coverage_data['overall'] = line_rate
        
        return coverage_data
    
    def _check_thresholds(self, coverage_data: Dict[str, float]) -> Dict[str, Any]:
        """Check coverage data against thresholds."""
        results = {
            'module_results': [],
            'overall_result': None,
            'summary': {
                'total_modules': 0,
                'passed_modules': 0,
                'failed_modules': 0,
                'overall_passed': False
            }
        }
        
        # Check module-specific thresholds
        for module_name, threshold in self.module_thresholds.items():
            # Find matching coverage data
            module_coverage = self._find_module_coverage(coverage_data, module_name)
            
            if module_coverage is not None:
                passed = module_coverage >= threshold
                status = 'PASS' if passed else 'FAIL'
                
                result = {
                    'module': module_name,
                    'coverage': module_coverage,
                    'threshold': threshold,
                    'status': status,
                    'passed': passed
                }
                
                results['module_results'].append(result)
                results['summary']['total_modules'] += 1
                
                if passed:
                    results['summary']['passed_modules'] += 1
                else:
                    results['summary']['failed_modules'] += 1
            else:
                # Module not found in coverage data
                result = {
                    'module': module_name,
                    'coverage': 0,
                    'threshold': threshold,
                    'status': 'NOT_FOUND',
                    'passed': False
                }
                
                results['module_results'].append(result)
                results['summary']['total_modules'] += 1
                results['summary']['failed_modules'] += 1
        
        # Check overall coverage
        overall_coverage = self._calculate_overall_coverage(coverage_data)
        overall_passed = overall_coverage >= self.overall_threshold
        
        results['overall_result'] = {
            'coverage': overall_coverage,
            'threshold': self.overall_threshold,
            'status': 'PASS' if overall_passed else 'FAIL',
            'passed': overall_passed
        }
        
        results['summary']['overall_passed'] = overall_passed
        
        return results
    
    def _find_module_coverage(self, coverage_data: Dict[str, float], module_name: str) -> float:
        """Find coverage for a specific module."""
        # Direct match
        if module_name in coverage_data:
            return coverage_data[module_name]
        
        # Find by prefix match
        matching_modules = [
            (name, coverage) for name, coverage in coverage_data.items()
            if name.startswith(module_name)
        ]
        
        if not matching_modules:
            return None
        
        # Calculate weighted average if multiple matches
        if len(matching_modules) == 1:
            return matching_modules[0][1]
        
        # For multiple matches, return the average
        total_coverage = sum(coverage for _, coverage in matching_modules)
        return total_coverage / len(matching_modules)
    
    def _calculate_overall_coverage(self, coverage_data: Dict[str, float]) -> float:
        """Calculate overall coverage from all modules."""
        if 'overall' in coverage_data:
            return coverage_data['overall']
        
        # Filter to only core modules
        core_modules = [
            (name, coverage) for name, coverage in coverage_data.items()
            if name.startswith('maya.core')
        ]
        
        if not core_modules:
            # Fallback to all modules
            core_modules = list(coverage_data.items())
        
        if not core_modules:
            return 0.0
        
        # Calculate weighted average
        total_coverage = sum(coverage for _, coverage in core_modules)
        return total_coverage / len(core_modules)
    
    def print_results(self, results: Dict[str, Any]) -> None:
        """Print formatted coverage results."""
        print("\n📊 Coverage Threshold Check Results")
        print("=" * 50)
        
        # Print module results
        print("\n📦 Module Coverage:")
        for result in results['module_results']:
            status_emoji = {
                'PASS': '✅',
                'FAIL': '❌',
                'NOT_FOUND': '❓'
            }
            
            emoji = status_emoji.get(result['status'], '❓')
            module = result['module']
            coverage = result['coverage']
            threshold = result['threshold']
            status = result['status']
            
            print(f"  {emoji} {module}: {coverage:.1f}% (threshold: {threshold}%) - {status}")
        
        # Print overall result
        overall = results['overall_result']
        overall_emoji = '✅' if overall['passed'] else '❌'
        print(f"\n🎯 Overall Coverage:")
        print(f"  {overall_emoji} {overall['coverage']:.1f}% (threshold: {overall['threshold']}%) - {overall['status']}")
        
        # Print summary
        summary = results['summary']
        print(f"\n📋 Summary:")
        print(f"  Total modules: {summary['total_modules']}")
        print(f"  ✅ Passed: {summary['passed_modules']}")
        print(f"  ❌ Failed: {summary['failed_modules']}")
        print(f"  🎯 Overall: {'PASS' if summary['overall_passed'] else 'FAIL'}")
        
        # Print recommendations
        failed_modules = [r for r in results['module_results'] if not r['passed']]
        if failed_modules:
            print(f"\n💡 Recommendations:")
            for result in failed_modules:
                if result['status'] == 'NOT_FOUND':
                    print(f"  • Add tests for {result['module']}")
                else:
                    needed = result['threshold'] - result['coverage']
                    print(f"  • Increase {result['module']} coverage by {needed:.1f}%")
    
    def generate_coverage_badge_data(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate data for coverage badges."""
        overall = results['overall_result']
        coverage_percent = overall['coverage']
        
        # Determine badge color based on coverage
        if coverage_percent >= 90:
            color = 'brightgreen'
        elif coverage_percent >= 80:
            color = 'green'
        elif coverage_percent >= 70:
            color = 'yellow'
        elif coverage_percent >= 60:
            color = 'orange'
        else:
            color = 'red'
        
        return {
            'schemaVersion': 1,
            'label': 'coverage',
            'message': f'{coverage_percent:.1f}%',
            'color': color
        }


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Check coverage thresholds')
    parser.add_argument('--coverage-files', nargs='+', type=Path,
                       help='Coverage XML files to check')
    parser.add_argument('--overall-threshold', type=float, default=80,
                       help='Overall coverage threshold (default: 80)')
    parser.add_argument('--module-threshold', action='append', nargs=2,
                       metavar=('MODULE', 'THRESHOLD'),
                       help='Set threshold for specific module')
    parser.add_argument('--badge-output', type=Path,
                       help='Output file for coverage badge JSON')
    
    args = parser.parse_args()
    
    # Create checker
    checker = CoverageThresholdChecker()
    checker.overall_threshold = args.overall_threshold
    
    # Set custom module thresholds
    if args.module_threshold:
        for module, threshold in args.module_threshold:
            checker.module_thresholds[module] = float(threshold)
    
    # Find coverage files if not specified
    coverage_files = args.coverage_files
    if not coverage_files:
        # Look for common coverage file names
        possible_files = [
            Path('coverage.xml'),
            Path('coverage-storage.xml'),
            Path('coverage-content.xml'),
            Path('coverage-analytics.xml'),
            Path('coverage-collaboration.xml'),
            Path('coverage-web.xml'),
            Path('coverage-integration.xml')
        ]
        
        coverage_files = [f for f in possible_files if f.exists()]
        
        if not coverage_files:
            print("❌ Error: No coverage files found")
            sys.exit(1)
    
    # Check coverage
    results = checker.check_coverage_xml(coverage_files)
    
    # Print results
    checker.print_results(results)
    
    # Generate badge data if requested
    if args.badge_output:
        badge_data = checker.generate_coverage_badge_data(results)
        try:
            import json
            with open(args.badge_output, 'w') as f:
                json.dump(badge_data, f, indent=2)
            print(f"\n📛 Coverage badge data written to {args.badge_output}")
        except Exception as e:
            print(f"❌ Error writing badge data: {e}")
    
    # Exit with appropriate code
    summary = results['summary']
    if not summary['overall_passed'] or summary['failed_modules'] > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()