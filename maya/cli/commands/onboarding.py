"""
Onboarding commands to help developers get started with Maya Git workflows.

This module provides guided tutorials and setup assistance for new users.
"""

import click
from pathlib import Path
from typing import Optional


@click.group()
def onboard():
    """Interactive onboarding for Maya Git workflows."""
    pass


@onboard.command()
@click.option("--skip-intro", is_flag=True, help="Skip the introduction")
def tutorial(skip_intro: bool):
    """Interactive tutorial for Maya Git workflows."""
    
    if not skip_intro:
        click.echo("🎓 Welcome to Maya Git Workflow Tutorial!")
        click.echo("=" * 50)
        click.echo()
        click.echo("This tutorial will teach you how to:")
        click.echo("• Set up a Maya repository with Git")
        click.echo("• Create and manage problems")
        click.echo("• Use Git for version control and collaboration")
        click.echo("• Deploy your problems to the web")
        click.echo()
        
        if not click.confirm("Ready to start?"):
            click.echo("Come back anytime with: maya onboard tutorial")
            return
    
    # Step 1: Check current setup
    current_dir = Path.cwd()
    maya_initialized = (current_dir / ".maya").exists()
    git_initialized = (current_dir / ".git").exists()
    
    click.echo("\n📋 Step 1: Repository Setup")
    click.echo("-" * 30)
    
    if maya_initialized and git_initialized:
        click.echo("✅ Maya Git repository already set up!")
        click.echo("   You can skip to problem creation.")
    elif maya_initialized:
        click.echo("⚠️  Maya initialized but not Git-based")
        click.echo("   Consider migrating to Git for better collaboration")
        if click.confirm("Migrate to Git-based storage?"):
            click.echo("Run: maya local init --git-only")
            return
    else:
        click.echo("❌ No Maya repository found")
        click.echo()
        click.echo("Let's set up your first repository!")
        
        repo_name = click.prompt("Repository name", default="my-problems")
        use_remote = click.confirm("Do you want to use a remote repository (GitHub/GitLab)?")
        
        if use_remote:
            remote_url = click.prompt("Remote repository URL (e.g., https://github.com/user/repo.git)")
            click.echo(f"\n🔧 Run this command to set up:")
            click.echo(f"   mkdir {repo_name}")
            click.echo(f"   cd {repo_name}")
            click.echo(f"   maya local init --remote-url {remote_url}")
        else:
            click.echo(f"\n🔧 Run this command to set up:")
            click.echo(f"   mkdir {repo_name}")
            click.echo(f"   cd {repo_name}")
            click.echo(f"   maya local init")
        
        click.echo("\nThen come back and run: maya onboard tutorial --skip-intro")
        return
    
    # Step 2: Problem creation
    click.echo("\n📝 Step 2: Creating Your First Problem")
    click.echo("-" * 40)
    
    canonical_dir = current_dir / "canonical"
    has_problems = canonical_dir.exists() and any(canonical_dir.iterdir())
    
    if has_problems:
        problem_count = len([d for d in canonical_dir.iterdir() if d.is_dir()])
        click.echo(f"✅ You have {problem_count} problems already!")
    else:
        click.echo("Let's create your first problem!")
        click.echo()
        click.echo("You can:")
        click.echo("1. Create interactively: maya quick add-problem -i")
        click.echo("2. Import existing files: maya local ingest")
        click.echo("3. Use the web interface: maya web serve")
        
        method = click.prompt("Choose method (1/2/3)", default="1")
        
        if method == "1":
            click.echo("\n🚀 Run: maya quick add-problem -i")
        elif method == "2":
            click.echo("\n🚀 Run: maya local ingest --recursive --generate-latex")
        else:
            click.echo("\n🚀 Run: maya web serve")
        
        click.echo("Then come back and run: maya onboard tutorial --skip-intro")
        return
    
    # Step 3: Git workflow
    click.echo("\n🔄 Step 3: Git Workflow Basics")
    click.echo("-" * 35)
    
    click.echo("Maya uses Git for version control. Here are the key commands:")
    click.echo()
    click.echo("📊 Check status:")
    click.echo("   maya quick status           # Smart status with suggestions")
    click.echo()
    click.echo("💾 Save your work:")
    click.echo("   maya quick commit           # Auto-commit with smart message")
    click.echo("   maya quick commit -m 'msg'  # Commit with custom message")
    click.echo()
    click.echo("🔄 Collaborate:")
    click.echo("   maya quick sync             # Full sync (commit + pull + push)")
    click.echo("   maya quick push             # Share your work")
    click.echo("   maya quick pull             # Get updates from others")
    click.echo()
    
    if click.confirm("Try checking status now?"):
        click.echo("\n🔧 Running: maya quick status")
        from maya.cli.commands.quick import status as quick_status
        from click.testing import CliRunner
        
        runner = CliRunner()
        result = runner.invoke(quick_status)
        click.echo(result.output)
    
    # Step 4: Problem variations
    click.echo("\n🎯 Step 4: Creating Problem Variations")
    click.echo("-" * 40)
    
    click.echo("Maya can automatically create different types of problems:")
    click.echo()
    click.echo("🔄 Derived problems (different formats):")
    click.echo("   maya quick derive           # Interactive selection")
    click.echo("   maya local derive <id> --to-type mcq_single")
    click.echo()
    click.echo("🎲 Variants (same format, different numbers/context):")
    click.echo("   maya local variant <id> --strategy numerical --count 5")
    click.echo("   maya local variant <id> --strategy contextual --count 3")
    click.echo()
    
    # Step 5: Collaboration
    click.echo("\n👥 Step 5: Collaboration & Sharing")
    click.echo("-" * 35)
    
    click.echo("Git makes collaboration easy:")
    click.echo()
    click.echo("🌐 Share your repository:")
    click.echo("   1. Push to GitHub/GitLab: maya quick push")
    click.echo("   2. Share the repository URL with others")
    click.echo("   3. Others can clone: git clone <your-url>")
    click.echo()
    click.echo("🔄 Work together:")
    click.echo("   • Use branches for different topics")
    click.echo("   • Regular sync: maya quick sync")
    click.echo("   • Review changes: maya local diff")
    click.echo()
    
    # Step 6: Web deployment
    click.echo("\n🌐 Step 6: Web Deployment")
    click.echo("-" * 30)
    
    click.echo("Deploy your problems to the web:")
    click.echo()
    click.echo("🚀 Quick deployment:")
    click.echo("   maya web generate --output site/")
    click.echo("   maya deploy --platform github-pages")
    click.echo()
    click.echo("🔧 Custom deployment:")
    click.echo("   maya web serve --host 0.0.0.0 --port 8000")
    click.echo()
    
    # Completion
    click.echo("\n🎉 Tutorial Complete!")
    click.echo("=" * 30)
    click.echo()
    click.echo("You now know how to:")
    click.echo("✅ Set up Maya repositories with Git")
    click.echo("✅ Create and manage problems")
    click.echo("✅ Use Git for version control")
    click.echo("✅ Collaborate with others")
    click.echo("✅ Deploy to the web")
    click.echo()
    click.echo("💡 Next steps:")
    click.echo("   maya quick help             # See all quick commands")
    click.echo("   maya onboard cheatsheet     # Get a command reference")
    click.echo("   docs/workflow-guides.md     # Detailed workflows")


