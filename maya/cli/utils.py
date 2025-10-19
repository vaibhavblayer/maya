"""
Common utilities for Maya CLI commands.
Consolidates repeated patterns across CLI modules.
"""

from typing import Optional
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from maya.core.db import configure_engine, init_db as _init_db
from .commands.status import get_status_tracker, StatusTracker


# Shared console instance
_console: Optional[Console] = None


def setup_database(reset_engine: bool = False) -> None:
    """
    Unified database setup for all CLI commands.
    
    Args:
        reset_engine: Whether to reset the database engine
    """
    if reset_engine:
        from maya.cli.commands.database import _ensure_engine
        _ensure_engine(True)
    else:
        configure_engine()
    _init_db()


def get_console() -> Console:
    """Get shared console instance for consistent output."""
    global _console
    if _console is None:
        _console = Console()
    return _console


def get_tracker() -> StatusTracker:
    """Get shared status tracker instance."""
    return get_status_tracker()


def create_progress() -> Progress:
    """Create standardized progress display."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=get_console()
    )


def create_simple_progress() -> Progress:
    """Create simple progress display without bar."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=get_console()
    )


class CLIContext:
    """
    Shared context for CLI commands with common setup.
    
    Usage:
        with CLIContext(reset_engine=True, chat_mode=True) as ctx:
            ctx.console.print("Hello!")
            ctx.tracker.update_stats(...)
    """
    
    def __init__(self, reset_engine: bool = False, chat_mode: bool = False):
        self.reset_engine = reset_engine
        self.chat_mode = chat_mode
        self.console = get_console()
        self.tracker = get_tracker()
        
    def __enter__(self):
        """Setup database and return context."""
        setup_database(self.reset_engine)
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Cleanup if needed."""
        pass
    
    def print_header(self, title: str, emoji: str = "🚀") -> None:
        """Print standardized command header."""
        if self.chat_mode:
            self.console.print(f"{emoji} [bold cyan]{title}[/bold cyan]")
        else:
            self.console.print(f"{emoji} {title}", style="cyan bold")
    
    def print_success(self, message: str) -> None:
        """Print success message."""
        if self.chat_mode:
            self.console.print(f"✅ [green]{message}[/green]")
        else:
            self.console.print(f"✅ {message}", style="green")
    
    def print_error(self, message: str) -> None:
        """Print error message."""
        if self.chat_mode:
            self.console.print(f"❌ [red]{message}[/red]")
        else:
            self.console.print(f"❌ {message}", style="red")
    
    def print_info(self, message: str) -> None:
        """Print info message."""
        if self.chat_mode:
            self.console.print(f"ℹ️ [blue]{message}[/blue]")
        else:
            self.console.print(f"ℹ️ {message}", style="blue")


# Backward compatibility functions
def setup_command_context(reset_engine: bool = False, chat_mode: bool = False) -> tuple[Console, StatusTracker]:
    """
    Legacy function for backward compatibility.
    Returns console and tracker after setting up database.
    """
    setup_database(reset_engine)
    return get_console(), get_tracker()