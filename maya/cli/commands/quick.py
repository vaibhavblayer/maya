"""
Quick commands for intuitive Maya Git workflows.

This module provides simplified, developer-friendly commands that abstract
away Git complexity and provide guided workflows for common tasks.
"""

import click
from pathlib import Path
from typing import Optional

from .git_workflow_helpers import get_workflow_helper


@click.group()
def quick():
    """Quick and intuitive Maya Git workflows."""
    pass


@quick.command()
def status():
    """Show smart status with actionable suggestions.
    
    DEPRECATED: Use 'maya status show --mode smart' instead.
    This command will be removed in a future version.
    """
    # Show deprecation warning
    click.secho("⚠️  DEPRECATED: 'maya quick status' is deprecated.", fg="yellow")
    click.secho("   Use 'maya status show --mode smart' instead.", fg="yellow")
    click.secho("   This command will be removed in a future version.", fg="yellow")
    click.echo()
    current_dir = Path.cwd()
    
    # Check if Maya is initialized
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized in this directory.")
        click.echo()
        click.echo("🚀 Get started:")
        click.echo("   maya local init                    # Set up new repository")
        click.echo("   maya local init --remote <url>     # Set up with remote")
        return
    
    try:
        helper = get_workflow_helper(current_dir)
        status_info = helper.get_smart_status()
        
        if "error" in status_info:
            click.echo(f"❌ {status_info['error']}")
            for suggestion in status_info.get("suggestions", []):
                click.echo(f"   {suggestion}")
            return
        
        git_status = status_info["git_status"]
        problem_counts = status_info["problem_counts"]
        suggestions = status_info["suggestions"]
        workflow_state = status_info["workflow_state"]
        
        # Show current state
        click.echo("📊 Maya Repository Status")
        click.echo("=" * 40)
        
        # Git info
        click.echo(f"📁 Branch: {git_status.current_branch}")
        
        if git_status.is_clean:
            click.echo("✅ Working directory: Clean")
        else:
            changes = []
            if git_status.untracked:
                changes.append(f"{len(git_status.untracked)} new")
            if git_status.modified:
                changes.append(f"{len(git_status.modified)} modified")
            click.echo(f"📝 Working directory: {', '.join(changes)} files")
        
        # Remote sync status
        if git_status.ahead > 0 or git_status.behind > 0:
            sync_status = []
            if git_status.ahead > 0:
                sync_status.append(f"{git_status.ahead} ahead")
            if git_status.behind > 0:
                sync_status.append(f"{git_status.behind} behind")
            click.echo(f"🔄 Remote sync: {', '.join(sync_status)}")
        else:
            click.echo("🔄 Remote sync: Up to date")
        
        # Problem counts
        click.echo()
        click.echo("📚 Problems:")
        click.echo(f"   📄 Canonical: {problem_counts['canonical']}")
        click.echo(f"   🔄 Derived: {problem_counts['derived']}")
        click.echo(f"   🎯 Variants: {problem_counts['variants']}")
        click.echo(f"   📊 Total: {problem_counts['total']}")
        
        # Smart suggestions
        if suggestions:
            click.echo()
            click.echo("💡 What to do next:")
            for suggestion in suggestions:
                click.echo(f"   {suggestion}")
        
        # Workflow guidance
        guidance = helper.get_workflow_guidance()
        click.echo()
        click.echo(f"{guidance['title']}")
        click.echo(f"   {guidance['description']}")
        if guidance.get('next_steps'):
            click.echo()
            click.echo("🔧 Quick commands:")
            for step in guidance['next_steps']:
                click.echo(f"   {step}")
        
    except Exception as e:
        click.echo(f"❌ Error getting status: {e}")


