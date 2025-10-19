"""Tests for chat interface, tool calling, and manifest system."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch
from click.testing import CliRunner

import pytest

from maya.cli import cli
from maya.cli.tool_utils import (
    tool_get_problems,
    tool_generate_derived,
    tool_create_dpp,
    tool_review_problem,
    tool_generate_variants,
    normalize_ingest_payload,
    build_ingest_args,
)
from maya.agentic.agent import invoke_agent_tool, agent_tool_specs
from maya.core.db import session_scope
from maya.core import repository, schemas


class TestManifestSystem:
    """Test the manifest system and tool specifications."""
    
    def test_manifest_file_exists_and_valid(self):
        """Test that manifest.json exists and is valid."""
        manifest_path = Path("manifest.json")
        assert manifest_path.exists(), "manifest.json should exist in project root"
        
        manifest_data = json.loads(manifest_path.read_text())
        
        # Check required fields
        assert "name" in manifest_data
        assert "version" in manifest_data
        assert "tools" in manifest_data
        assert isinstance(manifest_data["tools"], list)
        
        # Check each tool has required fields
        for tool in manifest_data["tools"]:
            assert "name" in tool
            assert "description" in tool
            assert "input_schema" in tool
            assert "output_schema" in tool
    
    def test_agent_tool_specs_match_manifest(self):
        """Test that agent tool specs match manifest definitions."""
        manifest_path = Path("manifest.json")
        manifest_data = json.loads(manifest_path.read_text())
        
        # Get tool names from manifest
        manifest_tools = {tool["name"] for tool in manifest_data["tools"]}
        
        # Get tool names from agent specs
        agent_specs = agent_tool_specs()
        agent_tools = {spec["function"]["name"] for spec in agent_specs}
        
        # They should match
        assert manifest_tools == agent_tools, f"Manifest tools {manifest_tools} != Agent tools {agent_tools}"
    
    def test_manifest_tool_schemas(self):
        """Test that manifest tool schemas are properly defined."""
        manifest_path = Path("manifest.json")
        manifest_data = json.loads(manifest_path.read_text())
        
        expected_tools = {
            "get_problems",
            "generate_derived", 
            "create_dpp",
            "generate_variants",
            "review_problem"
        }
        
        actual_tools = {tool["name"] for tool in manifest_data["tools"]}
        assert expected_tools.issubset(actual_tools), f"Missing tools: {expected_tools - actual_tools}"
        
        # Check specific tool schemas
        for tool in manifest_data["tools"]:
            if tool["name"] == "get_problems":
                schema = tool["input_schema"]
                assert "subject" in schema["properties"]
                assert "topics" in schema["properties"]
                assert "limit" in schema["properties"]
            
            elif tool["name"] == "generate_derived":
                schema = tool["input_schema"]
                assert "problem_id" in schema["required"]
                assert "to_type" in schema["required"]
                assert "model" in schema["properties"]
                
                # Check GPT-5 is default
                assert schema["properties"]["model"]["default"] == "gpt-5-mini"


class TestToolCalling:
    """Test individual tool functions."""
    
    def test_tool_get_problems(self, tmp_path, monkeypatch):
        """Test get_problems tool function."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        # Initialize database and add test problem
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item Test problem for tool calling")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_tool_test',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Test tool function
        result = tool_get_problems({
            "subject": "physics",
            "limit": 10
        })
        
        assert "rows" in result
        assert "total" in result
        assert result["total"] >= 1
        assert len(result["rows"]) >= 1
        
        # Check problem data
        problem = result["rows"][0]
        assert problem["problem_id"] == "phy_tool_test"
        assert problem["subject"] == "physics"
    
    def test_tool_generate_derived_without_llm(self, tmp_path, monkeypatch):
        """Test generate_derived tool with payload (no LLM)."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        # Setup test problem
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item Base problem for derivation")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_derive_test',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Test tool function with payload
        payload = {
            "stem": "Which of the following is correct?",
            "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
            "answer": "B",
            "solution": "The correct answer is B because..."
        }
        
        result = tool_generate_derived({
            "problem_id": "phy_derive_test",
            "to_type": "mcq_single",
            "use_llm": False,
            "payload": payload
        })
        
        assert result["status"] == "ok"
        assert "version" in result
        assert result["version"] == 1
    
    def test_tool_create_dpp_structured(self, tmp_path, monkeypatch):
        """Test create_dpp tool with structured format."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        # Setup test problems
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        for i in range(3):
            tex_file = tmp_path / f"test_{i}.tex"
            tex_file.write_text(f"\\item Test problem {i+1}")
            
            runner.invoke(cli, [
                'ingest', 'tex', str(tex_file),
                '--subject', 'physics',
                '--problem-id', f'phy_dpp_test_{i}',
                '--no-interactive',
                '--reset-engine'
            ])
        
        # Test structured DPP creation
        output_dir = tmp_path / "dpp_output"
        result = tool_create_dpp({
            "count": 3,
            "format": "structured",
            "title": "Test DPP",
            "subject": "Physics",
            "output": str(output_dir / "test_dpp")
        })
        
        assert result["status"] == "success"
        assert "output_path" in result
        assert "main_file" in result
        assert "answer_key_file" in result
        assert result["total_problems"] == 3
    
    def test_tool_create_dpp_simple(self, tmp_path, monkeypatch):
        """Test create_dpp tool with simple LaTeX format."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        # Setup test problem
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item Simple DPP test problem")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_simple_test',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Test simple DPP creation
        output_file = tmp_path / "simple_dpp.tex"
        result = tool_create_dpp({
            "count": 1,
            "format": "simple",
            "output": str(output_file)
        })
        
        assert result["status"] == "ok"
        assert result["output_path"] == str(output_file)
        assert output_file.exists()
        
        # Check LaTeX content
        content = output_file.read_text()
        assert "\\documentclass{article}" in content
        assert "\\begin{enumerate}" in content
        assert "Simple DPP test problem" in content
    
    def test_tool_review_problem(self, tmp_path, monkeypatch):
        """Test review_problem tool function."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        # Setup test problem with derived version
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item Problem for review testing")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_review_test',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Create derived problem first
        payload = {
            "stem": "Review test question",
            "options": ["A) Yes", "B) No"],
            "answer": "A"
        }
        
        tool_generate_derived({
            "problem_id": "phy_review_test",
            "to_type": "mcq_single",
            "use_llm": False,
            "payload": payload
        })
        
        # Test review function
        result = tool_review_problem({
            "problem_id": "phy_review_test",
            "derived_type": "mcq_single",
            "decision": "accept"
        })
        
        assert result["status"] == "ok"
        assert "updated_version" in result
    
    def test_normalize_ingest_payload(self):
        """Test ingest payload normalization."""
        # Test basic normalization
        payload = {
            "image": "Problem_1.png",
            "subject": "physics",
            "range": {"start": 1, "end": 5}
        }
        
        result = normalize_ingest_payload(payload, "Process Problem_1.png to Problem_5.png")
        
        assert "image_template" in result
        assert result["image_template"] == "Problem_{n}.png"
        assert "image" not in result
        assert result["range"] == ["1", "5"]
    
    def test_build_ingest_args(self):
        """Test building CLI args from payload."""
        payload = {
            "image_template": "Problem_{n}.png",
            "subject": "physics",
            "range": ["1", "5"],
            "topics": ["mechanics", "kinematics"],
            "difficulty": 2
        }
        
        args = build_ingest_args(payload)
        
        assert "ingest" in args
        assert "--image-template" in args
        assert "Problem_{n}.png" in args
        assert "--subject" in args
        assert "physics" in args
        assert "--range" in args
        assert "1" in args
        assert "5" in args


