"""Utilities for exposing Maya tools to the OpenAI Agent SDK.

The Agent SDK expects tool metadata (function name, description, JSON schema)
and Python callables that implement the behaviour.  We derive the metadata from
``manifest.json`` to avoid duplication, and reuse the existing CLI tool
implementations so that agent calls and CLI invocations stay in lock-step.
"""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

import jsonschema
from jsonschema import ValidationError

logger = logging.getLogger(__name__)

MANIFEST_PATH = Path(__file__).resolve().parent.parent.parent / "manifest.json"


class AgentError(Exception):
    """Base exception for agent-related errors."""
    pass


class ToolNotFoundError(AgentError):
    """Raised when a requested tool is not found."""
    pass


class ToolValidationError(AgentError):
    """Raised when tool arguments fail validation."""
    pass


class ManifestError(AgentError):
    """Raised when manifest loading or parsing fails."""
    pass


@lru_cache(maxsize=1)
def load_manifest() -> dict:
    """Return the parsed MCP manifest.
    
    Raises:
        ManifestError: If manifest file is missing or invalid.
    """
    try:
        if not MANIFEST_PATH.exists():
            raise ManifestError(f"Manifest file not found: {MANIFEST_PATH}")
        
        content = MANIFEST_PATH.read_text(encoding='utf-8')
        manifest = json.loads(content)
        
        # Basic validation
        if not isinstance(manifest, dict):
            raise ManifestError("Manifest must be a JSON object")
        
        if "tools" not in manifest:
            raise ManifestError("Manifest missing 'tools' section")
            
        return manifest
        
    except json.JSONDecodeError as e:
        raise ManifestError(f"Invalid JSON in manifest: {e}") from e
    except Exception as e:
        raise ManifestError(f"Failed to load manifest: {e}") from e


ALLOWED_GET_ORDER = {
    "created_at_desc",
    "created_at_asc",
    "newest",
    "oldest",
    "asc",
    "desc",
}


@lru_cache(maxsize=1)
def _tool_function_lookup() -> Dict[str, Callable[[dict], Any]]:
    """Get the mapping of tool names to their implementation functions.
    
    Returns:
        Dictionary mapping tool names to callable functions.
    """
    try:
        from maya.cli.tool_utils import (
            tool_create_dpp,
            tool_generate_derived,
            tool_generate_variants,
            tool_get_problems,
            tool_get_derived_problems,
            tool_get_statistics,
            tool_review_problem,
        )

        return {
            "get_problems": tool_get_problems,
            "get_derived_problems": tool_get_derived_problems,
            "generate_derived": tool_generate_derived,
            "create_dpp": tool_create_dpp,
            "generate_variants": tool_generate_variants,
            "get_statistics": tool_get_statistics,
            "review_problem": tool_review_problem,
        }
    except ImportError as e:
        logger.error(f"Failed to import tool functions: {e}")
        raise AgentError(f"Tool functions unavailable: {e}") from e


def get_available_tools() -> List[str]:
    """Get list of available tool names."""
    return list(_tool_function_lookup().keys())


def is_tool_available(tool_name: str) -> bool:
    """Check if a tool is available."""
    return tool_name in _tool_function_lookup()


def _canonicalize_arguments(tool_name: str, args: dict) -> dict:
    """Return a shallow copy of ``args`` with CLI-friendly aliases normalised.
    
    Args:
        tool_name: Name of the tool being called
        args: Raw arguments from the agent
        
    Returns:
        Canonicalized arguments dictionary
    """
    if not isinstance(args, dict):
        logger.warning(f"Expected dict arguments for {tool_name}, got {type(args)}")
        return {}
        
    payload = dict(args)
    
    try:
        if tool_name == "get_problems":
            payload = _canonicalize_get_problems_args(payload)
        elif tool_name == "create_dpp":
            payload = _canonicalize_create_dpp_args(payload)
        elif tool_name == "generate_derived":
            payload = _canonicalize_generate_derived_args(payload)
        elif tool_name == "generate_variants":
            payload = _canonicalize_generate_variants_args(payload)
        elif tool_name == "review_problem":
            payload = _canonicalize_review_problem_args(payload)
        elif tool_name == "get_statistics":
            payload = _canonicalize_get_statistics_args(payload)
            
    except Exception as e:
        logger.error(f"Error canonicalizing arguments for {tool_name}: {e}")
        # Return original payload if canonicalization fails
        return dict(args)
        
    return payload


