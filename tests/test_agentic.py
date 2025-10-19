from __future__ import annotations

import json
from pathlib import Path

import pytest

from maya.agentic.agent import agent_tool_specs, build_agent_config, invoke_agent_tool
from maya.core import repository, schemas
from maya.core.db import session_scope


def test_agent_tool_specs_matches_manifest(manifest_data):
    spec_names = {entry["function"]["name"] for entry in agent_tool_specs()}
    manifest_names = {tool["name"] for tool in manifest_data["tools"]}
    assert spec_names == manifest_names


def _seed_problem(invoke_cli, tmp_path: Path) -> str:
    tex_path = tmp_path / "seed.tex"
    tex_path.write_text(
        "% chapter: Gravitation\n"
        "% topics: ['Satellite Motion']\n"
        "% type: subjective\n"
        "\\item Agent seeded problem\n"
        "\\begin{solution}Seeded solution\\end{solution}\n"
    )
    args = [
        "ingest",
        "tex",
        str(tex_path),
        "--subject",
        "physics",
        "--problem-id",
        "phy_agent",
        "--reset-engine",
    ]
    result = invoke_cli(args)
    assert result.exit_code == 0, result.output
    return "phy_agent"


def test_invoke_agent_tool_roundtrip(invoke_cli, tmp_path: Path):
    problem_id = _seed_problem(invoke_cli, tmp_path)

    rows = invoke_agent_tool(
        "get_problems",
        {"subject": "physics", "limit": 0, "order": "created_at desc"},
    )
    assert any(row["problem_id"] == problem_id for row in rows["rows"])

    payload = {
        "problem_id": problem_id,
        "to_type": "mcq_single",
        "use_llm": False,
        "payload": {
            "stem": "Agent stem",
            "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
            "answer": "A",
            "solution": "Agent solution",
        },
        "review": True,
    }
    generated = invoke_agent_tool("generate_derived", payload)
    assert generated["status"] == "ok"

    reviewed = invoke_agent_tool(
        "review_problem",
        {
            "problem_id": problem_id,
            "target": "derived",
            "derived_type": "mcq_single",
            "decision": "accept",
        },
    )
    assert reviewed["status"] == "ok"

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        derived = repo.get_problem(problem_id).derived.mcq_single
        assert derived is not None
        assert derived.status == schemas.DerivedProblemStatus.ACCEPTED


def test_invoke_agent_tool_variants(monkeypatch, invoke_cli, tmp_path: Path):
    problem_id = _seed_problem(invoke_cli, tmp_path)

    class DummyResult:
        problem_text = "\\item Agent variant problem\n\\begin{solution}Variant\\end{solution}"
        usage = {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}

    class DummyGenerator:
        def __init__(self, model: str) -> None:
            self.model = model

        def generate(self, problem, strategy=None, notes=None):  # noqa: ANN001
            assert problem.problem_id == problem_id
            return DummyResult()

    monkeypatch.setattr("maya.cli.tool_utils.VariantGenerator", DummyGenerator)

    variants = invoke_agent_tool(
        "generate_variants",
        {
            "problem_id": problem_id,
            "variant_strategy": "data_change",
            "variant_count": 1,
            "id_template": "{prefix}_variant_{n}",
        },
    )
    assert variants["status"] == "ok"
    assert variants["count"] == 1




def test_invoke_agent_tool_create_dpp_defaults(invoke_cli, tmp_path: Path):
    problem_id = _seed_problem(invoke_cli, tmp_path)
    response = invoke_agent_tool("create_dpp", {"format": "dpp", "limit": 3})
    assert response["status"] == "ok"
    output_path = Path(response["output_path"])
    assert output_path.exists()
    content = output_path.read_text()
    assert "\\begin{document}" in content

def test_build_agent_config_contains_tools():
    config = build_agent_config()
    assert config["model"].startswith("gpt-")
    assert config["tools"] == agent_tool_specs()
