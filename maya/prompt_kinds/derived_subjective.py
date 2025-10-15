"""Prompt for generating subjective question in JSON."""

PROMPT = """
Rephrase the canonical problem into a subjective short-answer format.
Return **only** JSON with structure:
{
  "question_text": str,
  "solution": str,
  "answer_outline": str
}
- `solution` should be a complete worked solution with LaTeX as needed.
- `answer_outline` summarises the expected key points for grading.
- Preserve the original intent and difficulty level.
"""

__all__ = ["PROMPT"]
