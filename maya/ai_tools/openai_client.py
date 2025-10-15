"""Wrapper around the OpenAI Responses API used by Maya."""

from __future__ import annotations

from typing import Any, Dict

from openai import OpenAI


def get_openai_client() -> OpenAI:
    """Return a shared OpenAI client instance.

    The OpenAI SDK currently uses environment variables for authentication, so
    this helper just returns a new client while allowing future customisation
    (retry policies, logging, etc.).
    """

    return OpenAI()


def extract_output_text(resp: Any) -> str:
    """Extract plain text from an OpenAI Responses API response."""

    text = getattr(resp, "output_text", None)
    if isinstance(text, str) and text.strip():
        return text

    chunks: list[str] = []
    for output in getattr(resp, "output", []) or []:
        for content in getattr(output, "content", []) or []:
            piece = getattr(content, "text", None)
            if isinstance(piece, str):
                chunks.append(piece)
    return "\n".join(chunks)


def extract_usage(resp: Any) -> Dict[str, int]:
    """Return token usage information from the response if available."""

    usage = getattr(resp, "usage", None)
    if usage is None:
        return {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}

    def _maybe(attr: str) -> int:
        return int(getattr(usage, attr, 0) or 0)

    return {
        "input_tokens": _maybe("input_tokens"),
        "output_tokens": _maybe("output_tokens"),
        "total_tokens": _maybe("total_tokens"),
    }

