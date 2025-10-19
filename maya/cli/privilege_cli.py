"""Privileged command management CLI."""

from __future__ import annotations

import click

from maya.core import repository, schemas
# Removed SQLite dependency - using Git-based storage

from .display import display_privileged_commands
from .tool_utils import execute_privileged_command


def register_privilege_commands(cli, root_cli):
    @cli.group()
    def privilege() -> None:
        """Manage privileged command queue."""

    @privilege.command("list")
    @click.option("--status", type=str, help="Filter by status (pending/approved/executed/failed)")
    def privilege_list(status: str | None) -> None:
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            commands = repo.list_privileged_commands(status)
        rows = []
        for cmd in commands:
            rows.append(
                {
                    "id": cmd.id,
                    "command": cmd.command_name,
                    "status": cmd.status,
                    "requested_by": cmd.requested_by,
                    "requested_at": cmd.requested_at.isoformat() if cmd.requested_at else None,
                    "executed_at": cmd.executed_at.isoformat() if cmd.executed_at else None,
                }
            )
        display_privileged_commands(rows)

    @privilege.command("approve")
    @click.argument("command_id", type=int)
    @click.option("--actor", default="cli", help="Name of approver")
    @click.option("--note", default="", help="Optional note")
    def privilege_approve(command_id: int, actor: str, note: str) -> None:
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            repo.update_privileged_status(command_id, "approved", actor=actor, note=note)
            session.commit()
        click.secho(f"Privileged command {command_id} approved.", fg="green")

    @privilege.command("reject")
    @click.argument("command_id", type=int)
    @click.option("--actor", default="cli", help="Name of approver")
    @click.option("--note", default="", help="Optional note")
    def privilege_reject(command_id: int, actor: str, note: str) -> None:
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            repo.update_privileged_status(command_id, "rejected", actor=actor, note=note)
            session.commit()
        click.secho(f"Privileged command {command_id} rejected.", fg="yellow")

    @privilege.command("run")
    @click.argument("command_id", type=int)
    def privilege_run(command_id: int) -> None:
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            cmd = repo.get_privileged_command(command_id)
        try:
            output = execute_privileged_command(root_cli, cmd)
            with session_scope() as session:
                repo = repository.ProblemRepository(session)
                repo.mark_privileged_executed(command_id, result=output[:1000])
                session.commit()
            click.echo(output)
        except click.ClickException as exc:
            with session_scope() as session:
                repo = repository.ProblemRepository(session)
                repo.mark_privileged_executed(command_id, error=str(exc))
                session.commit()
            raise
