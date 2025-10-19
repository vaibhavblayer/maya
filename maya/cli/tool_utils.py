"\"\"\"Shared tooling functions for Maya CLI chat and commands.\"\"\""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

import click
from click.testing import CliRunner

from maya.ai_tools import DerivedGenerator, VariantGenerator, VariantGenerationError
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


def tool_get_derived_problems(payload: dict) -> dict:
    """Get derived problems for a canonical problem."""
    problem_id = payload.get("problem_id")
    if not problem_id:
        raise click.ClickException("problem_id is required")
    
    status_filter = payload.get("status")
    status_enum = None
    if status_filter:
        try:
            status_enum = schemas.DerivedProblemStatus(status_filter.lower())
        except ValueError as exc:
            raise click.ClickException(f"Invalid status: {status_filter}") from exc
    
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        
        # Check if canonical problem exists
        try:
            canonical = repo.get_problem(problem_id)
        except repository.ProblemNotFoundError as exc:
            raise click.ClickException(f"Problem {problem_id} not found") from exc
        
        # Get derived problems
        derived_problems = repo.list_derived_problems(problem_id, status_enum)
        
        rows = []
        for derived in derived_problems:
            # Parse the payload to get problem content
            payload_data = derived.payload if hasattr(derived, 'payload') and derived.payload else {}
            
            # Handle different payload structures
            stem_text = (
                payload_data.get("stem") or 
                payload_data.get("question_text") or 
                payload_data.get("problem_text") or 
                ""
            )
            
            answer_text = (
                payload_data.get("answer") or 
                payload_data.get("correct_answer") or 
                payload_data.get("solution_value") or 
                ""
            )
            
            # Truncate stem for display
            display_stem = stem_text[:100] + "..." if len(stem_text) > 100 else stem_text
            
            rows.append({
                "problem_id": problem_id,
                "derived_type": derived.derived_type or "",
                "version": derived.version,
                "status": derived.status or "unknown",
                "created_at": derived.created_at.isoformat() if derived.created_at else "",
                "stem": display_stem,
                "answer": str(answer_text) if answer_text else "",
                "has_solution": bool(payload_data.get("solution")),
                "prompt_version": derived.prompt_version or ""
            })
    
    return {
        "canonical_id": problem_id,
        "canonical_subject": canonical.metadata.subject.value if canonical else "unknown",
        "canonical_chapter": canonical.metadata.chapter or "unknown" if canonical else "unknown",
        "rows": rows,
        "total": len(rows),
        "returned": len(rows)
    }


