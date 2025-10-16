import json

from click.testing import CliRunner

from pathlib import Path

from maya.cli.main import cli
from maya.core import repository, schemas
from maya.core.db import reset_engine, session_scope
from maya.ai_tools import derived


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


def test_generate_derived_cli_with_llm(monkeypatch, tmp_path):
    db_path = tmp_path / "problems.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    runner = CliRunner()
    problem_file = tmp_path / "problem.tex"
    problem_file.write_text("Original problem text")

    add_result = runner.invoke(
        cli,
        [
            "add",
            "--subject",
            "physics",
            "--file",
            str(problem_file),
            "--problem-id",
            "phy_llm",
            "--reset-engine",
        ],
    )
    assert add_result.exit_code == 0

    class DummyGenerator:
        def __init__(self, model: str) -> None:  # noqa: ANN001
            self.model = model

        def generate(self, problem_id, derived_type, **kwargs):  # noqa: ANN001
            with session_scope() as session:
                repo = repository.ProblemRepository(session)
                version = repo.next_derived_version(problem_id, derived_type)
                status_value = kwargs.get("status", schemas.DerivedProblemStatus.DRAFT)
                if isinstance(status_value, str):
                    status_value = schemas.DerivedProblemStatus(status_value)
                record = schemas.DerivedProblemRecord(
                    derived_type=derived_type,
                    status=status_value,
                    version=version,
                    prompt_version=kwargs.get("prompt_version"),
                    payload=schemas.DerivedProblemPayload.model_validate(
                        {
                            "stem": "Derived stem",
                            "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
                            "answer": "A",
                            "solution": "Solution",
                        }
                    ),
                    review_notes=kwargs.get("review_notes"),
                )
                repo.add_derived_problem(problem_id, record)

            return derived.GenerationResult(
                problem_id=problem_id,
                derived_type=derived_type,
                version=version,
                payload={
                    "question_text": "Derived question",
                    "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
                    "correct_answer": "A",
                    "solution": "Solution",
                    "rationale": "Because",
                },
                status=status_value,
                usage={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
            )

    monkeypatch.setattr("maya.cli.main.DerivedGenerator", DummyGenerator)

    result = runner.invoke(
        cli,
        [
            "generate",
            "derived",
            "phy_llm",
            "--to",
            "mcq_single",
            "--use-llm",
            "--model",
            "gpt-test",
            "--reset-engine",
        ],
    )

    assert result.exit_code == 0
    assert "generated via LLM" in result.output

    reset_engine()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        stored = repo.get_problem("phy_llm")

    assert stored.derived.mcq_single is not None
    assert stored.derived.mcq_single.version == 1


def test_ingest_with_tex_only(tmp_path, monkeypatch):
    db_path = tmp_path / "problems.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    tex_file = tmp_path / "problem_1.tex"
    tex_file.write_text(
        "% chapter: Rotational Motion\n"
        "% topics: ['Moment of inertia']\n"
        "% type: mcq_sc\n"
        "\\item Sample problem text\n"
    )

    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "ingest",
            "--tex",
            str(tex_file),
            "--subject",
            "physics",
            "--id-template",
            "phy_ingest_tex",
            "--reset-engine",
        ],
    )

    assert result.exit_code == 0
    reset_engine()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        stored = repo.get_problem("phy_ingest_tex")

    assert stored.metadata.chapter == "Rotational Motion"
    assert stored.metadata.topics == ["Moment of inertia"]
    assert stored.original_form.type == schemas.ProblemFormType.MCQ_SINGLE


