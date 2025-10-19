from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import validate

from maya.core import repository, schemas
from maya.core.db import session_scope


def _write_seed_problem(tmp_path: Path) -> tuple[str, Path]:
    tex_path = tmp_path / "seed_problem.tex"
    tex_path.write_text(
        "% chapter: Gravitation\n"
        "% topics: ['Satellite Motion']\n"
        "% type: subjective\n"
        "\\item Seeded manifest problem\n"
        "\\begin{solution}Seed solution\\end{solution}\n"
    )
    return "phy_manifest", tex_path


@pytest.fixture
def schema_lookup(manifest_data):
    schemas_by_name = {tool["name"]: tool for tool in manifest_data["tools"]}

    def _schema(tool_name: str, key: str) -> dict:
        tool = schemas_by_name[tool_name]
        return tool[f"{key}_schema"]

    return _schema


@pytest.fixture
def base_problem_id(invoke_cli, tmp_path: Path) -> str:
    problem_id, tex_path = _write_seed_problem(tmp_path)
    args = [
        "ingest",
        "tex",
        str(tex_path),
        "--subject",
        "physics",
        "--problem-id",
        problem_id,
        "--reset-engine",
    ]
    result = invoke_cli(args)
    assert result.exit_code == 0, result.output
    return problem_id


@pytest.fixture
def tool_runner(invoke_cli):
    def _run(tool_name: str, payload: dict):
        result = invoke_cli(["tool", tool_name, "--json"], input_text=json.dumps(payload))
        assert result.exit_code == 0, result.output
        return json.loads(result.output)

    return _run


def test_manifest_get_problems(schema_lookup, tool_runner, base_problem_id):
    payload = {"subject": "physics", "limit": 5, "display": "json"}
    output = tool_runner("get_problems", payload)
    validate(output, schema_lookup("get_problems", "output"))
    problem_ids = [row["problem_id"] for row in output["rows"]]
    assert base_problem_id in problem_ids


def test_manifest_generate_and_review(schema_lookup, tool_runner, base_problem_id, tmp_path: Path):
    payload_path = tmp_path / "derived_payload.json"
    payload_path.write_text(
        json.dumps(
            {
                "stem": "Derived stem",
                "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
                "answer": "A",
                "solution": "Derived solution",
            }
        )
    )

    generate_payload = {
        "problem_id": base_problem_id,
        "to_type": "mcq_single",
        "use_llm": False,
        "payload": json.loads(payload_path.read_text()),
    }
    generated = tool_runner("generate_derived", generate_payload)
    validate(generated, schema_lookup("generate_derived", "output"))
    assert generated["status"] == "ok"

    review_payload = {
        "problem_id": base_problem_id,
        "target": "derived",
        "derived_type": "mcq_single",
        "decision": "accept",
    }
    reviewed = tool_runner("review_problem", review_payload)
    validate(reviewed, schema_lookup("review_problem", "output"))
    assert reviewed["status"] == "ok"

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        derived = repo.get_problem(base_problem_id).derived.mcq_single
        assert derived is not None
        assert derived.status == schemas.DerivedProblemStatus.ACCEPTED


def test_manifest_generate_variants(schema_lookup, tool_runner, base_problem_id, monkeypatch):
    class DummyResult:
        problem_text = "\\item Variant manifest problem\n\\begin{solution}Variant\\end{solution}"
        usage = {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}

    class DummyGenerator:
        def __init__(self, model: str) -> None:
            self.model = model

        def generate(self, problem, strategy=None, notes=None):  # noqa: ANN001
            assert problem.problem_id == base_problem_id
            assert strategy == "data_change"
            return DummyResult()

    monkeypatch.setattr("maya.cli.tool_utils.VariantGenerator", DummyGenerator)

    payload = {
        "problem_id": base_problem_id,
        "variant_strategy": "data_change",
        "variant_count": 1,
        "id_template": "{prefix}_variant_{n}",
        "notes": "manifest test",
    }
    variants = tool_runner("generate_variants", payload)
    validate(variants, schema_lookup("generate_variants", "output"))
    assert variants["count"] == 1
    assert variants["generated"][0]["problem_id"].startswith("phy_variant_")


def test_manifest_create_dpp(schema_lookup, tool_runner, base_problem_id, tmp_path: Path):
    output_path = tmp_path / "dpp.tex"
    payload = {
        "topics": ["Satellite Motion"],
        "count": 1,
        "format": "latex",
        "output": str(output_path),
    }
    response = tool_runner("create_dpp", payload)
    validate(response, schema_lookup("create_dpp", "output"))
    assert response["status"] == "ok"
    assert Path(response["output_path"]).exists()
