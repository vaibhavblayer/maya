"""Status and monitoring commands with chat integration."""

import json
from pathlib import Path
from typing import Dict, Any, Optional
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.live import Live
from rich.layout import Layout
from rich.text import Text

console = Console()


class StatusTracker:
    """Tracks and displays real-time status information."""
    
    def __init__(self, status_file: Path = Path(".maya_status.json")):
        self.status_file = status_file
        self.status_data: Dict[str, Any] = {}
        self.load_status()
    
    def load_status(self) -> None:
        """Load status from file."""
        if self.status_file.exists():
            try:
                self.status_data = json.loads(self.status_file.read_text())
            except (json.JSONDecodeError, FileNotFoundError):
                self.status_data = {}
    
    def save_status(self) -> None:
        """Save status to file."""
        self.status_file.write_text(json.dumps(self.status_data, indent=2))
    
    def update_pipeline_status(self, stage: str, current: int, total: int, 
                             current_file: Optional[str] = None) -> None:
        """Update pipeline processing status."""
        self.status_data.update({
            "pipeline": {
                "stage": stage,
                "current": current,
                "total": total,
                "current_file": current_file,
                "progress": (current / total * 100) if total > 0 else 0
            }
        })
        self.save_status()
    
    def update_ingestion_stats(self, images: int = 0, tex: int = 0, 
                             processed: int = 0, failed: int = 0) -> None:
        """Update ingestion statistics."""
        stats = self.status_data.get("ingestion", {})
        stats.update({
            "images_found": stats.get("images_found", 0) + images,
            "tex_found": stats.get("tex_found", 0) + tex,
            "processed": stats.get("processed", 0) + processed,
            "failed": stats.get("failed", 0) + failed
        })
        self.status_data["ingestion"] = stats
        self.save_status()
    
    def update_chat_activity(self, model: str, tokens_used: int, 
                           operation: str, file_path: Optional[str] = None) -> None:
        """Update chat/LLM activity."""
        activity = self.status_data.get("chat_activity", [])
        activity.append({
            "model": model,
            "tokens": tokens_used,
            "operation": operation,
            "file": file_path,
            "timestamp": str(Path().cwd())  # Simple timestamp placeholder
        })
        # Keep only last 50 activities
        self.status_data["chat_activity"] = activity[-50:]
        self.save_status()


@click.group()
@click.help_option("-h", "--help")
def status() -> None:
    """Unified status monitoring and tracking commands.
    
    Consolidated status commands that replace maya local status and maya quick status.
    Monitor system status, Git repository, problems, and get smart suggestions.
    
    Examples:
        maya status show                      # System status (default)
        maya status show --mode git           # Git repository status
        maya status show --mode smart         # Smart status with suggestions
        maya status show --mode problems      # Maya problems only
        maya status show --watch              # Real-time monitoring
        maya status pipeline                  # Pipeline details
        maya status export report.json       # Export data
    """


@status.command("show")
@click.option("--watch", is_flag=True, default=False, show_default=True, help="Watch status in real-time")
@click.option("--detailed", is_flag=True, default=False, show_default=True, help="Show detailed information")
@click.option("--mode", type=click.Choice(["system", "git", "problems", "smart"]), default="system", 
              help="Status mode: system (default), git (Git status), problems (Maya problems), smart (intelligent suggestions)")
