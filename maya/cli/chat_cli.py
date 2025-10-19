"""Conversational interface for Maya CLI."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import click
from openai import OpenAIError

from maya.core import repository, schemas
from maya.core.db import session_scope
from maya.cli.display import display_problems
from maya.cli.tool_utils import (
    execute_privileged_command,
    build_ingest_args,
    normalize_ingest_payload,
)
from maya.agentic.agent import invoke_agent_tool

LOG_DIR = Path.home() / ".maya" / "logs"
MAX_HISTORY = 10

PLANNER_PROMPT = """
You are Maya's planner. Convert the conversation into structured tool actions.
Always return strict JSON like {"tool": <tool_name>, "payload": { ... }}.
Valid tools: get_problems, get_derived_problems, generate_derived, generate_variants, create_dpp, review_problem, get_statistics, ingest.

CRITICAL DISTINCTION:
- get_problems: For finding/listing canonical problems (original problems)
- get_derived_problems: For finding derived/generated versions of a specific problem (MCQ, integer, subjective versions)

If user mentions "derived", "variations", "versions", "MCQ version", etc. -> use get_derived_problems
If user wants to find/list original problems -> use get_problems

STATISTICS TOOL:
For database analytics questions like "how many problems", "statistics", "breakdown by subject/topic/difficulty", use get_statistics:
- type: "overview" (general stats), "subjects" (by subject), "topics" (by topic), "difficulty" (by difficulty), "variants" (variant analysis)
- subject: optional filter ("physics", "math", "biology")  
- detailed: true for more details
- limit: max items to return (for topics)

Examples:
- "How many problems?" -> {"tool": "get_statistics", "payload": {"type": "overview"}}
- "Show subject breakdown" -> {"tool": "get_statistics", "payload": {"type": "subjects"}}
- "Physics topics" -> {"tool": "get_statistics", "payload": {"type": "topics", "subject": "physics"}}

GET_DERIVED_PROBLEMS TOOL:
IMPORTANT: When user asks about "derived problems", "variations", "different versions", "MCQ versions", "integer versions" of a problem, use get_derived_problems (NOT get_problems).

Keywords that indicate derived problems:
- "derived problems", "derived versions", "variations", "variants"
- "MCQ version", "integer version", "subjective version"
- "different formats", "other types", "alternative forms"
- "generated from", "based on", "versions of"

For questions about derived problems for a specific canonical problem, use get_derived_problems:
- problem_id: required canonical problem ID (or use base_problem_ref for references)
- status: optional filter ("draft", "accepted", "rejected")

Problem references (use base_problem_ref instead of problem_id):
- "most_recent_fetched" for the last problem shown (requires previous get_problems call)
- "first_recent_fetched" for the first problem in last results
- specific problem ID like "phy_123"

Examples:
- "Show derived problems for phy_123" -> {"tool": "get_derived_problems", "payload": {"problem_id": "phy_123"}}
- "What derived problems exist for the last problem?" -> {"tool": "get_derived_problems", "payload": {"base_problem_ref": "most_recent_fetched"}}
- "Show me all derived problems of last submitted problem" -> {"tool": "get_derived_problems", "payload": {"base_problem_ref": "most_recent_fetched"}}
- "What variations exist for this problem?" -> {"tool": "get_derived_problems", "payload": {"base_problem_ref": "most_recent_fetched"}}
- "Show MCQ versions of the first problem" -> {"tool": "get_derived_problems", "payload": {"base_problem_ref": "first_recent_fetched"}}

If the user requests an ingest or other privileged action, return tool 'ingest' with the appropriate payload; the assistant will handle confirmation/queueing.
Defaults you may assume when the user does not specify:
  - subject: "physics"
  - limit: 5
  - order: newest first (created_at desc)
  - topics: [] (no filter)
Only ask for clarification if an essential field is truly missing.
If the user says "last N" interpret as limit N with newest order.
Carry conversation context when generating payloads.
If user greets, respond with {"tool": "noop", "message": "..."}.
For ingest you may include keys image, tex, subject, chapter, topics (array), tags (array), difficulty (int), id_template, generate (array).
For get_problems you may include optional fields display (table/json/meta/ids) and columns (array of column names).
For generate_derived include problem_id (or base_problem_ref), to_type, and any optional keys like use_llm, model, review, prompt_version.

VALID DERIVED TYPES (to_type):
- "mcq_single" (single correct MCQ)
- "mcq_multi" (multiple correct MCQ)  
- "integer_type" (integer answer)
- "subjective_type" (descriptive answer)
- "match_type" (column matching)
- "assertion_reason" (assertion-reason format)