@onboard.command()
def cheatsheet():
    """Show a quick reference for Maya Git commands."""
    
    click.echo("📋 Maya Git Workflow Cheat Sheet")
    click.echo("=" * 50)
    click.echo()
    
    click.echo("🚀 Getting Started:")
    click.echo("   maya local init                    # New repository")
    click.echo("   maya local init -r <url>           # With remote")
    click.echo("   git clone <url> && cd <repo>       # Existing repository")
    click.echo()
    
    click.echo("📊 Status & Information:")
    click.echo("   maya quick status                  # Smart status + suggestions")
    click.echo("   maya local log --oneline           # Recent changes")
    click.echo("   maya local diff                    # See what changed")
    click.echo("   maya local branch --list           # List branches")
    click.echo()
    
    click.echo("📝 Creating Problems:")
    click.echo("   maya quick add-problem -i          # Interactive creation")
    click.echo("   maya local ingest                  # Import files")
    click.echo("   maya quick derive                  # Create variations")
    click.echo("   maya local variant <id> --count 5  # Generate variants")
    click.echo()
    
    click.echo("💾 Saving Work:")
    click.echo("   maya quick commit                  # Smart auto-commit")
    click.echo("   maya quick commit -m 'message'     # Custom message")
    click.echo("   maya local commit --all            # Commit everything")
    click.echo()
    
    click.echo("🔄 Collaboration:")
    click.echo("   maya quick sync                    # Full sync (recommended)")
    click.echo("   maya quick push                    # Share your work")
    click.echo("   maya quick pull                    # Get updates")
    click.echo("   maya local branch feature/topic    # Create feature branch")
    click.echo("   maya local merge feature/topic     # Merge branch")
    click.echo()
    
    click.echo("🌐 Deployment:")
    click.echo("   maya web generate                  # Generate static site")
    click.echo("   maya deploy --platform github-pages # Deploy to GitHub Pages")
    click.echo("   maya web serve                     # Local development server")
    click.echo()
    
    click.echo("🔧 Troubleshooting:")
    click.echo("   maya local status --verbose        # Detailed status")
    click.echo("   maya local validate --all          # Check problems")
    click.echo("   git status                         # Raw Git status")
    click.echo("   maya quick help                    # Command help")
    click.echo()
    
    click.echo("💡 Pro Tips:")
    click.echo("   • Use 'maya quick status' to see what to do next")
    click.echo("   • 'maya quick sync' handles most collaboration needs")
    click.echo("   • Create branches for different problem sets")
    click.echo("   • Regular commits make collaboration easier")
    click.echo("   • Use descriptive commit messages")


