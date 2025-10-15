"""Prompt for generating assertion-reason pair in JSON."""

PROMPT = """
Create an assertion-reason type question based on the canonical problem.
Return **only** JSON with structure:
{
  "assertion": str,
  "reason": str,
  "correct_combination": str,   // one of {"A", "B", "C", "D"}
  "explanation": str
}
Map the combination codes as per standard pattern:
- A: Both Assertion and Reason are true and Reason is the correct explanation.
- B: Both are true but Reason is not the correct explanation.
- C: Assertion is true, Reason is false.
- D: Assertion is false, Reason is true.
Keep statements precise and rooted in the source problem.
"""

__all__ = ["PROMPT"]
