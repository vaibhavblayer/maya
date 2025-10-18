"""Conversational interface for Maya CLI."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import click
import re
from openai import OpenAIError

from maya.core import repository, schemas
from maya.core.db import session_scope
from maya.cli.display import display_problems
from maya.cli.tool_utils import (
    tool_create_dpp,
    tool_generate_derived,
    tool_get_problems,
    tool_review_problem,
    execute_privileged_command,
    build_ingest_args,
)

LOG_DIR = Path.home() / ".maya" / "logs"


def _log_chat_event(event_type: str, data: dict) -> None:
    entry = {
        "time": datetime.now(timezone.utc).isoformat(),
        "event": event_type,
        "data": data,
    }
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        with (LOG_DIR / "chat.log").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
    except Exception:
        pass


def register_chat_command(cli):
    @cli.command(
        "chat",
        help=(
            "Conversational interface that maps natural language requests to Maya tools. "
            "Powered by an OpenAI planner. Type 'exit' to leave."
        ),
    )
    @click.option("--model", default="gpt-5-mini", show_default=True, help="OpenAI model used for instruction planning.")
    @click.option("--reset-engine", "reset_engine_flag", is_flag=True, help="Reload engine before starting conversation.")
    def chat(model: str, reset_engine_flag: bool) -> None:
        from .main import _ensure_engine  # lazy import to avoid circular
        from maya.core.db import init_db as _init_db

        _ensure_engine(reset_engine_flag)
        _init_db()

        try:
            from maya.cli.main import OpenAI
            client = OpenAI()
        except OpenAIError as exc:
            raise click.ClickException("OpenAI API key missing; set OPENAI_API_KEY before using chat.") from exc

        planner_prompt = (
            "You are Maya's planner. Convert the conversation into structured tool actions.\n"
            'Always return strict JSON like {"tool": <tool_name>, "payload": { ... }}.\n'
            "Valid tools: get_problems, generate_derived, create_dpp, review_problem, ingest.\n"
            "If the user requests an ingest or other privileged action, return tool 'ingest' with the appropriate payload; the assistant will handle confirmation/queueing.\n"
            "Defaults you may assume when the user does not specify:\n"
            '  - subject: "physics"\n'
            "  - limit: 5\n"
            "  - order: newest first (created_at desc)\n"
            "  - topics: [] (no filter)\n"
            "Only ask for clarification if an essential field is truly missing.\n"
            'If the user says "last N" interpret as limit N with newest order.\n'
            "Carry conversation context when generating payloads.\n"
            'If user greets, respond with {"tool": "noop", "message": "..."}.\n'
            "For ingest you may include keys image, tex, subject, chapter, topics (array), tags (array), difficulty (int), id_template, generate (array).\n"
            "For get_problems you may include optional fields display (table/json/meta/ids) and columns (array of column names).\n"
            "Ensure payloads match manifest schemas and use previous user answers when available."
        )

        click.secho("Maya chat ready. Type 'exit' to quit.", fg="green")
        history: list[dict] = []
        last_problem_ids: List[str] = []
        pending_question: Optional[str] = None
        pending_privileged: Optional[dict] = None
        last_user_message: str = ""

        while True:
            try:
                if pending_question:
                    click.secho(click.style("[Clarify]", fg="yellow") + f" {pending_question}", fg="yellow")
                if pending_privileged:
                    click.secho(click.style("[Confirm]", fg="yellow") + " Queue privileged action? (yes/no)", fg="yellow")
                prompt_label = click.style(">", fg="bright_yellow") + " "
                user_message = click.prompt(prompt_label, prompt_suffix="", show_default=False)
            except (EOFError, KeyboardInterrupt):
                click.echo()
                break

            stripped = user_message.strip()
            last_user_message = stripped
            if stripped.lower() in {"exit", "quit"} and not pending_question and not pending_privileged:
                break
            if not stripped:
                continue

            if pending_privileged:
                decision = stripped.lower()
                command_payload = pending_privileged["payload"]
                command_name = pending_privileged["command"]
                if decision in {"yes", "y"}:
                    with session_scope() as session:
                        repo = repository.ProblemRepository(session)
                        record = repo.create_privileged_command(
                            schemas.PrivilegedCommandRecord(
                                command_name=command_name,
                                payload=command_payload,
                                requested_by="chat",
                            )
                        )
                        session.commit()
                    _log_chat_event(
                        "privileged_queued",
                        {"command": command_name, "payload": command_payload, "id": record.id},
                    )
                    try:
                        output = execute_privileged_command(cli, record)
                        with session_scope() as session:
                            repo = repository.ProblemRepository(session)
                            repo.mark_privileged_executed(record.id, result=output[:1000])
                            session.commit()
                        if output:
                            click.echo(output)
                        click.secho(click.style("<", fg="bright_cyan") + " Privileged action completed.", fg="cyan")
                    except click.ClickException as exc:
                        with session_scope() as session:
                            repo = repository.ProblemRepository(session)
                            repo.mark_privileged_executed(record.id, error=str(exc))
                            session.commit()
                        click.secho(click.style("<", fg="bright_red") + f" Failed: {exc}", fg="red")
                else:
                    click.secho("Privileged command discarded.", fg="yellow")
                    _log_chat_event("privileged_discarded", {"command": command_name})
                pending_privileged = None
                pending_question = None
                continue

            pending_question = None
            _log_chat_event("user_message", {"message": user_message})
            history.append({"role": "user", "content": [{"type": "input_text", "text": user_message}]})
            history[:] = history[-10:]

            response = client.responses.create(
                model=model,
                input=[{"role": "developer", "content": [{"type": "input_text", "text": planner_prompt}]}] + history,
                text={"format": {"type": "text"}},
                stream=False,
                store=False,
            )

            planner_raw = response.output_text if hasattr(response, "output_text") else ""
            if not planner_raw:
                planner_raw = json.dumps({"tool": "noop", "message": "I'm not sure how to respond."})
            try:
                planner_output = json.loads(planner_raw)
            except json.JSONDecodeError:
                click.secho("Planner returned unparseable response; please rephrase.", fg="red")
                continue

            tool_name = (planner_output.get("tool") or "").lower()
            payload_data = planner_output.get("payload") or {}

            _log_chat_event("planner_output", {"tool": tool_name, "payload": payload_data, "raw": planner_raw})
            history.append({"role": "assistant", "content": [{"type": "output_text", "text": planner_raw}]})
            history[:] = history[-10:]

            if tool_name == "noop":
                message = planner_output.get("message", "Okay.")
                click.secho(click.style("<", fg="bright_cyan") + f" {message}", fg="cyan")
                continue

            if tool_name == "clarify":
                question = planner_output.get("question", "Could you provide more details?")
                click.secho(click.style("[CLI Planner]", fg="magenta") + f": {question}", fg="yellow")
                pending_question = question
                continue

            if tool_name == "ingest":
                payload_for_ingest = dict(payload_data)
                if not any(payload_for_ingest.get(key) for key in ("image", "tex", "image_template", "tex_template")):
                    click.secho(
                        click.style("<", fg="bright_cyan")
                        + " Please specify image/tex paths or templates before ingestion.",
                        fg="cyan",
                    )
                    _log_chat_event("ingest_missing_inputs", {"payload": payload_data})
                    continue
                message_digits = re.findall(r"\d+", last_user_message)
                if payload_for_ingest.get("image"):
                    image_path = payload_for_ingest["image"]
                    template = re.sub(r"\d+", "{n}", image_path)
                    if template != image_path:
                        payload_for_ingest.setdefault("image_template", template)
                        payload_for_ingest.pop("image", None)
                        match = re.search(r"(\d+)", image_path)
                        if match:
                            payload_for_ingest.setdefault("padding", len(match.group(1)))
                if payload_for_ingest.get("tex"):
                    tex_path = payload_for_ingest["tex"]
                    template = re.sub(r"\d+", "{n}", tex_path)
                    if template != tex_path:
                        payload_for_ingest.setdefault("tex_template", template)
                        payload_for_ingest.pop("tex", None)
                        match = re.search(r"(\d+)", tex_path)
                        if match:
                            payload_for_ingest.setdefault("padding", len(match.group(1)))
                if not payload_for_ingest.get("range") and len(message_digits) >= 2:
                    payload_for_ingest["range"] = [message_digits[0], message_digits[1]]
                pending_privileged = {"command": "ingest", "payload": payload_for_ingest}
                click.secho(
                    "Privileged action detected (ingest). Awaiting confirmation to queue for approval.",
                    fg="yellow",
                )
                _log_chat_event("privileged_prompt", {"command": "ingest", "payload": payload_for_ingest})
                continue

            click.secho(click.style("[CLI Planner]", fg="magenta") + f" (model {model}) -> {json.dumps(payload_data)}", fg="cyan")

            try:
                if tool_name == "get_problems":
                    display_mode = planner_output.get("display")
                    columns_hint = planner_output.get("columns")
                    payload_for_tool = dict(payload_data)
                    display_mode = payload_for_tool.pop("display", display_mode)
                    columns_value = payload_for_tool.pop("columns", columns_hint)
                    display_columns: Optional[list[str]] = None
                    if isinstance(columns_value, str):
                        display_columns = [col.strip() for col in columns_value.split(",") if col.strip()]
                    elif isinstance(columns_value, list):
                        display_columns = [str(col) for col in columns_value]
                    result = tool_get_problems(payload_for_tool)
                    display_problems(result, mode=display_mode or "table", columns=display_columns)
                    last_problem_ids = [row.get("problem_id") for row in result.get("rows", []) if row.get("problem_id")]
                elif tool_name == "generate_derived":
                    payload_for_tool = dict(payload_data)
                    base_ref = payload_for_tool.pop("base_problem_ref", None)
                    if base_ref == "most_recent_fetched" and last_problem_ids:
                        payload_for_tool.setdefault("problem_id", last_problem_ids[0])
                    elif base_ref and base_ref in last_problem_ids:
                        payload_for_tool.setdefault("problem_id", base_ref)
                    elif base_ref and base_ref not in last_problem_ids:
                        click.secho("I couldn't identify the referenced problem. Please specify a problem ID.", fg="yellow")
                        continue
                    if "problem_id" not in payload_for_tool:
                        click.secho("Please specify which problem to use (problem_id).", fg="yellow")
                        continue
                    result = tool_generate_derived(payload_for_tool)
                    click.echo(json.dumps(result, indent=2))
                elif tool_name == "create_dpp":
                    result = tool_create_dpp(payload_data)
                    click.echo(json.dumps(result, indent=2))
                elif tool_name == "review_problem":
                    result = tool_review_problem(payload_data)
                    click.echo(json.dumps(result, indent=2))
                else:
                    click.secho(f"Planner selected unsupported tool: {tool_name}", fg="red")
                    continue
            except click.ClickException as exc:
                click.secho(f"Tool execution error: {exc}", fg="red")
            except Exception as exc:  # noqa: BLE001
                click.secho(f"Unexpected error: {exc}", fg="red")
