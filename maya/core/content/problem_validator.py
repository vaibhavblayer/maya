"""
Problem validator for Maya content module.

This module provides validation capabilities for problem content,
structure, and metadata.
"""

import logging
from typing import Dict, Any, List, Optional
from pathlib import Path

# Import existing validation functionality
from .latex_content_validator import ComprehensiveLaTeXValidator, ValidationIssue

logger = logging.getLogger(__name__)


class ProblemValidationError(Exception):
    """Exception for problem validation operations."""
    pass


class ProblemValidator:
    """
    Problem validator for Maya content operations.
    
    Provides comprehensive validation for problem content, metadata,
    and structure across different problem types.
    """
    
    def __init__(self):
        """Initialize problem validator."""
        self.latex_validator = ComprehensiveLaTeXValidator()
    
    def validate_problem(self, problem_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate complete problem data.
        
        Args:
            problem_data: Problem data to validate
            
        Returns:
            Dict: Validation results with errors and warnings
            
        Raises:
            ProblemValidationError: If validation fails critically
        """
        try:
            results = {
                'valid': True,
                'errors': [],
                'warnings': [],
                'metadata_valid': True,
                'content_valid': True
            }
            
            # Validate metadata
            metadata_results = self.validate_metadata(problem_data)
            results['metadata_valid'] = metadata_results['valid']
            results['errors'].extend(metadata_results.get('errors', []))
            results['warnings'].extend(metadata_results.get('warnings', []))
            
            # Validate LaTeX content if present
            if 'latex_content' in problem_data:
                content_results = self.validate_latex_content(problem_data['latex_content'])
                results['content_valid'] = content_results['valid']
                results['errors'].extend(content_results.get('errors', []))
                results['warnings'].extend(content_results.get('warnings', []))
            
            # Validate solution content if present
            if 'solution_latex' in problem_data:
                solution_results = self.validate_latex_content(problem_data['solution_latex'])
                if not solution_results['valid']:
                    results['content_valid'] = False
                    results['errors'].extend([f"Solution: {err}" for err in solution_results.get('errors', [])])
                    results['warnings'].extend([f"Solution: {warn}" for warn in solution_results.get('warnings', [])])
            
            # Overall validity
            results['valid'] = results['metadata_valid'] and results['content_valid']
            
            return results
            
        except Exception as e:
            raise ProblemValidationError(f"Problem validation failed: {e}")
    
    def validate_metadata(self, problem_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate problem metadata.
        
        Args:
            problem_data: Problem data containing metadata
            
        Returns:
            Dict: Metadata validation results
        """
        results = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        try:
            # Check required fields
            required_fields = ['problem_id', 'subject']
            for field in required_fields:
                if field not in problem_data or not problem_data[field]:
                    results['errors'].append(f"Missing required field: {field}")
                    results['valid'] = False
            
            # Validate problem ID format
            if 'problem_id' in problem_data:
                problem_id = problem_data['problem_id']
                if not isinstance(problem_id, str) or not problem_id.strip():
                    results['errors'].append("Problem ID must be a non-empty string")
                    results['valid'] = False
                elif len(problem_id) > 100:
                    results['errors'].append("Problem ID cannot exceed 100 characters")
                    results['valid'] = False
            
            # Validate subject
            if 'subject' in problem_data:
                subject = problem_data['subject']
                valid_subjects = {'physics', 'mathematics', 'chemistry', 'biology', 'computer_science'}
                if subject not in valid_subjects:
                    results['warnings'].append(f"Subject '{subject}' is not in standard list: {valid_subjects}")
            
            # Validate difficulty
            if 'difficulty' in problem_data:
                difficulty = problem_data['difficulty']
                if not isinstance(difficulty, int) or difficulty < 1 or difficulty > 5:
                    results['errors'].append("Difficulty must be an integer between 1 and 5")
                    results['valid'] = False
            
            # Validate tags
            if 'tags' in problem_data:
                tags = problem_data['tags']
                if not isinstance(tags, list):
                    results['errors'].append("Tags must be a list")
                    results['valid'] = False
                else:
                    for tag in tags:
                        if not isinstance(tag, str):
                            results['errors'].append("All tags must be strings")
                            results['valid'] = False
                            break
            
            # Validate topics
            if 'topics' in problem_data:
                topics = problem_data['topics']
                if not isinstance(topics, list):
                    results['errors'].append("Topics must be a list")
                    results['valid'] = False
                else:
                    for topic in topics:
                        if not isinstance(topic, str):
                            results['errors'].append("All topics must be strings")
                            results['valid'] = False
                            break
            
            return results
            
        except Exception as e:
            results['valid'] = False
            results['errors'].append(f"Metadata validation error: {e}")
            return results
    
    def validate_latex_content(self, latex_content: str) -> Dict[str, Any]:
        """
        Validate LaTeX content.
        
        Args:
            latex_content: LaTeX content to validate
            
        Returns:
            Dict: LaTeX validation results
        """
        try:
            return self.latex_validator.validate_content(latex_content)
            
        except Exception as e:
            return {
                'valid': False,
                'errors': [str(e)],
                'warnings': []
            }
        except Exception as e:
            return {
                'valid': False,
                'errors': [f"LaTeX validation error: {e}"],
                'warnings': []
            }
    
    def validate_derived_problem(self, derived_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate derived problem data.
        
        Args:
            derived_data: Derived problem data to validate
            
        Returns:
            Dict: Validation results
        """
        # First validate as regular problem
        results = self.validate_problem(derived_data)
        
        # Additional validation for derived problems
        if 'parent_id' not in derived_data:
            results['errors'].append("Derived problem missing parent_id")
            results['valid'] = False
        
        if 'form_type' not in derived_data:
            results['errors'].append("Derived problem missing form_type")
            results['valid'] = False
        else:
            form_type = derived_data['form_type']
            valid_types = {'mcq_single', 'mcq_multi', 'integer', 'subjective', 'assertion_reason', 'match'}
            if form_type not in valid_types:
                results['errors'].append(f"Invalid form_type '{form_type}'. Valid types: {valid_types}")
                results['valid'] = False
        
        return results
    
    def validate_variant_problem(self, variant_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate variant problem data.
        
        Args:
            variant_data: Variant problem data to validate
            
        Returns:
            Dict: Validation results
        """
        # First validate as regular problem
        results = self.validate_problem(variant_data)
        
        # Additional validation for variant problems
        if 'parent_id' not in variant_data:
            results['errors'].append("Variant problem missing parent_id")
            results['valid'] = False
        
        if 'strategy' in variant_data:
            strategy = variant_data['strategy']
            valid_strategies = {'numerical', 'conceptual', 'context', 'difficulty'}
            if strategy not in valid_strategies:
                results['warnings'].append(f"Strategy '{strategy}' is not in standard list: {valid_strategies}")
        
        return results
    
    def validate_problem_relationships(self, problem_data: Dict[str, Any], parent_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Validate problem relationships and consistency.
        
        Args:
            problem_data: Problem data to validate
            parent_data: Optional parent problem data for relationship validation
            
        Returns:
            Dict: Relationship validation results
        """
        results = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        try:
            # If parent data is provided, validate consistency
            if parent_data:
                # Check subject consistency
                if problem_data.get('subject') != parent_data.get('subject'):
                    results['warnings'].append("Problem subject differs from parent")
                
                # Check chapter consistency
                if problem_data.get('chapter') != parent_data.get('chapter'):
                    results['warnings'].append("Problem chapter differs from parent")
                
                # Check topic overlap
                problem_topics = set(problem_data.get('topics', []))
                parent_topics = set(parent_data.get('topics', []))
                if not problem_topics.intersection(parent_topics):
                    results['warnings'].append("Problem has no topics in common with parent")
            
            return results
            
        except Exception as e:
            results['valid'] = False
            results['errors'].append(f"Relationship validation error: {e}")
            return results