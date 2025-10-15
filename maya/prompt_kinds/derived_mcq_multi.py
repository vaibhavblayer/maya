"""Prompt for generating multi-correct MCQ in JSON."""

PROMPT = """
Transform the provided canonical problem into a multi-correct MCQ.
Return **only** JSON with structure:
{
  "question_text": str,
  "options": {"A": str, "B": str, "C": str, "D": str},
  "correct_answers": [str, ...],
  "solution": str,
  "rationale": str
}
Guidelines:
- Preserve original context and concept difficulty.
- Ensure at least two options in `correct_answers`.
- Use LaTeX inline math as necessary.
- Provide solution outlining why each correct option is valid and others are not.
"""

__all__ = ["PROMPT"]
