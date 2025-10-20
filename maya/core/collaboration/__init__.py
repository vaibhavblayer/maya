"""
Collaboration module for Maya - Git workflows and team features.

This module provides tools for team collaboration, conflict resolution,
pull request management, and Git workflow automation.
"""

# Collaboration tools
from .workflow_automation import WorkflowAutomation, WorkflowAutomationError
from .review_tools import ReviewTools, ReviewToolsError

# Existing collaboration functionality
from .conflict_resolution import ConflictResolutionManager
from .team_workflows import TeamWorkflowManager
from .pr_templates import PRTemplateManager
from .git_hooks import GitHookManager

__all__ = [
    # New modular interfaces
    'WorkflowAutomation',
    'ReviewTools',
    
    # Exceptions
    'WorkflowAutomationError',
    'ReviewToolsError',
    
    # Existing functionality
    'ConflictResolutionManager',
    'TeamWorkflowManager',
    'PRTemplateManager', 
    'GitHookManager'
]