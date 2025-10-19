from __future__ import annotations

from maya.core import repository, schemas
from maya.core.db import session_scope


def _create_privileged_command(command_name: str, payload: dict | None = None) -> int:
    record = schemas.PrivilegedCommandRecord(
        command_name=command_name,
        payload=payload or {},
        requested_by="tests",
    )
    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        stored = repo.create_privileged_command(record)
        session.commit()
        return stored.id


def test_privilege_lifecycle(monkeypatch, invoke_cli):
    init_result = invoke_cli(["database", "init", "--reset-engine"])
    assert init_result.exit_code == 0

    ingest_id = _create_privileged_command("ingest", {"tex": "problem.tex"})
    reject_id = _create_privileged_command("ingest", {"tex": "other.tex"})

    list_result = invoke_cli(["privilege", "list"])
    assert list_result.exit_code == 0
    assert str(ingest_id) in list_result.output
    assert list_result.output.count("pending") >= 2

    approve_result = invoke_cli(["privilege", "approve", str(ingest_id), "--actor", "moderator"])
    assert approve_result.exit_code == 0
    assert f"Privileged command {ingest_id} approved." in approve_result.output

    reject_result = invoke_cli(["privilege", "reject", str(reject_id), "--actor", "moderator", "--note", "invalid"])
    assert reject_result.exit_code == 0
    assert f"Privileged command {reject_id} rejected." in reject_result.output

    executed = []

    def fake_execute(root_cli, command):  # noqa: ANN001
        executed.append(command.id)
        return "executed ok"

    monkeypatch.setattr("maya.cli.privilege_cli.execute_privileged_command", fake_execute)

    run_result = invoke_cli(["privilege", "run", str(ingest_id)])
    assert run_result.exit_code == 0
    assert "executed ok" in run_result.output
    assert executed == [ingest_id]

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        approved = repo.get_privileged_command(ingest_id)
        rejected = repo.get_privileged_command(reject_id)

    assert approved.status == "executed"
    assert approved.result_summary == "executed ok"
    assert rejected.status == "rejected"


def test_tool_command_validation(invoke_cli):
    bad_result = invoke_cli(["tool", "unknown", "--json"], input_text="{}")
    assert bad_result.exit_code != 0
    assert "Unknown tool" in bad_result.output

    malformed_result = invoke_cli(["tool", "get_problems"], input_text="{not json")
    assert malformed_result.exit_code != 0
    assert "Invalid JSON input" in malformed_result.output
