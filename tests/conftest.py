from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import pytest
from click.testing import CliRunner

from maya.cli.main import cli
from maya.core.db import reset_engine


@pytest.fixture
def cli_runner(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> CliRunner:
    """Provide a Click runner bound to a fresh SQLite database."""

    db_path = tmp_path / "maya.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))
    runner = CliRunner()
    try:
        yield runner
    finally:
        reset_engine()


@pytest.fixture
def invoke_cli(cli_runner: CliRunner):
    """Helper to invoke the Maya CLI with assertions left to the caller."""

    def _invoke(args: Iterable[str], *, input_text: str | None = None):
        return cli_runner.invoke(cli, list(args), input=input_text)

    return _invoke


@pytest.fixture
def manifest_data() -> dict:
    manifest_path = Path("manifest.json")
    return json.loads(manifest_path.read_text())
