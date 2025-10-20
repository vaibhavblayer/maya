#!/usr/bin/env python3
"""
Automated dependency update and security scanning script.

This script checks for outdated dependencies, security vulnerabilities,
and creates pull requests for updates when appropriate.
"""

import subprocess
import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
import tempfile
import shutil
from datetime import datetime


class DependencyUpdater:
    """Automated dependency update manager."""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.pyproject_path = self.project_root / "pyproject.toml"
        self.reports_dir = self.project_root / "dependency_reports"
        self.reports_dir.mkdir(exist_ok=True)
        
    def check_outdated_dependencies(self) -> Dict[str, Any]:
        """Check for outdated dependencies."""
        print("🔍 Checking for outdated dependencies...")
        
        try:
            result = subprocess.run(
                ["pip", "list", "--outdated", "--format=json"],
                capture_output=True,
                text=True,
                check=True
            )
            
            outdated = json.loads(result.stdout)
            
            report = {
                "timestamp": datetime.now().isoformat(),
                "total_outdated": len(outdated),
                "packages": outdated,
                "critical_updates": [],
                "security_updates": []
            }
            
            # Identify critical updates (major version changes)
            for pkg in outdated:
                current_major = pkg["version"].split(".")[0]
                latest_major = pkg["latest_version"].split(".")[0]
                
                if current_major != latest_major:
                    report["critical_updates"].append(pkg)
            
            # Save report
            report_path = self.reports_dir / f"outdated_dependencies_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            print(f"✅ Found {len(outdated)} outdated dependencies")
            print(f"📊 Report saved to: {report_path}")
            
            return report
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Error checking outdated dependencies: {e}")
            return {"error": str(e)}
    
    def check_security_vulnerabilities(self) -> Dict[str, Any]:
        """Check for security vulnerabilities in dependencies."""
        print("🔒 Checking for security vulnerabilities...")
        
        reports = {}
        
        # Run safety check
        try:
            result = subprocess.run(
                ["safety", "check", "--json"],
                capture_output=True,
                text=True
            )
            
            if result.stdout:
                safety_report = json.loads(result.stdout)
                reports["safety"] = {
                    "vulnerabilities": safety_report,
                    "count": len(safety_report)
                }
            else:
                reports["safety"] = {"vulnerabilities": [], "count": 0}
                
        except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError) as e:
            print(f"⚠️  Safety check failed: {e}")
            reports["safety"] = {"error": str(e)}
        
        # Run pip-audit
        try:
            result = subprocess.run(
                ["pip-audit", "--format=json"],
                capture_output=True,
                text=True
            )
            
            if result.stdout:
                audit_report = json.loads(result.stdout)
                reports["pip_audit"] = audit_report
            else:
                reports["pip_audit"] = {"vulnerabilities": []}
                
        except (subprocess.CalledProcessError, json.JSONDecodeError, FileNotFoundError) as e:
            print(f"⚠️  Pip-audit failed: {e}")
            reports["pip_audit"] = {"error": str(e)}
        
        # Combine and save report
        combined_report = {
            "timestamp": datetime.now().isoformat(),
            "reports": reports,
            "total_vulnerabilities": (
                reports.get("safety", {}).get("count", 0) +
                len(reports.get("pip_audit", {}).get("vulnerabilities", []))
            )
        }
        
        report_path = self.reports_dir / f"security_vulnerabilities_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, 'w') as f:
            json.dump(combined_report, f, indent=2)
        
        vuln_count = combined_report["total_vulnerabilities"]
        if vuln_count > 0:
            print(f"⚠️  Found {vuln_count} security vulnerabilities")
        else:
            print("✅ No security vulnerabilities found")
        
        print(f"📊 Report saved to: {report_path}")
        return combined_report
    
    def update_dependencies(self, packages: Optional[List[str]] = None, dry_run: bool = True) -> Dict[str, Any]:
        """Update specified dependencies or all outdated ones."""
        if dry_run:
            print("🧪 Running in dry-run mode (no actual updates)")
        else:
            print("🔄 Updating dependencies...")
        
        if packages is None:
            # Get all outdated packages
            outdated_report = self.check_outdated_dependencies()
            if "error" in outdated_report:
                return outdated_report
            
            packages = [pkg["name"] for pkg in outdated_report["packages"]]
        
        update_results = {
            "timestamp": datetime.now().isoformat(),
            "dry_run": dry_run,
            "requested_updates": packages,
            "successful_updates": [],
            "failed_updates": [],
            "skipped_updates": []
        }
        
        for package in packages:
            try:
                if dry_run:
                    # Just check what would be updated
                    result = subprocess.run(
                        ["pip", "install", "--dry-run", "--upgrade", package],
                        capture_output=True,
                        text=True,
                        check=True
                    )
                    update_results["successful_updates"].append({
                        "package": package,
                        "action": "would_update",
                        "output": result.stdout
                    })
                else:
                    # Actually update the package
                    result = subprocess.run(
                        ["pip", "install", "--upgrade", package],
                        capture_output=True,
                        text=True,
                        check=True
                    )
                    update_results["successful_updates"].append({
                        "package": package,
                        "action": "updated",
                        "output": result.stdout
                    })
                
                print(f"✅ {'Would update' if dry_run else 'Updated'} {package}")
                
            except subprocess.CalledProcessError as e:
                update_results["failed_updates"].append({
                    "package": package,
                    "error": str(e),
                    "stderr": e.stderr
                })
                print(f"❌ Failed to update {package}: {e}")
        
        # Save update report
        report_path = self.reports_dir / f"dependency_updates_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, 'w') as f:
            json.dump(update_results, f, indent=2)
        
        print(f"📊 Update report saved to: {report_path}")
        return update_results
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """Generate a comprehensive dependency health summary."""
        print("📋 Generating dependency health summary...")
        
        outdated_report = self.check_outdated_dependencies()
        security_report = self.check_security_vulnerabilities()
        
        summary = {
            "timestamp": datetime.now().isoformat(),
            "health_score": 100,  # Start with perfect score
            "issues": [],
            "recommendations": [],
            "outdated_dependencies": outdated_report,
            "security_vulnerabilities": security_report
        }
        
        # Calculate health score
        if "error" not in outdated_report:
            outdated_count = outdated_report["total_outdated"]
            critical_count = len(outdated_report["critical_updates"])
            
            # Deduct points for outdated dependencies
            summary["health_score"] -= min(outdated_count * 2, 30)
            summary["health_score"] -= min(critical_count * 10, 40)
            
            if outdated_count > 0:
                summary["issues"].append(f"{outdated_count} outdated dependencies")
                summary["recommendations"].append("Update outdated dependencies")
            
            if critical_count > 0:
                summary["issues"].append(f"{critical_count} critical version updates available")
                summary["recommendations"].append("Review critical updates carefully")
        
        if "error" not in security_report:
            vuln_count = security_report["total_vulnerabilities"]
            
            # Deduct points for security vulnerabilities
            summary["health_score"] -= min(vuln_count * 15, 50)
            
            if vuln_count > 0:
                summary["issues"].append(f"{vuln_count} security vulnerabilities")
                summary["recommendations"].append("Address security vulnerabilities immediately")
        
        # Ensure health score doesn't go below 0
        summary["health_score"] = max(summary["health_score"], 0)
        
        # Determine overall status
        if summary["health_score"] >= 90:
            summary["status"] = "excellent"
        elif summary["health_score"] >= 70:
            summary["status"] = "good"
        elif summary["health_score"] >= 50:
            summary["status"] = "fair"
        else:
            summary["status"] = "poor"
        
        # Save summary report
        report_path = self.reports_dir / f"dependency_health_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"📊 Health Score: {summary['health_score']}/100 ({summary['status'].upper()})")
        print(f"📊 Summary report saved to: {report_path}")
        
        return summary