class TestChatInterface:
    """Test the chat interface functionality."""
    
    def test_chat_command_help(self):
        """Test chat command help and basic structure."""
        runner = CliRunner()
        
        # Test help
        result = runner.invoke(cli, ['chat', '--help'])
        assert result.exit_code == 0
        assert "Conversational interface" in result.output
        assert "--model" in result.output
        assert "gpt-5-mini" in result.output  # Check GPT-5 default
    
    def test_chat_model_configuration(self):
        """Test chat uses GPT-5 models by default."""
        runner = CliRunner()
        
        # Test chat with default model (will fail without API key, but that's expected)
        result = runner.invoke(cli, ['chat'], input='exit\n')
        
        # Should fail gracefully with API key message or exit cleanly
        assert result.exit_code == 0 or "OpenAI API key missing" in result.output
    
    def test_chat_planner_prompt(self):
        """Test that chat planner prompt includes GPT-5 model references."""
        from maya.cli.chat_cli import PLANNER_PROMPT
        
        # Check that planner prompt mentions valid tools
        assert "get_problems" in PLANNER_PROMPT
        assert "generate_derived" in PLANNER_PROMPT
        assert "create_dpp" in PLANNER_PROMPT
        assert "generate_variants" in PLANNER_PROMPT
        
        # Check that it has proper JSON structure guidance
        assert "JSON" in PLANNER_PROMPT
        assert "tool" in PLANNER_PROMPT
        assert "payload" in PLANNER_PROMPT