@quick.command()
@click.option("--message", "-m", help="Commit message (auto-generated if not provided)")
def commit(message: Optional[str]):
    """Smart commit with auto-generated messages."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    try:
        helper = get_workflow_helper(current_dir)
        result = helper.quick_commit_workflow(message)
        
        click.echo(result["message"])
        
        if result["success"] and result["action"] == "committed":
            click.echo(f"📝 Commit: {result['commit_hash']}")
            click.echo(f"💬 Message: {result['commit_message']}")
            click.echo()
            click.echo("💡 Next steps:")
            click.echo("   maya quick-push      # Share your work")
            click.echo("   maya quick-derive    # Create variations")
            click.echo("   maya quick-status    # Check status")
        
    except Exception as e:
        click.echo(f"❌ Commit failed: {e}")


@quick.command()
def push():
    """Quick push to remote repository."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    try:
        helper = get_workflow_helper(current_dir)
        result = helper.quick_sync_workflow("push")
        
        click.echo(result["message"])
        
        if result["success"]:
            click.echo()
            click.echo("🎉 Your work is now shared!")
            click.echo("💡 Others can now:")
            click.echo("   git clone <your-repo-url>    # Get your problems")
            click.echo("   maya quick-pull              # Get your updates")
        
    except Exception as e:
        click.echo(f"❌ Push failed: {e}")


@quick.command()
def pull():
    """Quick pull from remote repository."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    try:
        helper = get_workflow_helper(current_dir)
        result = helper.quick_sync_workflow("pull")
        
        click.echo(result["message"])
        
        if result["success"]:
            click.echo()
            click.echo("✅ You're up to date!")
            click.echo("💡 Check what's new:")
            click.echo("   maya quick-status            # See current state")
            click.echo("   maya local log --limit 5     # Recent changes")
        
    except Exception as e:
        click.echo(f"❌ Pull failed: {e}")


@quick.command()
def sync():
    """Smart sync: commit, pull, and push in one command."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    try:
        helper = get_workflow_helper(current_dir)
        result = helper.quick_sync_workflow("both")
        
        click.echo(result["message"])
        
        if result["success"]:
            click.echo()
            click.echo("🎉 Fully synchronized!")
            click.echo("💡 Your repository is now:")
            click.echo("   ✅ All changes committed")
            click.echo("   ✅ Latest updates pulled")
            click.echo("   ✅ Your work shared")
        elif result["action"] == "conflicts":
            click.echo()
            click.echo("🔧 To resolve conflicts:")
            click.echo("   1. Edit the conflicted files")
            click.echo("   2. Run: maya quick-commit")
            click.echo("   3. Run: maya quick-sync")
        
    except Exception as e:
        click.echo(f"❌ Sync failed: {e}")


@quick.command()
@click.option("--subject", default="physics", help="Subject for the problem")
@click.option("--interactive", "-i", is_flag=True, help="Interactive problem creation")
def add_problem(subject: str, interactive: bool):
    """Quick way to add a new problem."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    if interactive:
        click.echo("🚀 Interactive Problem Creation")
        click.echo("=" * 40)
        
        # Get problem details
        subject = click.prompt("Subject", default=subject)
        problem_text = click.prompt("Problem statement")
        solution_text = click.prompt("Solution (optional)", default="", show_default=False)
        
        # Create problem ID
        import time
        problem_id = f"{subject.lower()}_{int(time.time()) % 10000:04d}"
        
        # Create problem directory
        problem_dir = current_dir / "canonical" / problem_id
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Create LaTeX file
        latex_content = f"""\\documentclass{{article}}
\\usepackage{{amsmath, amssymb}}
\\begin{{document}}

\\textbf{{Problem:}} {problem_text}

"""
        if solution_text:
            latex_content += f"""\\textbf{{Solution:}} {solution_text}

"""
        
        latex_content += "\\end{document}"
        
        (problem_dir / "problem.tex").write_text(latex_content)
        
        # Create metadata
        metadata_content = f"""problem_id: {problem_id}
