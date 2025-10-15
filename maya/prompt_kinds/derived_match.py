"""Prompt for generating match-the-following question in JSON."""

PROMPT = """
Convert the canonical problem into a match-the-following question.
Return **only** JSON with structure:
{
  "premises": [str, ...],
  "matches": {"P": str, "Q": str, "R": str, "S": str},
  "answer": str,   // e.g., "(P-2, Q-3, R-1, S-4)"
  "solution": str
}
Guidelines:
- Provide 3-4 premises covering key concepts.
- `matches` should contain concise descriptors or results to pair with premises.
- Ensure the answer encodes the correct mapping clearly.
- Include a short solution explaining the pairing logic.
"""

__all__ = ["PROMPT"]
