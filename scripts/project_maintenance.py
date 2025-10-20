#!/usr/bin/env python3
"""
Comprehensive project maintenance automation script.

This script orchestrates all maintenance tasks including code quality checks,
dependency updates, documentation generation, and test execution.
"""

import subprocess
import sys
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import time


class ProjectMaintenance:
    """Comprehensive project maintenance orchestrator."""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.scripts_dir = self.project_root / "scripts"
        self.reports_dir = self.project_root / "maintenance_reports"
        self.reports_dir.mkdir(exist_ok=True)
        
        self.maintenance_log = []
        self.start_time = datetime.now()
    
    def log_task(self, task: str, status: str, details: Optional[str] = None, duration: Optional[float] = None):
        """Log a maintenance task result."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "task": task,
            "status": status,
            "details": details,
            "duration_seconds": duration
        }
        self.maintenance_log.append(log_entry)
        
        status_emoji = "✅" if status == "success" else "❌" if status == "failed" else "⚠️"
        duration_str = f" ({duration:.1f}s)" if duration else ""
        print(f"{status_emoji} {task}: {status.upper()}{duration_str}")
        if details:
            print(f"   {details}")
    
    def run_command(self, command: List[str], task_name: str, timeout: int = 300) -> Dict[str, Any]:
        """Run a command and log the result."""
        start_time = time.time()
        
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=self.project_root
            )
            
            duration = time.time() - start_time
            
            if result.returncode == 0:
                self.log_task(task_name, "success", duration=duration)
                return {
                    "status": "success",
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "duration": duration
                }
            else:
                self.log_task(task_name, "failed", result.stderr, duration)
                return {
                    "status": "failed",
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "duration": duration,
                    "returncode": result.returncode
                }
                
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            self.log_task(task_name, "failed", f"Command timed out after {timeout}s", duration)
            return {
                "status": "failed",
                "error": "timeout",
                "duration": duration
            }
        except Exception as e:
            duration = time.time() - start_time
            self.log_task(task_name, "failed", str(e), duration)
            return {
                "status": "failed",
                "error": str(e),
                "duration": duration
            }
    
    def run_code_quality_checks(self) -> Dict[str, Any]:
        """Run code quality checks using pre-commit hooks."""
        print("🔍 Running code quality checks...")
        
        # Install pre-commit if not already installed
        install_result = self.run_command(
            ["pre-commit", "install"],
            "Install pre-commit hooks"
        )
        
        # Run all pre-commit hooks
        check_result = self.run_command(
            ["pre-commit", "run", "--all-files"],
            "Code quality checks",
            timeout=600
        )
        
        return {
            "install": install_result,
            "checks": check_result
        }
    
    def run_dependency_maintenance(self) -> Dict[str, Any]:
        """Run dependency checks and updates."""
        print("📦 Running dependency maintenance...")
        
        update_script = self.scripts_dir / "update_dependencies.py"
        
        # Check dependency health
        health_result = self.run_command(
            [sys.executable, str(update_script), "--summary"],
            "Dependency health check"
        )
        
        # Check for security vulnerabilities
        security_result = self.run_command(
            [sys.executable, str(update_script), "--check-security"],
            "Security vulnerability check"
        )
        
        return {
            "health": health_result,
            "security": security_result
        }
    
    def run_test_suite(self) -> Dict[str, Any]:
        """Run the comprehensive test suite."""
        print("🧪 Running test suite...")
        
        test_categories = ["unit", "integration", "system"]
        test_results = {}
        
        for category in test_categories:
            result = self.run_command(
                [sys.executable, "-m", "maya.cli.commands.test", category, "--report-format", "json"],
                f"{category.title()} tests",
                timeout=900  # 15 minutes for tests
            )
            test_results[category] = result
        
        return test_results
    
    def run_documentation_generation(self) -> Dict[str, Any]:
        """Generate and update documentation."""
        print("📚 Generating documentation...")
        
        docs_script = self.scripts_dir / "generate_docs.py"
        
        result = self.run_command(
            [sys.executable, str(docs_script), "--all"],
            "Documentation generation"
        )
        
        return result
    
    def run_performance_checks(self) -> Dict[str, Any]:
        """Run performance regression checks."""
        print("⚡ Running performance checks...")
        
        # Run performance tests
        perf_result = self.run_command(
            [sys.executable, "-m", "maya.cli.commands.test", "performance", "--report-format", "json"],
            "Performance tests",
            timeout=1800  # 30 minutes for performance tests
        )
        
        return perf_result
    
    def run_security_audit(self) -> Dict[str, Any]:
        """Run security audit checks."""
        print("🔒 Running security audit...")
        
        results = {}
        
        # Run bandit security check
        bandit_result = self.run_command(
            ["bandit", "-r", "maya/", "-f", "json", "-o", "bandit-report.json"],
            "Bandit security scan"
        )
        results["bandit"] = bandit_result
        
        # Run safety check for dependencies
        safety_result = self.run_command(
            ["safety", "check", "--json"],
            "Safety dependency check"
        )
        results["safety"] = safety_result
        
        return results
    
    def cleanup_temporary_files(self) -> Dict[str, Any]:
        """Clean up temporary files and caches."""
        print("🧹 Cleaning up temporary files...")
        
        cleanup_patterns = [
            "**/__pycache__",
            "**/*.pyc",
            "**/*.pyo",
            "**/.pytest_cache",
            "**/node_modules",
            "**/.DS_Store",
            "**/Thumbs.db"
        ]
        
        cleaned_files = []
        
        for pattern in cleanup_patterns:
            for path in self.project_root.glob(pattern):
                try:
                    if path.is_file():
                        path.unlink()
                        cleaned_files.append(str(path))
                    elif path.is_dir():
                        import shutil
                        shutil.rmtree(path)
                        cleaned_files.append(str(path))
                except Exception as e:
                    print(f"⚠️  Could not remove {path}: {e}")
        
        self.log_task("Cleanup temporary files", "success", f"Removed {len(cleaned_files)} items")
        
        return {
            "status": "success",
            "cleaned_files": cleaned_files,
            "count": len(cleaned_files)
        }
    
    def generate_maintenance_report(self, results: Dict[str, Any]) -> Path:
        """Generate a comprehensive maintenance report."""
        report = {
            "timestamp": datetime.now().isoformat(),
            "duration_minutes": (datetime.now() - self.start_time).total_seconds() / 60,
            "project_root": str(self.project_root),
            "maintenance_log": self.maintenance_log,
            "results": results,
            "summary": {
                "total_tasks": len(self.maintenance_log),
                "successful_tasks": len([log for log in self.maintenance_log if log["status"] == "success"]),
                "failed_tasks": len([log for log in self.maintenance_log if log["status"] == "failed"]),
                "warning_tasks": len([log for log in self.maintenance_log if log["status"] == "warning"])
            }
        }
        
        # Calculate overall health score
        total_tasks = report["summary"]["total_tasks"]
        successful_tasks = report["summary"]["successful_tasks"]
        
        if total_tasks > 0:
            health_score = (successful_tasks / total_tasks) * 100
            report["summary"]["health_score"] = round(health_score, 1)
            
            if health_score >= 90:
                report["summary"]["status"] = "excellent"
            elif health_score >= 75:
                report["summary"]["status"] = "good"
            elif health_score >= 50:
                report["summary"]["status"] = "fair"
            else:
                report["summary"]["status"] = "poor"
        else:
            report["summary"]["health_score"] = 0
            report["summary"]["status"] = "unknown"
        
        # Save report
        report_filename = f"maintenance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_path = self.reports_dir / report_filename
        
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📊 Maintenance Report Summary:")
        print(f"   Duration: {report['duration_minutes']:.1f} minutes")
        print(f"   Health Score: {report['summary']['health_score']}/100 ({report['summary']['status'].upper()})")
        print(f"   Tasks: {successful_tasks}/{total_tasks} successful")
        print(f"   Report saved to: {report_path}")
        
        return report_path
    
    def run_full_maintenance(self, skip_tasks: Optional[List[str]] = None) -> Dict[str, Any]:
        """Run full maintenance cycle."""
        skip_tasks = skip_tasks or []
        results = {}
        
        print(f"🚀 Starting full project maintenance at {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📁 Project root: {self.project_root}")
        
        # Define maintenance tasks
        tasks = [
            ("cleanup", "Cleanup temporary files", self.cleanup_temporary_files),
            ("code_quality", "Code quality checks", self.run_code_quality_checks),
            ("dependencies", "Dependency maintenance", self.run_dependency_maintenance),
            ("tests", "Test suite", self.run_test_suite),
            ("documentation", "Documentation generation", self.run_documentation_generation),
            ("performance", "Performance checks", self.run_performance_checks),
            ("security", "Security audit", self.run_security_audit),
        ]
        
        # Run tasks
        for task_key, task_name, task_func in tasks:
            if task_key in skip_tasks:
                print(f"⏭️  Skipping {task_name}")
                continue
            
            try:
                print(f"\n{'='*50}")
                print(f"🔄 Running: {task_name}")
                print(f"{'='*50}")
                
                task_start = time.time()
                result = task_func()
                task_duration = time.time() - task_start
                
                results[task_key] = result
                
                print(f"✅ Completed {task_name} in {task_duration:.1f}s")
                
            except Exception as e:
                print(f"❌ Error in {task_name}: {e}")
                results[task_key] = {"status": "failed", "error": str(e)}
                self.log_task(task_name, "failed", str(e))
        
        # Generate final report
        report_path = self.generate_maintenance_report(results)
        results["report_path"] = str(report_path)
        
        return results


def main():
    """Main entry point for project maintenance script."""
    parser = argparse.ArgumentParser(description="Comprehensive project maintenance automation")
    parser.add_argument("--project-root", type=Path, default=Path.cwd(), help="Project root directory")
    parser.add_argument("--skip", nargs="*", choices=["cleanup", "code_quality", "dependencies", "tests", "documentation", "performance", "security"], help="Tasks to skip")
    parser.add_argument("--code-quality-only", action="store_true", help="Run only code quality checks")
    parser.add_argument("--dependencies-only", action="store_true", help="Run only dependency maintenance")
    parser.add_argument("--tests-only", action="store_true", help="Run only test suite")
    parser.add_argument("--docs-only", action="store_true", help="Run only documentation generation")
    
    args = parser.parse_args()
    
    maintenance = ProjectMaintenance(args.project_root)
    
    try:
        if args.code_quality_only:
            result = maintenance.run_code_quality_checks()
            success = result.get("checks", {}).get("status") == "success"
        elif args.dependencies_only:
            result = maintenance.run_dependency_maintenance()
            success = all(r.get("status") == "success" for r in result.values())
        elif args.tests_only:
            result = maintenance.run_test_suite()
            success = all(r.get("status") == "success" for r in result.values())
        elif args.docs_only:
            result = maintenance.run_documentation_generation()
            success = result.get("status") == "success"
        else:
            # Run full maintenance
            results = maintenance.run_full_maintenance(skip_tasks=args.skip)
            
            # Determine overall success
            report_path = Path(results["report_path"])
            with open(report_path) as f:
                report = json.load(f)
            
            success = report["summary"]["health_score"] >= 75
        
        if success:
            print("\n🎉 Project maintenance completed successfully!")
            sys.exit(0)
        else:
            print("\n⚠️  Project maintenance completed with issues. Please review the report.")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⏹️  Maintenance interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n💥 Maintenance failed with error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()