def tool_generate_derived(payload: dict) -> dict:
    problem_id = payload.get("problem_id")
    to_type = payload.get("to_type")
    if not problem_id or not to_type:
        raise click.ClickException("problem_id and to_type are required")

    derived_type = schemas.ProblemFormType(to_type)
    use_llm = payload.get("use_llm", True)
    model = payload.get("model", "gpt-5-mini")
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
    topics_raw = payload.get("topics")
    if isinstance(topics_raw, str):
        topics = [topics_raw]
    elif topics_raw is None:
        topics = []
    else:
        topics = [str(item) for item in topics_raw]

    count_value = payload.get("count")
    try:
        count = int(count_value) if count_value is not None else 5
    except (TypeError, ValueError):
        count = 5
    if count <= 0:
        count = 5

    output_path = payload.get("output")
    difficulty_max = payload.get("difficulty_max")
    format_value = (payload.get("format") or "structured").lower()
    
    # Handle legacy format names
    if format_value == "dpp":
        format_value = "structured"
    elif format_value == "latex":
        format_value = "simple"

    # Enhanced DPP options
    include_solutions = payload.get("include_solutions", True)
    include_answer_key = payload.get("include_answer_key", True)
    title = payload.get("title", "Daily Practice Problems")
    subject = payload.get("subject", "Physics")

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        problems = repo.list_problems(
            topics=topics or None,
            difficulty_max=difficulty_max,
            limit=count,
        )

    if not problems:
        return {"status": "empty", "output_path": None}

    # Use enhanced DPP generator for structured format
    if format_value == "structured":
        from maya.dpp import DPPGenerator
        
        base_dir = Path(output_path).parent if output_path else Path.cwd()
        generator = DPPGenerator(base_dir)
        
        # Determine difficulty range
        difficulties = [p.metadata.difficulty for p in problems if p.metadata.difficulty]
        difficulty_range = None
        if difficulties:
            min_diff = min(difficulties)
            max_diff = max(difficulties)
            diff_map = {1: "Easy", 2: "Medium", 3: "Hard"}
            if min_diff == max_diff:
                difficulty_range = diff_map.get(min_diff, "Mixed")
            else:
                difficulty_range = f"{diff_map.get(min_diff, 'Easy')} to {diff_map.get(max_diff, 'Hard')}"
        
        result = generator.generate_structured_dpp(
            problems=problems,
            title=title,
            subject=subject,
            topics=topics,
            difficulty_range=difficulty_range,
            include_solutions=include_solutions,
            include_answer_key=include_answer_key,
        )
        
        return {
            "status": result["status"],
            "output_path": result.get("dpp_directory"),
            "main_file": result.get("main_file"),
            "answer_key_file": result.get("answer_key_file"),
            "total_problems": result.get("total_problems"),
            "files_created": {
                "main_file": result.get("main_file"),
                "answer_key": result.get("answer_key_file"),
                "problem_files": len(result.get("problem_files", [])),
                "summary_files": len(result.get("summary_files", {})),
            }
        }
    
    # Legacy simple format
    elif format_value == "simple":
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = Path.cwd() / f"dpp_{timestamp}.tex"
        else:
            output_path = Path(output_path)
            
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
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
        output_path.write_text(content)
        
        return {"status": "ok", "output_path": str(output_path)}
    
    # JSON format
    elif format_value == "json":
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = Path.cwd() / f"dpp_{timestamp}.json"
        else:
            output_path = Path(output_path)
            
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        data = [
            {
                "problem_id": record.problem_id,
                "problem_text": record.original_form.problem_text,
                "chapter": record.metadata.chapter,
                "topics": record.metadata.topics,
                "difficulty": record.metadata.difficulty,
                "type": record.original_form.type.value,
            }
            for record in problems
        ]
        output_path.write_text(json.dumps(data, indent=2))
        
        return {"status": "ok", "output_path": str(output_path)}
    
    else:
        raise click.ClickException(f"Unsupported format: {format_value}. Use 'structured', 'simple', or 'json'.")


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


VARIANT_STRATEGY_DEFAULT = "data_change"
VARIANT_ID_MAX = 10
VARIANT_STRATEGY_ALIASES = {
    "data_change": ("variant_numerical", "data_change"),
    "numerical": ("variant_numerical", "data_change"),
    "numerical_change": ("variant_numerical", "data_change"),
    "context_change": ("variant_context", "context_change"),
    "contextual": ("variant_context", "context_change"),
    "concept_change": ("variant_conceptual", "concept_change"),
    "conceptual": ("variant_conceptual", "concept_change"),
    "context_and_data": ("variant_numerical_context", "context_and_data"),
    "mixed_change": ("variant_numerical_context", "context_and_data"),
    "concept_calculus": ("variant_conceptual_calculus", "concept_calculus"),
    "calculus_concept": ("variant_conceptual_calculus", "concept_calculus"),
}


def _resolve_variant_strategy(raw_strategy: Optional[str]) -> tuple[str, str]:
    key = (raw_strategy or VARIANT_STRATEGY_DEFAULT).strip().lower()
    if key not in VARIANT_STRATEGY_ALIASES:
        raise click.ClickException(f"Unsupported variant strategy: {raw_strategy}")
    slug, relation = VARIANT_STRATEGY_ALIASES[key]
    return key, relation


