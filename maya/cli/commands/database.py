"""Database management commands."""

import click
# Database commands are deprecated in Git-based storage


def _ensure_engine(reset_flag: bool) -> None:
    """Ensure database engine is configured."""
    if reset_flag:
        reset_engine()
    else:
        configure_engine()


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
    """Create the Maya database schema if it does not already exist."""
    _ensure_engine(reset_engine_flag)
    _init_db()
    db_path = get_database_path()
    click.secho(f"✅ Database initialized at {db_path}", fg="green")


@database.command("status")
@click.help_option("-h", "--help")
def database_status() -> None:
    """Show database connection and schema status."""
    try:
        configure_engine()
        db_path = get_database_path()
        click.secho(f"📊 Database Status", fg="cyan", bold=True)
        click.echo(f"📁 Path: {db_path}")
        
        # Check if database exists and is accessible
        from maya.core.db import session_scope
        from maya.core import repository
        
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            problem_count = repo.count_problems()
            click.echo(f"📚 Problems: {problem_count}")
            
        click.secho("✅ Database is accessible", fg="green")
        
    except Exception as e:
        click.secho(f"❌ Database error: {e}", fg="red")


def register_database_commands(cli_group: click.Group) -> None:
    """Register database commands with the main CLI group."""
    cli_group.add_command(database)