"""
Workflow automation for Maya collaboration module.

This module provides automation capabilities for Git workflows,
including automated testing, validation, and deployment processes.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime

logger = logging.getLogger(__name__)


class WorkflowAutomationError(Exception):
    """Exception for workflow automation operations."""
    pass


class WorkflowAutomation:
    """
    Workflow automation for Maya collaboration operations.
    
    Provides automation for common Git workflows, validation processes,
    and team collaboration tasks.
    """
    
    def __init__(self, repository_path: Path):
        """
        Initialize workflow automation.
        
        Args:
            repository_path: Path to the Git repository
        """
        self.repository_path = Path(repository_path)
        self.hooks = {}
        self.validators = []
        self.automation_rules = []
    
    def register_hook(self, event: str, callback: Callable) -> None:
        """
        Register a workflow hook for specific events.
        
        Args:
            event: Event name (e.g., 'pre-commit', 'post-merge')
            callback: Function to call when event occurs
        """
        if event not in self.hooks:
            self.hooks[event] = []
        
        self.hooks[event].append(callback)
        logger.info(f"Registered hook for event: {event}")
    
    def trigger_hooks(self, event: str, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Trigger all hooks for a specific event.
        
        Args:
            event: Event name
            context: Context data for the hooks
            
        Returns:
            List[Dict]: Results from all triggered hooks
        """
        results = []
        
        if event in self.hooks:
            for hook in self.hooks[event]:
                try:
                    result = hook(context)
                    results.append({
                        'hook': hook.__name__,
                        'success': True,
                        'result': result
                    })
                except Exception as e:
                    results.append({
                        'hook': hook.__name__,
                        'success': False,
                        'error': str(e)
                    })
                    logger.error(f"Hook {hook.__name__} failed for event {event}: {e}")
        
        return results
    
    def add_validator(self, validator: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        """
        Add a validation function to the workflow.
        
        Args:
            validator: Function that validates workflow data
        """
        self.validators.append(validator)
        logger.info(f"Added validator: {validator.__name__}")
    
    def validate_workflow(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run all validators on workflow data.
        
        Args:
            workflow_data: Data to validate
            
        Returns:
            Dict: Validation results
        """
        results = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'validator_results': []
        }
        
        for validator in self.validators:
            try:
                validator_result = validator(workflow_data)
                results['validator_results'].append({
                    'validator': validator.__name__,
                    'result': validator_result
                })
                
                if not validator_result.get('valid', True):
                    results['valid'] = False
                    results['errors'].extend(validator_result.get('errors', []))
                
                results['warnings'].extend(validator_result.get('warnings', []))
                
            except Exception as e:
                results['valid'] = False
                error_msg = f"Validator {validator.__name__} failed: {e}"
                results['errors'].append(error_msg)
                logger.error(error_msg)
        
        return results
    
    def create_automation_rule(self, name: str, condition: Callable, action: Callable) -> None:
        """
        Create an automation rule that triggers actions based on conditions.
        
        Args:
            name: Rule name
            condition: Function that returns True if rule should trigger
            action: Function to execute when rule triggers
        """
        rule = {
            'name': name,
            'condition': condition,
            'action': action,
            'created_at': datetime.now()
        }
        
        self.automation_rules.append(rule)
        logger.info(f"Created automation rule: {name}")
    
    def evaluate_automation_rules(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Evaluate all automation rules against the current context.
        
        Args:
            context: Current workflow context
            
        Returns:
            List[Dict]: Results from triggered rules
        """
        results = []
        
        for rule in self.automation_rules:
            try:
                if rule['condition'](context):
                    action_result = rule['action'](context)
                    results.append({
                        'rule': rule['name'],
                        'triggered': True,
                        'success': True,
                        'result': action_result
                    })
                    logger.info(f"Automation rule triggered: {rule['name']}")
                
            except Exception as e:
                results.append({
                    'rule': rule['name'],
                    'triggered': True,
                    'success': False,
                    'error': str(e)
                })
                logger.error(f"Automation rule {rule['name']} failed: {e}")
        
        return results
    
    def setup_default_workflows(self) -> None:
        """Set up default workflow automation rules."""
        # Problem validation on commit
        self.create_automation_rule(
            name="validate_problems_on_commit",
            condition=lambda ctx: ctx.get('event') == 'pre-commit' and 'problems' in ctx,
            action=self._validate_problems_action
        )
        
        # LaTeX compilation check
        self.create_automation_rule(
            name="check_latex_compilation",
            condition=lambda ctx: ctx.get('event') == 'pre-commit' and self._has_latex_changes(ctx),
            action=self._check_latex_compilation_action
        )
        
        # Automatic tagging for releases
        self.create_automation_rule(
            name="auto_tag_releases",
            condition=lambda ctx: ctx.get('event') == 'post-merge' and ctx.get('branch') == 'main',
            action=self._auto_tag_release_action
        )
        
        logger.info("Set up default workflow automation rules")
    
    def generate_workflow_report(self) -> Dict[str, Any]:
        """
        Generate a report of workflow automation status.
        
        Returns:
            Dict: Workflow automation report
        """
        return {
            'hooks_count': sum(len(hooks) for hooks in self.hooks.values()),
            'validators_count': len(self.validators),
            'automation_rules_count': len(self.automation_rules),
            'hooks_by_event': {event: len(hooks) for event, hooks in self.hooks.items()},
            'automation_rules': [
                {
                    'name': rule['name'],
                    'created_at': rule['created_at'].isoformat()
                }
                for rule in self.automation_rules
            ]
        }
    
    def _validate_problems_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Action to validate problems in the workflow."""
        try:
            # This would integrate with the problem validator
            problems = context.get('problems', [])
            
            validation_results = []
            for problem in problems:
                # Placeholder for actual problem validation
                validation_results.append({
                    'problem_id': problem.get('problem_id', 'unknown'),
                    'valid': True,
                    'errors': []
                })
            
            return {
                'action': 'validate_problems',
                'validated_count': len(validation_results),
                'results': validation_results
            }
            
        except Exception as e:
            return {'action': 'validate_problems', 'error': str(e)}
    
    def _check_latex_compilation_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Action to check LaTeX compilation."""
        try:
            # This would integrate with the LaTeX processor
            latex_files = context.get('latex_files', [])
            
            compilation_results = []
            for latex_file in latex_files:
                # Placeholder for actual LaTeX compilation check
                compilation_results.append({
                    'file': latex_file,
                    'compiled': True,
                    'errors': []
                })
            
            return {
                'action': 'check_latex_compilation',
                'checked_count': len(compilation_results),
                'results': compilation_results
            }
            
        except Exception as e:
            return {'action': 'check_latex_compilation', 'error': str(e)}
    
    def _auto_tag_release_action(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Action to automatically tag releases."""
        try:
            # This would integrate with Git operations
            commit_hash = context.get('commit_hash', 'unknown')
            
            # Generate tag name based on timestamp or version
            tag_name = f"auto-release-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            
            return {
                'action': 'auto_tag_release',
                'tag_name': tag_name,
                'commit_hash': commit_hash
            }
            
        except Exception as e:
            return {'action': 'auto_tag_release', 'error': str(e)}
    
    def _has_latex_changes(self, context: Dict[str, Any]) -> bool:
        """Check if the context contains LaTeX file changes."""
        changed_files = context.get('changed_files', [])
        return any(file.endswith('.tex') for file in changed_files)