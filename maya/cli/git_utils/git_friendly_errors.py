"""
User-friendly Git error handling and messaging.

This module provides better error messages and recovery suggestions
for common Git operations in Maya.
"""

import re
from typing import Dict, List, Optional, Tuple


class GitErrorTranslator:
    """Translates Git errors into user-friendly messages with actionable suggestions."""
    
    def __init__(self):
        self.error_patterns = {
            # Authentication errors
            r"permission denied.*publickey": {
                "message": "🔐 SSH key authentication failed",
                "suggestions": [
                    "Check your SSH key: ssh -T git@github.com",
                    "Add SSH key to GitHub/GitLab account",
                    "Use HTTPS instead: git remote set-url origin https://..."
                ],
                "docs": "https://docs.github.com/en/authentication/connecting-to-github-with-ssh"
            },
            
            r"authentication failed": {
                "message": "🔐 Git authentication failed",
                "suggestions": [
                    "Check your username and password/token",
                    "Use personal access token instead of password",
                    "Configure Git credentials: git config --global credential.helper store"
                ],
                "docs": "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/creating-a-personal-access-token"
            },
            
            # Network errors
            r"could not resolve host|network is unreachable|connection timed out": {
                "message": "🌐 Network connection failed",
                "suggestions": [
                    "Check your internet connection",
                    "Verify the remote URL: git remote -v",
                    "Try again in a few minutes",
                    "Check if you're behind a firewall/proxy"
                ]
            },
            
            # Repository errors
            r"not a git repository": {
                "message": "📁 Not a Git repository",
                "suggestions": [
                    "Initialize Git repository: maya local init",
                    "Navigate to the correct directory",
                    "Clone the repository: git clone <url>"
                ]
            },
            
            r"remote.*not found|repository.*not found": {
                "message": "🔍 Remote repository not found",
                "suggestions": [
                    "Check the repository URL: git remote -v",
                    "Verify repository exists and you have access",
                    "Update remote URL: git remote set-url origin <correct-url>"
                ]
            },
            
            # Merge conflicts
            r"merge conflict|conflict.*merge": {
                "message": "⚔️ Merge conflicts detected",
                "suggestions": [
                    "Edit conflicted files to resolve conflicts",
                    "Look for conflict markers: <<<<<<< ======= >>>>>>>",
                    "After resolving: git add <file> && maya quick commit",
                    "Use a merge tool: git mergetool"
                ]
            },
            
            # Branch errors
            r"branch.*already exists": {
                "message": "🌿 Branch already exists",
                "suggestions": [
                    "Switch to existing branch: maya local branch <name> --checkout",
                    "Use a different branch name",
                    "Delete existing branch: maya local branch --delete <name>"
                ]
            },
            
            r"cannot delete.*current branch": {
                "message": "🚫 Cannot delete current branch",
                "suggestions": [
                    "Switch to another branch first: maya local branch main --checkout",
                    "Then delete the branch: maya local branch --delete <name>"
                ]
            },
            
            # Commit errors
            r"nothing to commit|working tree clean": {
                "message": "✅ Nothing to commit - working directory is clean",
                "suggestions": [
                    "Make changes to files first",
                    "Check status: maya quick status",
                    "Add new problems: maya quick add-problem"
                ]
            },
            
            r"please tell me who you are": {
                "message": "👤 Git user identity not configured",
                "suggestions": [
                    "Set your name: git config --global user.name 'Your Name'",
                    "Set your email: git config --global user.email 'you@example.com'",
                    "Then try the command again"
                ]
            },
            
            # Push/pull errors
            r"rejected.*non-fast-forward": {
                "message": "🔄 Push rejected - remote has newer commits",
                "suggestions": [
                    "Pull latest changes first: maya quick pull",
                    "Then push: maya quick push",
                    "Or use full sync: maya quick sync"
                ]
            },
            
            r"would be overwritten by merge": {
                "message": "⚠️ Local changes would be overwritten",
                "suggestions": [
                    "Commit your changes first: maya quick commit",
                    "Or stash changes: git stash",
                    "Then pull: maya quick pull"
                ]
            },
            
            # File errors
            r"pathspec.*did not match": {
                "message": "📄 File or path not found",
                "suggestions": [
                    "Check the file path is correct",
                    "Use tab completion for file names",
                    "Check current directory: pwd"
                ]
            },
            
            # Large file errors
            r"file.*too large|exceeds.*size limit": {
                "message": "📦 File too large for Git",
                "suggestions": [
                    "Use Git LFS for large files: git lfs track '*.png'",
                    "Compress images before adding",
                    "Consider using external storage for large assets"
                ]
            }
        }
    
    def translate_error(self, error_message: str) -> Dict[str, any]:
        """
        Translate a Git error message into user-friendly format.
        
        Args:
            error_message: Raw Git error message
            
        Returns:
            Dictionary with friendly message, suggestions, and optional docs link
        """
        error_lower = error_message.lower()
        
        for pattern, translation in self.error_patterns.items():
            if re.search(pattern, error_lower):
                return {
                    "friendly_message": translation["message"],
                    "suggestions": translation["suggestions"],
                    "docs": translation.get("docs"),
                    "original_error": error_message
                }
        
        # Default fallback for unknown errors
        return {
            "friendly_message": "❌ Git operation failed",
            "suggestions": [
                "Check the error message above for details",
                "Try the operation again",
                "Check Git status: git status",
                "Get help: maya quick help"
            ],
            "original_error": error_message
        }
    
    def format_error_output(self, error_message: str) -> str:
        """
        Format error message for CLI output.
        
        Args:
            error_message: Raw Git error message
            
        Returns:
            Formatted error message with suggestions
        """
        translation = self.translate_error(error_message)
        
        output = [translation["friendly_message"]]
        
        if translation["suggestions"]:
            output.append("")
            output.append("🔧 How to fix:")
            for suggestion in translation["suggestions"]:
                output.append(f"   • {suggestion}")
        
        if translation.get("docs"):
            output.append("")
            output.append(f"📚 Documentation: {translation['docs']}")
        
        return "\n".join(output)


