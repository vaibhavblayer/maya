"""Agentic workflow helpers for Maya."""

from __future__ import annotations

from .agent import (
    AgentError,
    ToolNotFoundError,
    ToolValidationError,
    ManifestError,
    build_agent_config,
    create_agent_with_curriculum,
    invoke_agent_tool,
    agent_tool_specs,
    get_available_tools,
    is_tool_available,
    validate_agent_config,
)
from .curriculum import (
    CURRICULUM,
    format_for_prompt,
    validate_selection,
    find_chapters_for_topic,
    get_related_topics,
    suggest_topics_for_chapter,
)
from .workflows import (
    WorkflowError,
    ProblemGenerationWorkflow,
    ReviewWorkflow,
    CurriculumWorkflow,
    create_comprehensive_study_set,
)

__all__ = [
    # Agent utilities
    "AgentError",
    "ToolNotFoundError", 
    "ToolValidationError",
    "ManifestError",
    "build_agent_config",
    "create_agent_with_curriculum",
    "invoke_agent_tool",
    "agent_tool_specs",
    "get_available_tools",
    "is_tool_available",
    "validate_agent_config",
    
    # Curriculum utilities
    "CURRICULUM",
    "format_for_prompt",
    "validate_selection",
    "find_chapters_for_topic",
    "get_related_topics",
    "suggest_topics_for_chapter",
    
    # Workflow utilities
    "WorkflowError",
    "ProblemGenerationWorkflow",
    "ReviewWorkflow", 
    "CurriculumWorkflow",
    "create_comprehensive_study_set",
]
