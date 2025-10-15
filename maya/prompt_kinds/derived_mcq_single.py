"""Prompt for generating single-correct MCQ in JSON."""

PROMPT = """
Produce a single-correct multiple-choice question derived from the provided canonical problem.
Return **only** JSON with the following structure:
{
  "question_text": str,
  "options": {"A": str, "B": str, "C": str, "D": str},
  "correct_answer": str,   // key from options
  "solution": str,
  "rationale": str
}
Guidelines:
- Preserve the underlying concept and difficulty of the original problem.
- Ensure exactly four options with one correct answer.
- Use LaTeX inline math where appropriate.
- Provide a concise solution explaining the reasoning.
"""

__all__ = ["PROMPT"]