def _canonicalize_get_problems_args(payload: dict) -> dict:
    """Canonicalize arguments for get_problems tool."""
    order = payload.get("order")
    if isinstance(order, str):
        cleaned = order.strip().lower().replace(" ", "_")
        alias_map = {
            "created_at": "created_at_desc",
            "created_at_desc": "created_at_desc", 
            "created_at_asc": "created_at_asc",
            "newest": "created_at_desc",
            "newest_first": "created_at_desc",
            "latest": "created_at_desc",
            "recent": "created_at_desc",
            "oldest": "created_at_asc",
            "ascending": "asc",
            "descending": "desc",
            "desc": "desc",
            "asc": "asc",
        }
        mapped = alias_map.get(cleaned)
        if mapped in ALLOWED_GET_ORDER:
            payload["order"] = mapped
        elif cleaned in ALLOWED_GET_ORDER:
            payload["order"] = cleaned
        else:
            payload.pop("order", None)
            
    limit = payload.get("limit")
    if isinstance(limit, int) and limit <= 0:
        payload.pop("limit", None)
        
    topics = payload.get("topics")
    if isinstance(topics, str):
        payload["topics"] = [topics]
        
    return payload


def _canonicalize_create_dpp_args(payload: dict) -> dict:
    """Canonicalize arguments for create_dpp tool."""
    topics = payload.get("topics")
    if isinstance(topics, str):
        payload["topics"] = [topics]
    elif topics is None:
        payload["topics"] = []
        
    count = payload.get("count")
    if count is None:
        limit = payload.get("limit")
        if isinstance(limit, int) and limit > 0:
            payload["count"] = limit
        else:
            payload["count"] = 5
            
    fmt = payload.get("format")
    if isinstance(fmt, str) and fmt.lower() == "dpp":
        payload["format"] = "latex"
        
    output = payload.get("output")
    if not output:
        from datetime import datetime
        payload["output"] = str(Path.cwd() / f"dpp_{datetime.now().strftime('%Y%m%d_%H%M%S')}.tex")
        
    return payload


def _canonicalize_generate_derived_args(payload: dict) -> dict:
    """Canonicalize arguments for generate_derived tool."""
    # Ensure use_llm defaults to True if not specified
    if "use_llm" not in payload:
        payload["use_llm"] = True
        
    # Set default model if not specified
    if "model" not in payload:
        payload["model"] = "gpt-5-mini"
        
    return payload


def _canonicalize_generate_variants_args(payload: dict) -> dict:
    """Canonicalize arguments for generate_variants tool."""
    # Handle strategy aliases
    strategy = payload.get("variant_strategy") or payload.get("strategy")
    if strategy:
        payload["variant_strategy"] = strategy
        
    # Ensure count is reasonable
    count = payload.get("variant_count", 1)
    if isinstance(count, int) and count > 10:
        payload["variant_count"] = 10
        
    return payload


def _canonicalize_review_problem_args(payload: dict) -> dict:
    """Canonicalize arguments for review_problem tool."""
    # Ensure target defaults to 'derived'
    if "target" not in payload:
        payload["target"] = "derived"
        
    return payload


def _canonicalize_get_statistics_args(payload: dict) -> dict:
    """Canonicalize arguments for get_statistics tool."""
    # Ensure type defaults to 'overview'
    if "type" not in payload:
        payload["type"] = "overview"
        
    # Validate type
    valid_types = ["overview", "subjects", "topics", "difficulty", "variants"]
    if payload.get("type") not in valid_types:
        payload["type"] = "overview"
        
    # Validate subject
    valid_subjects = ["physics", "math", "biology"]
    subject = payload.get("subject")
    if subject and subject not in valid_subjects:
        payload.pop("subject", None)
        
    # Ensure limit is reasonable
    limit = payload.get("limit")
    if isinstance(limit, int):
        payload["limit"] = max(1, min(100, limit))
    elif limit is not None:
        payload["limit"] = 20
        
    return payload


