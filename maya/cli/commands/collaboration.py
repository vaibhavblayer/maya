"""
Collaboration commands for Maya Git-based workflows.

This module provides CLI commands for team collaboration features including
conflict resolution, team workflow management, and pull request templates.
"""

import click
from pathlib import Path
from typing import List, Optional
import logging

from maya.core.storage.git_integration import GitRepository, GitError, GitConflictError
from maya.core.collaboration.conflict_resolution import ConflictResolutionManager
from maya.core.collaboration.team_workflows import TeamWorkflowManager
from maya.core.collaboration.pr_templates import PRTemplateManager
from maya.core.collaboration.git_hooks import GitHookManager

logger = logging.getLogger(__name__)


@click.group()
def collaboration():
    """Team collaboration commands for Maya Git workflows."""
    pass


@collaboration.command("resolve-conflicts")
@click.option("--auto", is_flag=True, help="Automatically resolve high-confidence conflicts")
@click.option("--file", "-f", multiple=True, help="Resolve conflicts in specific files only")
@click.option("--report", is_flag=True, help="Generate conflict resolution report")
def resolve_conflicts(auto: bool, file: List[str], report: bool):
    """
    Resolve Git merge conflicts in Maya problem files.
    
    This command provides intelligent conflict resolution for LaTeX files,
    metadata, and Maya problem structures.
    """
    try:
        repo_path = Path.cwd()
        
        # Check if we're in a Git repository
        if not (repo_path / ".git").exists():
            click.echo("❌ Not a Git repository. Run 'maya local init' first.")
            return
        
        # Initialize conflict resolution manager
        manager = ConflictResolutionManager(repo_path)
        
        # Find conflicted files
        conflicted_files = manager.find_conflicted_files()
        
        if not conflicted_files:
            click.echo("✅ No merge conflicts found.")
            return
        
        click.echo(f"🔍 Found {len(conflicted_files)} conflicted files:")
        for file_path in conflicted_files:
            click.echo(f"   📄 {file_path.relative_to(repo_path)}")
        click.echo()
        
        # Filter files if specific files requested
        if file:
            file_paths = [Path(f) for f in file]
            conflicted_files = [f for f in conflicted_files if any(str(f).endswith(str(fp)) for fp in file_paths)]
            
            if not conflicted_files:
                click.echo("❌ No conflicts found in specified files.")
                return
        
        # Resolve conflicts
        click.echo("🔧 Resolving conflicts...")
        all_resolutions = manager.resolve_all_conflicts(auto_resolve=auto)
        
        if not all_resolutions:
            click.echo("❌ No resolutions generated.")
            return
        
        # Generate and display report
        if report or not auto:
            report_content = manager.generate_conflict_report(all_resolutions)
            click.echo("\n" + "="*60)
            click.echo(report_content)
            click.echo("="*60)
        
        # Count resolution types
        total_conflicts = sum(len(res_list) for res_list in all_resolutions.values())
        auto_resolved = sum(1 for res_list in all_resolutions.values() 
                          for res in res_list 
                          if res.confidence >= 0.8 and not res.manual_review_needed)
        manual_needed = total_conflicts - auto_resolved
        
        click.echo(f"\n📊 Resolution Summary:")
        click.echo(f"   Total conflicts: {total_conflicts}")
        click.echo(f"   Auto-resolved: {auto_resolved}")
        click.echo(f"   Manual review needed: {manual_needed}")
        
        if manual_needed > 0:
            click.echo(f"\n⚠️  {manual_needed} conflicts require manual review.")
            click.echo("   Edit the conflicted files and run 'git add <file>' when resolved.")
        
        if auto_resolved > 0:
            click.echo(f"\n✅ {auto_resolved} conflicts resolved automatically.")
            click.echo("   Run 'git add .' to stage resolved files.")
            click.echo("   Then run 'maya local commit' to complete the merge.")
        
    except Exception as e:
        click.echo(f"❌ Error resolving conflicts: {e}")
        logger.error(f"Conflict resolution error: {e}", exc_info=True)


