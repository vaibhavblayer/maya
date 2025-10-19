"""Tool command registration."""

from __future__ import annotations

import json
from typing import Optional

import click

from .display import display_problems
from .tool_utils import (
    tool_create_dpp,
    tool_generate_derived,
    tool_generate_variants,
    tool_get_problems,
    tool_get_statistics,
    tool_review_problem,
)


def register_tool_command(cli):
    @cli.command(
        "tool",
        help=(
            "Execute one of Maya's manifest tools. TOOL_NAME must be one of: "
            "get_problems, generate_derived, create_dpp, review_problem, "
            "generate_variants, get_statistics. "
            "Provide JSON input via stdin or --input."
        ),
    )
    @click.argument("tool_name")
    @click.option("--input", "input_file", type=click.File("r"), default="-")
    @click.option("--json/--no-json", "json_mode", default=False, help="Emit JSON output (default table/text for CLI).")
    def tool_command(tool_name: str, input_file, json_mode: bool) -> None:
        try:
            payload = json.load(input_file)
        except json.JSONDecodeError as exc:
            raise click.ClickException(f"Invalid JSON input: {exc}") from exc

        name = tool_name.lower()
        display_mode = None
        display_columns = None
        if name == "get_problems":
            if isinstance(payload, dict):
                display_mode = payload.pop("display", None)
                columns_value = payload.pop("columns", None)
                if isinstance(columns_value, str):
                    display_columns = [col.strip() for col in columns_value.split(",") if col.strip()]
                elif isinstance(columns_value, list):
                    display_columns = [str(col) for col in columns_value]
            result = tool_get_problems(payload)
        elif name == "generate_derived":
            result = tool_generate_derived(payload)
        elif name == "create_dpp":
            result = tool_create_dpp(payload)
        elif name == "review_problem":
            result = tool_review_problem(payload)
        elif name == "generate_variants":
            result = tool_generate_variants(payload)
        elif name == "get_statistics":
            result = tool_get_statistics(payload)
        else:
            raise click.ClickException(f"Unknown tool: {tool_name}")

        if name == "get_problems":
            if json_mode or (display_mode and display_mode.lower() == "json"):
                click.echo(json.dumps(result, indent=2))
            else:
                display_problems(result, mode=display_mode or "table", columns=display_columns)
            return

        if json_mode:
            click.echo(json.dumps(result, indent=2))
            return

        if isinstance(result, dict):
            for key, value in result.items():
                click.echo(f"{key}: {value}")
        else:
            click.echo(result)
