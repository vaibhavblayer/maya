import json

from click.testing import CliRunner

from maya.cli.main import cli
from maya.core import repository, schemas
from maya.core.db import reset_engine, session_scope


def test_init_db_command_creates_database(tmp_path, monkeypatch):
    db_path = tmp_path / "problems.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    runner = CliRunner()
    result = runner.invoke(cli, ["init-db", "--reset-engine"])

    assert result.exit_code == 0
    assert db_path.exists()
    assert "Database initialized" in result.output


def test_add_and_generate_derived_cli(tmp_path, monkeypatch):
    db_path = tmp_path / "problems.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    runner = CliRunner()
    problem_file = tmp_path / "problem.tex"
    solution_file = tmp_path / "solution.tex"
    problem_file.write_text("Sample problem text")
    solution_file.write_text("Sample solution text")

    problem_id = "phy_test_cli"

    add_result = runner.invoke(
        cli,
        [
            "add",
            "--subject",
            "physics",
            "--chapter",
            "Gravitation",
            "--topic",
            "Orbit",
            "--tag",
            "energy",
            "--file",
            str(problem_file),
            "--solution-file",
            str(solution_file),
            "--exam-tag",
            "jee_main",
            "--created-by",
            "tester",
            "--problem-id",
            problem_id,
            "--reset-engine",
        ],
    )
    assert add_result.exit_code == 0
    assert problem_id in add_result.output

    payload_file = tmp_path / "payload.json"
    payload_file.write_text(
        json.dumps(
            {
                "stem": "Derived stem",
                "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
                "answer": "A",
                "solution": "Derived rationale",
            }
        )
    )

    derived_result = runner.invoke(
        cli,
        [
            "generate",
            "derived",
            problem_id,
            "--to",
            "mcq_single",
            "--payload-file",
            str(payload_file),
            "--prompt-version",
            "v1",
            "--status",
            "accepted",
            "--pdf-path",
            "assets/pdfs/test.pdf",
            "--reset-engine",
        ],
    )

    assert derived_result.exit_code == 0
    assert "Derived problem recorded" in derived_result.output

    reset_engine()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        saved = repo.get_problem(problem_id)

    assert saved.original_form.problem_text == "Sample problem text"
    assert saved.metadata.chapter == "Gravitation"
    assert saved.derived.mcq_single is not None
    assert saved.derived.mcq_single.payload.stem == "Derived stem"
    assert saved.derived.mcq_single.status == schemas.DerivedProblemStatus.ACCEPTED