@click.help_option("-h", "--help")
def show_status(watch: bool, detailed: bool, mode: str) -> None:
    """Show current Maya system status with multiple modes.
    
    Unified status command that replaces maya local status and maya quick status.
    
    Modes:
    - system: Show system status (default, original behavior)
    - git: Show Git repository status (equivalent to maya local status)
    - problems: Show Maya problem status only
    - smart: Show smart status with suggestions (equivalent to maya quick status)
    """
    tracker = StatusTracker()
    
    # Handle different modes
    if mode == "git":
        _show_git_status_mode(watch, detailed)
        return
    elif mode == "problems":
        _show_problems_status_mode(watch, detailed)
        return
    elif mode == "smart":
        _show_smart_status_mode(watch, detailed)
        return
    
    # Default system mode
    def create_status_display() -> Layout:
        """Create the status display layout."""
        layout = Layout()
        
        # Main sections
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        # Header
        header_text = Text("Maya System Status", style="bold cyan")
        layout["header"].update(Panel(header_text, style="cyan"))
        
        # Main content
        layout["main"].split_row(
            Layout(name="left"),
            Layout(name="right")
        )
        
        # Pipeline status
        pipeline_data = tracker.status_data.get("pipeline", {})
        if pipeline_data:
            pipeline_table = Table(title="Pipeline Status", style="blue")
            pipeline_table.add_column("Stage")
            pipeline_table.add_column("Progress")
            pipeline_table.add_column("Current File")
            
            stage = pipeline_data.get("stage", "Unknown")
            current = pipeline_data.get("current", 0)
            total = pipeline_data.get("total", 0)
            current_file = pipeline_data.get("current_file", "N/A")
            progress = pipeline_data.get("progress", 0)
            
            pipeline_table.add_row(
                stage,
                f"{current}/{total} ({progress:.1f}%)",
                current_file or "N/A"
            )
            layout["left"].update(pipeline_table)
        else:
            layout["left"].update(Panel("No active pipeline", style="dim"))
        
        # Ingestion stats
        ingestion_data = tracker.status_data.get("ingestion", {})
        if ingestion_data:
            stats_table = Table(title="Ingestion Statistics", style="green")
            stats_table.add_column("Type")
            stats_table.add_column("Count")
            
            stats_table.add_row("Images Found", str(ingestion_data.get("images_found", 0)))
            stats_table.add_row("LaTeX Found", str(ingestion_data.get("tex_found", 0)))
            stats_table.add_row("Processed", str(ingestion_data.get("processed", 0)))
            stats_table.add_row("Failed", str(ingestion_data.get("failed", 0)))
            
            layout["right"].update(stats_table)
        else:
            layout["right"].update(Panel("No ingestion data", style="dim"))
        
        # Footer with recent activity
        if detailed:
            activity = tracker.status_data.get("chat_activity", [])
            if activity:
                recent = activity[-3:]  # Last 3 activities
                activity_text = "\n".join([
                    f"🤖 {a['model']}: {a['operation']} ({a['tokens']} tokens)"
                    for a in recent
                ])
                layout["footer"].update(Panel(activity_text, title="Recent AI Activity"))
            else:
                layout["footer"].update(Panel("No recent AI activity", style="dim"))
        else:
            layout["footer"].update(Panel("Use --detailed for more info", style="dim"))
        
        return layout
    
    if watch:
        # Real-time watching mode
        with Live(create_status_display(), refresh_per_second=2) as live:
            try:
                while True:
                    tracker.load_status()  # Reload from file
                    live.update(create_status_display())
            except KeyboardInterrupt:
                console.print("\n👋 Status monitoring stopped")
    else:
        # Single display
        console.print(create_status_display())


@status.command("pipeline")
@click.help_option("-h", "--help")
def pipeline_status() -> None:
    """Show detailed pipeline status."""
    from maya.core.pipeline import RobustPipeline
    
    try:
        pipeline = RobustPipeline()
        pipeline.show_status()
    except Exception as e:
        click.secho(f"❌ Error loading pipeline status: {e}", fg="red")


@status.command("clear")
@click.help_option("-h", "--help")
def clear_status() -> None:
    """Clear all status tracking data."""
    status_file = Path(".maya_status.json")
    if status_file.exists():
        status_file.unlink()
        click.secho("✅ Status data cleared", fg="green")
    else:
        click.secho("ℹ️  No status data to clear", fg="blue")


@status.command("export")
@click.argument("output_file", type=click.Path(path_type=Path))
@click.help_option("-h", "--help")
def export_status(output_file: Path) -> None:
    """Export status data to a file."""
    tracker = StatusTracker()
    output_file.write_text(json.dumps(tracker.status_data, indent=2))
    click.secho(f"✅ Status exported to {output_file}", fg="green")


# Backward compatibility aliases
@status.command("git", hidden=True)
@click.option("--watch", is_flag=True, default=False, help="Watch status in real-time")
@click.option("--detailed", is_flag=True, default=False, help="Show detailed information")
@click.help_option("-h", "--help")
def git_status_alias(watch: bool, detailed: bool) -> None:
    """Alias for 'maya status show --mode git' (backward compatibility)."""
    console.print("ℹ️  [yellow]Note: 'maya status git' is deprecated. Use 'maya status show --mode git' instead.[/yellow]")
    _show_git_status_mode(watch, detailed)


@status.command("smart", hidden=True)
@click.option("--watch", is_flag=True, default=False, help="Watch status in real-time")
@click.option("--detailed", is_flag=True, default=False, help="Show detailed information")
@click.help_option("-h", "--help")
def smart_status_alias(watch: bool, detailed: bool) -> None:
    """Alias for 'maya status show --mode smart' (backward compatibility)."""
    console.print("ℹ️  [yellow]Note: 'maya status smart' is deprecated. Use 'maya status show --mode smart' instead.[/yellow]")
    _show_smart_status_mode(watch, detailed)


def register_status_commands(cli_group: click.Group) -> None:
    """Register status commands with the main CLI group."""
    cli_group.add_command(status)


# Global status tracker instance
_status_tracker = StatusTracker()

def get_status_tracker() -> StatusTracker:
    """Get the global status tracker instance."""
    return _status_tracker