type: canonical
subject: {subject}
difficulty: 2
created_at: "{datetime.now().isoformat()}"
version: 1
"""
        (problem_dir / "metadata.yaml").write_text(metadata_content)
        
        click.echo(f"✅ Created problem: {problem_id}")
        click.echo(f"📁 Directory: {problem_dir.relative_to(current_dir)}")
        click.echo()
        click.echo("💡 Next steps:")
        click.echo(f"   vim {problem_dir / 'problem.tex'}  # Edit LaTeX")
        click.echo("   maya quick-commit                  # Save your work")
        click.echo("   maya quick-derive                  # Create variations")
        
    else:
        click.echo("📝 Quick problem creation:")
        click.echo("   maya quick add-problem --interactive  # Interactive creation")
        click.echo("   maya local ingest                     # Import existing files")
        click.echo("   maya help                             # See all options")


@quick.command()
@click.argument("problem_id", required=False)
@click.option("--type", "derive_type", default="mcq_single", 
              type=click.Choice(["mcq_single", "mcq_multi", "integer_type", "subjective_type"]),
              help="Type of derived problem")
def derive(problem_id: Optional[str], derive_type: str):
    """Quick way to create derived problems."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # If no problem ID provided, show available problems
    if not problem_id:
        canonical_dir = current_dir / "canonical"
        if not canonical_dir.exists():
            click.echo("❌ No canonical problems found.")
            click.echo("💡 Create one first: maya quick add-problem")
            return
        
        problems = [d.name for d in canonical_dir.iterdir() if d.is_dir()]
        if not problems:
            click.echo("❌ No canonical problems found.")
            click.echo("💡 Create one first: maya quick add-problem")
            return
        
        click.echo("📚 Available problems:")
        for i, prob in enumerate(problems, 1):
            click.echo(f"   {i}. {prob}")
        
        choice = click.prompt("Select problem number", type=int)
        if 1 <= choice <= len(problems):
            problem_id = problems[choice - 1]
        else:
            click.echo("❌ Invalid selection")
            return
    
    # Create derived problem
    click.echo(f"🔄 Creating {derive_type} version of {problem_id}...")
    
    try:
        # Use the existing derive command
        from maya.cli.commands.local import derive as local_derive
        from click.testing import CliRunner
        
        runner = CliRunner()
        result = runner.invoke(local_derive, [
            problem_id, 
            '--to-type', derive_type,
            '--use-llm',
            '--auto-commit'
        ])
        
        if result.exit_code == 0:
            click.echo("✅ Derived problem created!")
            click.echo()
            click.echo("💡 Next steps:")
            click.echo("   maya quick-status    # Check what was created")
            click.echo("   maya quick-commit    # Save your work")
            click.echo("   maya quick-derive    # Create more variations")
        else:
            click.echo(f"❌ Failed to create derived problem: {result.output}")
    
    except Exception as e:
        click.echo(f"❌ Error creating derived problem: {e}")


@quick.command()
def help():
    """Show quick help for common workflows."""
    click.echo("🚀 Maya Quick Commands - Developer-Friendly Git Workflows")
    click.echo("=" * 60)
    click.echo()
    
    click.echo("📊 Status & Information:")
    click.echo("   maya quick status           # Smart status with suggestions")
    click.echo("   maya local log --oneline    # Recent changes")
    click.echo("   maya local diff             # See what changed")
    click.echo()
    
    click.echo("📝 Creating & Editing:")
    click.echo("   maya quick add-problem -i   # Interactive problem creation")
    click.echo("   maya local ingest           # Import existing files")
    click.echo("   maya quick derive           # Create problem variations")
    click.echo()
    
    click.echo("💾 Saving Work:")
    click.echo("   maya quick commit           # Smart commit with auto-message")
    click.echo("   maya quick commit -m 'msg'  # Commit with custom message")
    click.echo()
    
    click.echo("🔄 Collaboration:")
    click.echo("   maya quick sync             # Full sync (commit + pull + push)")
    click.echo("   maya quick push             # Share your work")
    click.echo("   maya quick pull             # Get latest updates")
    click.echo()
    
    click.echo("🚀 Getting Started:")
    click.echo("   maya local init             # Set up new repository")
    click.echo("   maya local init -r <url>    # Set up with remote")
    click.echo("   git clone <url>             # Get existing repository")
    click.echo()
    
    click.echo("💡 Pro Tips:")
    click.echo("   • Use 'maya quick status' to see what to do next")
    click.echo("   • 'maya quick sync' handles most collaboration needs")
    click.echo("   • All commands provide helpful next-step suggestions")
    click.echo("   • Add '--help' to any command for detailed options")
    click.echo()
    
    click.echo("🔗 Full Documentation:")
    click.echo("   maya help                   # All Maya commands")
    click.echo("   maya local --help           # Git-specific commands")
    click.echo("   docs/workflow-guides.md     # Detailed workflows")


# Add quick commands to the main CLI
def register_quick_commands(cli_group):
    """Register quick commands with the main CLI."""
    cli_group.add_command(quick)