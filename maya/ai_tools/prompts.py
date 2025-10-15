"""Prompt loading and rendering utilities."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Callable


@dataclass(slots=True)
class PromptTemplate:
    slug: str
    prompt: str

    def render(self, **kwargs: str) -> str:
        return self.prompt.format(**kwargs)


def load_prompt(slug: str) -> PromptTemplate:
    """Load a prompt module from ``maya.prompt_kinds`` and return its template."""

    module = importlib.import_module(f"maya.prompt_kinds.{slug}")
    prompt_text = getattr(module, "PROMPT")
    if not isinstance(prompt_text, str):
        raise ValueError(f"Prompt module {slug!r} missing PROMPT string")
    return PromptTemplate(slug=slug, prompt=prompt_text)