def _show_git_status_mode(watch: bool, detailed: bool) -> None:
    """Show Git repository status (equivalent to maya local status)."""
    from pathlib import Path
    from maya.core.storage.git_integration import GitRepository, GitError
    from maya.core.storage.git_problem_repository import GitProblemRepository
    
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        console.print("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git-based repository
    git_repo = GitRepository(current_dir)
    is_git_repo = git_repo.is_git_repository()
    
    def create_git_status_display() -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        # Header
        header_text = Text("Maya Git Repository Status", style="bold cyan")
        layout["header"].update(Panel(header_text, style="cyan"))
        
        if is_git_repo:
            try:
                from .local import _show_git_status, _show_maya_status
                # Import and use the existing Git status functions
                _show_git_status(git_repo)
                _show_maya_status(current_dir, is_git_repo)
            except GitError as e:
                layout["main"].update(Panel(f"Git status error: {e}", style="red"))
        else:
            layout["main"].update(Panel("Not a Git repository. Use 'maya local init --git-only' to enable Git.", style="yellow"))
        
        layout["footer"].update(Panel("Use --mode smart for intelligent suggestions", style="dim"))
        return layout
    
    if watch:
        with Live(create_git_status_display(), refresh_per_second=2) as live:
            try:
                while True:
                    live.update(create_git_status_display())
            except KeyboardInterrupt:
                console.print("\n👋 Git status monitoring stopped")
    else:
        # For non-watch mode, use the existing functions directly
        if is_git_repo:
            try:
                from .local import _show_git_status, _show_maya_status
                _show_git_status(git_repo)
                _show_maya_status(current_dir, is_git_repo)
            except GitError as e:
                console.print(f"⚠️  Git status error: {e}")
        else:
            console.print("❌ Not a Git repository. Use 'maya local init --git-only' to enable Git.")


def _show_problems_status_mode(watch: bool, detailed: bool) -> None:
    """Show Maya problem status only."""
    from pathlib import Path
    from maya.core.storage.git_integration import GitRepository
    
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        console.print("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    def create_problems_display() -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        # Header
        header_text = Text("Maya Problems Status", style="bold green")
        layout["header"].update(Panel(header_text, style="green"))
        
        # Main content - problem counts
        git_repo = GitRepository(current_dir)
        is_git_repo = git_repo.is_git_repository()
        
        try:
            from .local import _show_maya_status
            _show_maya_status(current_dir, is_git_repo)
        except Exception as e:
            layout["main"].update(Panel(f"Error reading problems: {e}", style="red"))
        
        layout["footer"].update(Panel("Use --mode git to see Git status", style="dim"))
        return layout
    
    if watch:
        with Live(create_problems_display(), refresh_per_second=2) as live:
            try:
                while True:
                    live.update(create_problems_display())
            except KeyboardInterrupt:
                console.print("\n👋 Problems status monitoring stopped")
    else:
        # For non-watch mode, use the existing function directly
        git_repo = GitRepository(current_dir)
        is_git_repo = git_repo.is_git_repository()
        
        try:
            from .local import _show_maya_status
            _show_maya_status(current_dir, is_git_repo)
        except Exception as e:
            console.print(f"❌ Error reading problems: {e}")


def _show_smart_status_mode(watch: bool, detailed: bool) -> None:
    """Show smart status with suggestions (equivalent to maya quick status)."""
    from pathlib import Path
    from maya.cli.commands.git_workflow_helpers import get_workflow_helper
    
    current_dir = Path.cwd()
    
    # Check if Maya is initialized
    if not (current_dir / ".maya").exists():
        console.print("❌ Maya not initialized in this directory.")
        console.print()
        console.print("🚀 Get started:")
        console.print("   maya local init                    # Set up new repository")
        console.print("   maya local init --remote <url>     # Set up with remote")
        return
    
    def create_smart_display() -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        # Header
        header_text = Text("Maya Smart Status", style="bold magenta")
        layout["header"].update(Panel(header_text, style="magenta"))
        
        try:
            helper = get_workflow_helper(current_dir)
            status_info = helper.get_smart_status()
            
            if "error" in status_info:
                layout["main"].update(Panel(f"❌ {status_info['error']}", style="red"))
                return layout
            
            # Use the existing smart status logic from quick.py
            from .quick import status as quick_status_func
            # This will display the smart status
            
        except Exception as e:
            layout["main"].update(Panel(f"Error getting smart status: {e}", style="red"))
        
        layout["footer"].update(Panel("Smart status with actionable suggestions", style="dim"))
        return layout
    
    if watch:
        with Live(create_smart_display(), refresh_per_second=2) as live:
            try:
                while True:
                    live.update(create_smart_display())
            except KeyboardInterrupt:
                console.print("\n👋 Smart status monitoring stopped")
    else:
        # For non-watch mode, use the existing quick status function
        try:
            from .quick import status as quick_status_func
            # Import the CliRunner to invoke the quick status command
            from click.testing import CliRunner
            runner = CliRunner()
            result = runner.invoke(quick_status_func, [])
            console.print(result.output)
        except Exception as e:
            console.print(f"❌ Error showing smart status: {e}")