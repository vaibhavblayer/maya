from click.testing import CliRunner

from maya.cli.main import cli


def test_init_db_command_creates_database(tmp_path, monkeypatch):
    db_path = tmp_path / "problems.db"
    monkeypatch.setenv("DPP_DB_PATH", str(db_path))

    runner = CliRunner()
    result = runner.invoke(cli, ["init-db", "--reset-engine"])

    assert result.exit_code == 0
    assert db_path.exists()
    assert "Database initialized" in result.output
