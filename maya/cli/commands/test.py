"""
Centralized testing commands for Maya CLI.

This module provides comprehensive testing infrastructure with support for
unit tests, integration tests, system tests, and performance benchmarks.
Includes test discovery, parallel execution, and detailed reporting.
"""

import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.panel import Panel
from rich.tree import Tree

console = Console()


class TestResult:
    """Represents the result of a test execution."""
    
    def __init__(self, name: str, status: str, duration: float, output: str = "", error: str = ""):
        self.name = name
        self.status = status  # "passed", "failed", "skipped", "error"
        self.duration = duration
        self.output = output
        self.error = error


class TestSuite:
    """Manages test discovery, execution, and reporting."""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.test_categories = {
            'unit': self._discover_unit_tests(),
            'integration': self._discover_integration_tests(),
            'system': self._discover_system_tests(),
            'performance': self._discover_performance_tests()
        }
        
        # Test execution dependencies (run unit tests before integration, etc.)
        self.test_dependencies = {
            'integration': ['unit'],
            'system': ['unit', 'integration'],
            'performance': ['unit']
        }
        
        # Retry configuration for flaky tests
        self.retry_config = {
            'flaky_tests': 3,
            'network_tests': 2,
            'default': 1
        }
    
    def _discover_unit_tests(self) -> List[Path]:
        """Discover unit test files."""
        unit_tests = []
        
        # Module-specific unit tests
        for module_dir in (self.project_root / 'maya').glob('*/tests'):
            if module_dir.is_dir():
                unit_tests.extend(module_dir.glob('test_*.py'))
        
        # Core unit tests in tests/ directory
        tests_dir = self.project_root / 'tests'
        if tests_dir.exists():
            # Include specific unit test patterns
            unit_patterns = [
                'test_*_unit.py',
                'test_schemas.py',
                'test_config.py',
                'test_repository.py'
            ]
            for pattern in unit_patterns:
                unit_tests.extend(tests_dir.glob(pattern))
        
        return sorted(set(unit_tests))
    
    def _discover_integration_tests(self) -> List[Path]:
        """Discover integration test files."""
        integration_tests = []
        tests_dir = self.project_root / 'tests'
        
        if tests_dir.exists():
            integration_patterns = [
                'test_*_integration.py',
                'test_module_integration.py',
                'test_cross_module_integration.py',
                'test_git_*_integration.py',
                'test_web_deployment_integration.py',
                'test_collaboration_integration.py'
            ]
            for pattern in integration_patterns:
                integration_tests.extend(tests_dir.glob(pattern))
        
        return sorted(set(integration_tests))
    
    def _discover_system_tests(self) -> List[Path]:
        """Discover system/end-to-end test files."""
        system_tests = []
        tests_dir = self.project_root / 'tests'
        
        if tests_dir.exists():
            system_patterns = [
                'test_full_system_integration.py',
                'test_*_e2e.py',
                'test_git_workflow_*.py',
                'test_*_cli.py'
            ]
            for pattern in system_patterns:
                system_tests.extend(tests_dir.glob(pattern))
        
        return sorted(set(system_tests))
    
    def _discover_performance_tests(self) -> List[Path]:
        """Discover performance test files."""
        performance_tests = []
        tests_dir = self.project_root / 'tests'
        
        if tests_dir.exists():
            performance_patterns = [
                'test_performance_*.py',
                'test_*_performance.py',
                'test_performance_at_scale.py'
            ]
            for pattern in performance_patterns:
                performance_tests.extend(tests_dir.glob(pattern))
        
        return sorted(set(performance_tests))
    
    def run_tests(self, category: str, pattern: Optional[str] = None, 
                  parallel: bool = True, max_workers: int = 4,
                  tags: Optional[List[str]] = None, modules: Optional[List[str]] = None) -> List[TestResult]:
        """Run tests for a specific category with filtering options."""
        if category not in self.test_categories:
            raise ValueError(f"Unknown test category: {category}")
        
        test_files = self.test_categories[category]
        
        # Apply various filters
        test_files = self._apply_filters(test_files, pattern, tags, modules)
        
        if not test_files:
            console.print(f"[yellow]No {category} tests found matching criteria[/yellow]")
            return []
        
        console.print(f"[blue]Running {len(test_files)} {category} tests[/blue]")
        
        results = []
        
        if parallel and len(test_files) > 1:
            results = self._run_tests_parallel(test_files, max_workers)
        else:
            results = self._run_tests_sequential(test_files)
        
        return results
    
    def _apply_filters(self, test_files: List[Path], pattern: Optional[str] = None,
                      tags: Optional[List[str]] = None, modules: Optional[List[str]] = None) -> List[Path]:
        """Apply various filters to test files."""
        filtered_files = test_files
        
        # Filter by pattern
        if pattern:
            filtered_files = [f for f in filtered_files if pattern in f.name]
        
        # Filter by tags (check file content for pytest markers)
        if tags:
            tag_filtered = []
            for test_file in filtered_files:
                try:
                    content = test_file.read_text()
                    if any(f"@pytest.mark.{tag}" in content or f"pytest.mark.{tag}" in content 
                          for tag in tags):
                        tag_filtered.append(test_file)
                except Exception:
                    # If we can't read the file, include it to be safe
                    tag_filtered.append(test_file)
            filtered_files = tag_filtered
        
        # Filter by modules
        if modules:
            module_filtered = []
            for test_file in filtered_files:
                if any(module in str(test_file) for module in modules):
                    module_filtered.append(test_file)
            filtered_files = module_filtered
        
        return filtered_files
    
    def _resolve_test_dependencies(self, categories: List[str]) -> List[str]:
        """Resolve test dependencies and return ordered list of categories."""
        resolved = []
        remaining = set(categories)
        
        while remaining:
            # Find categories with no unresolved dependencies
            ready = []
            for category in remaining:
                deps = self.test_dependencies.get(category, [])
                if all(dep in resolved for dep in deps):
                    ready.append(category)
            
            if not ready:
                # Circular dependency or missing dependency
                console.print(f"[yellow]Warning: Circular or missing dependencies detected. Running remaining tests: {list(remaining)}[/yellow]")
                resolved.extend(sorted(remaining))
                break
            
            # Add ready categories in original order
            for category in categories:
                if category in ready:
                    resolved.append(category)
                    remaining.remove(category)
        
        return resolved
    
    def _check_dependencies_passed(self, category: str, completed_reports: List[Dict[str, Any]]) -> bool:
        """Check if all dependencies for a category have passed."""
        deps = self.test_dependencies.get(category, [])
        
        for dep in deps:
            # Find the report for this dependency
            dep_report = next((r for r in completed_reports if r['category'] == dep), None)
            if not dep_report:
                return False  # Dependency not run yet
            
            # Check if dependency passed (no failures or errors)
            if dep_report['summary']['failed'] > 0 or dep_report['summary']['errors'] > 0:
                return False
        
        return True
    
    def _run_tests_parallel(self, test_files: List[Path], max_workers: int) -> List[TestResult]:
        """Run tests in parallel."""
        results = []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console
        ) as progress:
            
            task = progress.add_task("Running tests...", total=len(test_files))
            
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                future_to_test = {
                    executor.submit(self._run_single_test, test_file): test_file 
                    for test_file in test_files
                }
                
                for future in as_completed(future_to_test):
                    test_file = future_to_test[future]
                    try:
                        result = future.result()
                        results.append(result)
                        progress.advance(task)
                        
                        # Update progress description with current status
                        status_icon = "✅" if result.status == "passed" else "❌"
                        progress.update(task, description=f"{status_icon} {result.name}")
                        
                    except Exception as e:
                        results.append(TestResult(
                            name=test_file.name,
                            status="error",
                            duration=0.0,
                            error=str(e)
                        ))
                        progress.advance(task)
        
        return results
    
    def _run_tests_sequential(self, test_files: List[Path]) -> List[TestResult]:
        """Run tests sequentially."""
        results = []
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console
        ) as progress:
            
            task = progress.add_task("Running tests...", total=len(test_files))
            
            for test_file in test_files:
                progress.update(task, description=f"Running {test_file.name}")
                result = self._run_single_test(test_file)
                results.append(result)
                
                status_icon = "✅" if result.status == "passed" else "❌"
                progress.update(task, description=f"{status_icon} {result.name}")
                progress.advance(task)
        
        return results
    
    def _run_single_test(self, test_file: Path, retry_count: int = 1) -> TestResult:
        """Run a single test file with retry logic."""
        max_retries = self._get_retry_count(test_file)
        
        for attempt in range(max_retries):
            start_time = time.time()
            
            try:
                # Run pytest on the specific test file
                cmd = [sys.executable, '-m', 'pytest', str(test_file), '-v', '--tb=short']
                
                # Add markers for test categorization
                if 'performance' in test_file.name:
                    cmd.extend(['-m', 'performance'])
                elif 'integration' in test_file.name:
                    cmd.extend(['-m', 'integration'])
                elif 'system' in test_file.name or 'e2e' in test_file.name:
                    cmd.extend(['-m', 'system'])
                else:
                    cmd.extend(['-m', 'unit'])
                
                result = subprocess.run(
                    cmd,
                    cwd=self.project_root,
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minute timeout per test file
                )
                
                duration = time.time() - start_time
                
                if result.returncode == 0:
                    status = "passed"
                elif result.returncode == 5:  # No tests collected
                    status = "skipped"
                else:
                    status = "failed"
                
                # If test passed or this is the last attempt, return result
                if status == "passed" or attempt == max_retries - 1:
                    return TestResult(
                        name=test_file.name,
                        status=status,
                        duration=duration,
                        output=result.stdout,
                        error=result.stderr if result.returncode != 0 else ""
                    )
                
                # If test failed but we have retries left, continue
                if attempt < max_retries - 1:
                    console.print(f"[yellow]Retrying {test_file.name} (attempt {attempt + 2}/{max_retries})[/yellow]")
                    time.sleep(1)  # Brief pause between retries
                
            except subprocess.TimeoutExpired:
                duration = time.time() - start_time
                if attempt == max_retries - 1:
                    return TestResult(
                        name=test_file.name,
                        status="error",
                        duration=duration,
                        error="Test execution timed out (5 minutes)"
                    )
            except Exception as e:
                duration = time.time() - start_time
                if attempt == max_retries - 1:
                    return TestResult(
                        name=test_file.name,
                        status="error",
                        duration=duration,
                        error=str(e)
                    )
        
        # This should never be reached, but just in case
        return TestResult(
            name=test_file.name,
            status="error",
            duration=0.0,
            error="Unexpected error in retry logic"
        )
    
    def _get_retry_count(self, test_file: Path) -> int:
        """Determine retry count for a test file based on its characteristics."""
        filename = test_file.name.lower()
        
        # Check for flaky test indicators
        if any(indicator in filename for indicator in ['flaky', 'unstable', 'timing']):
            return self.retry_config['flaky_tests']
        
        # Check for network-dependent tests
        if any(indicator in filename for indicator in ['web', 'deployment', 'collaboration', 'network']):
            return self.retry_config['network_tests']
        
        return self.retry_config['default']
    
    def generate_report(self, results: List[TestResult], category: str) -> Dict[str, Any]:
        """Generate a comprehensive test report with detailed metrics."""
        total_tests = len(results)
        passed = len([r for r in results if r.status == "passed"])
        failed = len([r for r in results if r.status == "failed"])
        skipped = len([r for r in results if r.status == "skipped"])
        errors = len([r for r in results if r.status == "error"])
        
        durations = [r.duration for r in results if r.duration > 0]
        total_duration = sum(durations)
        
        # Calculate performance metrics
        performance_metrics = {
            'total_duration': total_duration,
            'average_duration': total_duration / total_tests if total_tests > 0 else 0,
            'median_duration': sorted(durations)[len(durations) // 2] if durations else 0,
            'min_duration': min(durations) if durations else 0,
            'max_duration': max(durations) if durations else 0,
            'slow_tests': len([d for d in durations if d > 10.0]),  # Tests taking > 10 seconds
            'fast_tests': len([d for d in durations if d < 1.0]),   # Tests taking < 1 second
        }
        
        # Calculate quality metrics
        quality_metrics = {
            'pass_rate': (passed / total_tests * 100) if total_tests > 0 else 0,
            'failure_rate': (failed / total_tests * 100) if total_tests > 0 else 0,
            'error_rate': (errors / total_tests * 100) if total_tests > 0 else 0,
            'skip_rate': (skipped / total_tests * 100) if total_tests > 0 else 0,
            'reliability_score': (passed / (total_tests - skipped) * 100) if (total_tests - skipped) > 0 else 0
        }
        
        # Identify problematic tests
        problematic_tests = [
            {
                'name': r.name,
                'issue': 'slow' if r.duration > 10.0 else 'failed' if r.status == 'failed' else 'error',
                'duration': r.duration,
                'error': r.error[:200] + "..." if r.error and len(r.error) > 200 else r.error
            }
            for r in results 
            if r.status in ['failed', 'error'] or r.duration > 10.0
        ]
        
        report = {
            'category': category,
            'timestamp': time.time(),
            'summary': {
                'total': total_tests,
                'passed': passed,
                'failed': failed,
                'skipped': skipped,
                'errors': errors,
            },
            'performance': performance_metrics,
            'quality': quality_metrics,
            'problematic_tests': problematic_tests,
            'results': [
                {
                    'name': r.name,
                    'status': r.status,
                    'duration': r.duration,
                    'error': r.error if r.error else None
                }
                for r in results
            ]
        }
        
        return report
    
    def print_report(self, report: Dict[str, Any]) -> None:
        """Print a formatted test report with comprehensive metrics."""
        summary = report['summary']
        performance = report['performance']
        quality = report['quality']
        
        # Create summary panel
        summary_text = f"""
[bold]Test Category:[/bold] {report['category'].title()}
[bold]Total Tests:[/bold] {summary['total']}
[bold]Passed:[/bold] [green]{summary['passed']}[/green]
[bold]Failed:[/bold] [red]{summary['failed']}[/red]
[bold]Skipped:[/bold] [yellow]{summary['skipped']}[/yellow]
[bold]Errors:[/bold] [red]{summary['errors']}[/red]
[bold]Pass Rate:[/bold] {quality['pass_rate']:.1f}%
[bold]Reliability Score:[/bold] {quality['reliability_score']:.1f}%
        """.strip()
        
        console.print(Panel(summary_text, title="Test Summary", border_style="blue"))
        
        # Create performance metrics panel
        perf_text = f"""
[bold]Total Duration:[/bold] {performance['total_duration']:.2f}s
[bold]Average Duration:[/bold] {performance['average_duration']:.2f}s
[bold]Median Duration:[/bold] {performance['median_duration']:.2f}s
[bold]Fastest Test:[/bold] {performance['min_duration']:.2f}s
[bold]Slowest Test:[/bold] {performance['max_duration']:.2f}s
[bold]Fast Tests (< 1s):[/bold] [green]{performance['fast_tests']}[/green]
[bold]Slow Tests (> 10s):[/bold] [red]{performance['slow_tests']}[/red]
        """.strip()
        
        console.print(Panel(perf_text, title="Performance Metrics", border_style="cyan"))
        
        # Show problematic tests if any
        if report['problematic_tests']:
            console.print("\n[bold red]⚠️ Problematic Tests[/bold red]")
            problem_table = Table()
            problem_table.add_column("Test Name", style="cyan")
            problem_table.add_column("Issue", justify="center")
            problem_table.add_column("Duration", justify="right")
            problem_table.add_column("Details", style="red")
            
            for problem in report['problematic_tests']:
                issue_style = {
                    'slow': '[yellow]🐌 SLOW[/yellow]',
                    'failed': '[red]❌ FAILED[/red]',
                    'error': '[red]💥 ERROR[/red]'
                }
                
                problem_table.add_row(
                    problem['name'],
                    issue_style.get(problem['issue'], problem['issue']),
                    f"{problem['duration']:.2f}s",
                    problem['error'] or ""
                )
            
            console.print(problem_table)
        
        # Create detailed results table (only show if not too many tests)
        if report['results'] and len(report['results']) <= 20:
            table = Table(title="Detailed Test Results")
            table.add_column("Test Name", style="cyan")
            table.add_column("Status", justify="center")
            table.add_column("Duration", justify="right")
            table.add_column("Error", style="red")
            
            for result in report['results']:
                status_style = {
                    'passed': '[green]✅ PASSED[/green]',
                    'failed': '[red]❌ FAILED[/red]',
                    'skipped': '[yellow]⏭️ SKIPPED[/yellow]',
                    'error': '[red]💥 ERROR[/red]'
                }
                
                table.add_row(
                    result['name'],
                    status_style.get(result['status'], result['status']),
                    f"{result['duration']:.2f}s",
                    result['error'][:100] + "..." if result['error'] and len(result['error']) > 100 else result['error'] or ""
                )
            
            console.print(table)
        elif len(report['results']) > 20:
            console.print(f"[dim]({len(report['results'])} tests - detailed results omitted for brevity)[/dim]")
    
    def save_report(self, report: Dict[str, Any], format: str, output_path: Optional[Path] = None) -> Path:
        """Save test report in specified format."""
        if not output_path:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            output_path = self.project_root / f"test_report_{report['category']}_{timestamp}.{format}"
        
        if format == 'json':
            output_path.write_text(json.dumps(report, indent=2))
        elif format == 'html':
            html_content = self._generate_html_report(report)
            output_path.write_text(html_content)
        else:
            raise ValueError(f"Unsupported report format: {format}")
        
        return output_path
    
    def _generate_html_report(self, report: Dict[str, Any]) -> str:
        """Generate HTML report from test results."""
        summary = report['summary']
        performance = report['performance']
        quality = report['quality']
        
        # Determine overall status color
        status_color = "green" if summary['failed'] == 0 and summary['errors'] == 0 else "red"
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Maya Test Report - {report['category'].title()}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .metric-card {{ background-color: #f9f9f9; padding: 15px; border-radius: 5px; flex: 1; }}
        .metric-value {{ font-size: 24px; font-weight: bold; color: {status_color}; }}
        .performance-table, .results-table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        .performance-table th, .performance-table td, .results-table th, .results-table td {{ 
            border: 1px solid #ddd; padding: 8px; text-align: left; 
        }}
        .performance-table th, .results-table th {{ background-color: #f2f2f2; }}
        .status-passed {{ color: green; font-weight: bold; }}
        .status-failed {{ color: red; font-weight: bold; }}
        .status-error {{ color: red; font-weight: bold; }}
        .status-skipped {{ color: orange; font-weight: bold; }}
        .problematic {{ background-color: #ffe6e6; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Maya Test Report</h1>
        <h2>{report['category'].title()} Tests</h2>
        <p>Generated on: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(report['timestamp']))}</p>
    </div>
    
    <div class="summary">
        <div class="metric-card">
            <h3>Total Tests</h3>
            <div class="metric-value">{summary['total']}</div>
        </div>
        <div class="metric-card">
            <h3>Passed</h3>
            <div class="metric-value" style="color: green;">{summary['passed']}</div>
        </div>
        <div class="metric-card">
            <h3>Failed</h3>
            <div class="metric-value" style="color: red;">{summary['failed']}</div>
        </div>
        <div class="metric-card">
            <h3>Pass Rate</h3>
            <div class="metric-value">{quality['pass_rate']:.1f}%</div>
        </div>
    </div>
    
    <h3>Performance Metrics</h3>
    <table class="performance-table">
        <tr><th>Metric</th><th>Value</th></tr>
        <tr><td>Total Duration</td><td>{performance['total_duration']:.2f}s</td></tr>
        <tr><td>Average Duration</td><td>{performance['average_duration']:.2f}s</td></tr>
        <tr><td>Median Duration</td><td>{performance['median_duration']:.2f}s</td></tr>
        <tr><td>Fastest Test</td><td>{performance['min_duration']:.2f}s</td></tr>
        <tr><td>Slowest Test</td><td>{performance['max_duration']:.2f}s</td></tr>
        <tr><td>Fast Tests (&lt; 1s)</td><td>{performance['fast_tests']}</td></tr>
        <tr><td>Slow Tests (&gt; 10s)</td><td>{performance['slow_tests']}</td></tr>
    </table>
        """
        
        # Add problematic tests section
        if report['problematic_tests']:
            html += """
    <h3>Problematic Tests</h3>
    <table class="results-table">
        <tr><th>Test Name</th><th>Issue</th><th>Duration</th><th>Details</th></tr>
            """
            for problem in report['problematic_tests']:
                html += f"""
        <tr class="problematic">
            <td>{problem['name']}</td>
            <td>{problem['issue'].upper()}</td>
            <td>{problem['duration']:.2f}s</td>
            <td>{problem['error'] or ''}</td>
        </tr>
                """
            html += "</table>"
        
        # Add detailed results
        html += """
    <h3>Detailed Results</h3>
    <table class="results-table">
        <tr><th>Test Name</th><th>Status</th><th>Duration</th><th>Error</th></tr>
        """
        
        for result in report['results']:
            status_class = f"status-{result['status']}"
            html += f"""
        <tr>
            <td>{result['name']}</td>
            <td class="{status_class}">{result['status'].upper()}</td>
            <td>{result['duration']:.2f}s</td>
            <td>{result['error'] or ''}</td>
        </tr>
            """
        
        html += """
    </table>
</body>
</html>
        """
        
        return html
    
    def save_trend_data(self, report: Dict[str, Any]) -> None:
        """Save test results for trend analysis."""
        trends_dir = self.project_root / '.maya' / 'test_trends'
        trends_dir.mkdir(parents=True, exist_ok=True)
        
        # Create trend data entry
        trend_entry = {
            'timestamp': report['timestamp'],
            'category': report['category'],
            'summary': report['summary'],
            'performance': report['performance'],
            'quality': report['quality']
        }
        
        # Append to trend file
        trend_file = trends_dir / f"{report['category']}_trends.jsonl"
        with trend_file.open('a') as f:
            f.write(json.dumps(trend_entry) + '\n')
    
    def analyze_trends(self, category: str, days: int = 30) -> Dict[str, Any]:
        """Analyze test trends over time."""
        trends_dir = self.project_root / '.maya' / 'test_trends'
        trend_file = trends_dir / f"{category}_trends.jsonl"
        
        if not trend_file.exists():
            return {'error': 'No trend data available'}
        
        # Load trend data
        trends = []
        cutoff_time = time.time() - (days * 24 * 60 * 60)
        
        with trend_file.open('r') as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    if entry['timestamp'] >= cutoff_time:
                        trends.append(entry)
                except json.JSONDecodeError:
                    continue
        
        if not trends:
            return {'error': f'No trend data available for the last {days} days'}
        
        # Calculate trend metrics
        pass_rates = [t['quality']['pass_rate'] for t in trends]
        durations = [t['performance']['total_duration'] for t in trends]
        
        trend_analysis = {
            'period_days': days,
            'total_runs': len(trends),
            'pass_rate': {
                'current': pass_rates[-1] if pass_rates else 0,
                'average': sum(pass_rates) / len(pass_rates) if pass_rates else 0,
                'trend': 'improving' if len(pass_rates) > 1 and pass_rates[-1] > pass_rates[0] else 'declining' if len(pass_rates) > 1 else 'stable'
            },
            'performance': {
                'current_duration': durations[-1] if durations else 0,
                'average_duration': sum(durations) / len(durations) if durations else 0,
                'trend': 'improving' if len(durations) > 1 and durations[-1] < durations[0] else 'declining' if len(durations) > 1 else 'stable'
            },
            'stability': {
                'consistent_passes': len([t for t in trends if t['summary']['failed'] == 0 and t['summary']['errors'] == 0]),
                'stability_rate': len([t for t in trends if t['summary']['failed'] == 0 and t['summary']['errors'] == 0]) / len(trends) * 100 if trends else 0
            }
        }
        
        return trend_analysis


@click.group()
def test():
    """Centralized testing commands for Maya."""
    pass


@test.command()
@click.option('--module', '-m', help='Test specific module (e.g., storage, analytics)')
@click.option('--pattern', '-p', help='Filter tests by pattern')
@click.option('--tags', '-t', multiple=True, help='Filter tests by pytest markers/tags')
@click.option('--parallel/--sequential', default=True, help='Run tests in parallel')
@click.option('--max-workers', default=4, help='Maximum parallel workers')
@click.option('--report-format', type=click.Choice(['console', 'json']), default='console')
def unit(module: Optional[str], pattern: Optional[str], tags: Tuple[str, ...], 
         parallel: bool, max_workers: int, report_format: str):
    """Run unit tests for individual modules."""
    project_root = Path.cwd()
    test_suite = TestSuite(project_root)
    
    console.print("[bold blue]🧪 Running Unit Tests[/bold blue]")
    
    modules = [module] if module else None
    tag_list = list(tags) if tags else None
    
    results = test_suite.run_tests('unit', pattern, parallel, max_workers, tag_list, modules)
    report = test_suite.generate_report(results, 'unit')
    
    # Save trend data
    test_suite.save_trend_data(report)
    
    if report_format == 'console':
        test_suite.print_report(report)
    else:
        console.print(json.dumps(report, indent=2))
    
    # Exit with error code if tests failed
    if report['summary']['failed'] > 0 or report['summary']['errors'] > 0:
        sys.exit(1)


@test.command()
@click.option('--pattern', '-p', help='Filter tests by pattern')
@click.option('--tags', '-t', multiple=True, help='Filter tests by pytest markers/tags')
@click.option('--modules', '-m', multiple=True, help='Filter tests by modules')
@click.option('--parallel/--sequential', default=True, help='Run tests in parallel')
@click.option('--max-workers', default=2, help='Maximum parallel workers')
@click.option('--report-format', type=click.Choice(['console', 'json']), default='console')
def integration(pattern: Optional[str], tags: Tuple[str, ...], modules: Tuple[str, ...],
                parallel: bool, max_workers: int, report_format: str):
    """Run integration tests for cross-module functionality."""
    project_root = Path.cwd()
    test_suite = TestSuite(project_root)
    
    console.print("[bold blue]🔗 Running Integration Tests[/bold blue]")
    
    tag_list = list(tags) if tags else None
    module_list = list(modules) if modules else None
    
    results = test_suite.run_tests('integration', pattern, parallel, max_workers, tag_list, module_list)
    report = test_suite.generate_report(results, 'integration')
    
    # Save trend data
    test_suite.save_trend_data(report)
    
    if report_format == 'console':
        test_suite.print_report(report)
    else:
        console.print(json.dumps(report, indent=2))
    
    if report['summary']['failed'] > 0 or report['summary']['errors'] > 0:
        sys.exit(1)


@test.command()
@click.option('--pattern', '-p', help='Filter tests by pattern')
@click.option('--timeout', default=600, help='Test timeout in seconds')
@click.option('--report-format', type=click.Choice(['console', 'json']), default='console')
def system(pattern: Optional[str], timeout: int, report_format: str):
    """Run system/end-to-end tests."""
    project_root = Path.cwd()
    test_suite = TestSuite(project_root)
    
    console.print("[bold blue]🌐 Running System Tests[/bold blue]")
    
    # System tests run sequentially due to potential resource conflicts
    results = test_suite.run_tests('system', pattern, parallel=False)
    report = test_suite.generate_report(results, 'system')
    
    if report_format == 'console':
        test_suite.print_report(report)
    else:
        console.print(json.dumps(report, indent=2))
    
    if report['summary']['failed'] > 0 or report['summary']['errors'] > 0:
        sys.exit(1)


@test.command()
@click.option('--pattern', '-p', help='Filter tests by pattern')
@click.option('--benchmark/--no-benchmark', default=False, help='Run performance benchmarks')
@click.option('--report-format', type=click.Choice(['console', 'json']), default='console')
def performance(pattern: Optional[str], benchmark: bool, report_format: str):
    """Run performance tests and benchmarks."""
    project_root = Path.cwd()
    test_suite = TestSuite(project_root)
    
    console.print("[bold blue]⚡ Running Performance Tests[/bold blue]")
    
    results = test_suite.run_tests('performance', pattern, parallel=False)
    report = test_suite.generate_report(results, 'performance')
    
    if report_format == 'console':
        test_suite.print_report(report)
    else:
        console.print(json.dumps(report, indent=2))
    
    if report['summary']['failed'] > 0 or report['summary']['errors'] > 0:
        sys.exit(1)


@test.command()
@click.option('--include-slow/--exclude-slow', default=False, help='Include slow tests')
@click.option('--parallel/--sequential', default=True, help='Run tests in parallel')
@click.option('--max-workers', default=4, help='Maximum parallel workers')
@click.option('--report-format', type=click.Choice(['console', 'json']), default='console')
@click.option('--fail-fast/--no-fail-fast', default=True, help='Stop on first failure')
@click.option('--check-dependencies/--skip-dependencies', default=True, help='Check test dependencies')
def all(include_slow: bool, parallel: bool, max_workers: int, report_format: str,
        fail_fast: bool, check_dependencies: bool):
    """Run all tests with dependency management: unit -> integration -> system."""
    project_root = Path.cwd()
    test_suite = TestSuite(project_root)
    
    console.print("[bold blue]🚀 Running All Tests[/bold blue]")
    
    all_reports = []
    categories = ['unit', 'integration']
    
    if include_slow:
        categories.extend(['system', 'performance'])
    
    # Check dependencies if enabled
    if check_dependencies:
        categories = test_suite._resolve_test_dependencies(categories)
    
    for category in categories:
        console.print(f"\n[bold cyan]Running {category.title()} Tests[/bold cyan]")
        
        # Check if dependencies passed (if dependency checking is enabled)
        if check_dependencies and not test_suite._check_dependencies_passed(category, all_reports):
            console.print(f"[yellow]⏭️ Skipping {category} tests due to failed dependencies[/yellow]")
            continue
        
        # Use parallel for unit and integration, sequential for system and performance
        use_parallel = parallel and category in ['unit', 'integration']
        workers = max_workers if use_parallel else 1
        
        results = test_suite.run_tests(category, parallel=use_parallel, max_workers=workers)
        report = test_suite.generate_report(results, category)
        all_reports.append(report)
        
        if report_format == 'console':
            test_suite.print_report(report)
        
        # Stop on first failure if fail_fast is enabled
        if fail_fast and (report['summary']['failed'] > 0 or report['summary']['errors'] > 0):
            console.print(f"[red]❌ {category.title()} tests failed. Stopping execution.[/red]")
            break
    
    # Generate overall summary
    total_tests = sum(r['summary']['total'] for r in all_reports)
    total_passed = sum(r['summary']['passed'] for r in all_reports)
    total_failed = sum(r['summary']['failed'] for r in all_reports)
    total_errors = sum(r['summary']['errors'] for r in all_reports)
    
    overall_summary = f"""
[bold]Overall Test Results[/bold]
Total Tests: {total_tests}
Passed: [green]{total_passed}[/green]
Failed: [red]{total_failed}[/red]
Errors: [red]{total_errors}[/red]
Overall Pass Rate: {(total_passed / total_tests * 100) if total_tests > 0 else 0:.1f}%
    """.strip()
    
    console.print(Panel(overall_summary, title="Final Summary", border_style="green" if total_failed == 0 and total_errors == 0 else "red"))
    
    if report_format == 'json':
        console.print(json.dumps(all_reports, indent=2))
    
    if total_failed > 0 or total_errors > 0:
        sys.exit(1)


@test.command()
@click.option('--threshold', default=80.0, help='Minimum coverage threshold')
@click.option('--report-format', type=click.Choice(['console', 'html', 'xml']), default='console')
def coverage(threshold: float, report_format: str):
    """Run tests with coverage reporting."""
    project_root = Path.cwd()
    
    console.print("[bold blue]📊 Running Coverage Analysis[/bold blue]")
    
    try:
        # Run pytest with coverage
        cmd = [
            sys.executable, '-m', 'pytest',
            '--cov=maya',
            '--cov-report=term-missing',
            f'--cov-fail-under={threshold}'
        ]
        
        if report_format == 'html':
            cmd.append('--cov-report=html')
        elif report_format == 'xml':
            cmd.append('--cov-report=xml')
        
        result = subprocess.run(
            cmd,
            cwd=project_root,
            text=True
        )
        
        if result.returncode == 0:
            console.print("[green]✅ Coverage threshold met![/green]")
        else:
            console.print(f"[red]❌ Coverage below threshold ({threshold}%)[/red]")
            sys.exit(1)
            
    except FileNotFoundError:
        console.print("[red]❌ pytest-cov not installed. Install with: pip install pytest-cov[/red]")
        sys.exit(1)


@test.command()
@click.option('--category', type=click.Choice(['unit', 'integration', 'system', 'performance']), 
              help='Generate report for specific category')
@click.option('--format', 'report_format', type=click.Choice(['html', 'json']), default='html',
              help='Report format')
@click.option('--output', '-o', type=click.Path(), help='Output file path')
def report(category: Optional[str], report_format: str, output: Optional[str]):
    """Generate comprehensive test reports."""
    project_root = Path.cwd()
    test_suite = TestSuite(project_root)
    
    console.print("[bold blue]📊 Generating Test Reports[/bold blue]")
    
    categories_to_run = [category] if category else ['unit', 'integration', 'system', 'performance']
    
    for cat in categories_to_run:
        console.print(f"\n[cyan]Running {cat} tests for report generation...[/cyan]")
        
        # Run tests for this category
        results = test_suite.run_tests(cat, parallel=True, max_workers=4)
        if not results:
            console.print(f"[yellow]No {cat} tests found, skipping report[/yellow]")
            continue
        
        # Generate report
        report_data = test_suite.generate_report(results, cat)
        
        # Save report
        output_path = Path(output) if output else None
        saved_path = test_suite.save_report(report_data, report_format, output_path)
        
        console.print(f"[green]✅ {cat.title()} test report saved to: {saved_path}[/green]")


@test.command()
@click.option('--category', type=click.Choice(['unit', 'integration', 'system', 'performance']), 
              required=True, help='Test category to analyze')
@click.option('--days', default=30, help='Number of days to analyze')
def trends(category: str, days: int):
    """Analyze test trends and performance over time."""
    project_root = Path.cwd()
    test_suite = TestSuite(project_root)
    
    console.print(f"[bold blue]📈 Analyzing {category.title()} Test Trends[/bold blue]")
    
    trend_analysis = test_suite.analyze_trends(category, days)
    
    if 'error' in trend_analysis:
        console.print(f"[red]❌ {trend_analysis['error']}[/red]")
        return
    
    # Display trend analysis
    trend_text = f"""
[bold]Analysis Period:[/bold] {trend_analysis['period_days']} days
[bold]Total Test Runs:[/bold] {trend_analysis['total_runs']}

[bold]Pass Rate Trends:[/bold]
  Current: {trend_analysis['pass_rate']['current']:.1f}%
  Average: {trend_analysis['pass_rate']['average']:.1f}%
  Trend: {trend_analysis['pass_rate']['trend'].title()}

[bold]Performance Trends:[/bold]
  Current Duration: {trend_analysis['performance']['current_duration']:.2f}s
  Average Duration: {trend_analysis['performance']['average_duration']:.2f}s
  Trend: {trend_analysis['performance']['trend'].title()}

[bold]Stability Metrics:[/bold]
  Consistent Passes: {trend_analysis['stability']['consistent_passes']}/{trend_analysis['total_runs']}
  Stability Rate: {trend_analysis['stability']['stability_rate']:.1f}%
    """.strip()
    
    # Determine border color based on trends
    border_color = "green"
    if trend_analysis['pass_rate']['trend'] == 'declining' or trend_analysis['performance']['trend'] == 'declining':
        border_color = "yellow"
    if trend_analysis['stability']['stability_rate'] < 80:
        border_color = "red"
    
    console.print(Panel(trend_text, title="Test Trends Analysis", border_style=border_color))


@test.command()
def discover():
    """Discover and list all available tests."""
    project_root = Path.cwd()
    test_suite = TestSuite(project_root)
    
    console.print("[bold blue]🔍 Test Discovery[/bold blue]")
    
    tree = Tree("📁 Maya Test Suite")
    
    for category, test_files in test_suite.test_categories.items():
        category_node = tree.add(f"📂 {category.title()} Tests ({len(test_files)} files)")
        
        for test_file in test_files:
            relative_path = test_file.relative_to(project_root)
            category_node.add(f"📄 {relative_path}")
    
    console.print(tree)
    
    # Print summary
    total_files = sum(len(files) for files in test_suite.test_categories.values())
    console.print(f"\n[bold]Total test files discovered: {total_files}[/bold]")


if __name__ == '__main__':
    test()