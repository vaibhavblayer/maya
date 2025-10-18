"\"\"\"Shared tooling functions for Maya CLI chat and commands.\"\"\""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

import click
from click.testing import CliRunner

from maya.ai_tools import DerivedGenerator
from maya.ai_tools.derived import DerivedProblemError
from maya.core import repository, schemas
from maya.core.db import session_scope
MAX_DISPLAY = 50


def tool_get_problems(payload: dict) -> dict:
    limit_value = payload.get("limit")
    show_all = isinstance(limit_value, str) and limit_value.lower() in {"all", "*", "infinite"}
    if not limit_value or (isinstance(limit_value, int) and limit_value <= 0) or show_all:
        desired_limit = None
    else:
        desired_limit = int(limit_value)

    subject_value = payload.get("subject")
    if subject_value:
        try:
            subject_enum = schemas.Subject(subject_value.lower())
        except ValueError as exc:
            raise click.ClickException(f"Unsupported subject: {subject_value}") from exc
    else:
        subject_enum = schemas.Subject.PHYSICS
    topics = payload.get("topics") or []
    if isinstance(topics, str):
        topics = [topics]
    difficulty_min = payload.get("difficulty_min")
    difficulty_max = payload.get("difficulty_max")
    if difficulty_min is not None:
        difficulty_min = int(difficulty_min)
    if difficulty_max is not None:
        difficulty_max = int(difficulty_max)
    order = (payload.get("order") or "created_at_desc").lower()

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        total = repo.count_problems(
            subject=subject_enum,
            topics=topics,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
        )
        if desired_limit is None:
            applied_limit = min(total, MAX_DISPLAY) if total else 0
        else:
            applied_limit = min(desired_limit, MAX_DISPLAY)
        if applied_limit == 0 and total > 0:
            applied_limit = min(total, MAX_DISPLAY)
        raw_records = repo.list_problems(
            subject=subject_enum,
            topics=topics,
            difficulty_min=difficulty_min,
            difficulty_max=difficulty_max,
            limit=applied_limit if applied_limit else None,
            order=order,
            raw=True,
        )

        rows = []
        for problem in raw_records:
            record = repository._to_problem_record(problem)  # type: ignore[attr-defined]
            topics_list = [str(t).strip("'\" []") for t in (record.metadata.topics or []) if str(t).strip()]
            topics_summary = ", ".join(topics_list)
            rows.append(
                {
                    "problem_id": record.problem_id,
                    "subject": record.metadata.subject.value,
                    "chapter": record.metadata.chapter,
                    "topics": topics_list,
                    "topics_summary": topics_summary,
                    "topics_count": len(topics_list),
                    "difficulty": record.metadata.difficulty,
                    "problem_text": record.original_form.problem_text,
                    "type": record.original_form.type.value,
                    "created_at": problem.created_at.isoformat() if problem.created_at else None,
                }
            )

    return {
        "rows": rows,
        "total": total,
        "returned": len(rows),
        "limit": applied_limit if applied_limit else None,
        "truncated": total > len(rows),
    }


def tool_generate_derived(payload: dict) -> dict:
    problem_id = payload.get("problem_id")
    to_type = payload.get("to_type")
    if not problem_id or not to_type:
        raise click.ClickException("problem_id and to_type are required")

    derived_type = schemas.ProblemFormType(to_type)
    use_llm = payload.get("use_llm", True)
    model = payload.get("model", "gpt-5.1-mini")
    status = schemas.DerivedProblemStatus.ACCEPTED if payload.get("review") else schemas.DerivedProblemStatus.DRAFT
    prompt_version = payload.get("prompt_version")
    review_notes = payload.get("review_notes")

    token_usage: dict[str, int] = {}

    if not use_llm or payload.get("payload") is not None:
        payload_data = payload.get("payload")
        if payload_data is None:
            raise click.ClickException("payload object must be provided when use_llm is false")

        derived_payload = schemas.DerivedProblemPayload.model_validate(payload_data)

        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            version = repo.next_derived_version(problem_id, derived_type)
            derived_record = schemas.DerivedProblemRecord(
                derived_type=derived_type,
                status=status,
                version=version,
                prompt_version=prompt_version,
                payload=derived_payload,
                review_notes=review_notes,
            )
            repo.add_derived_problem(problem_id, derived_record)
            session.commit()
        return {"status": "ok", "version": version, "token_usage": token_usage}

    generator = DerivedGenerator(model=model)
    try:
        result = generator.generate(
            problem_id,
            derived_type,
            status=status,
            prompt_version=prompt_version,
            review_notes=review_notes,
        )
    except DerivedProblemError as exc:
        raise click.ClickException(str(exc)) from exc

    token_usage = result.usage
    return {"status": "ok", "version": result.version, "token_usage": token_usage}