@collaboration.command("setup-team")
@click.option("--github", is_flag=True, help="Create GitHub collaboration templates")
@click.option("--gitlab", is_flag=True, help="Create GitLab collaboration templates")
@click.option("--hooks", is_flag=True, help="Install Git hooks for validation")
@click.option("--docs", is_flag=True, help="Generate team workflow documentation")
def setup_team(github: bool, gitlab: bool, hooks: bool, docs: bool):
    """
    Set up team collaboration features for Maya repository.
    
    This command configures pull request templates, Git hooks,
    and team workflow documentation.
    """
    try:
        repo_path = Path.cwd()
        
        # Check if we're in a Git repository
        if not (repo_path / ".git").exists():
            click.echo("❌ Not a Git repository. Run 'maya local init' first.")
            return
        
        click.echo("🚀 Setting up team collaboration features...")
        
        # Set up PR/MR templates
        if github or gitlab or (not github and not gitlab and not hooks and not docs):
            pr_manager = PRTemplateManager(repo_path)
            
            if github or (not gitlab):
                click.echo("📝 Creating GitHub PR templates...")
                pr_manager.create_github_templates()
                click.echo("   ✅ GitHub templates created in .github/pull_request_template/")
            
            if gitlab:
                click.echo("📝 Creating GitLab MR templates...")
                pr_manager.create_gitlab_templates()
                click.echo("   ✅ GitLab templates created in .gitlab/merge_request_templates/")
        
        # Install Git hooks
        if hooks or (not github and not gitlab and not docs):
            click.echo("🔗 Installing Git hooks...")
            hook_manager = GitHookManager(repo_path)
            hook_manager.install_hooks()
            click.echo("   ✅ Git hooks installed for problem validation")
        
        # Generate team documentation
        if docs or (not github and not gitlab and not hooks):
            click.echo("📚 Generating team workflow documentation...")
            workflow_manager = TeamWorkflowManager(repo_path)
            workflow_manager.create_all_documentation()
            click.echo("   ✅ Team documentation created in docs/workflows/")
            click.echo("   ✅ Workflow examples created in examples/workflows/")
        
        click.echo("\n🎉 Team collaboration setup complete!")
        click.echo("\nNext steps:")
        click.echo("   1. Review generated templates and documentation")
        click.echo("   2. Customize templates for your team's needs")
        click.echo("   3. Share repository setup with team members")
        click.echo("   4. Configure branch protection rules on GitHub/GitLab")
        
    except Exception as e:
        click.echo(f"❌ Error setting up team collaboration: {e}")
        logger.error(f"Team setup error: {e}", exc_info=True)


@collaboration.command("validate-hooks")
@click.option("--install", is_flag=True, help="Install hooks if not present")
@click.option("--test", is_flag=True, help="Test hook validation on staged files")
def validate_hooks(install: bool, test: bool):
    """
    Validate and manage Git hooks for Maya problem validation.
    
    This command checks if Git hooks are properly installed and
    optionally tests them on currently staged files.
    """
    try:
        repo_path = Path.cwd()
        
        # Check if we're in a Git repository
        if not (repo_path / ".git").exists():
            click.echo("❌ Not a Git repository. Run 'maya local init' first.")
            return
        
        hook_manager = GitHookManager(repo_path)
        hooks_dir = repo_path / ".git" / "hooks"
        
        # Check hook status
        pre_commit_exists = (hooks_dir / "pre-commit").exists()
        commit_msg_exists = (hooks_dir / "commit-msg").exists()
        
        click.echo("🔍 Git Hook Status:")
        click.echo(f"   Pre-commit hook: {'✅ Installed' if pre_commit_exists else '❌ Missing'}")
        click.echo(f"   Commit-msg hook: {'✅ Installed' if commit_msg_exists else '❌ Missing'}")
        
        # Install hooks if requested or missing
        if install or (not pre_commit_exists or not commit_msg_exists):
            if install or click.confirm("\nInstall missing hooks?"):
                click.echo("\n🔗 Installing Git hooks...")
                hook_manager.install_hooks()
                click.echo("   ✅ Git hooks installed successfully")
        
        # Test hooks if requested
        if test:
            click.echo("\n🧪 Testing hook validation...")
            is_valid, errors = hook_manager.validate_staged_files()
            
            if is_valid:
                click.echo("   ✅ All staged files pass validation")
            else:
                click.echo("   ❌ Validation errors found:")
                for error in errors:
                    click.echo(f"      📄 {error.file_path}")
                    click.echo(f"         {error.error_type}: {error.message}")
                    if error.line_number:
                        click.echo(f"         Line {error.line_number}")
        
        click.echo("\n💡 Hook Information:")
        click.echo("   • Pre-commit hook validates problem files before commits")
        click.echo("   • Commit-msg hook ensures proper commit message format")
        click.echo("   • Hooks run automatically on 'git commit'")
        click.echo("   • Use 'git commit --no-verify' to skip hooks (not recommended)")
        
    except Exception as e:
        click.echo(f"❌ Error managing hooks: {e}")
        logger.error(f"Hook validation error: {e}", exc_info=True)


