# Maya Full Specification (for Codex CLI)

## Purpose

This document captures all technical and conceptual details discussed about the **Maya CLI / 10xDPP system**, designed for generating, managing, and reviewing AI-generated STEM questions (physics, math, etc.) using GPT‑5‑Codex and integrated with the Model Context Protocol (MCP).

It is intended as **machine‑readable local documentation** so the Codex CLI (or `gpt-5-codex` agent) can access the project context directly without relying on external chat links.

---

## Core Idea

Maya CLI builds a structured database of questions with fields for metadata, LaTeX question text, TikZ diagrams, answers, solutions, and derived variants (MCQ, integer, assertion-reason, etc.).  It orchestrates AI generation, validation, and human review.

A question can be **original** or a **variant** of others.  Variants can later become new independent problems or serve as training examples for pattern expansion.

Maya connects via the MCP so an AI agent can call local tools, e.g.:

> “Create a DPP of 20 easy problems on Gravitation from 4–5 topics.”

This triggers a structured generation and assembly workflow in the CLI and database.

---

## Data Model Summary

### Problem Schema

```json
{
  "problem_id": "phy_<uuid>",
  "subject": "Physics",
  "chapter": "Gravitation",
  "topics": ["Orbits", "Energy"],
  "difficulty": 2,
  "tags": ["satellite", "gravity"],
  "concepts_used": ["Newton’s law", "Energy conservation"],
  "idea_used": "Reduction to circular motion",
  "original_form": {
    "type": "subjective",  // or mcq_single, integer_type, etc.
    "exam_type": "jee_main",
    "problem_text": "LaTeX + TikZ question body",
    "options": null,
    "answer": "$2v_0$",
    "solution": "LaTeX explanation with derivations"
  },
  "derived": {
    "mcq_single": null,
    "mcq_multi": null,
    "integer_type": null,
    "subjective_type": null,
    "match_type": null,
    "assertion_reason": null
  },
  "relations": {
    "variants_of": [],
    "variant_children": []
  },
  "alternate_solutions": [],
  "version": 1
}
```

### UUID Convention

* Physics → `phy_<uuid4>`
* Math → `mat_<uuid4>`
* Biology → `bio_<uuid4>`

### Storage Policy

* PDFs stored as files (not base64) in `assets/pdfs/`.
* DB stores only paths, hashes, and optional thumbnail previews.

---

## Derived Problem Types

Each original problem can spawn:

* **MCQ Single‑Correct**  (`mcq_single`)
* **MCQ Multi‑Correct**  (`mcq_multi`)
* **Integer Type**  (`integer_type`)
* **Subjective Type**  (`subjective_type`)
* **Match Type**  (`match_type`)
* **Assertion‑Reason**  (`assertion_reason`)

These can be generated later using Codex prompts, reviewed, versioned, and committed.

---

## Generation & Review Workflow

### Step 1 — Generation

Maya loads the canonical problem, selects a transformation prompt (from `maya/prompt_kinds/derived_*.py`), and calls GPT‑5‑Codex (or a local JSON payload) with deterministic parameters (temperature ≈ 0.0–0.2).  The orchestration happens in `maya/ai_tools/derived.py` which enforces strict JSON schemas before persisting results.

### Step 2 — Validation

Returned JSON is validated using Pydantic/JSON Schema. Maya retries up to 2–3 times if the structure fails.

### Step 3 — Compilation

Question text and solution are compiled with LaTeX in a sandbox container. Compilation errors are logged.

### Step 4 — Review

If run with `--review`, Maya opens an interactive terminal UI (Click):

* `[A]ccept` — commit and version‑increment.
* `[R]eject` — mark as rejected.
* `[E]dit` — open JSON in `$EDITOR`.
* `[G]enerate again` — retry Codex with tweak.

### Step 5 — Commit

Accepted outputs are saved with:

* `pdf_path`, `pdf_hash`
* `thumbnail_base64` (optional)
* new `version` and audit log entry.

Audit example:

```json
{
  "actor": "ai:gpt-5-codex",
  "action": "generate",
  "result": "accepted",
  "prompt_hash": "sha256:...",
  "model": "gpt-5-codex",
  "time": "2025-10-15T11:40:00Z"
}
```

---

## Maya CLI Commands

### Add Problem

```bash
maya add --subject physics --chapter "Gravitation" --file problems/gravity_1.tex
```

### Generate Derived Problem

```bash
maya generate derived phy_<uuid> --to mcq_single --review
```

### Create DPP

```bash
maya create-dpp --topics Gravitation,Orbit --count 20 --difficulty-max 2 --format latex --output dpp_2025_10_15.tex
```

### Manage Variants

```bash
maya variant link --parent phy_x --child phy_y --type context_change
maya variant promote --id phy_y
```

---

## MCP Integration

### Manifest Overview

Located in `mcp_server/manifest.json`.
Defines tools:

* `get_problems` — fetch by filters (subject, topic, difficulty).
* `create_dpp` — build DPP sets.
* `generate_derived` — generate new derived questions (either by passing a JSON payload or by invoking the LLM using the new orchestration stack).

### Example JSON

```json
{
  "tool": "generate_derived",
  "input": {
    "problem_id": "phy_xx",
    "to_type": "mcq_single",
    "review": true
  }
}
```

Adapters in `mcp_server/adapters.py` translate these to CLI subprocesses or direct function calls.

---

## Prompt Strategy (Codex)

Prompts live in `maya/prompt_kinds/`. Examples (all return structured JSON):

### 1. Subjective → MCQ

```
You are an expert physics question generator. Convert the given canonical problem into a 4‑option single‑correct MCQ.
Return JSON only:
{
  "question_text": "...",
  "options": {"A": "...", "B": "...", "C": "...", "D": "..."},
  "correct_answer": "B",
  "rationale": "Short reasoning"
}
```

### 2. Subjective → Integer Type

```
Convert the problem into an integer answer question.
Output JSON:
{
  "question_text": "...",
  "answer": 42,
  "units": "m/s",
  "confidence": 0.8
}
```

### 3. Subjective → Assertion‑Reason

```
Produce an Assertion‑Reason pair from the original problem.
Output JSON:
{
  "assertion": "A ...",
  "reason": "Because ...",
  "correct_combination": "A and R true and R explains A"
}
```

---

## LaTeX & Validation Rules

* Compile with `pdflatex` in a Docker sandbox.
* No `\write18` or unsafe commands.
* Capture compile logs and error output.
* Generate optional thumbnails via `convert -density 150 pdf[0] thumbnail.png`.

---

## Versioning & Audit Rules

* Increment version on every accepted generation.
* Keep full change log and author info.
* Allow `--rollback <version>` if needed.

---

## Developer Workflow

1. Ensure `.env` and Poetry env ready.
2. Add base problem with `maya add`.
3. Generate derived problems (MCQ, integer, etc.) using either:
   * `maya generate derived <id> --to mcq_single --payload-file response.json`
   * `maya generate derived <id> --to mcq_single --use-llm --model gpt-5.1-mini`
4. Use `--review` to approve and commit.
5. Assemble DPP with `maya create-dpp`.
6. Expose via MCP for agentic automation.

---

## Recommendations

* Keep PDFs as files, not base64.
* Use thumbnails for previews.
* Store prompt templates and responses for reproducibility.
* Deterministic temperature for accuracy; slight randomness only for distractor generation.
* Human review always precedes final publish.

---

**Author:** Vaibhav Blayer
**Project:** Maya CLI / 10xDPP
**LLM:** GPT‑5‑Codex
**Purpose:** Structured question generation, transformation, and review system for physics, math, and coding education.