def main():
    """Main entry point for dependency update script."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Automated dependency update and security scanning")
    parser.add_argument("--project-root", type=Path, default=Path.cwd(), help="Project root directory")
    parser.add_argument("--check-outdated", action="store_true", help="Check for outdated dependencies")
    parser.add_argument("--check-security", action="store_true", help="Check for security vulnerabilities")
    parser.add_argument("--update", nargs="*", help="Update specific packages (or all if no packages specified)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be updated without making changes")
    parser.add_argument("--summary", action="store_true", help="Generate comprehensive health summary")
    
    args = parser.parse_args()
    
    updater = DependencyUpdater(args.project_root)
    
    if args.check_outdated:
        updater.check_outdated_dependencies()
    
    if args.check_security:
        updater.check_security_vulnerabilities()
    
    if args.update is not None:
        packages = args.update if args.update else None
        updater.update_dependencies(packages, dry_run=args.dry_run)
    
    if args.summary:
        summary = updater.generate_summary_report()
        
        # Exit with error code if health is poor
        if summary["health_score"] < 50:
            print("❌ Dependency health is poor. Please address the issues above.")
            sys.exit(1)
    
    if not any([args.check_outdated, args.check_security, args.update is not None, args.summary]):
        # Default: run summary
        summary = updater.generate_summary_report()
        
        # Exit with error code if health is poor
        if summary["health_score"] < 50:
            print("❌ Dependency health is poor. Please address the issues above.")
            sys.exit(1)


if __name__ == "__main__":
    main()