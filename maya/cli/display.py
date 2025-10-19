"""Rendering helpers for Maya CLI outputs."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from typing import Optional

import click


COLUMN_ALIASES = {
    "id": "problem_id",
    "problem": "problem_text",
    "statement": "problem_text",
    "title": "problem_text",
    "chapter": "chapter",
    "topics": "topics_summary",
    "topics_summary": "topics_summary",
    "topics_count": "topics_count",
    "difficulty": "difficulty",
    "type": "type",
    "created_at": "created_at",
}


def _print_table(rows: list[dict], columns: list[str]) -> None:
    if not rows:
        click.echo("No records found.")
        return
    widths = {col: len(col) for col in columns}
    for row in rows:
        for col in columns:
            value = row.get(col)
            text = ", ".join(value) if isinstance(value, (list, tuple)) else ("" if value is None else str(value))
            widths[col] = max(widths[col], len(text))
    header = " | ".join(col.ljust(widths[col]) for col in columns)
    divider = "-+-".join("-" * widths[col] for col in columns)
    click.echo(header)
    click.echo(divider)
    for row in rows:
        rendered = []
        for col in columns:
            value = row.get(col)
            text = ", ".join(value) if isinstance(value, (list, tuple)) else ("" if value is None else str(value))
            rendered.append(text.ljust(widths[col]))
        click.echo(" | ".join(rendered))


def _resolve_columns(columns: Optional[list[str]], rows: list[dict]) -> list[str]:
    if not rows:
        return []
    available_keys = set()
    for row in rows:
        available_keys.update(row.keys())
    resolved: list[str] = []
    for col in columns or []:
        key = COLUMN_ALIASES.get(col, col)
        if key in available_keys:
            resolved.append(key)
    return resolved


def display_problems(result: dict, mode: str = "table", columns: Optional[list[str]] = None) -> None:
    rows = result.get("rows", []) if isinstance(result, dict) else result
    if mode == "json":
        click.echo(json.dumps(result, indent=2))
        return

    if mode == "meta":
        use_bat = shutil.which("bat") is not None and click.get_text_stream("stdout").isatty()
        for row in rows:
            metadata = {
                "problem_id": row.get("problem_id"),
                "subject": row.get("subject"),
                "chapter": row.get("chapter"),
                "topics": row.get("topics"),
                "difficulty": row.get("difficulty"),
                "type": row.get("type"),
                "created_at": row.get("created_at"),
            }
            text = json.dumps(metadata, indent=2)
            if use_bat:
                try:
                    env = os.environ.copy()
                    env.update({"BAT_PAGER": "", "PAGER": ""})
                    subprocess.run(
                        ["bat", "--language=json", "--style=plain", "--paging=never"],
                        input=text.encode("utf-8"),
                        check=False,
                        env=env,
                    )
                except Exception:
                    click.echo(text)
            else:
                click.echo(text)
            click.echo()
        return

    if mode == "ids":
        if not rows:
            click.echo("No records found.")
            return
        for row in rows:
            click.echo(row.get("problem_id"))
        total = result.get("total") if isinstance(result, dict) else None
        if total is not None and total > len(rows):
            click.secho(f"(Only showing {len(rows)} of {total} problems)", fg="yellow")
        return

    default_cols = ["problem_id", "subject", "chapter", "difficulty", "type", "topics_count", "topics_summary"]
    resolved_columns = _resolve_columns(columns, rows)
    if not resolved_columns:
        resolved_columns = default_cols
    _print_table(rows, resolved_columns)

    if mode in {"table", "full"}:
        use_bat = shutil.which("bat") is not None and click.get_text_stream("stdout").isatty()
        for row in rows:
            click.echo("\n" + "-" * 40)
            click.echo(f"Problem {row.get('problem_id')}")
            click.echo("-" * 40)
            if row.get("topics_summary"):
                click.secho(f"Topics: {row['topics_summary']}", fg="blue")
            if row.get("difficulty") is not None:
                click.secho(f"Difficulty: {row['difficulty']}", fg="blue")
            problem_text = (row.get("problem_text") or "").strip()
            if use_bat and problem_text:
                try:
                    env = os.environ.copy()
                    env.update({"BAT_PAGER": "", "PAGER": ""})
                    subprocess.run(
                        ["bat", "--language=latex", "--style=plain", "--paging=never"],
                        input=problem_text.encode("utf-8"),
                        check=False,
                        env=env,
                    )
                except Exception:
                    click.echo("\n".join("  " + line for line in problem_text.splitlines()))
            else:
                click.echo("\n".join("  " + line for line in problem_text.splitlines()))
            click.echo()

    if isinstance(result, dict):
        total = result.get("total", 0)
        returned = result.get("returned", len(rows))
        if result.get("truncated") and total:
            click.secho(
                f"Showing {returned} of {total} problems. Refine filters or use display='json' for complete export.",
                fg="yellow",
            )


def display_privileged_commands(rows: list[dict]) -> None:
    if not rows:
        click.echo("No privileged commands found.")
        return
    _print_table(rows, ["id", "command", "status", "requested_by", "requested_at", "executed_at"])
