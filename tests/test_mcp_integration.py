"""Tests for MCP (Model Context Protocol) integration."""

from __future__ import annotations

import json
from pathlib import Path
from click.testing import CliRunner

import pytest

from maya.cli import cli


class TestMCPIntegration:
    """Test MCP integration and configuration."""
    
    def test_manifest_mcp_compatibility(self):
        """Test that manifest.json is MCP-compatible."""
        manifest_path = Path("manifest.json")
        assert manifest_path.exists()
        
        manifest_data = json.loads(manifest_path.read_text())
        
        # Check MCP-required fields
        assert "name" in manifest_data
        assert "version" in manifest_data
        assert "tools" in manifest_data
        
        # Check entrypoint for MCP
        assert "entrypoint" in manifest_data
        assert manifest_data["entrypoint"]["type"] == "cli"
        assert manifest_data["entrypoint"]["command"] == "maya"
        
        # Check tool schemas are MCP-compatible
        for tool in manifest_data["tools"]:
            assert "name" in tool
            assert "description" in tool
            assert "input_schema" in tool
            assert "output_schema" in tool
            
            # Check schema structure
            input_schema = tool["input_schema"]
            assert input_schema["type"] == "object"
            assert "properties" in input_schema
            
            output_schema = tool["output_schema"]
            assert output_schema["type"] == "object"
            assert "properties" in output_schema
    
    def test_tool_command_json_output(self, tmp_path, monkeypatch):
        """Test tool command with JSON output for MCP compatibility."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        
        # Initialize database and add test problem
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item MCP test problem")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_mcp_test',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Test tool command with JSON output
        payload = json.dumps({"subject": "physics", "limit": 1})
        result = runner.invoke(cli, [
            'tool', 'get_problems', '--json'
        ], input=payload)
        
        assert result.exit_code == 0
        
        # Parse JSON output
        output_data = json.loads(result.output)
        assert "rows" in output_data
        assert len(output_data["rows"]) >= 1
        assert output_data["rows"][0]["problem_id"] == "phy_mcp_test"
    
    def test_tool_command_all_tools(self):
        """Test that all manifest tools are available via tool command."""
        manifest_path = Path("manifest.json")
        manifest_data = json.loads(manifest_path.read_text())
        
        runner = CliRunner()
        result = runner.invoke(cli, ['tool', '--help'])
        
        # Check that all manifest tools are listed
        for tool in manifest_data["tools"]:
            tool_name = tool["name"]
            assert tool_name in result.output
    
    def test_mcp_tool_schemas_validation(self):
        """Test that tool schemas match expected MCP format."""
        manifest_path = Path("manifest.json")
        manifest_data = json.loads(manifest_path.read_text())
        
        # Test specific tool schemas
        get_problems_tool = next(
            (tool for tool in manifest_data["tools"] if tool["name"] == "get_problems"),
            None
        )
        assert get_problems_tool is not None
        
        # Check input schema
        input_schema = get_problems_tool["input_schema"]
        assert "subject" in input_schema["properties"]
        assert "limit" in input_schema["properties"]
        assert input_schema["properties"]["limit"]["default"] == 5
        
        # Check output schema
        output_schema = get_problems_tool["output_schema"]
        assert "rows" in output_schema["properties"]
        assert "total" in output_schema["properties"]
        assert "truncated" in output_schema["properties"]
    
    def test_create_dpp_tool_enhanced_schema(self):
        """Test create_dpp tool has enhanced schema for structured format."""
        manifest_path = Path("manifest.json")
        manifest_data = json.loads(manifest_path.read_text())
        
        create_dpp_tool = next(
            (tool for tool in manifest_data["tools"] if tool["name"] == "create_dpp"),
            None
        )
        assert create_dpp_tool is not None
        
        # Check enhanced input schema
        input_schema = create_dpp_tool["input_schema"]
        properties = input_schema["properties"]
        
        assert "format" in properties
        assert "structured" in properties["format"]["enum"]
        assert properties["format"]["default"] == "structured"
        
        assert "include_solutions" in properties
        assert properties["include_solutions"]["default"] is True
        
        assert "include_answer_key" in properties
        assert properties["include_answer_key"]["default"] is True
        
        # Check enhanced output schema
        output_schema = create_dpp_tool["output_schema"]
        output_properties = output_schema["properties"]
        
        assert "main_file" in output_properties
        assert "answer_key_file" in output_properties
        assert "total_problems" in output_properties
        assert "files_created" in output_properties


class TestMCPConfiguration:
    """Test MCP configuration examples and setup."""
    
    def test_create_mcp_config_example(self, tmp_path):
        """Create an example MCP configuration file."""
        mcp_config = {
            "mcpServers": {
                "maya": {
                    "command": "maya",
                    "args": ["tool"],
                    "env": {
                        "DPP_DB_PATH": str(tmp_path / "maya_problems.db")
                    },
                    "disabled": False,
                    "autoApprove": [
                        "get_problems",
                        "create_dpp"
                    ]
                }
            }
        }
        
        config_file = tmp_path / "mcp.json"
        config_file.write_text(json.dumps(mcp_config, indent=2))
        
        # Validate the config
        assert config_file.exists()
        loaded_config = json.loads(config_file.read_text())
        assert "mcpServers" in loaded_config
        assert "maya" in loaded_config["mcpServers"]
        
        maya_server = loaded_config["mcpServers"]["maya"]
        assert maya_server["command"] == "maya"
        assert "tool" in maya_server["args"]
        assert not maya_server["disabled"]
    
    def test_mcp_workspace_config_example(self, tmp_path):
        """Create workspace-level MCP configuration."""
        kiro_dir = tmp_path / ".kiro" / "settings"
        kiro_dir.mkdir(parents=True)
        
        workspace_mcp_config = {
            "mcpServers": {
                "maya-local": {
                    "command": "python",
                    "args": ["-m", "maya.cli", "tool"],
                    "env": {
                        "DPP_DB_PATH": "./data/problems.db",
                        "MAYA_CLASSIFICATION_MODEL": "gpt-5-mini",
                        "MAYA_GENERATION_MODEL": "gpt-5"
                    },
                    "disabled": False,
                    "autoApprove": [
                        "get_problems",
                        "create_dpp",
                        "review_problem"
                    ]
                }
            }
        }
        
        config_file = kiro_dir / "mcp.json"
        config_file.write_text(json.dumps(workspace_mcp_config, indent=2))
        
        # Validate workspace config
        assert config_file.exists()
        loaded_config = json.loads(config_file.read_text())
        
        maya_local = loaded_config["mcpServers"]["maya-local"]
        assert "gpt-5-mini" in maya_local["env"]["MAYA_CLASSIFICATION_MODEL"]
        assert "gpt-5" in maya_local["env"]["MAYA_GENERATION_MODEL"]


class TestToolCommandIntegration:
    """Test tool command integration for MCP usage."""
    
    def test_tool_command_stdin_input(self, tmp_path, monkeypatch):
        """Test tool command accepts JSON via stdin."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        # Test with JSON input via stdin
        payload = json.dumps({
            "subject": "physics",
            "limit": 5,
            "display": "json"
        })
        
        result = runner.invoke(cli, [
            'tool', 'get_problems', '--json'
        ], input=payload)
        
        assert result.exit_code == 0
        
        # Should return valid JSON
        try:
            output_data = json.loads(result.output)
            assert "rows" in output_data
            assert "total" in output_data
        except json.JSONDecodeError:
            pytest.fail("Tool command did not return valid JSON")
    
    def test_tool_command_file_input(self, tmp_path, monkeypatch):
        """Test tool command accepts JSON via file input."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        # Create input file
        input_file = tmp_path / "input.json"
        payload = {
            "count": 1,
            "format": "json",
            "output": str(tmp_path / "test_dpp.json")
        }
        input_file.write_text(json.dumps(payload))
        
        # Test with file input
        result = runner.invoke(cli, [
            'tool', 'create_dpp', '--json', '--input', str(input_file)
        ])
        
        assert result.exit_code == 0
        
        # Should return valid JSON
        try:
            output_data = json.loads(result.output)
            assert "status" in output_data
        except json.JSONDecodeError:
            pytest.fail("Tool command did not return valid JSON")
    
    def test_all_tools_json_compatibility(self, tmp_path, monkeypatch):
        """Test that all tools work with JSON input/output."""
        db_path = tmp_path / "test.db"
        monkeypatch.setenv("DPP_DB_PATH", str(db_path))
        
        runner = CliRunner()
        runner.invoke(cli, ['database', 'init', '--reset-engine'])
        
        # Add test problem for tools that need it
        tex_file = tmp_path / "test.tex"
        tex_file.write_text("\\item Test problem for all tools")
        
        runner.invoke(cli, [
            'ingest', 'tex', str(tex_file),
            '--subject', 'physics',
            '--problem-id', 'phy_all_tools_test',
            '--no-interactive',
            '--reset-engine'
        ])
        
        # Test get_problems
        result = runner.invoke(cli, [
            'tool', 'get_problems', '--json'
        ], input='{"subject": "physics", "limit": 1}')
        assert result.exit_code == 0
        assert json.loads(result.output)  # Valid JSON
        
        # Test create_dpp
        dpp_payload = {
            "count": 1,
            "format": "json",
            "output": str(tmp_path / "dpp_test.json")
        }
        result = runner.invoke(cli, [
            'tool', 'create_dpp', '--json'
        ], input=json.dumps(dpp_payload))
        assert result.exit_code == 0
        assert json.loads(result.output)  # Valid JSON


if __name__ == "__main__":
    pytest.main([__file__])