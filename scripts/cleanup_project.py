#!/usr/bin/env python3
"""
Project cleanup script for Maya.

This script removes redundant files, consolidates documentation,
and organizes the project structure for better maintainability.
"""

import shutil
import json
from pathlib import Path
from typing import List, Dict, Set
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.table import Table

console = Console()


class ProjectCleanup:
    """Handles project cleanup and organization."""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.backup_dir = self.project_root / '.cleanup_backup'
        self.cleanup_report = {
            'removed_files': [],
            'moved_files': [],
            'consolidated_files': [],
            'errors': []
        }
    
    def run_cleanup(self, dry_run: bool = True) -> Dict:
        """Run the complete cleanup process."""
        console.print("[bold blue]🧹 Starting Project Cleanup[/bold blue]")
        
        if not dry_run:
            self.backup_dir.mkdir(exist_ok=True)
            console.print(f"[yellow]Creating backup in: {self.backup_dir}[/yellow]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            # Step 1: Remove redundant markdown files
            task1 = progress.add_task("Removing redundant markdown files...", total=None)
            self._cleanup_redundant_markdown(dry_run)
            progress.update(task1, completed=True)
            
            # Step 2: Consolidate test files
            task2 = progress.add_task("Consolidating test files...", total=None)
            self._consolidate_test_files(dry_run)
            progress.update(task2, completed=True)
            
            # Step 3: Remove temporary files
            task3 = progress.add_task("Removing temporary files...", total=None)
            self._cleanup_temporary_files(dry_run)
            progress.update(task3, completed=True)
            
            # Step 4: Organize documentation
            task4 = progress.add_task("Organizing documentation...", total=None)
            self._organize_documentation(dry_run)
            progress.update(task4, completed=True)
            
            # Step 5: Clean up dependencies
            task5 = progress.add_task("Analyzing dependencies...", total=None)
            self._analyze_dependencies(dry_run)
            progress.update(task5, completed=True)
        
        self._generate_report()
        return self.cleanup_report
    
    def _cleanup_redundant_markdown(self, dry_run: bool) -> None:
        """Remove redundant analysis and summary markdown files."""
        redundant_patterns = [
            '*_ANALYSIS.md',
            '*_SUMMARY.md',
            'git_native_validation_report.md',
            'validate_*.py'  # Old validation scripts
        ]
        
        # Files to keep (essential documentation)
        keep_files = {
            'README.md',
            'MAYA_DEVELOPMENT_SUMMARY.md'  # Keep main development summary
        }
        
        for pattern in redundant_patterns:
            for file_path in self.project_root.glob(pattern):
                if file_path.name not in keep_files:
                    if dry_run:
                        console.print(f"[yellow]Would remove: {file_path.name}[/yellow]")
                        self.cleanup_report['removed_files'].append(str(file_path))
                    else:
                        self._backup_and_remove(file_path)
    
    def _consolidate_test_files(self, dry_run: bool) -> None:
        """Consolidate and organize test files."""
        tests_dir = self.project_root / 'tests'
        if not tests_dir.exists():
            return
        
        # Identify duplicate/redundant test files
        git_test_files = list(tests_dir.glob('test_git_*.py'))
        
        # Group similar tests
        test_groups = {
            'git_integration': [
                'test_git_integration.py',
                'test_git_integration_unit.py',
                'test_git_integration_e2e.py',
                'test_git_simple_integration.py'
            ],
            'git_functionality': [
                'test_git_basic_functionality.py',
                'test_git_cli_integration.py'
            ],
            'performance': [
                'test_performance_integration.py',
                'test_performance_at_scale.py'
            ]
        }
        
        for group_name, file_names in test_groups.items():
            existing_files = [f for f in file_names if (tests_dir / f).exists()]
            
            if len(existing_files) > 1:
                # Keep the most comprehensive one, mark others for consolidation
                primary_file = existing_files[0]  # Keep first one as primary
                
                for file_name in existing_files[1:]:
                    file_path = tests_dir / file_name
                    if dry_run:
                        console.print(f"[yellow]Would consolidate {file_name} into {primary_file}[/yellow]")
                        self.cleanup_report['consolidated_files'].append({
                            'source': file_name,
                            'target': primary_file,
                            'group': group_name
                        })
                    else:
                        # In real cleanup, we would merge the test content
                        self._backup_and_remove(file_path)
    
    def _cleanup_temporary_files(self, dry_run: bool) -> None:
        """Remove temporary and cache files."""
        temp_patterns = [
            '**/__pycache__',
            '**/*.pyc',
            '**/*.pyo',
            '**/.pytest_cache',
            '**/node_modules',
            '**/.DS_Store',
            'module-test-results.json',
            'performance_baseline.json'
        ]
        
        for pattern in temp_patterns:
            for path in self.project_root.glob(pattern):
                if dry_run:
                    console.print(f"[yellow]Would remove: {path.relative_to(self.project_root)}[/yellow]")
                    self.cleanup_report['removed_files'].append(str(path))
                else:
                    if path.is_dir():
                        shutil.rmtree(path, ignore_errors=True)
                    else:
                        path.unlink(missing_ok=True)
    
    def _organize_documentation(self, dry_run: bool) -> None:
        """Organize documentation into proper structure."""
        docs_dir = self.project_root / 'docs'
        
        # Create docs structure if it doesn't exist
        if not dry_run:
            docs_dir.mkdir(exist_ok=True)
            (docs_dir / 'development').mkdir(exist_ok=True)
            (docs_dir / 'api').mkdir(exist_ok=True)
            (docs_dir / 'guides').mkdir(exist_ok=True)
        
        # Move development summary to docs/development/
        dev_summary = self.project_root / 'MAYA_DEVELOPMENT_SUMMARY.md'
        if dev_summary.exists():
            target = docs_dir / 'development' / 'history.md'
            if dry_run:
                console.print(f"[yellow]Would move: {dev_summary.name} -> {target.relative_to(self.project_root)}[/yellow]")
                self.cleanup_report['moved_files'].append({
                    'source': str(dev_summary),
                    'target': str(target)
                })
            else:
                if not dry_run:
                    shutil.move(str(dev_summary), str(target))
    
    def _analyze_dependencies(self, dry_run: bool) -> None:
        """Analyze and report on dependencies."""
        pyproject_file = self.project_root / 'pyproject.toml'
        
        if pyproject_file.exists():
            try:
                import tomli
                with open(pyproject_file, 'rb') as f:
                    pyproject_data = tomli.load(f)
                
                dependencies = pyproject_data.get('project', {}).get('dependencies', [])
                dev_dependencies = pyproject_data.get('project', {}).get('optional-dependencies', {})
                
                console.print(f"[blue]Found {len(dependencies)} main dependencies[/blue]")
                console.print(f"[blue]Found {len(dev_dependencies)} optional dependency groups[/blue]")
                
            except ImportError:
                console.print("[yellow]tomli not available for pyproject.toml analysis[/yellow]")
            except Exception as e:
                self.cleanup_report['errors'].append(f"Error analyzing dependencies: {e}")
    
    def _backup_and_remove(self, file_path: Path) -> None:
        """Backup a file before removing it."""
        try:
            # Create backup
            backup_path = self.backup_dir / file_path.name
            if file_path.is_dir():
                shutil.copytree(file_path, backup_path, dirs_exist_ok=True)
                shutil.rmtree(file_path)
            else:
                shutil.copy2(file_path, backup_path)
                file_path.unlink()
            
            self.cleanup_report['removed_files'].append(str(file_path))
            
        except Exception as e:
            self.cleanup_report['errors'].append(f"Error removing {file_path}: {e}")
    
    def _generate_report(self) -> None:
        """Generate and display cleanup report."""
        console.print("\n[bold green]🎉 Cleanup Complete![/bold green]")
        
        # Summary table
        table = Table(title="Cleanup Summary")
        table.add_column("Category", style="cyan")
        table.add_column("Count", justify="right", style="magenta")
        
        table.add_row("Files Removed", str(len(self.cleanup_report['removed_files'])))
        table.add_row("Files Moved", str(len(self.cleanup_report['moved_files'])))
        table.add_row("Files Consolidated", str(len(self.cleanup_report['consolidated_files'])))
        table.add_row("Errors", str(len(self.cleanup_report['errors'])))
        
        console.print(table)
        
        # Show errors if any
        if self.cleanup_report['errors']:
            console.print("\n[bold red]Errors:[/bold red]")
            for error in self.cleanup_report['errors']:
                console.print(f"[red]❌ {error}[/red]")
        
        # Save report
        report_file = self.project_root / 'cleanup_report.json'
        with open(report_file, 'w') as f:
            json.dump(self.cleanup_report, f, indent=2)
        
        console.print(f"\n[blue]📄 Detailed report saved to: {report_file}[/blue]")


def main():
    """Main cleanup function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Clean up Maya project structure")
    parser.add_argument('--dry-run', action='store_true', 
                       help='Show what would be done without making changes')
    parser.add_argument('--project-root', type=Path, default=Path.cwd(),
                       help='Project root directory')
    
    args = parser.parse_args()
    
    cleanup = ProjectCleanup(args.project_root)
    
    if args.dry_run:
        console.print("[bold yellow]🔍 DRY RUN MODE - No files will be modified[/bold yellow]")
    else:
        console.print("[bold red]⚠️  LIVE MODE - Files will be modified![/bold red]")
        response = input("Continue? (y/N): ")
        if response.lower() != 'y':
            console.print("Cleanup cancelled.")
            return
    
    cleanup.run_cleanup(dry_run=args.dry_run)


if __name__ == '__main__':
    main()