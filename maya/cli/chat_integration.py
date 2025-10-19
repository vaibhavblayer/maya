"""Chat integration for real-time progress and AI interaction display."""

import time
from pathlib import Path
from typing import Optional, Dict, Any, List
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.layout import Layout
from rich.text import Text
from rich.align import Align

from .commands.status import get_status_tracker


class ChatProgressDisplay:
    """Real-time chat-style progress display for Maya operations."""

    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()
        self.tracker = get_status_tracker()
        self.active_operations: Dict[str, Any] = {}

    def show_ai_interaction(self, model: str, operation: str, file_path: Optional[str] = None) -> None:
        """Show AI interaction in chat style."""
        self.console.print(f"🤖 [bold cyan]AI Assistant ({model})[/bold cyan]")

        if file_path:
            self.console.print(
                f"📁 Processing: [blue]{Path(file_path).name}[/blue]")

        operation_messages = {
            "classify": "🔍 Analyzing image to determine subject, chapter, and difficulty...",
            "transcribe": "📝 Converting image to LaTeX format...",
            "generate_mcq": "🎯 Generating multiple choice questions...",
            "generate_integer": "🔢 Creating integer-type problems...",
            "generate_subjective": "📋 Developing subjective questions...",
            "review": "👀 Reviewing and validating content...",
        }

        message = operation_messages.get(
            operation, f"⚙️ Performing {operation}...")
        self.console.print(f"💭 {message}")

    def show_ai_response(self, response_data: Dict[str, Any], tokens_used: int) -> None:
        """Show AI response in chat style."""
        self.console.print("✅ [green]AI Response received![/green]")

        # Show key information from response
        if "subject" in response_data:
            self.console.print(
                f"📚 Subject: [yellow]{response_data['subject']}[/yellow]")

        if "chapter" in response_data:
            self.console.print(
                f"📖 Chapter: [yellow]{response_data['chapter']}[/yellow]")

        if "difficulty" in response_data:
            self.console.print(
                f"⭐ Difficulty: [yellow]{response_data['difficulty']}[/yellow]")

        if "type" in response_data:
            self.console.print(
                f"🎯 Type: [yellow]{response_data['type']}[/yellow]")

        # Show token usage
        self.console.print(f"🔋 Tokens used: [dim]{tokens_used}[/dim]")
        self.console.print()  # Add spacing

    def show_pipeline_stage(self, stage: str, current: int, total: int, current_file: Optional[str] = None) -> None:
        """Show pipeline stage progress in chat style."""
        stage_emojis = {
            "discover": "🔍",
            "analyze": "🔬",
            "extract": "📤",
            "process": "⚙️",
            "derive": "🔄",
            "batch_ingest": "📦",
            "batch_generate": "🏭",
            "range_process": "🔢",
        }

        emoji = stage_emojis.get(stage, "⚙️")
        progress_percent = (current / total * 100) if total > 0 else 0

        self.console.print(
            f"{emoji} [bold cyan]{stage.title()} Stage[/bold cyan]")
        self.console.print(
            f"📊 Progress: {current}/{total} ({progress_percent:.1f}%)")

        if current_file:
            self.console.print(
                f"📄 Current: [blue]{Path(current_file).name}[/blue]")

        # Update tracker
        self.tracker.update_pipeline_status(
            stage, current, total, current_file)

    def show_file_processing(self, file_path: Path, file_type: str, status: str = "processing") -> None:
        """Show individual file processing in chat style."""
        type_emojis = {"image": "🖼️", "tex": "📄", "pdf": "📋"}
        status_colors = {
            "processing": "yellow",
            "success": "green",
            "error": "red",
            "skipped": "dim"
        }

        emoji = type_emojis.get(file_type, "📄")
        color = status_colors.get(status, "white")

        self.console.print(
            f"{emoji} [{color}]{file_path.name}[/{color}] - {status}")

    def show_batch_summary(self, total_processed: int, successes: int, failures: int,
                           total_tokens: int = 0) -> None:
        """Show batch processing summary."""
        self.console.print("\n" + "="*50)
        self.console.print("📊 [bold cyan]Batch Processing Summary[/bold cyan]")

        summary_table = Table(show_header=False, box=None)
        summary_table.add_column("Metric", style="bold")
        summary_table.add_column("Value")

        summary_table.add_row("Total Files", str(total_processed))
        summary_table.add_row("✅ Successful", f"[green]{successes}[/green]")
        summary_table.add_row("❌ Failed", f"[red]{failures}[/red]")

        if total_tokens > 0:
            summary_table.add_row("🔋 Total Tokens", str(total_tokens))

        success_rate = (successes / total_processed *
                        100) if total_processed > 0 else 0
        summary_table.add_row("📈 Success Rate", f"{success_rate:.1f}%")

        self.console.print(summary_table)
        self.console.print("="*50 + "\n")


