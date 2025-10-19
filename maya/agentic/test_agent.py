"""Simple tests for the improved agentic module."""

from __future__ import annotations

import json
from pathlib import Path

def test_manifest_loading():
    """Test that manifest loading works correctly."""
    from maya.agentic.agent import load_manifest, ManifestError
    
    try:
        manifest = load_manifest()
        assert isinstance(manifest, dict)
        assert "tools" in manifest
        print("✓ Manifest loading works")
    except ManifestError as e:
        print(f"✗ Manifest loading failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False
    
    return True


def test_tool_specs():
    """Test tool specification generation."""
    from maya.agentic.agent import agent_tool_specs, get_available_tools
    
    try:
        specs = agent_tool_specs()
        assert isinstance(specs, list)
        assert len(specs) > 0
        
        tools = get_available_tools()
        assert isinstance(tools, list)
        assert len(tools) > 0
        
        print(f"✓ Tool specs generated: {len(specs)} tools available")
        print(f"  Available tools: {', '.join(tools)}")
    except Exception as e:
        print(f"✗ Tool specs generation failed: {e}")
        return False
        
    return True


def test_agent_config():
    """Test agent configuration building."""
    from maya.agentic.agent import build_agent_config, validate_agent_config
    
    try:
        config = build_agent_config(
            model="gpt-5-mini",
            temperature=0.7,
            parallel_tool_calls=True
        )
        
        assert isinstance(config, dict)
        assert config["model"] == "gpt-5-mini"
        assert config["temperature"] == 0.7
        assert "tools" in config
        
        # Validate the config
        issues = validate_agent_config(config)
        assert len(issues) == 0, f"Config validation issues: {issues}"
        
        print("✓ Agent config building and validation works")
    except Exception as e:
        print(f"✗ Agent config building failed: {e}")
        return False
        
    return True


def test_curriculum_functions():
    """Test curriculum utility functions."""
    from maya.agentic.curriculum import (
        validate_selection,
        find_chapters_for_topic,
        suggest_topics_for_chapter
    )
    
    try:
        # Test validation
        is_valid, missing = validate_selection("Kinematics", ["Speed", "Velocity"])
        assert is_valid, f"Validation failed: {missing}"
        
        # Test invalid selection
        is_valid, missing = validate_selection("Kinematics", ["Invalid Topic"])
        assert not is_valid
        
        # Test chapter finding
        chapters = find_chapters_for_topic("velocity")
        assert len(chapters) > 0
        
        # Test topic suggestions
        suggestions = suggest_topics_for_chapter("Kinematics")
        assert len(suggestions) > 0
        
        print("✓ Curriculum functions work correctly")
    except Exception as e:
        print(f"✗ Curriculum functions failed: {e}")
        return False
        
    return True


def test_error_handling():
    """Test error handling in agent functions."""
    from maya.agentic.agent import invoke_agent_tool, ToolNotFoundError, ToolValidationError
    
    try:
        # Test unknown tool
        try:
            invoke_agent_tool("nonexistent_tool", {})
            assert False, "Should have raised ToolNotFoundError"
        except ToolNotFoundError:
            pass  # Expected
            
        # Test invalid arguments (this might not fail depending on tool implementation)
        # Just ensure it doesn't crash unexpectedly
        
        print("✓ Error handling works correctly")
    except Exception as e:
        print(f"✗ Error handling test failed: {e}")
        return False
        
    return True


def run_all_tests():
    """Run all tests and report results."""
    tests = [
        test_manifest_loading,
        test_tool_specs,
        test_agent_config,
        test_curriculum_functions,
        test_error_handling,
    ]
    
    passed = 0
    total = len(tests)
    
    print("Running agentic module tests...\n")
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print(f"Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed!")
    else:
        print("❌ Some tests failed")
        
    return passed == total


if __name__ == "__main__":
    run_all_tests()