@onboard.command()
def check():
    """Check if Maya Git setup is working correctly."""
    
    click.echo("🔍 Maya Git Setup Check")
    click.echo("=" * 40)
    click.echo()
    
    current_dir = Path.cwd()
    issues = []
    
    # Check Maya initialization
    maya_dir = current_dir / ".maya"
    if maya_dir.exists():
        click.echo("✅ Maya initialized")
        
        config_file = maya_dir / "config.yaml"
        if config_file.exists():
            click.echo("✅ Configuration file exists")
        else:
            click.echo("⚠️  Configuration file missing")
            issues.append("Run: maya local init to fix configuration")
    else:
        click.echo("❌ Maya not initialized")
        issues.append("Run: maya local init to set up Maya")
    
    # Check Git initialization
    git_dir = current_dir / ".git"
    if git_dir.exists():
        click.echo("✅ Git repository initialized")
        
        # Check for remote
        try:
            import subprocess
            result = subprocess.run(
                ["git", "remote", "-v"], 
                cwd=current_dir, 
                capture_output=True, 
                text=True
            )
            if result.returncode == 0 and result.stdout.strip():
                click.echo("✅ Git remote configured")
            else:
                click.echo("⚠️  No Git remote configured")
                issues.append("Add remote: git remote add origin <url>")
        except:
            click.echo("⚠️  Cannot check Git remote")
    else:
        click.echo("❌ Git repository not initialized")
        issues.append("Run: maya local init to set up Git")
    
    # Check directory structure
    for dirname in ["canonical", "derived", "variants"]:
        dir_path = current_dir / dirname
        if dir_path.exists():
            click.echo(f"✅ {dirname}/ directory exists")
        else:
            click.echo(f"⚠️  {dirname}/ directory missing")
            issues.append(f"Create directory: mkdir {dirname}")
    
    # Check for problems
    canonical_dir = current_dir / "canonical"
    if canonical_dir.exists():
        problem_count = len([d for d in canonical_dir.iterdir() if d.is_dir()])
        if problem_count > 0:
            click.echo(f"✅ {problem_count} problems found")
        else:
            click.echo("ℹ️  No problems yet")
            issues.append("Create problems: maya quick add-problem -i")
    
    # Summary
    click.echo()
    if issues:
        click.echo("🔧 Issues to fix:")
        for issue in issues:
            click.echo(f"   {issue}")
    else:
        click.echo("🎉 Everything looks good!")
        click.echo()
        click.echo("💡 Next steps:")
        click.echo("   maya quick status    # See current state")
        click.echo("   maya quick help      # Learn quick commands")


@onboard.command()
def migrate():
    """Help migrate from SQLite to Git-based storage."""
    
    click.echo("🔄 Migrate from SQLite to Git")
    click.echo("=" * 40)
    click.echo()
    
    current_dir = Path.cwd()
    maya_dir = current_dir / ".maya"
    git_dir = current_dir / ".git"
    
    # Check current state
    has_sqlite = sqlite_db.exists()
    has_git = git_dir.exists()
    
    if not has_sqlite:
        click.echo("❌ No SQLite database found")
        click.echo("   This command is for migrating existing SQLite repositories")
        return
    
    if has_git:
        click.echo("✅ Git repository already exists")
        click.echo("   Migration may have already been completed")
        
        if not click.confirm("Continue with migration check?"):
            return
    
    click.echo("📋 Migration Steps:")
    click.echo()
    
    # Step 1: Backup
    click.echo("1. 📦 Backup existing data")
    click.echo("   cp -r .maya .maya.backup.$(date +%Y%m%d)")
    click.echo("   maya export --all --format yaml --output backup.yaml")
    click.echo()
    
    # Step 2: Initialize Git
    if not has_git:
        click.echo("2. 🔧 Initialize Git repository")
        click.echo("   maya local init --git-only")
        click.echo()
    
    # Step 3: Import data
    click.echo("3. 📥 Import problems to Git")
    click.echo("   maya local import --from-yaml backup.yaml")
    click.echo()
    
    # Step 4: Verify
    click.echo("4. ✅ Verify migration")
    click.echo("   maya local status")
    click.echo("   maya local validate --all")
    click.echo()
    
    # Step 5: Cleanup
    click.echo("5. 🧹 Cleanup (after verification)")
    click.echo("   # Git-based storage is now the default - no cleanup needed")
    click.echo("   # Update .maya/config.yaml to set storage_type: 'git'")
    click.echo()
    
    if click.confirm("Start automatic migration?"):
        click.echo("🚀 Starting migration...")
        
        # This would implement the actual migration
        # For now, just show the commands
        click.echo("⚠️  Automatic migration not yet implemented")
        click.echo("   Please follow the manual steps above")
        click.echo("   Or contact support for assistance")


# Register with main CLI
def register_onboarding_commands(cli_group):
    """Register onboarding commands with the main CLI."""
    cli_group.add_command(onboard)