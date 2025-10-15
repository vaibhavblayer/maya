"""Command line entry points for the Maya toolkit."""

from __future__ import annotations

import click

from maya.core.db import get_database_path, init_db, reset_engine


@click.group()
def cli() -> None:
    """Maya CLI for managing canonical and derived STEM problems."""


@cli.command("init-db")
@click.option(
    "--reset-engine",
    "reset_engine_flag",
    is_flag=True,
    help="Reload the database engine before initializing (useful after changing environment variables).",
)
def init_db_command(reset_engine_flag: bool) -> None:
    """Create the Maya database schema if it does not already exist."""
    if reset_engine_flag:
        reset_engine()
    init_db()
    db_path = get_database_path()
    click.secho(f"Database initialized at {db_path}", fg="green")