def test_ingest_with_image_only_uses_llm_transcriber(tmp_path, monkeypatch):
    db_path = tmp_path / "problems.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    image_path = tmp_path / "Problem_1.png"
    image_path.write_bytes(b"fake")

    def fake_classify(path: str, model: str, allowed_types: list[str], *, reasoning_effort=None):  # noqa: ANN001
        return (
            {
                "type": "mcq_sc",
                "subject": "Physics",
                "chapter": "Rotational Motion",
                "topics": ["Moment of inertia"],
                "difficulty": "Medium",
            },
            {"total_tokens": 0},
        )

    class DummyTranscriber:
        def __init__(self, model: str) -> None:  # noqa: ANN001
            self.model = model

        def transcribe(self, image: Path, derived_type):  # noqa: ANN001
            return {
                "problem_text": "\\item Transcribed problem",
                "solution_text": None,
                "type": "mcq_sc",
            }

    monkeypatch.setattr("maya.cli.main.classify_image", fake_classify)
    monkeypatch.setattr("maya.cli.main.ImageTranscriber", DummyTranscriber)

    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "ingest",
            "--image",
            str(image_path),
            "--subject",
            "physics",
            "--id-template",
            "phy_ingest_image",
            "--llm-transcribe",
            "--reset-engine",
        ],
    )

    assert result.exit_code == 0
    reset_engine()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        stored = repo.get_problem("phy_ingest_image")

    assert stored.metadata.chapter == "Rotational Motion"
    assert stored.original_form.problem_text.startswith("\\item Transcribed problem")


def test_ingest_generate_creates_derived(monkeypatch, tmp_path):
    db_path = tmp_path / "problems.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    tex_file = tmp_path / "problem_2.tex"
    tex_file.write_text(
        "% chapter: Rotational Motion\n"
        "% topics: ['Moment of inertia']\n"
        "% type: subjective\n"
        "\\item Sample derived generation problem\n"
        "\\begin{solution}Solution text\\end{solution}\n"
    )

    generated_calls: list[tuple[str, schemas.ProblemFormType]] = []

    class DummyGenerator:
        def __init__(self, model: str) -> None:  # noqa: ANN001
            self.model = model

        def generate(self, problem_id, derived_type, **kwargs):  # noqa: ANN001
            generated_calls.append((problem_id, derived_type))
            with session_scope() as session:
                repo = repository.ProblemRepository(session)
                record = schemas.DerivedProblemRecord(
                    derived_type=derived_type,
                    status=schemas.DerivedProblemStatus.DRAFT,
                    version=repo.next_derived_version(problem_id, derived_type),
                    payload=schemas.DerivedProblemPayload.model_validate(
                        {
                            "stem": "Auto stem",
                            "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
                            "answer": "A",
                            "solution": "Auto solution",
                        }
                    ),
                )
                repo.add_derived_problem(problem_id, record)

            return derived.GenerationResult(
                problem_id=problem_id,
                derived_type=derived_type,
                version=1,
                payload={
                    "question_text": "Auto stem",
                    "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
                    "correct_answer": "A",
                    "solution": "Auto solution",
                },
                status=schemas.DerivedProblemStatus.DRAFT,
                usage={"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
            )

    monkeypatch.setattr("maya.cli.main.DerivedGenerator", DummyGenerator)

    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "ingest",
            "--tex",
            str(tex_file),
            "--subject",
            "physics",
            "--id-template",
            "phy_auto",
            "--generate",
            "mcq_single",
            "--generate-model",
            "gpt-test",
            "--reset-engine",
        ],
    )

    assert result.exit_code == 0
    assert generated_calls == [("phy_auto", schemas.ProblemFormType.MCQ_SINGLE)]

    reset_engine()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        stored = repo.get_problem("phy_auto")

    assert stored.derived.mcq_single is not None


