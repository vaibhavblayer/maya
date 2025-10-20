#!/usr/bin/env python3
"""
Test organization script for Maya project.

This script categorizes existing tests and organizes them into appropriate
directories based on their type (unit, integration, system, performance).
"""

import shutil
from pathlib import Path
from typing import Dict, List, Set
import re


class TestOrganizer:
    """Organizes Maya test files into appropriate categories."""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.tests_dir = self.project_root / 'tests'
        
        # Test categorization patterns
        self.test_patterns = {
            'unit': [
                r'test_.*_unit\.py$',
                r'test_schemas\.py$',
                r'test_config\.py$',
                r'test_repository\.py$',
                r'test_.*_core\.py$',
            ],
            'integration': [
                r'test_.*_integration\.py$',
                r'test_module_integration\.py$',
                r'test_cross_module_integration\.py$',
                r'test_collaboration_integration\.py$',
                r'test_web_deployment_integration\.py$',
            ],
            'system': [
                r'test_full_system_integration\.py$',
                r'test_.*_e2e\.py$',
                r'test_git_workflow_.*\.py$',
                r'test_.*_cli\.py$',
                r'test_modular_cli\.py$',
                r'test_multimodal_cli\.py$',
            ],
            'performance': [
                r'test_performance_.*\.py$',
                r'test_.*_performance\.py$',
                r'test_git_performance\.py$',
            ]
        }
        
        # Files to consolidate (merge similar functionality)
        self.consolidation_map = {
            'test_git_integration_consolidated.py': [
                'test_git_integration.py',
                'test_git_basic_functionality.py',
                'test_git_directory_unit.py',
                'test_git_problem_repository_unit.py',
            ],
            'test_enhanced_features_consolidated.py': [
                'test_enhanced_latex_pipeline.py',
                'test_enhanced_schemas.py',
            ],
            'test_agentic_consolidated.py': [
                'test_agentic.py',
                'test_agentic_enhanced.py',
                'test_agentic_workflow.py',
            ]
        }
        
        # Files to remove (redundant or obsolete)
        self.files_to_remove = [
            'test_final_pipeline.py',  # Redundant with other pipeline tests
            'test_complex_formats.py',  # Covered by other tests
            'test_manifest_tools.py',  # Not core functionality
        ]
    
    def categorize_test_file(self, test_file: Path) -> str:
        """Categorize a test file based on its name and content."""
        filename = test_file.name
        
        # Check patterns for each category
        for category, patterns in self.test_patterns.items():
            for pattern in patterns:
                if re.match(pattern, filename):
                    return category
        
        # Default categorization based on content analysis
        try:
            content = test_file.read_text()
            
            # Check for integration test indicators
            if any(indicator in content.lower() for indicator in [
                'integration test', 'cross-module', 'end-to-end', 'workflow'
            ]):
                return 'integration'
            
            # Check for system test indicators
            if any(indicator in content.lower() for indicator in [
                'system test', 'cli test', 'full system', 'e2e'
            ]):
                return 'system'
            
            # Check for performance test indicators
            if any(indicator in content.lower() for indicator in [
                'performance test', 'benchmark', 'timing', 'memory usage'
            ]):
                return 'performance'
            
            # Default to unit test
            return 'unit'
            
        except Exception:
            # If we can't read the file, default to unit
            return 'unit'
    
    def find_module_for_test(self, test_file: Path) -> str:
        """Determine which module a test belongs to."""
        filename = test_file.name
        content = test_file.read_text() if test_file.exists() else ""
        
        # Module mapping based on imports and content
        module_indicators = {
            'storage': ['git_repository', 'git_integration', 'repository_interface', 'storage'],
            'analytics': ['analytics', 'metrics', 'git_analytics', 'performance_monitor'],
            'collaboration': ['collaboration', 'conflict_resolution', 'team_workflows'],
            'content': ['latex', 'template', 'content', 'problem_validator'],
            'web': ['web_deployment', 'api_server', 'static_generator'],
            'cli': ['cli', 'command', 'click'],
            'agentic': ['agentic', 'agent', 'workflow'],
        }
        
        for module, indicators in module_indicators.items():
            if any(indicator in filename.lower() or indicator in content.lower() 
                   for indicator in indicators):
                return module
        
        return 'core'  # Default module
    
    def organize_tests(self, dry_run: bool = True) -> Dict[str, List[str]]:
        """Organize all test files into appropriate categories."""
        if not self.tests_dir.exists():
            print(f"Tests directory not found: {self.tests_dir}")
            return {}
        
        organization_plan = {
            'unit': [],
            'integration': [],
            'system': [],
            'performance': [],
            'consolidated': [],
            'removed': []
        }
        
        # Find all test files
        test_files = list(self.tests_dir.glob('test_*.py'))
        
        print(f"Found {len(test_files)} test files to organize")
        
        # Process each test file
        for test_file in test_files:
            filename = test_file.name
            
            # Skip conftest.py and __init__.py
            if filename in ['conftest.py', '__init__.py']:
                continue
            
            # Check if file should be removed
            if filename in self.files_to_remove:
                organization_plan['removed'].append(filename)
                if not dry_run:
                    print(f"Removing redundant test file: {filename}")
                    test_file.unlink()
                continue
            
            # Check if file should be consolidated
            consolidated = False
            for target_file, source_files in self.consolidation_map.items():
                if filename in source_files:
                    organization_plan['consolidated'].append(f"{filename} -> {target_file}")
                    consolidated = True
                    break
            
            if consolidated:
                continue
            
            # Categorize the test file
            category = self.categorize_test_file(test_file)
            organization_plan[category].append(filename)
            
            if not dry_run:
                # Move to appropriate category (for now, just track)
                print(f"Categorized {filename} as {category}")
        
        return organization_plan
    
    def consolidate_similar_tests(self, dry_run: bool = True) -> None:
        """Consolidate similar test files to reduce redundancy."""
        for target_file, source_files in self.consolidation_map.items():
            target_path = self.tests_dir / target_file
            
            if target_path.exists() and not dry_run:
                print(f"Target file {target_file} already exists, skipping consolidation")
                continue
            
            print(f"\nConsolidating tests into {target_file}:")
            
            consolidated_content = []
            consolidated_content.append(f'"""')
            consolidated_content.append(f'Consolidated test file: {target_file}')
            consolidated_content.append(f'')
            consolidated_content.append(f'This file consolidates the following test files:')
            for source in source_files:
                consolidated_content.append(f'- {source}')
            consolidated_content.append(f'"""')
            consolidated_content.append('')
            consolidated_content.append('from __future__ import annotations')
            consolidated_content.append('')
            
            # Collect imports and test classes from source files
            all_imports = set()
            all_content = []
            
            for source_file in source_files:
                source_path = self.tests_dir / source_file
                if not source_path.exists():
                    print(f"  Warning: Source file {source_file} not found")
                    continue
                
                print(f"  - Including {source_file}")
                
                try:
                    content = source_path.read_text()
                    lines = content.split('\n')
                    
                    # Extract imports
                    in_imports = True
                    content_lines = []
                    
                    for line in lines:
                        if line.startswith('import ') or line.startswith('from '):
                            if in_imports:
                                all_imports.add(line)
                        elif line.startswith('"""') or line.startswith("'''"):
                            in_imports = False
                        elif not in_imports and line.strip():
                            content_lines.append(line)
                    
                    if content_lines:
                        all_content.append(f"# === Content from {source_file} ===")
                        all_content.extend(content_lines)
                        all_content.append("")
                
                except Exception as e:
                    print(f"  Error reading {source_file}: {e}")
            
            # Build final consolidated content
            consolidated_content.extend(sorted(all_imports))
            consolidated_content.append('')
            consolidated_content.extend(all_content)
            
            if not dry_run:
                target_path.write_text('\n'.join(consolidated_content))
                print(f"  Created consolidated file: {target_file}")
                
                # Remove source files
                for source_file in source_files:
                    source_path = self.tests_dir / source_file
                    if source_path.exists():
                        source_path.unlink()
                        print(f"  Removed source file: {source_file}")
    
    def create_category_directories(self, dry_run: bool = True) -> None:
        """Create category-based test directories."""
        categories = ['unit', 'integration', 'system', 'performance']
        
        for category in categories:
            category_dir = self.tests_dir / category
            if not category_dir.exists() and not dry_run:
                category_dir.mkdir()
                (category_dir / '__init__.py').write_text(f'"""Tests for {category} category."""')
                print(f"Created category directory: {category}")
    
    def generate_report(self, organization_plan: Dict[str, List[str]]) -> None:
        """Generate a report of the test organization."""
        print("\n" + "="*60)
        print("TEST ORGANIZATION REPORT")
        print("="*60)
        
        total_files = sum(len(files) for files in organization_plan.values())
        print(f"Total test files processed: {total_files}")
        
        for category, files in organization_plan.items():
            if files:
                print(f"\n{category.upper()} ({len(files)} files):")
                for file in sorted(files):
                    print(f"  - {file}")
        
        print("\n" + "="*60)
        print("RECOMMENDATIONS:")
        print("- Review consolidated files for duplicate functionality")
        print("- Update CI/CD pipeline to run tests by category")
        print("- Consider moving module-specific tests to module directories")
        print("- Add performance benchmarks for critical operations")
        print("="*60)


def main():
    """Main function to organize tests."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Organize Maya test files")
    parser.add_argument('--dry-run', action='store_true', 
                       help='Show what would be done without making changes')
    parser.add_argument('--consolidate', action='store_true',
                       help='Consolidate similar test files')
    parser.add_argument('--project-root', type=Path, default=Path.cwd(),
                       help='Project root directory')
    
    args = parser.parse_args()
    
    organizer = TestOrganizer(args.project_root)
    
    print("Maya Test Organization Tool")
    print("="*40)
    
    if args.dry_run:
        print("DRY RUN MODE - No files will be modified")
    
    # Organize tests
    organization_plan = organizer.organize_tests(dry_run=args.dry_run)
    
    # Consolidate similar tests if requested
    if args.consolidate:
        organizer.consolidate_similar_tests(dry_run=args.dry_run)
    
    # Create category directories
    organizer.create_category_directories(dry_run=args.dry_run)
    
    # Generate report
    organizer.generate_report(organization_plan)


if __name__ == '__main__':
    main()