class LiveStatusDisplay:
    """Live updating status display for long-running operations."""

    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()
        self.tracker = get_status_tracker()
        self.live_display: Optional[Live] = None

    def create_status_layout(self) -> Layout:
        """Create the live status layout."""
        layout = Layout()

        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=5)
        )

        # Header
        header_text = Text("Maya AI Processing Status", style="bold cyan")
        layout["header"].update(Panel(Align.center(header_text), style="cyan"))

        # Main content
        layout["main"].split_row(
            Layout(name="pipeline", ratio=2),
            Layout(name="stats", ratio=1)
        )

        # Pipeline status
        pipeline_data = self.tracker.status_data.get("pipeline", {})
        if pipeline_data:
            pipeline_table = Table(
                title="Current Pipeline", style="blue", show_header=False)
            pipeline_table.add_column("Field", style="bold")
            pipeline_table.add_column("Value")

            stage = pipeline_data.get("stage", "Idle")
            current = pipeline_data.get("current", 0)
            total = pipeline_data.get("total", 0)
            current_file = pipeline_data.get("current_file", "N/A")
            progress = pipeline_data.get("progress", 0)

            pipeline_table.add_row("Stage", stage.title())
            pipeline_table.add_row(
                "Progress", f"{current}/{total} ({progress:.1f}%)")
            pipeline_table.add_row("Current File", Path(
                current_file).name if current_file else "N/A")

            layout["pipeline"].update(pipeline_table)
        else:
            layout["pipeline"].update(Panel("No active pipeline", style="dim"))

        # Statistics
        stats_data = self.tracker.status_data.get("ingestion", {})
        if stats_data:
            stats_table = Table(title="Statistics",
                                style="green", show_header=False)
            stats_table.add_column("Metric", style="bold")
            stats_table.add_column("Count")

            stats_table.add_row("📁 Images", str(
                stats_data.get("images_found", 0)))
            stats_table.add_row("📄 LaTeX", str(stats_data.get("tex_found", 0)))
            stats_table.add_row("✅ Processed", str(
                stats_data.get("processed", 0)))
            stats_table.add_row("❌ Failed", str(stats_data.get("failed", 0)))

            layout["stats"].update(stats_table)
        else:
            layout["stats"].update(Panel("No statistics", style="dim"))

        # Footer with recent AI activity
        activity = self.tracker.status_data.get("chat_activity", [])
        if activity:
            recent_activity = activity[-3:]  # Last 3 activities
            activity_text = "\n".join([
                f"🤖 {a['model']}: {a['operation']} ({a['tokens']} tokens)"
                for a in recent_activity
            ])
            layout["footer"].update(
                Panel(activity_text, title="Recent AI Activity", style="yellow"))
        else:
            layout["footer"].update(
                Panel("No recent AI activity", style="dim"))

        return layout

    def start_live_display(self) -> None:
        """Start the live status display."""
        if self.live_display is None:
            self.live_display = Live(
                self.create_status_layout(),
                console=self.console,
                refresh_per_second=2
            )
            self.live_display.start()

    def update_display(self) -> None:
        """Update the live display."""
        if self.live_display:
            self.tracker.load_status()  # Reload from file
            self.live_display.update(self.create_status_layout())

    def stop_live_display(self) -> None:
        """Stop the live status display."""
        if self.live_display:
            self.live_display.stop()
            self.live_display = None


class ChatLogger:
    """Logger for chat-style interactions and AI conversations."""

    def __init__(self, log_file: Optional[Path] = None):
        self.log_file = log_file or Path(".maya_chat.log")
        self.console = Console()

    def log_ai_interaction(self, model: str, operation: str, input_data: Dict[str, Any],
                           output_data: Dict[str, Any], tokens_used: int) -> None:
        """Log AI interaction for review and debugging."""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

        log_entry = {
            "timestamp": timestamp,
            "model": model,
            "operation": operation,
            "input": input_data,
            "output": output_data,
            "tokens": tokens_used
        }

        # Append to log file
        with open(self.log_file, "a") as f:
            f.write(
                f"{timestamp} - {model} - {operation} - {tokens_used} tokens\n")

        # Also show in console if verbose
        self.console.print(
            f"📝 [dim]Logged: {model} {operation} ({tokens_used} tokens)[/dim]")

    def show_recent_interactions(self, count: int = 10) -> None:
        """Show recent AI interactions."""
        if not self.log_file.exists():
            self.console.print("ℹ️ No interaction log found")
            return

        lines = self.log_file.read_text().splitlines()
        recent_lines = lines[-count:] if len(lines) > count else lines

        self.console.print(
            f"📋 [bold]Recent AI Interactions (last {len(recent_lines)}):[/bold]")
        for line in recent_lines:
            self.console.print(f"  {line}")


# Global instances for easy access
chat_display = ChatProgressDisplay()
live_display = LiveStatusDisplay()
chat_logger = ChatLogger()


def show_ai_thinking(model: str, operation: str, file_path: Optional[str] = None) -> None:
    """Show AI thinking process."""
    chat_display.show_ai_interaction(model, operation, file_path)


def show_ai_result(response_data: Dict[str, Any], tokens_used: int) -> None:
    """Show AI result."""
    chat_display.show_ai_response(response_data, tokens_used)


def show_pipeline_progress(stage: str, current: int, total: int, current_file: Optional[str] = None) -> None:
    """Show pipeline progress."""
    chat_display.show_pipeline_stage(stage, current, total, current_file)


def show_file_status(file_path: Path, file_type: str, status: str) -> None:
    """Show file processing status."""
    chat_display.show_file_processing(file_path, file_type, status)


def show_batch_results(total: int, successes: int, failures: int, tokens: int = 0) -> None:
    """Show batch processing results."""
    chat_display.show_batch_summary(total, successes, failures, tokens)