@lru_cache(maxsize=1)
def agent_tool_specs() -> List[dict]:
    """Return tool specs suitable for ``client.agents.create`` or similar APIs.
    
    Returns:
        List of tool specifications in OpenAI Agent SDK format.
        
    Raises:
        ManifestError: If manifest cannot be loaded or is invalid.
    """
    try:
        manifest = load_manifest()
        specs: List[dict] = []
        
        tools = manifest.get("tools", [])
        if not isinstance(tools, list):
            raise ManifestError("Manifest 'tools' must be a list")
            
        for tool in tools:
            if not isinstance(tool, dict):
                logger.warning(f"Skipping invalid tool definition: {tool}")
                continue
                
            name = tool.get("name")
            if not name:
                logger.warning("Skipping tool without name")
                continue
                
            spec = {
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool.get("description", f"Maya tool: {name}"),
                    "parameters": tool.get("input_schema", {"type": "object"}),
                },
            }
            
            # Add strict mode if supported
            if "strict" in tool:
                spec["function"]["strict"] = tool["strict"]
                
            specs.append(spec)
            
        logger.info(f"Loaded {len(specs)} tool specifications")
        return specs
        
    except Exception as e:
        logger.error(f"Failed to generate tool specs: {e}")
        raise ManifestError(f"Cannot generate tool specs: {e}") from e


def get_tool_spec(tool_name: str) -> Optional[dict]:
    """Get specification for a specific tool.
    
    Args:
        tool_name: Name of the tool
        
    Returns:
        Tool specification or None if not found
    """
    specs = agent_tool_specs()
    for spec in specs:
        if spec.get("function", {}).get("name") == tool_name:
            return spec
    return None


def invoke_agent_tool(tool_name: str, arguments: dict) -> Any:
    """Validate arguments against the manifest schema and execute the tool.
    
    Args:
        tool_name: Name of the tool to invoke
        arguments: Arguments to pass to the tool
        
    Returns:
        Tool execution result
        
    Raises:
        ToolNotFoundError: If the tool is not found
        ToolValidationError: If arguments fail validation
        AgentError: For other execution errors
    """
    if not tool_name:
        raise ToolValidationError("Tool name cannot be empty")
        
    if not isinstance(arguments, dict):
        raise ToolValidationError(f"Arguments must be a dict, got {type(arguments)}")
    
    try:
        # Load manifest and find tool definition
        manifest = load_manifest()
        lookup = {tool["name"]: tool for tool in manifest.get("tools", [])}
        
        if tool_name not in lookup:
            available = list(lookup.keys())
            raise ToolNotFoundError(f"Unknown tool '{tool_name}'. Available: {available}")

        definition = lookup[tool_name]
        
        # Canonicalize arguments
        try:
            canonical_args = _canonicalize_arguments(tool_name, arguments)
        except Exception as e:
            raise ToolValidationError(f"Failed to canonicalize arguments: {e}") from e
        
        # Validate input schema
        input_schema = definition.get("input_schema", {"type": "object"})
        try:
            jsonschema.validate(canonical_args, input_schema)
        except ValidationError as e:
            raise ToolValidationError(f"Invalid arguments for {tool_name}: {e.message}") from e

        # Get and execute tool function
        func_lookup = _tool_function_lookup()
        if tool_name not in func_lookup:
            raise ToolNotFoundError(f"No implementation registered for tool '{tool_name}'")

        logger.info(f"Invoking tool '{tool_name}' with args: {list(canonical_args.keys())}")
        
        try:
            result = func_lookup[tool_name](canonical_args)
        except Exception as e:
            logger.error(f"Tool execution failed for '{tool_name}': {e}")
            raise AgentError(f"Tool execution failed: {e}") from e

        # Validate output schema if present
        output_schema = definition.get("output_schema")
        if output_schema is not None:
            try:
                jsonschema.validate(result, output_schema)
            except ValidationError as e:
                logger.error(f"Tool output validation failed for '{tool_name}': {e.message}")
                # Don't raise here, just log - output validation is less critical
                
        logger.info(f"Tool '{tool_name}' executed successfully")
        return result
        
    except (ToolNotFoundError, ToolValidationError):
        # Re-raise our custom exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error invoking tool '{tool_name}': {e}")
        raise AgentError(f"Unexpected error: {e}") from e


