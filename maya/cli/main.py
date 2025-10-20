"""Maya CLI - Modern modular interface for AI-powered STEM problem management."""

from __future__ import annotations

import click

# Import modular command groups
from .commands import (
    register_database_commands,
    register_ingestion_commands,
    register_generation_commands,
    register_pipeline_commands,
    register_status_commands,
    register_analytics_commands,
    register_local_commands,
)
from .commands.performance import performance

# Import existing command modules
from .tools_cli import register_tool_command
from .privilege_cli import register_privilege_commands
from .chat_cli import register_chat_command


# ---------------------------------------------------------------------------
# Main CLI group
# ---------------------------------------------------------------------------


@click.group()
@click.option("--verbose", "-v", is_flag=True, default=False, show_default=True, help="Enable verbose output")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style interactions globally")
@click.help_option("-h", "--help")
@click.pass_context
def cli(ctx: click.Context, verbose: bool, chat_mode: bool) -> None:
    """Maya CLI for managing canonical and derived STEM problems.
    
    A modular CLI with enhanced status tracking, real-time progress reporting,
    and chat-style interactions for AI-powered problem management.
    
    Examples:
        maya database init                    # Initialize database
        maya local ingest --generate-latex   # Ingest problems (recommended)
        maya --chat-mode pipeline process     # Process with chat UI
        maya status show --mode smart        # Smart status with suggestions
    """
    # Ensure context object exists
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    ctx.obj['chat_mode'] = chat_mode
    
    if verbose:
        click.secho("🚀 Maya CLI initialized", fg="cyan")


# ---------------------------------------------------------------------------
# Register all command modules
# ---------------------------------------------------------------------------

def setup_cli() -> click.Group:
    """Set up the complete CLI with all command modules."""
    
    # Register modular command groups
    register_database_commands(cli)
    register_ingestion_commands(cli)
    register_generation_commands(cli)
    register_pipeline_commands(cli)
    register_status_commands(cli)
    register_analytics_commands(cli)
    register_local_commands(cli)
    
    # Register performance commands
    cli.add_command(performance)
    
    # Register quick commands for intuitive Git workflows
    from .commands.quick import quick
    cli.add_command(quick)
    
    # Register onboarding commands for new users
    from .commands.onboarding import onboard
    cli.add_command(onboard)
    
    # Register LaTeX editing commands
    from .commands.latex_editor import register_latex_commands
    register_latex_commands(cli)
    
    # Register LaTeX LSP commands
    from .commands.latex_lsp import register_lsp_commands
    register_lsp_commands(cli)
    
    # Register collaboration commands
    from .commands.collaboration import register_collaboration_commands
    register_collaboration_commands(cli)
    
    # Register test commands
    from .commands.test import test
    cli.add_command(test)
    
    # Register existing command modules
    register_tool_command(cli)
    register_privilege_commands(cli, cli)
    register_chat_command(cli)
    
    return cli


# Register commands immediately when module is imported
setup_cli()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    cli()