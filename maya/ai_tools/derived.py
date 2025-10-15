"""High level orchestration for generating derived problems via LLM."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, Optional

import jsonschema

from maya.ai_tools.openai_client import (
    extract_output_text,
    extract_usage,
    get_openai_client,
)
from maya.ai_tools.prompts import load_prompt
from maya.core import repository, schemas
from maya.core.db import session_scope


class DerivedProblemError(Exception):
    """Raised for errors during derived generation."""


@dataclass(slots=True)
class GenerationResult:
    problem_id: str
    derived_type: schemas.ProblemFormType
    version: int
    payload: Dict[str, Any]
    status: schemas.DerivedProblemStatus
    usage: Dict[str, int]


DERIVED_PROMPT_SLUG = {
    schemas.ProblemFormType.MCQ_SINGLE: "derived_mcq_single",
    schemas.ProblemFormType.MCQ_MULTI: "derived_mcq_multi",
    schemas.ProblemFormType.INTEGER: "derived_integer",
    schemas.ProblemFormType.ASSERTION_REASON: "derived_assertion_reason",
    schemas.ProblemFormType.MATCH_TYPE: "derived_match",
    schemas.ProblemFormType.SUBJECTIVE_TYPE: "derived_subjective",
}


DERIVED_OUTPUT_SCHEMAS: Dict[schemas.ProblemFormType, Dict[str, Any]] = {
    schemas.ProblemFormType.MCQ_SINGLE: {
        "type": "object",
        "required": ["question_text", "options", "correct_answer", "solution"],
        "properties": {
            "question_text": {"type": "string"},
            "options": {
                "type": "object",
                "minProperties": 4,
                "additionalProperties": {"type": "string"},
            },
            "correct_answer": {"type": "string"},
            "solution": {"type": "string"},
            "rationale": {"type": "string"},
        },
    },
    schemas.ProblemFormType.ASSERTION_REASON: {
        "type": "object",
        "required": ["assertion", "reason", "correct_combination"],
        "properties": {
            "assertion": {"type": "string"},
            "reason": {"type": "string"},
            "correct_combination": {"type": "string"},
            "explanation": {"type": "string"},
        },
    },
    schemas.ProblemFormType.MATCH_TYPE: {
        "type": "object",
        "required": ["premises", "matches", "answer"],
        "properties": {
            "premises": {"type": "array", "items": {"type": "string"}},
            "matches": {"type": "object", "additionalProperties": {"type": "string"}},
            "answer": {"type": "string"},
            "solution": {"type": "string"},
        },
    },
    schemas.ProblemFormType.MCQ_MULTI: {
        "type": "object",
        "required": ["question_text", "options", "correct_answers", "solution"],
        "properties": {
            "question_text": {"type": "string"},
            "options": {
                "type": "object",
                "minProperties": 4,
                "additionalProperties": {"type": "string"},
            },
            "correct_answers": {"type": "array", "items": {"type": "string"}},
            "solution": {"type": "string"},
            "rationale": {"type": "string"},
        },
    },
    schemas.ProblemFormType.INTEGER: {
        "type": "object",
        "required": ["question_text", "answer"],
        "properties": {
            "question_text": {"type": "string"},
            "answer": {"type": ["integer", "number", "string"]},
            "units": {"type": "string"},
            "solution": {"type": "string"},
        },
    },
    schemas.ProblemFormType.SUBJECTIVE_TYPE: {
        "type": "object",
        "required": ["question_text", "solution"],
        "properties": {
            "question_text": {"type": "string"},
            "solution": {"type": "string"},
            "answer_outline": {"type": "string"},
        },
    },
}


def _build_system_prompt(problem: schemas.ProblemRecord, derived_type: schemas.ProblemFormType) -> str:
    topics_line = ", ".join(problem.metadata.topics)
    chapter_line = problem.metadata.chapter or "Unspecified Chapter"
    type_name = derived_type.value.replace("_", " ").title()
    return (
        "You are Maya, an expert STEM question author. "
        "You will transform a canonical physics problem into a derived representation.\n\n"
        f"Original chapter: {chapter_line}\n"
        f"Original topics: {topics_line}\n"
        f"Output format: {type_name}\n"
        "Respond with strict JSON matching the required schema."
    )


def _prompt_for(problem: schemas.ProblemRecord, derived_type: schemas.ProblemFormType) -> str:
    slug = DERIVED_PROMPT_SLUG.get(derived_type)
    if not slug:
        raise DerivedProblemError(f"No prompt template defined for {derived_type.value}")
    template = load_prompt(slug)
    return template.prompt


def _response_to_payload(derived_type: schemas.ProblemFormType, response_text: str) -> Dict[str, Any]:
    try:
        payload = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise DerivedProblemError(f"LLM returned invalid JSON: {exc}") from exc

    schema = DERIVED_OUTPUT_SCHEMAS.get(derived_type)
    if schema:
        try:
            jsonschema.validate(payload, schema)
        except jsonschema.ValidationError as exc:
            raise DerivedProblemError(f"LLM JSON failed schema validation: {exc.message}") from exc
    return payload


class DerivedGenerator:
    """Generate and persist derived problems using the LLM stack."""

    def __init__(self, model: str = "gpt-5.1-mini"):
        self._client = get_openai_client()
        self._model = model

    def generate(
        self,
        problem_id: str,
        derived_type: schemas.ProblemFormType,
        *,
        status: schemas.DerivedProblemStatus = schemas.DerivedProblemStatus.DRAFT,
        prompt_version: Optional[str] = None,
        review_notes: Optional[str] = None,
    ) -> GenerationResult:
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            problem = repo.get_problem(problem_id)
            version = repo.next_derived_version(problem_id, derived_type)

        system_prompt = _build_system_prompt(problem, derived_type)
        user_prompt = _prompt_for(problem, derived_type)

        response = self._client.responses.create(
            model=self._model,
            input=[
                {"role": "developer", "content": [{"type": "input_text", "text": system_prompt}]},
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": user_prompt},
                        {"type": "input_text", "text": problem.original_form.problem_text},
                    ],
                },
            ],
            text={"format": {"type": "text"}},
            reasoning={"effort": "medium"},
            stream=False,
            store=True,
        )

        raw_text = extract_output_text(response)
        payload = _response_to_payload(derived_type, raw_text)
        usage = extract_usage(response)

        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            derived_record = schemas.DerivedProblemRecord(
                derived_type=derived_type,
                status=status,
                version=version,
                prompt_version=prompt_version,
                payload=schemas.DerivedProblemPayload.model_validate(payload),
                review_notes=review_notes,
            )
            repo.add_derived_problem(problem_id, derived_record)

        return GenerationResult(
            problem_id=problem_id,
            derived_type=derived_type,
            version=version,
            payload=payload,
            status=status,
            usage=usage,
        )


__all__ = [
    "DerivedGenerator",
    "DerivedProblemError",
    "GenerationResult",
]