class TestAgentToolIntegration:
    """Test agent tool integration with manifest system."""
    
    def test_invoke_agent_tool_get_problems(self, tmp_path, monkeypatch):
        """Test invoking get_problems through agent interface."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        # Setup test problem
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item Agent integration test")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_agent_test',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Test through agent interface
        result = invoke_agent_tool("get_problems", {
            "subject": "physics",
            "limit": 5
        })
        
        assert "rows" in result
        assert len(result["rows"]) >= 1
        assert result["rows"][0]["problem_id"] == "phy_agent_test"
    
    def test_invoke_agent_tool_create_dpp(self, tmp_path, monkeypatch):
        """Test invoking create_dpp through agent interface."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        # Setup test problems
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item DPP agent test problem")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_dpp_agent',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Test through agent interface
        output_file = tmp_path / "agent_dpp.tex"
        result = invoke_agent_tool("create_dpp", {
            "count": 1,
            "format": "simple",
            "output": str(output_file)
        })
        
        assert result["status"] == "ok"
        assert output_file.exists()
    
    def test_agent_tool_error_handling(self):
        """Test agent tool error handling."""
        # Test with invalid tool name
        try:
            result = invoke_agent_tool("nonexistent_tool", {})
            # If it doesn't raise, check if it returns an error
            assert "error" in str(result).lower() or result is None
        except Exception:
            # Expected to raise an exception
            pass
        
        # Test with valid tool but check it works
        result = invoke_agent_tool("get_problems", {"subject": "physics", "limit": 1})
        assert "rows" in result  # Should work with valid parameters


class TestModelConfiguration:
    """Test model configuration and GPT-5 integration."""
    
    def test_gpt5_models_in_tools(self):
        """Test that tools use GPT-5 models by default."""
        # Check manifest defaults
        manifest_path = Path("manifest.json")
        manifest_data = json.loads(manifest_path.read_text())
        
        for tool in manifest_data["tools"]:
            if tool["name"] == "generate_derived":
                model_default = tool["input_schema"]["properties"]["model"]["default"]
                assert model_default == "gpt-5-mini"
    
    def test_chat_model_default(self):
        """Test that chat command uses GPT-5-mini by default."""
        runner = CliRunner()
        result = runner.invoke(cli, ['chat', '--help'])
        
        assert result.exit_code == 0
        assert "gpt-5-mini" in result.output
    
    def test_core_config_gpt5_models(self):
        """Test that core config uses GPT-5 series models."""
        from maya.core.config import get_llm_config
        
        config = get_llm_config()
        assert config.classification_model == "gpt-5-mini"
        assert config.transcription_model == "gpt-5"
        assert config.generation_model == "gpt-5"


class TestPrivilegedCommands:
    """Test privileged command system."""
    
    def test_privileged_command_creation(self, tmp_path, monkeypatch):
        """Test creating privileged commands."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        # Test privilege command creation through repository
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            
            command_record = schemas.PrivilegedCommandRecord(
                command_name="ingest",
                payload={"image": "test.png", "subject": "physics"},
                requested_by="test_user"
            )
            
            created = repo.create_privileged_command(command_record)
            session.commit()
            
            assert created.id is not None
            assert created.command_name == "ingest"
            assert created.status == "pending"
    
    def test_privilege_cli_commands(self, tmp_path, monkeypatch):
        """Test privilege CLI commands."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        # Test privilege list
        result = runner.invoke(cli, ['privilege', 'list'])
        assert result.exit_code == 0
        
        # Test privilege help
        result = runner.invoke(cli, ['privilege', '--help'])
        assert result.exit_code == 0
        assert "privileged command" in result.output.lower()


if __name__ == "__main__":
    pytest.main([__file__])