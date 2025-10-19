"""High level orchestration for generating canonical problem variants via LLM."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from maya.ai_tools.openai_client import (
    extract_output_text,
    extract_usage,
    get_openai_client,
)
from maya.ai_tools.prompts import load_prompt
from maya.core import schemas


class VariantGenerationError(Exception):
    """Raised when variant generation fails or returns invalid output."""


@dataclass(slots=True)
class VariantGenerationResult:
    problem_text: str
    usage: Dict[str, int]


DEFAULT_STRATEGY = "data_change"

_STRATEGY_PROMPTS: Dict[str, Tuple[str, str]] = {
    "data_change": ("variant_numerical", "data_change"),
    "numerical": ("variant_numerical", "data_change"),
    "numerical_change": ("variant_numerical", "data_change"),
    "context_change": ("variant_context", "context_change"),
    "contextual": ("variant_context", "context_change"),
    "concept_change": ("variant_conceptual", "concept_change"),
    "conceptual": ("variant_conceptual", "concept_change"),
    "context_and_data": ("variant_numerical_context", "context_and_data"),
    "mixed_change": ("variant_numerical_context", "context_and_data"),
    "calculus_concept": ("variant_conceptual_calculus", "concept_calculus"),
    "concept_calculus": ("variant_conceptual_calculus", "concept_calculus"),
}


def _resolve_strategy(strategy: Optional[str]) -> Tuple[str, str, str]:
    normalized = (strategy or DEFAULT_STRATEGY).strip().lower()
    slug, relation = _STRATEGY_PROMPTS.get(normalized, (None, None))  # type: ignore[arg-type]
    if slug is None:
        raise VariantGenerationError(f"Unsupported variant strategy: {strategy}")
    return normalized, slug, relation


def _clean_variant_text(raw: str) -> str:
    text = raw.strip()
    if not text:
        raise VariantGenerationError("LLM returned empty variant text.")

    start_idx = text.find("\\item")
    if start_idx != -1:
        text = text[start_idx:]

    end_marker = "\\end{solution}"
    end_match = re.search(r"\\end\{solution\}", text)
    if not end_match:
        raise VariantGenerationError("Variant text missing \\end{solution} block.")
    end_idx = end_match.end()
    snippet = text[:end_idx].strip()

    if not snippet.startswith("\\item"):
        raise VariantGenerationError("Variant text must start with \\item.")
    return snippet


class VariantGenerator:
    """Generate new canonical variants for an existing problem."""

    def __init__(self, model: str = "gpt-5-mini") -> None:
        self._client = get_openai_client()
        self._model = model

    def generate(
        self,
        problem: schemas.ProblemRecord,
        *,
        strategy: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> VariantGenerationResult:
        normalized, prompt_slug, _ = _resolve_strategy(strategy)
        template = load_prompt(prompt_slug)

        subject = problem.metadata.subject.value
        chapter = problem.metadata.chapter or "Unspecified"
        topics = ", ".join(problem.metadata.topics) if problem.metadata.topics else "Unspecified"
        difficulty = problem.metadata.difficulty or "Unspecified"

        metadata_text = (
            f"Subject: {subject}\n"
            f"Chapter: {chapter}\n"
            f"Topics: {topics}\n"
            f"Difficulty: {difficulty}\n"
            f"Requested strategy: {normalized}\n"
        )

        system_prompt = (
            "You are Maya's variant generator. Produce a single LaTeX snippet for a new problem variant. "
            "Follow the developer instructions exactly. Return only the raw LaTeX snippet."
        )

        user_content = [
            {"type": "input_text", "text": metadata_text},
            {"type": "input_text", "text": "Original problem (LaTeX):\n" + problem.original_form.problem_text.strip()},
        ]
        if notes:
            user_content.append({"type": "input_text", "text": f"Additional operator notes: {notes}"})

        response = self._client.responses.create(
            model=self._model,
            input=[
                {
                    "role": "developer",
                    "content": [
                        {"type": "input_text", "text": system_prompt},
                        {"type": "input_text", "text": template.prompt},
                    ],
                },
                {"role": "user", "content": user_content},
            ],
            text={"format": {"type": "text"}},
            reasoning={"effort": "medium"},
            stream=False,
            store=True,
        )

        raw_text = extract_output_text(response)
        snippet = _clean_variant_text(raw_text)
        usage = extract_usage(response)
        return VariantGenerationResult(problem_text=snippet, usage=usage)