@collaboration.command("team-status")
@click.option("--verbose", "-v", is_flag=True, help="Show detailed team information")
@click.option("--contributors", "-c", is_flag=True, help="Show contributor statistics")
def team_status(verbose: bool, contributors: bool):
    """
    Show team collaboration status and statistics.
    
    This command displays information about team collaboration features,
    recent activity, and contributor statistics.
    """
    try:
        repo_path = Path.cwd()
        
        # Check if we're in a Git repository
        if not (repo_path / ".git").exists():
            click.echo("❌ Not a Git repository. Run 'maya local init' first.")
            return
        
        git_repo = GitRepository(repo_path)
        
        click.echo("👥 Team Collaboration Status")
        click.echo("=" * 40)
        
        # Check collaboration features
        github_templates = (repo_path / ".github" / "pull_request_template").exists()
        gitlab_templates = (repo_path / ".gitlab" / "merge_request_templates").exists()
        hooks_installed = (repo_path / ".git" / "hooks" / "pre-commit").exists()
        team_docs = (repo_path / "docs" / "workflows").exists()
        
        click.echo("\n🔧 Collaboration Features:")
        click.echo(f"   GitHub PR templates: {'✅ Configured' if github_templates else '❌ Not set up'}")
        click.echo(f"   GitLab MR templates: {'✅ Configured' if gitlab_templates else '❌ Not set up'}")
        click.echo(f"   Git hooks: {'✅ Installed' if hooks_installed else '❌ Not installed'}")
        click.echo(f"   Team documentation: {'✅ Available' if team_docs else '❌ Not generated'}")
        
        # Show Git status
        try:
            status = git_repo.get_status()
            click.echo(f"\n📊 Repository Status:")
            click.echo(f"   Current branch: {status.current_branch}")
            click.echo(f"   Working directory: {'Clean' if status.is_clean else 'Has changes'}")
            
            if not status.is_clean:
                if status.modified:
                    click.echo(f"   Modified files: {len(status.modified)}")
                if status.added:
                    click.echo(f"   Staged files: {len(status.added)}")
                if status.untracked:
                    click.echo(f"   Untracked files: {len(status.untracked)}")
        except Exception as e:
            click.echo(f"\n⚠️  Could not get Git status: {e}")
        
        # Show recent activity
        try:
            recent_commits = git_repo.get_history(limit=5)
            if recent_commits:
                click.echo(f"\n📈 Recent Activity:")
                for commit in recent_commits:
                    click.echo(f"   {commit.short_hash} - {commit.author} - {commit.message[:50]}...")
        except Exception as e:
            if verbose:
                click.echo(f"\n⚠️  Could not get commit history: {e}")
        
        # Show contributor statistics if requested
        if contributors:
            try:
                all_commits = git_repo.get_history(limit=100)  # Last 100 commits
                if all_commits:
                    contributor_stats = {}
                    for commit in all_commits:
                        if commit.email not in contributor_stats:
                            contributor_stats[commit.email] = {
                                'name': commit.author,
                                'commits': 0,
                                'last_commit': commit.timestamp
                            }
                        contributor_stats[commit.email]['commits'] += 1
                    
                    click.echo(f"\n👤 Contributors (last 100 commits):")
                    for email, stats in sorted(contributor_stats.items(), 
                                             key=lambda x: x[1]['commits'], reverse=True):
                        click.echo(f"   {stats['name']} ({email}): {stats['commits']} commits")
            except Exception as e:
                if verbose:
                    click.echo(f"\n⚠️  Could not get contributor statistics: {e}")
        
        # Show recommendations
        recommendations = []
        if not github_templates and not gitlab_templates:
            recommendations.append("Set up PR/MR templates: maya collaboration setup-team")
        if not hooks_installed:
            recommendations.append("Install Git hooks: maya collaboration validate-hooks --install")
        if not team_docs:
            recommendations.append("Generate team docs: maya collaboration setup-team --docs")
        
        if recommendations:
            click.echo(f"\n💡 Recommendations:")
            for rec in recommendations:
                click.echo(f"   • {rec}")
        else:
            click.echo(f"\n🎉 All collaboration features are set up!")
        
    except Exception as e:
        click.echo(f"❌ Error getting team status: {e}")
        logger.error(f"Team status error: {e}", exc_info=True)