def _generate_variant_id(
    template: Optional[str],
    prefix: str,
    source_id: str,
    index: int,
) -> str:
    if template:
        try:
            return template.format(n=index, prefix=prefix, source=source_id)
        except KeyError as exc:
            raise click.ClickException(f"id_template contains unknown placeholder: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            raise click.ClickException(f"Failed to render id_template: {exc}") from exc
    unique = uuid.uuid4()
    return f"{prefix}_var_{unique}"


def tool_generate_variants(payload: dict) -> dict:
    problem_id = payload.get("problem_id")
    if not problem_id:
        raise click.ClickException("problem_id is required for generate_variants")

    count_raw = payload.get("variant_count") or payload.get("count") or 1
    try:
        count = int(count_raw)
    except (TypeError, ValueError) as exc:
        raise click.ClickException(f"variant_count must be an integer, got {count_raw!r}") from exc
    if count <= 0:
        raise click.ClickException("variant_count must be positive")
    count = min(count, VARIANT_ID_MAX)

    strategy_key, relation_type = _resolve_variant_strategy(payload.get("variant_strategy") or payload.get("strategy"))
    id_template = payload.get("id_template")
    model_name = payload.get("model") or "gpt-5-mini"
    notes = payload.get("notes")
    created_by = payload.get("created_by") or "variant_generator"

    generator = VariantGenerator(model=model_name)
    generated: list[dict] = []
    total_usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        try:
            source_problem = repo.get_problem(problem_id)
        except repository.ProblemNotFoundError as exc:
            raise click.ClickException(f"Problem {problem_id} not found") from exc

        prefix = problem_id.split("_", 1)[0]
        for idx in range(1, count + 1):
            new_problem_id = _generate_variant_id(id_template, prefix, problem_id, idx)
            try:
                result = generator.generate(
                    source_problem,
                    strategy=strategy_key,
                    notes=notes,
                )
            except VariantGenerationError as exc:
                raise click.ClickException(str(exc)) from exc

            record = schemas.ProblemRecord(
                problem_id=new_problem_id,
                original_form=schemas.OriginalProblemForm(
                    type=source_problem.original_form.type,
                    exam_tags=source_problem.original_form.exam_tags,
                    exam_type=source_problem.original_form.exam_type,
                    problem_text=result.problem_text,
                    created_by=created_by,
                ),
                metadata=schemas.ProblemMetadata(
                    subject=source_problem.metadata.subject,
                    chapter=source_problem.metadata.chapter,
                    topics=source_problem.metadata.topics,
                    difficulty=source_problem.metadata.difficulty,
                    tags=source_problem.metadata.tags,
                ),
            )

            repo.create_problem(record)
            session.flush()
            repo.add_variant_relation(problem_id, new_problem_id, relation_type)

            generated.append(
                {
                    "problem_id": new_problem_id,
                    "relation_type": relation_type,
                    "token_usage": result.usage,
                }
            )
            for key in total_usage:
                total_usage[key] += int(result.usage.get(key, 0) or 0)

        session.commit()

    return {
        "status": "ok",
        "parent_problem_id": problem_id,
        "strategy": strategy_key,
        "generated": generated,
        "total_usage": total_usage,
        "model": model_name,
        "count": len(generated),
        "notes": notes,
    }



def normalize_ingest_payload(payload: dict, last_message: str = "") -> dict:
    data = dict(payload or {})

    # Clean provisional range structures
    range_val = data.get("range")
    if isinstance(range_val, dict):
        start = range_val.get("start")
        end = range_val.get("end")
        if start is not None and end is not None:
            data["range"] = [str(start), str(end)]
        else:
            data.pop("range", None)
    elif isinstance(range_val, (list, tuple)) and len(range_val) == 2:
        data["range"] = [str(range_val[0]), str(range_val[1])]

    message_digits = re.findall(r"\d+", last_message or "")
    if not data.get("range") and len(message_digits) >= 2:
        data["range"] = [message_digits[-2], message_digits[-1]]
    if isinstance(data.get("range"), list) and len(data["range"]) == 2:
        data["range"] = [str(data["range"][0]), str(data["range"][1])]
    else:
        data.pop("range", None)

    def _promote_template(path_key: str, template_key: str) -> None:
        path_value = data.get(path_key)
        template_value = data.get(template_key)
        if template_value:
            return
        if path_value and isinstance(path_value, str):
            nums = re.findall(r"\d+", path_value)
            if nums:
                template = re.sub(r"\d+", "{n}", path_value)
                data[template_key] = template
                data.pop(path_key, None)
                padding = max(len(num) for num in nums)
                current = data.get("padding")
                if current is None or int(current) < padding:
                    data["padding"] = padding

    _promote_template("image", "image_template")
    _promote_template("tex", "tex_template")

    if "padding" in data:
        try:
            data["padding"] = int(data["padding"])
        except (TypeError, ValueError):
            data.pop("padding", None)

    id_template = data.get("id_template")
    if isinstance(id_template, str):
        normalized = id_template.strip()
        if normalized.lower() in {"auto", "default"}:
            data.pop("id_template", None)
        elif "{" in normalized and "}" in normalized and "{n" not in normalized:
            data.pop("id_template", None)

    if isinstance(data.get("generate"), list):
        allowed = {"mcq_single", "mcq_multi", "integer_type", "subjective_type", "match_type", "assertion_reason"}
        filtered = [item for item in data["generate"] if isinstance(item, str) and item in allowed]
        if filtered:
            data["generate"] = filtered
        else:
            data.pop("generate", None)
    else:
        data.pop("generate", None)

    return data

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


def tool_get_statistics(payload: dict) -> dict:
    """Get database statistics and analytics with enhanced data structures.
    
    Args:
        payload: {
            "type": "overview",  # overview, subjects, topics, difficulty, variants, quality, activity
            "subject": "physics",  # Optional subject filter
            "detailed": true,  # Optional detailed breakdown
            "limit": 20,  # Optional limit for topics
            "timeframe": "all_time"  # all_time, last_7_days, last_30_days, last_90_days, this_year
        }
    
    Returns:
        Enhanced analytics data with better organization and insights
    """
    try:
        from maya.core.analytics import get_analytics_summary, AnalyticsMetric, AnalyticsTimeframe
        
        stat_type = payload.get("type", "overview")
        subject = payload.get("subject")
        detailed = payload.get("detailed", False)
        limit = payload.get("limit", 20)
        timeframe_str = payload.get("timeframe", "all_time")
        
        # Convert string to enum
        try:
            timeframe = AnalyticsTimeframe(timeframe_str)
        except ValueError:
            timeframe = AnalyticsTimeframe.ALL_TIME
        
        try:
            metric = AnalyticsMetric(stat_type)
        except ValueError:
            return {"status": "error", "message": f"Unknown statistics type: {stat_type}"}
        
        # Get analytics using the enhanced system
        result = get_analytics_summary(
            metric=metric,
            subject=subject,
            detailed=detailed,
            limit=limit,
            timeframe=timeframe
        )
        
        return result
        
    except Exception as e:
        # Fallback to legacy system for compatibility
        return _legacy_get_statistics(payload)
def _legacy_get_statistics(payload: dict) -> dict:
    """Legacy statistics function for backward compatibility."""
    try:
        from maya.core.db import session_scope
        from maya.core import repository, schemas, models
        from collections import defaultdict
        
        stat_type = payload.get("type", "overview")
        subject = payload.get("subject")
        detailed = payload.get("detailed", False)
        limit = payload.get("limit", 20)
        
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            
            if stat_type == "overview":
                # General overview
                total_problems = repo.count_problems()
                
                subject_counts = {}
                for subj in schemas.Subject:
                    count = repo.count_problems(subject=subj)
                    if count > 0:
                        subject_counts[subj.value] = count
                
                derived_count = session.query(models.DerivedProblem).count()
                variant_count = session.query(models.ProblemVariant).count()
                
                return {
                    "status": "ok",
                    "type": "overview",
                    "data": {
                        "total_problems": total_problems,
                        "subjects": subject_counts,
                        "derived_problems": derived_count,
                        "variants": variant_count
                    }
                }
            
            elif stat_type == "topics":
                # Topic analysis
                subject_enum = schemas.Subject(subject) if subject else None
                problems = repo.list_problems(subject=subject_enum, raw=True)
                
                topic_counts = defaultdict(int)
                topic_subjects = defaultdict(set)
                
                for problem in problems:
                    if problem.topics:
                        for topic in problem.topics:
                            if isinstance(topic, str) and topic.strip():
                                clean_topic = topic.strip()
                                topic_counts[clean_topic] += 1
                                topic_subjects[clean_topic].add(problem.subject)
                
                sorted_topics = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
                
                topic_data = {}
                for topic, count in sorted_topics:
                    topic_data[topic] = {
                        "count": count,
                        "subjects": list(topic_subjects[topic])
                    }
                
                return {
                    "status": "ok",
                    "type": "topics",
                    "data": topic_data
                }
            
            else:
                return {"status": "error", "message": f"Legacy system: Unknown statistics type: {stat_type}"}
        
    except Exception as e:
        return {"status": "error", "message": f"Legacy system error: {str(e)}"}