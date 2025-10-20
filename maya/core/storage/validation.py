"""
Validation utilities for Maya storage operations.

This module provides validation functions for problem data,
metadata schemas, and storage operations.
"""

import re
import logging
from typing import Dict, Any, List, Optional, Union
from pathlib import Path

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Exception raised for validation errors."""
    pass


class StorageValidator:
    """
    Validator for storage operations and data integrity.
    
    Provides validation for problem data, metadata schemas,
    file paths, and storage operations.
    """
    
    # Valid problem ID pattern (alphanumeric with underscores)
    PROBLEM_ID_PATTERN = re.compile(r'^[a-zA-Z0-9_]+$')
    
    # Valid subjects
    VALID_SUBJECTS = {
        'physics', 'mathematics', 'chemistry', 'biology',
        'computer_science', 'engineering', 'statistics'
    }
    
    # Valid problem types
    VALID_PROBLEM_TYPES = {
        'canonical', 'derived', 'variant'
    }
    
    # Valid derived problem form types
    VALID_FORM_TYPES = {
        'mcq_single', 'mcq_multi', 'integer', 'subjective',
        'assertion_reason', 'match', 'passage'
    }
    
    # Valid difficulty levels
    VALID_DIFFICULTIES = {1, 2, 3, 4, 5}
    
    @classmethod
    def validate_problem_id(cls, problem_id: str) -> None:
        """
        Validate a problem ID.
        
        Args:
            problem_id: Problem ID to validate
            
        Raises:
            ValidationError: If problem ID is invalid
        """
        if not problem_id:
            raise ValidationError("Problem ID cannot be empty")
        
        if not isinstance(problem_id, str):
            raise ValidationError("Problem ID must be a string")
        
        if len(problem_id) > 100:
            raise ValidationError("Problem ID cannot exceed 100 characters")
        
        if not cls.PROBLEM_ID_PATTERN.match(problem_id):
            raise ValidationError(
                "Problem ID can only contain letters, numbers, and underscores"
            )
    
    @classmethod
    def validate_problem_data(cls, problem_data: Dict[str, Any]) -> None:
        """
        Validate problem data dictionary.
        
        Args:
            problem_data: Problem data to validate
            
        Raises:
            ValidationError: If problem data is invalid
        """
        if not isinstance(problem_data, dict):
            raise ValidationError("Problem data must be a dictionary")
        
        # Validate required fields
        required_fields = ['problem_id', 'subject']
        for field in required_fields:
            if field not in problem_data:
                raise ValidationError(f"Missing required field: {field}")
        
        # Validate problem ID
        cls.validate_problem_id(problem_data['problem_id'])
        
        # Validate subject
        subject = problem_data['subject']
        if not isinstance(subject, str):
            raise ValidationError("Subject must be a string")
        
        if subject not in cls.VALID_SUBJECTS:
            raise ValidationError(
                f"Invalid subject '{subject}'. Valid subjects: {', '.join(cls.VALID_SUBJECTS)}"
            )
        
        # Validate optional fields
        cls._validate_optional_fields(problem_data)
    
    @classmethod
    def validate_derived_problem_data(cls, derived_data: Dict[str, Any]) -> None:
        """
        Validate derived problem data dictionary.
        
        Args:
            derived_data: Derived problem data to validate
            
        Raises:
            ValidationError: If derived problem data is invalid
        """
        # First validate as regular problem data
        cls.validate_problem_data(derived_data)
        
        # Validate derived-specific fields
        required_fields = ['parent_id', 'form_type']
        for field in required_fields:
            if field not in derived_data:
                raise ValidationError(f"Missing required field for derived problem: {field}")
        
        # Validate parent ID
        cls.validate_problem_id(derived_data['parent_id'])
        
        # Validate form type
        form_type = derived_data['form_type']
        if not isinstance(form_type, str):
            raise ValidationError("Form type must be a string")
        
        if form_type not in cls.VALID_FORM_TYPES:
            raise ValidationError(
                f"Invalid form type '{form_type}'. Valid types: {', '.join(cls.VALID_FORM_TYPES)}"
            )
    
    @classmethod
    def validate_variant_data(cls, variant_data: Dict[str, Any]) -> None:
        """
        Validate variant problem data dictionary.
        
        Args:
            variant_data: Variant problem data to validate
            
        Raises:
            ValidationError: If variant problem data is invalid
        """
        # First validate as regular problem data
        cls.validate_problem_data(variant_data)
        
        # Validate variant-specific fields
        if 'parent_id' not in variant_data:
            raise ValidationError("Missing required field for variant problem: parent_id")
        
        # Validate parent ID
        cls.validate_problem_id(variant_data['parent_id'])
        
        # Validate strategy if provided
        if 'strategy' in variant_data:
            strategy = variant_data['strategy']
            if not isinstance(strategy, str):
                raise ValidationError("Variant strategy must be a string")
    
    @classmethod
    def validate_file_path(cls, file_path: Union[str, Path]) -> None:
        """
        Validate a file path for security and correctness.
        
        Args:
            file_path: File path to validate
            
        Raises:
            ValidationError: If file path is invalid or unsafe
        """
        if not file_path:
            raise ValidationError("File path cannot be empty")
        
        path_obj = Path(file_path)
        
        # Check for path traversal attempts
        path_str = str(path_obj)
        if '..' in path_str or path_str.startswith('/'):
            raise ValidationError("File path contains invalid characters or path traversal")
        
        # Check for reserved names (Windows)
        reserved_names = {
            'CON', 'PRN', 'AUX', 'NUL',
            'COM1', 'COM2', 'COM3', 'COM4', 'COM5', 'COM6', 'COM7', 'COM8', 'COM9',
            'LPT1', 'LPT2', 'LPT3', 'LPT4', 'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
        }
        
        for part in path_obj.parts:
            if part.upper() in reserved_names:
                raise ValidationError(f"File path contains reserved name: {part}")
        
        # Check path length (reasonable limit)
        if len(path_str) > 255:
            raise ValidationError("File path is too long (max 255 characters)")
    
    @classmethod
    def validate_metadata_schema(cls, metadata: Dict[str, Any], schema_type: str = 'canonical') -> None:
        """
        Validate metadata against expected schema.
        
        Args:
            metadata: Metadata dictionary to validate
            schema_type: Type of schema ('canonical', 'derived', 'variant')
            
        Raises:
            ValidationError: If metadata doesn't match schema
        """
        if not isinstance(metadata, dict):
            raise ValidationError("Metadata must be a dictionary")
        
        if schema_type == 'canonical':
            cls._validate_canonical_metadata(metadata)
        elif schema_type == 'derived':
            cls._validate_derived_metadata(metadata)
        elif schema_type == 'variant':
            cls._validate_variant_metadata(metadata)
        else:
            raise ValidationError(f"Unknown schema type: {schema_type}")
    
    @classmethod
    def _validate_optional_fields(cls, problem_data: Dict[str, Any]) -> None:
        """Validate optional fields in problem data."""
        # Validate difficulty
        if 'difficulty' in problem_data:
            difficulty = problem_data['difficulty']
            if not isinstance(difficulty, int):
                raise ValidationError("Difficulty must be an integer")
            
            if difficulty not in cls.VALID_DIFFICULTIES:
                raise ValidationError(
                    f"Invalid difficulty {difficulty}. Valid range: 1-5"
                )
        
        # Validate tags
        if 'tags' in problem_data:
            tags = problem_data['tags']
            if not isinstance(tags, list):
                raise ValidationError("Tags must be a list")
            
            for tag in tags:
                if not isinstance(tag, str):
                    raise ValidationError("All tags must be strings")
                
                if len(tag) > 50:
                    raise ValidationError("Tag cannot exceed 50 characters")
        
        # Validate topics
        if 'topics' in problem_data:
            topics = problem_data['topics']
            if not isinstance(topics, list):
                raise ValidationError("Topics must be a list")
            
            for topic in topics:
                if not isinstance(topic, str):
                    raise ValidationError("All topics must be strings")
        
        # Validate chapter
        if 'chapter' in problem_data:
            chapter = problem_data['chapter']
            if not isinstance(chapter, str):
                raise ValidationError("Chapter must be a string")
            
            if len(chapter) > 200:
                raise ValidationError("Chapter name cannot exceed 200 characters")
        
        # Validate LaTeX content
        if 'latex_content' in problem_data:
            latex_content = problem_data['latex_content']
            if not isinstance(latex_content, str):
                raise ValidationError("LaTeX content must be a string")
        
        # Validate solution LaTeX
        if 'solution_latex' in problem_data:
            solution_latex = problem_data['solution_latex']
            if not isinstance(solution_latex, str):
                raise ValidationError("Solution LaTeX must be a string")
    
    @classmethod
    def _validate_canonical_metadata(cls, metadata: Dict[str, Any]) -> None:
        """Validate canonical problem metadata."""
        required_fields = ['problem_id', 'type', 'subject']
        for field in required_fields:
            if field not in metadata:
                raise ValidationError(f"Missing required metadata field: {field}")
        
        if metadata['type'] != 'canonical':
            raise ValidationError("Metadata type must be 'canonical' for canonical problems")
    
    @classmethod
    def _validate_derived_metadata(cls, metadata: Dict[str, Any]) -> None:
        """Validate derived problem metadata."""
        required_fields = ['problem_id', 'type', 'subject', 'parent_id', 'relationship_type']
        for field in required_fields:
            if field not in metadata:
                raise ValidationError(f"Missing required metadata field: {field}")
        
        if metadata['type'] != 'derived':
            raise ValidationError("Metadata type must be 'derived' for derived problems")
        
        if metadata['relationship_type'] != 'derived':
            raise ValidationError("Relationship type must be 'derived' for derived problems")
    
    @classmethod
    def _validate_variant_metadata(cls, metadata: Dict[str, Any]) -> None:
        """Validate variant problem metadata."""
        required_fields = ['problem_id', 'type', 'subject', 'parent_id', 'relationship_type']
        for field in required_fields:
            if field not in metadata:
                raise ValidationError(f"Missing required metadata field: {field}")
        
        if metadata['type'] != 'variant':
            raise ValidationError("Metadata type must be 'variant' for variant problems")
        
        if metadata['relationship_type'] != 'variant':
            raise ValidationError("Relationship type must be 'variant' for variant problems")