def tool_create_dpp(payload: dict) -> dict:
    topics = payload.get("topics") or []
    count = payload.get("count")
    output_path = payload.get("output")
    if not topics or count is None or output_path is None:
        raise click.ClickException("topics, count, and output are required")

    difficulty_max = payload.get("difficulty_max")
    format_value = payload.get("format", "latex").lower()

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        problems = repo.list_problems(
            topics=topics,
            difficulty_max=difficulty_max,
            limit=count,
        )

    if not problems:
        return {"status": "empty", "output_path": None}

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    if format_value == "latex":
        body_lines = ["\\begin{enumerate}"]
        for record in problems:
            body_lines.append(record.original_form.problem_text.strip())
        body_lines.append("\\end{enumerate}")
        content = (
            "\\documentclass{article}\n"
            "\\usepackage{enumitem}\n"
            "\\begin{document}\n"
            f"{'\\n'.join(body_lines)}\n"
            "\\end{document}\n"
        )
        output.write_text(content)
    elif format_value == "json":
        data = [
            {
                "problem_id": record.problem_id,
                "problem_text": record.original_form.problem_text,
                "chapter": record.metadata.chapter,
                "topics": record.metadata.topics,
            }
            for record in problems
        ]
        output.write_text(json.dumps(data, indent=2))
    elif format_value == "pdf":
        raise click.ClickException("PDF output not yet implemented; choose latex or json")
    else:
        raise click.ClickException(f"Unsupported format: {format_value}")

    return {"status": "ok", "output_path": str(output)}


def tool_review_problem(payload: dict) -> dict:
    problem_id = payload.get("problem_id")
    decision = payload.get("decision")
    target = (payload.get("target") or "derived").lower()
    derived_type_value = payload.get("derived_type") or payload.get("to_type")
    version_value = payload.get("version")

    if not problem_id or not decision:
        raise click.ClickException("problem_id and decision are required")
    if target != "derived":
        raise click.ClickException("Only derived target is supported")
    if not derived_type_value:
        raise click.ClickException("derived_type is required for review")

    derived_type = schemas.ProblemFormType(derived_type_value)
    decision_lower = decision.lower()
    if decision_lower not in {"accept", "reject"}:
        raise click.ClickException("decision must be 'accept' or 'reject'")

    status = (
        schemas.DerivedProblemStatus.ACCEPTED
        if decision_lower == "accept"
        else schemas.DerivedProblemStatus.REJECTED
    )

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        updated_version = repo.update_derived_status(problem_id, derived_type, status, version_value)
        session.commit()

    return {"status": "ok", "updated_version": updated_version}


def build_ingest_args(payload: dict) -> list[str]:
    args = ["ingest"]
    if payload.get("image"):
        args.extend(["--image", payload["image"]])
    if payload.get("image_template"):
        args.extend(["--image-template", payload["image_template"]])
    if payload.get("tex"):
        args.extend(["--tex", payload["tex"]])
    if payload.get("tex_template"):
        args.extend(["--tex-template", payload["tex_template"]])
    if payload.get("subject"):
        args.extend(["--subject", payload["subject"]])
    if payload.get("chapter"):
        args.extend(["--chapter", payload["chapter"]])
    for topic in payload.get("topics", []) or []:
        args.extend(["--topic", topic])
    for tag in payload.get("tags", []) or []:
        args.extend(["--tag", tag])
    if payload.get("difficulty") is not None:
        args.extend(["--difficulty", str(payload["difficulty"])])
    if payload.get("padding") is not None:
        args.extend(["--padding", str(payload["padding"])])
    id_template = payload.get("id_template")
    if id_template and id_template.lower() not in {"auto", "default"}:
        args.extend(["--id-template", id_template])
    range_value = payload.get("range")
    if isinstance(range_value, str) and range_value:
        nums = re.findall(r"\d+", range_value)
        if len(nums) >= 2:
            args.extend(["--range", nums[0], nums[1]])
    elif isinstance(range_value, (list, tuple)) and len(range_value) == 2:
        args.extend(["--range", str(range_value[0]), str(range_value[1])])

    if payload.get("generate"):
        for dtype in payload["generate"]:
            args.extend(["--generate", dtype])
    if payload.get("classifier_model"):
        args.extend(["--classifier-model", payload["classifier_model"]])
    if payload.get("classifier_effort"):
        args.extend(["--classifier-effort", payload["classifier_effort"]])
    if payload.get("llm_transcribe"):
        args.append("--llm-transcribe")
    if payload.get("transcribe_model"):
        args.extend(["--transcribe-model", payload["transcribe_model"]])
    return args


def execute_privileged_command(cli, command: repository.models.PrivilegedCommand) -> str:  # type: ignore[attr-defined]
    runner = CliRunner()
    if command.command_name == "ingest":
        args = build_ingest_args(command.payload or {})
        result = runner.invoke(cli, args, catch_exceptions=False)
        if result.exit_code != 0:
            raise click.ClickException(result.output.strip())
        return result.output.strip()
    raise click.ClickException(f"Unsupported privileged command: {command.command_name}")