@collaboration.command("sync-team")
@click.option("--pull-only", is_flag=True, help="Only pull changes, don't push")
@click.option("--force", is_flag=True, help="Force sync even with conflicts")
@click.option("--branch", "-b", help="Sync specific branch (default: current)")
def sync_team(pull_only: bool, force: bool, branch: Optional[str]):
    """
    Synchronize with team repository (pull and push changes).
    
    This command handles team synchronization with intelligent conflict
    detection and resolution suggestions.
    """
    try:
        repo_path = Path.cwd()
        
        # Check if we're in a Git repository
        if not (repo_path / ".git").exists():
            click.echo("❌ Not a Git repository. Run 'maya local init' first.")
            return
        
        git_repo = GitRepository(repo_path)
        
        click.echo("🔄 Synchronizing with team repository...")
        
        # Get current status
        status = git_repo.get_status()
        current_branch = branch or status.current_branch
        
        click.echo(f"   Branch: {current_branch}")
        
        # Check for uncommitted changes
        if not status.is_clean and not force:
            click.echo("⚠️  You have uncommitted changes:")
            if status.modified:
                click.echo("   Modified files:")
                for file_path in status.modified[:5]:  # Show first 5
                    click.echo(f"     📄 {file_path}")
                if len(status.modified) > 5:
                    click.echo(f"     ... and {len(status.modified) - 5} more")
            
            if not click.confirm("Commit changes before syncing?"):
                click.echo("❌ Sync cancelled. Commit or stash changes first.")
                return
            
            # Auto-commit changes
            commit_message = click.prompt("Commit message", default="WIP: Auto-commit before team sync")
            git_repo.add_files(["."])
            git_repo.commit(commit_message)
            click.echo("   ✅ Changes committed")
        
        # Pull changes
        try:
            click.echo("📥 Pulling latest changes...")
            git_repo.pull("origin", current_branch)
            click.echo("   ✅ Successfully pulled changes")
        except GitConflictError as e:
            click.echo("⚠️  Merge conflicts detected during pull!")
            click.echo("   Run 'maya collaboration resolve-conflicts' to fix conflicts")
            click.echo("   Then run this command again to complete sync")
            return
        except GitError as e:
            if "network" in str(e).lower():
                click.echo(f"❌ Network error: {e}")
                click.echo("   Check your internet connection and remote URL")
            else:
                click.echo(f"❌ Pull failed: {e}")
            return
        
        # Push changes (unless pull-only)
        if not pull_only:
            try:
                click.echo("📤 Pushing your changes...")
                git_repo.push("origin", current_branch)
                click.echo("   ✅ Successfully pushed changes")
            except GitError as e:
                if "network" in str(e).lower():
                    click.echo(f"❌ Network error during push: {e}")
                elif "rejected" in str(e).lower():
                    click.echo("❌ Push rejected - remote has newer changes")
                    click.echo("   Run sync again to pull latest changes first")
                else:
                    click.echo(f"❌ Push failed: {e}")
                return
        
        # Show final status
        final_status = git_repo.get_status()
        click.echo(f"\n✅ Team sync complete!")
        click.echo(f"   Branch: {final_status.current_branch}")
        click.echo(f"   Status: {'Clean' if final_status.is_clean else 'Has local changes'}")
        
        if not pull_only:
            click.echo("   Your changes are now shared with the team")
        
    except Exception as e:
        click.echo(f"❌ Error during team sync: {e}")
        logger.error(f"Team sync error: {e}", exc_info=True)


# Add the collaboration group to the main CLI
def register_collaboration_commands(cli_group):
    """Register collaboration commands with the main CLI."""
    cli_group.add_command(collaboration)