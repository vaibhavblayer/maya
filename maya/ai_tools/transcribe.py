"""Image to LaTeX transcription utilities."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from maya.ai_tools.openai_client import extract_output_text, get_openai_client
from maya.llm.utils import make_data_url


TRANSCRIBE_PROMPT = """You are an expert STEM educator. Convert the provided problem image into LaTeX.
Return ONLY JSON:
{
  "problem_text": str,      // canonical LaTeX snippet representing the question
  "solution_text": str|null,
  "type": str|null          // mcq_sc, mcq_mc, integer, subjective, assertion_reason, match
}
Preserve the intent and notation of the source. When unsure about type, set it to null.
"""


@dataclass(slots=True)
class TranscriptionResult:
    problem_text: str
    solution_text: str | None
    type: str | None


class ImageTranscriber:
    """Generate LaTeX from problem images using the OpenAI Responses API."""

    def __init__(self, model: Optional[str] = None) -> None:
        self._client = get_openai_client()
        if model is None:
            from maya.core.config import get_llm_config
            model = get_llm_config().transcription_model
        self._model = model

    def transcribe(self, image_path: Path, derived_type: Any) -> Dict[str, Any]:
        if not image_path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        image_data_url = make_data_url(str(image_path))

        # Get reasoning effort from config
        from maya.core.config import get_llm_config
        config = get_llm_config()
        
        request_kwargs = {
            "model": self._model,
            "input": [
                {"role": "developer", "content": [{"type": "input_text", "text": TRANSCRIBE_PROMPT}]},
                {
                    "role": "user",
                    "content": [
                        {"type": "input_image", "image_url": image_data_url},
                    ],
                },
            ],
            "text": {"format": {"type": "text"}},
            "stream": False,
            "store": True,
        }
        
        # Add reasoning effort if configured
        if config.transcription_effort:
            request_kwargs["reasoning"] = {"effort": config.transcription_effort}
            
        response = self._client.responses.create(**request_kwargs)

        raw = extract_output_text(response)
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Transcription returned invalid JSON: {exc}") from exc

        if "problem_text" not in payload or not isinstance(payload["problem_text"], str):
            raise ValueError("Transcription JSON missing problem_text")

        return payload


__all__ = ["ImageTranscriber", "TranscriptionResult"]