Examples:
- "Generate MCQ single for phy_123" -> {"tool": "generate_derived", "payload": {"problem_id": "phy_123", "to_type": "mcq_single"}}
- "Create integer version with high accuracy" -> {"tool": "generate_derived", "payload": {"base_problem_ref": "most_recent_fetched", "to_type": "integer_type", "model": "gpt-5", "review": true}}
For generate_variants include problem_id (or base_problem_ref), variant_strategy (data_change/context_change/concept_change/context_and_data/concept_calculus), variant_count (default 1, prefer <=5 unless the user insists), and optional keys notes/model/id_template.
For ingest, when the user provides file paths with digits (e.g. Problem_1.png), convert them to image_template/tex_template by replacing digits with {n} and infer range when start/end numbers are mentioned.
When the user references "the last problem" or similar, set "base_problem_ref": "most_recent_fetched" instead of repeating the ID.
Ensure payloads match manifest schemas and reuse context gathered earlier.
"""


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
        from .commands.database import _ensure_engine  # lazy import to avoid circular
        from maya.core.db import init_db as _init_db

        _ensure_engine(reset_engine_flag)
        _init_db()

        try:
            from openai import OpenAI
            client = OpenAI()
        except OpenAIError as exc:
            raise click.ClickException("OpenAI API key missing; set OPENAI_API_KEY before using chat.") from exc

        click.secho("Maya chat ready. Type 'exit' to quit.", fg="green")
        history: list[dict] = []
        last_problem_ids: List[str] = []
        pending_question: Optional[str] = None
        pending_privileged: Optional[dict] = None
        last_user_message: str = ""

        def _apply_problem_reference(payload_for_tool: dict) -> bool:
            base_ref = payload_for_tool.pop("base_problem_ref", None)
            if not base_ref:
                return True
            if base_ref == "most_recent_fetched":
                if last_problem_ids:
                    payload_for_tool.setdefault("problem_id", last_problem_ids[0])
                    return True
                click.secho("No previously fetched problems available. Please run 'get problems' first to fetch some problems.", fg="yellow")
                return False
            if base_ref in last_problem_ids:
                payload_for_tool.setdefault("problem_id", base_ref)
                return True
            click.secho("I couldn't identify the referenced problem. Please specify a problem ID.", fg="yellow")
            return False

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
                    command_line = None
                    if command_name == "ingest":
                        cmd_args = build_ingest_args(command_payload)
                        command_line = "maya " + " ".join(cmd_args)
                        click.secho(click.style("<", fg="bright_cyan") + f" Command: {command_line}", fg="cyan")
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
                        if command_line:
                            click.secho(click.style("<", fg="bright_red") + f" Command failed: {command_line}", fg="red")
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
            history[:] = history[-MAX_HISTORY:]

            response = client.responses.create(
                model=model,
                input=[{"role": "developer", "content": [{"type": "input_text", "text": PLANNER_PROMPT}]}] + history,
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
            history[:] = history[-MAX_HISTORY:]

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
                payload_for_ingest = normalize_ingest_payload(payload_data, last_user_message)
                if not any(payload_for_ingest.get(key) for key in ("image", "tex", "image_template", "tex_template")):
                    click.secho(
                        click.style("<", fg="bright_cyan")
                        + " Please specify image/tex paths or templates before ingestion.",
                        fg="cyan",
                    )
                    _log_chat_event("ingest_missing_inputs", {"payload": payload_data})
                    continue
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
                    result = invoke_agent_tool("get_problems", payload_for_tool)
                    display_problems(result, mode=display_mode or "table", columns=display_columns)
                    last_problem_ids = [row.get("problem_id") for row in result.get("rows", []) if row.get("problem_id")]
                elif tool_name == "get_derived_problems":
                    payload_for_tool = dict(payload_data)
                    if not _apply_problem_reference(payload_for_tool):
                        continue
                    if "problem_id" not in payload_for_tool:
                        click.secho("Please specify which problem to use (problem_id).", fg="yellow")
                        continue
                    
                    result = invoke_agent_tool("get_derived_problems", payload_for_tool)
                    if result.get("rows"):
                        click.secho(f"\nDerived problems for {result.get('canonical_id')}:", fg="cyan", bold=True)
                        click.secho(f"Subject: {result.get('canonical_subject')}, Chapter: {result.get('canonical_chapter')}", fg="blue")
                        
                        # Display derived problems in a table
                        derived_columns = ["derived_type", "version", "status", "stem", "answer", "has_solution"]
                        display_problems({"rows": result.get("rows", [])}, mode="table", columns=derived_columns)
                    else:
                        click.secho(f"No derived problems found for {payload_for_tool.get('problem_id')}", fg="yellow")
                elif tool_name == "generate_derived":
                    payload_for_tool = dict(payload_data)
                    if not _apply_problem_reference(payload_for_tool):
                        continue
                    if "problem_id" not in payload_for_tool:
                        click.secho("Please specify which problem to use (problem_id).", fg="yellow")
                        continue
                    result = invoke_agent_tool("generate_derived", payload_for_tool)
                    click.echo(json.dumps(result, indent=2))
                elif tool_name == "generate_variants":
                    payload_for_tool = dict(payload_data)
                    if not _apply_problem_reference(payload_for_tool):
                        continue
                    if "problem_id" not in payload_for_tool:
                        click.secho("Please specify which problem to use (problem_id).", fg="yellow")
                        continue
                    result = invoke_agent_tool("generate_variants", payload_for_tool)
                    click.echo(json.dumps(result, indent=2))
                    new_ids = [
                        entry.get("problem_id")
                        for entry in result.get("generated", [])
                        if isinstance(entry, dict) and entry.get("problem_id")
                    ]
                    if new_ids:
                        last_problem_ids = new_ids + last_problem_ids
                elif tool_name == "create_dpp":
                    result = invoke_agent_tool("create_dpp", payload_data)
                    click.echo(json.dumps(result, indent=2))
                elif tool_name == "review_problem":
                    result = invoke_agent_tool("review_problem", payload_data)
                    click.echo(json.dumps(result, indent=2))
                elif tool_name == "get_statistics":
                    result = invoke_agent_tool("get_statistics", payload_data)
                    if result.get("status") == "ok":
                        # Pretty print statistics
                        stat_type = result.get("type", "unknown")
                        data = result.get("data", {})
                        
                        if stat_type == "overview":
                            click.secho("📊 Database Overview", fg="cyan", bold=True)
                            click.echo(f"Total Problems: {data.get('total_problems', 0)}")
                            click.echo(f"Derived Problems: {data.get('derived_problems', 0)}")
                            click.echo(f"Variants: {data.get('variants', 0)}")
                            
                            subjects = data.get('subjects', {})
                            if subjects:
                                click.echo("\nBy Subject:")
                                for subject, count in subjects.items():
                                    click.echo(f"  {subject.title()}: {count}")
                                    
                        elif stat_type == "subjects":
                            click.secho("📚 Subject Breakdown", fg="cyan", bold=True)
                            for subject, stats in data.items():
                                click.echo(f"\n{subject.title()}:")
                                click.echo(f"  Total: {stats.get('total', 0)}")
                                click.echo(f"  Derived: {stats.get('derived_problems', 0)}")
                                diff_dist = stats.get('difficulty_distribution', {})
                                if diff_dist:
                                    click.echo(f"  Difficulty: Easy: {diff_dist.get(1, 0)}, Medium: {diff_dist.get(2, 0)}, Hard: {diff_dist.get(3, 0)}")
                                    
                        elif stat_type == "topics":
                            click.secho("🏷️ Topic Analysis", fg="cyan", bold=True)
                            for topic, info in data.items():
                                count = info.get('count', 0) if isinstance(info, dict) else info
                                click.echo(f"  {topic}: {count}")
                                
                        elif stat_type == "difficulty":
                            click.secho("📈 Difficulty Distribution", fg="cyan", bold=True)
                            dist = data.get('difficulty_distribution', {})
                            click.echo(f"Easy (1): {dist.get(1, 0)}")
                            click.echo(f"Medium (2): {dist.get(2, 0)}")
                            click.echo(f"Hard (3): {dist.get(3, 0)}")
                            without = data.get('without_difficulty', 0)
                            if without > 0:
                                click.echo(f"No difficulty set: {without}")
                                
                        elif stat_type == "variants":
                            click.secho("🔄 Variant Analysis", fg="cyan", bold=True)
                            click.echo(f"Total Variants: {data.get('total_variants', 0)}")
                            click.echo(f"Problems with Variants: {data.get('problems_with_variants', 0)}")
                            
                        else:
                            click.echo(json.dumps(result, indent=2))
                    else:
                        click.secho(f"Statistics error: {result.get('message', 'Unknown error')}", fg="red")
                else:
                    click.secho(f"Planner selected unsupported tool: {tool_name}", fg="red")
                    continue
            except click.ClickException as exc:
                click.secho(f"Tool execution error: {exc}", fg="red")
            except Exception as exc:  # noqa: BLE001
                click.secho(f"Unexpected error: {exc}", fg="red")
