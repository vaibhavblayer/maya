"""Prompt for generating integer type question in JSON."""

PROMPT = """
Convert the canonical problem into an integer-answer question.
Return **only** JSON with structure:
{
  "question_text": str,
  "answer": int | str,
  "units": str | null,
  "solution": str
}
Guidelines:
- The question should require a single integer response.
- Maintain conceptual fidelity to the original problem.
- If units apply, populate `units`, otherwise use null.
- Provide a clear solution walkthrough leading to the integer answer.
"""

__all__ = ["PROMPT"]