def build_agent_config(
    model: str = "gpt-5-mini",
    name: Optional[str] = None,
    instructions: Optional[str] = None,
    temperature: Optional[float] = None,
    top_p: Optional[float] = None,
    response_format: Optional[Union[str, dict]] = None,
    tool_choice: Optional[str] = None,
    parallel_tool_calls: bool = True,
    metadata: Optional[dict] = None,
) -> dict:
    """Return a comprehensive config dict for creating an OpenAI agent.
    
    Args:
        model: Model name (e.g., "gpt-5-mini", "gpt-5")
        name: Agent name (defaults to "maya-cli-agent")
        instructions: System instructions (defaults to Maya-specific instructions)
        temperature: Sampling temperature (0.0 to 2.0)
        top_p: Nucleus sampling parameter
        response_format: Response format specification
        tool_choice: Tool choice strategy ("auto", "none", or specific tool)
        parallel_tool_calls: Whether to allow parallel tool calls
        metadata: Additional metadata for the agent
        
    Returns:
        Agent configuration dictionary
        
    Raises:
        ManifestError: If tool specs cannot be loaded
    """
    config = {
        "model": model,
        "name": name or "maya-cli-agent",
        "instructions": instructions or _get_default_instructions(),
        "tools": agent_tool_specs(),
    }
    
    # Add optional parameters if specified
    if temperature is not None:
        config["temperature"] = max(0.0, min(2.0, temperature))
        
    if top_p is not None:
        config["top_p"] = max(0.0, min(1.0, top_p))
        
    if response_format is not None:
        config["response_format"] = response_format
        
    if tool_choice is not None:
        config["tool_choice"] = tool_choice
        
    config["parallel_tool_calls"] = parallel_tool_calls
    
    if metadata:
        config["metadata"] = metadata
        
    return config


def _get_default_instructions() -> str:
    """Get default system instructions for Maya agent."""
    return """You are Maya, an AI assistant specialized in STEM education and problem generation.

Your capabilities include:
- Fetching and filtering physics, math, and biology problems
- Generating derived problem variants (MCQ, integer-type, assertion-reason, etc.)
- Creating Daily Practice Problem (DPP) sets
- Generating problem variants with different contexts, data, or concepts
- Reviewing and managing AI-generated content

Guidelines:
- Always cite problem IDs when referencing specific problems
- Keep responses concise and focused on the user's request
- Use appropriate tools to fetch current data rather than making assumptions
- When generating problems, ensure they maintain educational value and accuracy
- Validate generated content before presenting it to users

Available subjects: physics, math, biology
Supported problem types: subjective, mcq_single, mcq_multi, integer_type, assertion_reason, match_type
"""


def create_agent_with_curriculum(
    client,
    model: str = "gpt-5-mini",
    subject: str = "physics",
    **kwargs
) -> Any:
    """Create an agent with curriculum-aware instructions.
    
    Args:
        client: OpenAI client instance
        model: Model to use
        subject: Subject focus (physics, math, biology)
        **kwargs: Additional arguments for build_agent_config
        
    Returns:
        Created agent instance
    """
    from maya.agentic.curriculum import format_for_prompt
    
    base_instructions = _get_default_instructions()
    curriculum_info = f"\n\nCurriculum Structure:\n{format_for_prompt()}"
    
    instructions = kwargs.pop("instructions", base_instructions + curriculum_info)
    
    config = build_agent_config(
        model=model,
        instructions=instructions,
        metadata={"subject_focus": subject},
        **kwargs
    )
    
    return client.agents.create(**config)


def validate_agent_config(config: dict) -> List[str]:
    """Validate agent configuration and return list of issues.
    
    Args:
        config: Agent configuration dictionary
        
    Returns:
        List of validation issues (empty if valid)
    """
    issues = []
    
    required_fields = ["model", "name", "instructions", "tools"]
    for field in required_fields:
        if field not in config:
            issues.append(f"Missing required field: {field}")
            
    if "model" in config and not isinstance(config["model"], str):
        issues.append("Model must be a string")
        
    if "tools" in config:
        if not isinstance(config["tools"], list):
            issues.append("Tools must be a list")
        elif len(config["tools"]) == 0:
            issues.append("At least one tool must be specified")
            
    if "temperature" in config:
        temp = config["temperature"]
        if not isinstance(temp, (int, float)) or temp < 0 or temp > 2:
            issues.append("Temperature must be between 0.0 and 2.0")
            
    return issues
