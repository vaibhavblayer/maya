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
    """Status monitoring and tracking commands.
    
    Monitor system status, pipeline progress, and AI activity.
    Supports real-time watching and data export.
    
    Examples:
        maya status show                      # Current status
        maya status show --watch              # Real-time monitoring
        maya status pipeline                  # Pipeline details
        maya status export report.json       # Export data
    """


@status.command("show")
@click.option("--watch", is_flag=True, default=False, show_default=True, help="Watch status in real-time")
@click.option("--detailed", is_flag=True, default=False, show_default=True, help="Show detailed information")
@click.help_option("-h", "--help")
def show_status(watch: bool, detailed: bool) -> None:
    """Show current Maya system status."""
    tracker = StatusTracker()
    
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


def register_status_commands(cli_group: click.Group) -> None:
    """Register status commands with the main CLI group."""
    cli_group.add_command(status)


# Global status tracker instance
_status_tracker = StatusTracker()

def get_status_tracker() -> StatusTracker:
    """Get the global status tracker instance."""
    return _status_tracker