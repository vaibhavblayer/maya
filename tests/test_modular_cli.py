"""Tests for the modular Maya CLI."""

from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner

from maya.cli import cli
from maya.core.db import session_scope
from maya.core import repository


class TestModularCLI:
    """Test the modular CLI structure and commands."""
    
    def test_main_help_shows_all_commands(self):
        """Test that main help shows all modular commands."""
        runner = CliRunner()
        result = runner.invoke(cli, ['--help'])
        
        assert result.exit_code == 0
        assert "database" in result.output
        assert "ingest" in result.output
        assert "generate" in result.output
        assert "pipeline" in result.output
        assert "status" in result.output
    
    def test_database_commands(self, tmp_path, monkeypatch):
        """Test database command group."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        
        # Test database init
        result = runner.invoke(cli, ['database', 'init', '--reset-engine'])
        assert result.exit_code == 0
        assert "Database initialized" in result.output
        assert db_path.exists()
        
        # Test database status
        result = runner.invoke(cli, ['database', 'status'])
        assert result.exit_code == 0
        assert "Database Status" in result.output
    
    def test_ingest_tex_command(self, tmp_path, monkeypatch):
        """Test ingest tex command."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        
        # Initialize database
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        # Create test LaTeX file
        tex_file = tmp_path / "test.tex"
        tex_file.write_text(
            "% subject: physics\n"
            "% chapter: Mechanics\n"
            "% topics: ['kinematics']\n"
            "% difficulty: 2\n"
            "\\item Test problem statement\n"
            "\\begin{solution}Test solution\\end{solution}\n"
        )
        
        # Test ingest tex
        result = runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--problem-id', 'phy_test_problem',
            '--no-interactive',
            '--reset-engine'
        ])
        
        assert result.exit_code == 0
        assert "Ingested" in result.output or "succeeded" in result.output
        
        # Verify problem was created
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            problem = repo.get_problem('phy_test_problem')
            assert problem.metadata.subject.value == 'physics'
            assert problem.metadata.chapter == 'Mechanics'
    
    def test_generate_derived_command(self, tmp_path, monkeypatch):
        """Test generate derived command."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        
        # Initialize database and create base problem
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item Base problem for generation")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_base_problem',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Test generate derived (without actually calling LLM)
        result = runner.invoke(cli, [
            'generate', 'derived', 'phy_base_problem',
            '--to', 'mcq_single',
            '--no-llm',  # Don't use LLM for test
            '--reset-engine'
        ])
        
        # Should fail without payload file, but command structure should work
        assert result.exit_code != 0
        assert "Provide --payload-file or enable --use-llm" in result.output
    
    def test_status_commands(self):
        """Test status command group."""
        runner = CliRunner()
        
        # Test status show
        result = runner.invoke(cli, ['status', 'show'])
        assert result.exit_code == 0
        
        # Test status clear
        result = runner.invoke(cli, ['status', 'clear'])
        assert result.exit_code == 0
    
    def test_pipeline_commands(self, tmp_path):
        """Test pipeline command group."""
        runner = CliRunner()
        
        # Test pipeline discover
        result = runner.invoke(cli, ['pipeline', 'discover', str(tmp_path)])
        assert result.exit_code == 0
        
        # Test pipeline status (should work even with no active pipeline)
        result = runner.invoke(cli, ['status', 'pipeline'])
        assert result.exit_code == 0
    
    def test_help_shorthand(self):
        """Test that -h shorthand works for all commands."""
        runner = CliRunner()
        
        # Test main help
        result = runner.invoke(cli, ['-h'])
        assert result.exit_code == 0
        
        # Test command group help
        result = runner.invoke(cli, ['database', '-h'])
        assert result.exit_code == 0
        
        result = runner.invoke(cli, ['ingest', '-h'])
        assert result.exit_code == 0
        
        # Test subcommand help
        result = runner.invoke(cli, ['ingest', 'tex', '-h'])
        assert result.exit_code == 0
    
    def test_chat_mode_flag(self):
        """Test global chat mode flag."""
        runner = CliRunner()
        
        # Test with chat mode flag
        result = runner.invoke(cli, ['--chat-mode', 'status', 'show'])
        assert result.exit_code == 0
    
    def test_verbose_flag(self):
        """Test global verbose flag."""
        runner = CliRunner()
        
        # Test with verbose flag
        result = runner.invoke(cli, ['--verbose', 'status', 'show'])
        assert result.exit_code == 0


class TestCLIConfiguration:
    """Test CLI configuration and model defaults."""
    
    def test_gpt5_model_defaults(self):
        """Test that GPT-5 series models are used by default."""
        from maya.core.config import get_llm_config
        
        config = get_llm_config()
        assert config.classification_model == "gpt-5-mini"
        assert config.transcription_model == "gpt-5"
        assert config.generation_model == "gpt-5"
        assert config.classification_effort == "medium"
        assert config.transcription_effort == "medium"
    
    def test_generate_command_defaults(self):
        """Test that generate commands use GPT-5 by default."""
        runner = CliRunner()
        
        result = runner.invoke(cli, ['generate', 'derived', '--help'])
        assert result.exit_code == 0
        assert "gpt-5" in result.output  # Should show gpt-5 as default model


class TestCLIIntegration:
    """Integration tests for CLI workflows."""
    
    def test_complete_workflow(self, tmp_path, monkeypatch):
        """Test a complete workflow from database init to problem generation."""
        db_path = tmp_path / "workflow.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        
        # 1. Initialize database
        result = runner.invoke(cli, ['database', 'init', '--reset-engine'])
        assert result.exit_code == 0
        
        # 2. Create and ingest a problem
        tex_file = tmp_path / "workflow.tex"
        tex_file.write_text(
            "% subject: physics\n"
            "% chapter: Thermodynamics\n"
            "% difficulty: 3\n"
            "\\item A gas undergoes an isothermal process...\n"
            "\\begin{solution}Using PV = constant...\\end{solution}\n"
        )
        
        result = runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--problem-id', 'phy_workflow_test',
            '--no-interactive',
            '--reset-engine'
        ])
        assert result.exit_code == 0
        
        # 3. Check database status
        result = runner.invoke(cli, ['database', 'status'])
        assert result.exit_code == 0
        assert "1" in result.output  # Should show 1 problem
        
        # 4. Check system status
        result = runner.invoke(cli, ['status', 'show'])
        assert result.exit_code == 0
        
        # Verify the problem exists in database
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            problem = repo.get_problem('phy_workflow_test')
            assert problem.metadata.subject.value == 'physics'
            assert problem.metadata.chapter == 'Thermodynamics'
            assert problem.metadata.difficulty in [2, 3]  # Allow for parsing variations


if __name__ == "__main__":
    import pytest
    pytest.main([__file__])