class GitWorkflowGuide:
    """Provides contextual guidance for Git workflows in Maya."""
    
    def __init__(self):
        self.workflow_guides = {
            "first_time": {
                "title": "🚀 First Time Setup",
                "steps": [
                    "maya local init                    # Initialize repository",
                    "maya quick add-problem -i          # Create first problem",
                    "maya quick commit                  # Save your work",
                    "git remote add origin <url>        # Add remote (optional)",
                    "maya quick push                    # Share your work"
                ]
            },
            
            "daily_workflow": {
                "title": "📅 Daily Workflow",
                "steps": [
                    "maya quick status                  # Check current state",
                    "maya quick pull                    # Get latest updates",
                    "# ... work on problems ...",
                    "maya quick commit                  # Save your work",
                    "maya quick push                    # Share your work"
                ]
            },
            
            "collaboration": {
                "title": "👥 Collaboration Workflow",
                "steps": [
                    "maya local branch feature/topic    # Create feature branch",
                    "# ... work on problems ...",
                    "maya quick commit                  # Commit your work",
                    "maya quick push                    # Push feature branch",
                    "# ... create pull request ...",
                    "maya local branch main --checkout  # Switch back to main",
                    "maya quick pull                    # Get merged changes"
                ]
            },
            
            "problem_creation": {
                "title": "📝 Problem Creation Workflow",
                "steps": [
                    "maya quick add-problem -i          # Interactive creation",
                    "# OR",
                    "maya local ingest --recursive       # Import existing files",
                    "maya quick derive                  # Create variations",
                    "maya local variant <id> --count 5  # Generate variants",
                    "maya quick commit                  # Save everything"
                ]
            },
            
            "conflict_resolution": {
                "title": "⚔️ Conflict Resolution",
                "steps": [
                    "# When conflicts occur during pull/merge:",
                    "git status                         # See conflicted files",
                    "# Edit files to resolve conflicts",
                    "git add <resolved-files>           # Mark as resolved",
                    "maya quick commit                  # Complete the merge",
                    "maya quick push                    # Share resolution"
                ]
            }
        }
    
    def get_guide(self, workflow_type: str) -> Optional[Dict[str, any]]:
        """Get workflow guide for specific type."""
        return self.workflow_guides.get(workflow_type)
    
    def get_contextual_guide(self, current_state: str) -> Dict[str, any]:
        """Get contextual guide based on current repository state."""
        
        state_to_guide = {
            "empty": "first_time",
            "working": "daily_workflow",
            "conflicts": "conflict_resolution",
            "clean": "problem_creation"
        }
        
        guide_type = state_to_guide.get(current_state, "daily_workflow")
        return self.workflow_guides[guide_type]
    
    def format_guide(self, guide: Dict[str, any]) -> str:
        """Format guide for CLI output."""
        output = [guide["title"]]
        output.append("=" * len(guide["title"]))
        output.append("")
        
        for step in guide["steps"]:
            if step.startswith("#"):
                output.append(step)
            else:
                output.append(f"   {step}")
        
        return "\n".join(output)


# Global instances
error_translator = GitErrorTranslator()
workflow_guide = GitWorkflowGuide()


def friendly_git_error(error_message: str) -> str:
    """Convert Git error to friendly message."""
    return error_translator.format_error_output(error_message)


def get_workflow_guide(workflow_type: str) -> str:
    """Get formatted workflow guide."""
    guide = workflow_guide.get_guide(workflow_type)
    if guide:
        return workflow_guide.format_guide(guide)
    return "Workflow guide not found. Use 'maya quick help' for available commands."


def get_contextual_help(current_state: str) -> str:
    """Get contextual help based on current state."""
    guide = workflow_guide.get_contextual_guide(current_state)
    return workflow_guide.format_guide(guide)