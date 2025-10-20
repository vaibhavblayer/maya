"""Database management commands."""

import click
# Database commands are deprecated in Git-based storage


def _ensure_engine(reset_flag: bool) -> None:
    """Deprecated: Database engine configuration no longer needed with Git-based storage."""
    # No-op: Git-based storage doesn't require database engine
    pass


@click.group()
@click.help_option("-h", "--help")
def database() -> None:
    """Database management commands (DEPRECATED).
    
    These commands are deprecated in favor of Git-based storage.
    Use 'maya local init' to initialize a Git-based Maya repository.
    
    Examples:
        maya local init                       # Initialize Git repository
        maya local status                     # Check repository status
    """


@database.command("init")
@click.option(
    "--reset-engine",
    "reset_engine_flag",
    is_flag=True,
    default=False,
    show_default=True,
    help="Reload the database engine before initializing.",
)
@click.help_option("-h", "--help")
def init_db_command(reset_engine_flag: bool) -> None:
    """Deprecated: Database initialization is no longer needed with Git-based storage."""
    click.secho("⚠️  Database commands are deprecated. Use 'maya local init' for Git-based storage.", fg="yellow")
    click.secho("✅ Git-based storage requires no database initialization", fg="green")


@database.command("status")
@click.help_option("-h", "--help")
def database_status() -> None:
    """Show Git repository status (database commands are deprecated)."""
    try:
        click.secho(f"📊 Repository Status (Git-based)", fg="cyan", bold=True)
        
        # Check if Git repository exists and is accessible
        from maya.core import repository
        
        repo = repository.ProblemRepository()
        problem_count = repo.count_problems()
        click.echo(f"📚 Problems: {problem_count}")
            
        click.secho("✅ Git repository is accessible", fg="green")
        click.secho("ℹ️  Use 'maya local status' for detailed Git status", fg="blue")
        
    except Exception as e:
        click.secho(f"❌ Repository error: {e}", fg="red")
        click.secho("💡 Try 'maya local init' to initialize a Git repository", fg="blue")


def register_database_commands(cli_group: click.Group) -> None:
    """Register database commands with the main CLI group."""
    cli_group.add_command(database)