"""
Git workflow helpers to make Maya Git operations more intuitive for developers.

This module provides simplified, developer-friendly interfaces for common
Git operations in Maya, with better error messages and guided workflows.
"""

import click
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

from maya.core.storage.git_integration import GitRepository, GitError, GitStatus
from maya.core.storage.git_problem_repository import GitProblemRepository


class GitWorkflowHelper:
    """Helper class to make Git workflows more intuitive."""
    
    def __init__(self, repo_path: Path):
        self.repo_path = repo_path
        self.git_repo = GitRepository(repo_path)
        self.problem_repo = GitProblemRepository(self.git_repo)
    
    def get_smart_status(self) -> Dict[str, Any]:
        """Get intelligent status with actionable suggestions."""
        try:
            git_status = self.git_repo.get_status()
            
            # Count problems by type
            canonical_count = self._count_problems("canonical")
            derived_count = self._count_problems("derived") 
            variants_count = self._count_problems("variants")
            
            # Analyze what the user should do next
            suggestions = self._get_smart_suggestions(git_status)
            
            return {
                "git_status": git_status,
                "problem_counts": {
                    "canonical": canonical_count,
                    "derived": derived_count,
                    "variants": variants_count,
                    "total": canonical_count + derived_count + variants_count
                },
                "suggestions": suggestions,
                "workflow_state": self._detect_workflow_state(git_status)
            }
            
        except GitError as e:
            return {
                "error": str(e),
                "suggestions": ["Run 'maya local init' to set up Git repository"]
            }
    
    def _count_problems(self, problem_type: str) -> int:
        """Count problems of a specific type."""
        problem_dir = self.repo_path / problem_type
        if not problem_dir.exists():
            return 0
        return len([d for d in problem_dir.iterdir() if d.is_dir()])
    
    def _get_smart_suggestions(self, git_status: GitStatus) -> List[str]:
        """Generate smart suggestions based on current state."""
        suggestions = []
        
        # Check if there are untracked files
        if git_status.untracked:
            maya_files = [f for f in git_status.untracked 
                         if any(str(f).startswith(d) for d in ['canonical/', 'derived/', 'variants/'])]
            if maya_files:
                suggestions.append("💡 You have new problems to commit. Run: maya quick-commit")
        
        # Check if there are modified files
        if git_status.modified:
            suggestions.append("📝 You have modified problems. Run: maya quick-commit")
        
        # Check if we're ahead of remote
        if git_status.ahead > 0:
            suggestions.append(f"📤 Push {git_status.ahead} commits to share your work: maya quick-push")
        
        # Check if we're behind remote
        if git_status.behind > 0:
            suggestions.append(f"📥 Pull {git_status.behind} commits from remote: maya quick-pull")
        
        # Check if repository is clean but empty
        if git_status.is_clean and self._count_problems("canonical") == 0:
            suggestions.append("🚀 Start by adding problems: maya quick-add-problem")
        
        # Check if we have canonical but no derived problems
        canonical_count = self._count_problems("canonical")
        derived_count = self._count_problems("derived")
        if canonical_count > 0 and derived_count == 0:
            suggestions.append("🔄 Create problem variations: maya quick-derive")
        
        return suggestions
    
    def _detect_workflow_state(self, git_status: GitStatus) -> str:
        """Detect what workflow state the user is in."""
        if not git_status.is_clean:
            return "working"
        elif git_status.ahead > 0:
            return "ready_to_push"
        elif git_status.behind > 0:
            return "needs_pull"
        elif self._count_problems("canonical") == 0:
            return "empty"
        else:
            return "clean"
    
    def quick_commit_workflow(self, message: Optional[str] = None) -> Dict[str, Any]:
        """Simplified commit workflow with smart defaults."""
        try:
            status = self.git_repo.get_status()
            
            if status.is_clean:
                return {
                    "success": True,
                    "message": "✅ Nothing to commit - working directory is clean",
                    "action": "none"
                }
            
            # Auto-generate commit message if not provided
            if not message:
                message = self._generate_smart_commit_message(status)
            
            # Add all Maya-related files
            files_to_add = []
            for file_path in status.untracked + status.modified:
                if any(str(file_path).startswith(d) for d in ['canonical/', 'derived/', 'variants/', '.maya/']):
                    files_to_add.append(str(file_path))
            
            if not files_to_add:
                return {
                    "success": False,
                    "message": "❌ No Maya files to commit",
                    "action": "none"
                }
            
            # Perform the commit
            self.git_repo.add_files(files_to_add)
            commit_hash = self.git_repo.commit(message)
            
            return {
                "success": True,
                "message": f"✅ Committed {len(files_to_add)} files",
                "commit_hash": commit_hash[:8],
                "commit_message": message,
                "files_count": len(files_to_add),
                "action": "committed"
            }
            
        except GitError as e:
            return {
                "success": False,
                "message": f"❌ Commit failed: {self._friendly_git_error(e)}",
                "action": "error"
            }
    
    def _generate_smart_commit_message(self, status: GitStatus) -> str:
        """Generate intelligent commit message based on changes."""
        # Analyze what types of files changed
        problem_changes = {"canonical": 0, "derived": 0, "variants": 0}
        
        for file_path in status.untracked + status.modified:
            path_str = str(file_path)
            for problem_type in problem_changes.keys():
                if path_str.startswith(f"{problem_type}/"):
                    problem_changes[problem_type] += 1
        
        # Generate message based on changes
        if problem_changes["canonical"] > 0 and problem_changes["derived"] == 0 and problem_changes["variants"] == 0:
            return f"Add {problem_changes['canonical']} canonical problems"
        elif problem_changes["derived"] > 0 and problem_changes["canonical"] == 0:
            return f"Generate {problem_changes['derived']} derived problems"
        elif problem_changes["variants"] > 0 and problem_changes["canonical"] == 0:
            return f"Create {problem_changes['variants']} problem variants"
        elif sum(problem_changes.values()) > 1:
            return f"Update problems: {problem_changes['canonical']} canonical, {problem_changes['derived']} derived, {problem_changes['variants']} variants"
        else:
            return "Update Maya problems"
    
    def quick_sync_workflow(self, direction: str = "both") -> Dict[str, Any]:
        """Simplified sync workflow with smart conflict resolution."""
        try:
            status = self.git_repo.get_status()
            results = []
            
            # Check if we need to commit first
            if not status.is_clean and direction in ["both", "push"]:
                commit_result = self.quick_commit_workflow()
                if commit_result["success"]:
                    results.append(f"📝 Auto-committed changes: {commit_result['commit_message']}")
                else:
                    return {
                        "success": False,
                        "message": "❌ Cannot sync with uncommitted changes. Commit first.",
                        "action": "commit_required"
                    }
            
            # Pull if needed
            if direction in ["both", "pull"] and status.behind > 0:
                try:
                    self.git_repo.pull()
                    results.append(f"📥 Pulled {status.behind} commits from remote")
                except GitError as e:
                    if "conflict" in str(e).lower():
                        return {
                            "success": False,
                            "message": "⚠️ Merge conflicts detected. Use 'maya collaboration resolve-conflicts' to fix.",
                            "action": "conflicts"
                        }
                    else:
                        raise
            
            # Push if needed
            if direction in ["both", "push"] and status.ahead > 0:
                self.git_repo.push()
                results.append(f"📤 Pushed {status.ahead} commits to remote")
            
            if not results:
                results.append("✅ Already up to date with remote")
            
            return {
                "success": True,
                "message": "\n".join(results),
                "action": "synced"
            }
            
        except GitError as e:
            return {
                "success": False,
                "message": f"❌ Sync failed: {self._friendly_git_error(e)}",
                "action": "error"
            }
    
    def _friendly_git_error(self, error: GitError) -> str:
        """Convert Git errors to friendly messages."""
        error_str = str(error).lower()
        
        if "permission denied" in error_str:
            return "Permission denied. Check your Git credentials and repository access."
        elif "network" in error_str or "connection" in error_str:
            return "Network error. Check your internet connection and remote URL."
        elif "conflict" in error_str:
            return "Merge conflicts detected. Edit conflicted files and commit the resolution."
        elif "not a git repository" in error_str:
            return "Not a Git repository. Run 'maya local init' to set up Git storage."
        elif "remote" in error_str and "not found" in error_str:
            return "Remote repository not found. Check the remote URL in your configuration."
        else:
            return str(error)
    
    def get_workflow_guidance(self) -> Dict[str, Any]:
        """Get contextual workflow guidance for current state."""
        try:
            status = self.git_repo.get_status()
            workflow_state = self._detect_workflow_state(status)
            
            guidance = {
                "empty": {
                    "title": "🚀 Getting Started",
                    "description": "Your repository is ready for problems!",
                    "next_steps": [
                        "maya quick-add-problem  # Add your first problem",
                        "maya local ingest       # Import existing problems", 
                        "maya help               # See all available commands"
                    ]
                },
                "working": {
                    "title": "💻 Working on Problems",
                    "description": "You have uncommitted changes.",
                    "next_steps": [
                        "maya quick-commit       # Save your work",
                        "maya local status       # See what changed",
                        "maya local diff         # Review your changes"
                    ]
                },
                "ready_to_push": {
                    "title": "📤 Ready to Share",
                    "description": f"You have {status.ahead} commits ready to push.",
                    "next_steps": [
                        "maya quick-push         # Share your work",
                        "maya local log          # Review your commits",
                        "maya quick-sync         # Full sync with remote"
                    ]
                },
                "needs_pull": {
                    "title": "📥 Updates Available", 
                    "description": f"There are {status.behind} new commits to pull.",
                    "next_steps": [
                        "maya quick-pull         # Get latest changes",
                        "maya quick-sync         # Full sync with remote",
                        "maya local log --remote # See what's new"
                    ]
                },
                "clean": {
                    "title": "✅ All Up to Date",
                    "description": "Everything is committed and synced!",
                    "next_steps": [
                        "maya quick-derive       # Create problem variations",
                        "maya quick-add-problem  # Add more problems",
                        "maya local branch       # Start a new feature"
                    ]
                }
            }
            
            return guidance.get(workflow_state, guidance["clean"])
            
        except GitError:
            return {
                "title": "❌ Git Setup Needed",
                "description": "Maya Git repository not initialized.",
                "next_steps": [
                    "maya local init         # Set up Git repository",
                    "maya help               # Get help with setup"
                ]
            }


def get_workflow_helper(repo_path: Optional[Path] = None) -> GitWorkflowHelper:
    """Get workflow helper for current or specified repository."""
    if repo_path is None:
        repo_path = Path.cwd()
    return GitWorkflowHelper(repo_path)