def test_tool_commands_end_to_end(tmp_path, monkeypatch):
    db_path = tmp_path / "problems.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    tex_file = tmp_path / "tool_problem.tex"
    tex_file.write_text(
        "% chapter: Gravitation\n"
        "% topics: ['Satellite Motion']\n"
        "% type: subjective\n"
        "\\item Tool problem text\\n"
        "\\begin{solution}Solution\\end{solution}\n"
    )

    runner = CliRunner()
    ingest_result = runner.invoke(
        cli,
        [
            "ingest",
            "--tex",
            str(tex_file),
            "--subject",
            "physics",
            "--id-template",
            "phy_tool",
            "--reset-engine",
        ],
    )
    assert ingest_result.exit_code == 0

    # get_problems
    payload_get = {
        "subject": "physics",
        "topics": ["Satellite Motion"],
        "limit": 5,
    }
    get_result = runner.invoke(cli, ["tool", "get_problems", "--json"], input=json.dumps(payload_get))
    assert get_result.exit_code == 0
    problems_response = json.loads(get_result.output)
    assert any(item["problem_id"] == "phy_tool" for item in problems_response["rows"])

    # generate_derived using payload
    payload_generate = {
        "problem_id": "phy_tool",
        "to_type": "mcq_single",
        "use_llm": False,
        "payload": {
            "question_text": "Derived question",
            "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
            "correct_answer": "A",
            "solution": "Solution",
        },
    }
    generate_result = runner.invoke(
        cli,
        ["tool", "generate_derived", "--json"],
        input=json.dumps(payload_generate),
    )
    assert generate_result.exit_code == 0
    gen_response = json.loads(generate_result.output)
    assert gen_response["status"] == "ok"

    # review derived problem
    payload_review = {
        "problem_id": "phy_tool",
        "target": "derived",
        "derived_type": "mcq_single",
        "decision": "accept",
    }
    review_result = runner.invoke(
        cli,
        ["tool", "review_problem", "--json"],
        input=json.dumps(payload_review),
    )
    assert review_result.exit_code == 0
    review_response = json.loads(review_result.output)
    assert review_response["status"] == "ok"

    # create_dpp
    dpp_output = tmp_path / "dpp.tex"
    payload_dpp = {
        "topics": ["Satellite Motion"],
        "count": 1,
        "format": "latex",
        "output": str(dpp_output),
    }
    dpp_result = runner.invoke(
        cli,
        ["tool", "create_dpp", "--json"],
        input=json.dumps(payload_dpp),
    )
    assert dpp_result.exit_code == 0
    dpp_response = json.loads(dpp_result.output)
    assert dpp_response["status"] == "ok"
    assert dpp_output.exists()

    reset_engine()
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        stored = repo.get_problem("phy_tool")

    assert stored.derived.mcq_single is not None
    assert stored.derived.mcq_single.status == schemas.DerivedProblemStatus.ACCEPTED


def test_chat_wrapper(monkeypatch, tmp_path):
    db_path = tmp_path / "chat.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    tex_file = tmp_path / "chat.tex"
    tex_file.write_text(
        "% chapter: Gravitation\n"
        "% topics: ['Satellite Motion']\n"
        "% type: subjective\n"
        "\\item Chat problem text\\n"
    )

    runner = CliRunner()
    ingest_result = runner.invoke(
        cli,
        [
            "ingest",
            "--tex",
            str(tex_file),
            "--subject",
            "physics",
            "--id-template",
            "phy_chat",
            "--reset-engine",
        ],
    )
    assert ingest_result.exit_code == 0

    outputs = iter(
        [
            json.dumps(
                {
                    "tool": "get_problems",
                    "payload": {
                        "subject": "physics",
                        "topics": ["Satellite Motion"],
                        "limit": 1,
                    },
                }
            )
        ]
    )

    class DummyResponses:
        def create(self, **kwargs):
            text = next(outputs)

            class Resp:
                output_text = text

            return Resp()

    class DummyOpenAI:
        def __init__(self):
            self.responses = DummyResponses()

    monkeypatch.setattr("maya.cli.main.OpenAI", lambda: DummyOpenAI())

    chat_input = "Show me satellite motion problems\nexit\n"
    chat_result = runner.invoke(cli, ["chat", "--model", "dummy"], input=chat_input)
    assert chat_result.exit_code == 0
    assert "phy_chat" in chat_result.output
