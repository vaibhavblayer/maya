"""
LaTeX processor for Maya content module.

This module provides LaTeX processing capabilities, wrapping the existing
latex_pipeline functionality with a clean interface.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, List

# Import existing LaTeX functionality
from .latex_pipeline import EnhancedLaTeXPipeline
from .latex_content_validator import ComprehensiveLaTeXValidator

logger = logging.getLogger(__name__)


class LaTeXProcessorError(Exception):
    """Exception for LaTeX processor operations."""
    pass


class LaTeXProcessor:
    """
    LaTeX processor for Maya content operations.
    
    Provides a unified interface for LaTeX compilation, validation,
    and content processing operations.
    """
    
    def __init__(self, base_path: Path):
        """
        Initialize LaTeX processor.
        
        Args:
            base_path: Base path for LaTeX operations
        """
        self.base_path = Path(base_path)
        self.pipeline = LaTeXPipeline()
        self.validator = LaTeXContentValidator()
    
    def compile_latex(self, latex_content: str, output_path: Optional[Path] = None) -> Path:
        """
        Compile LaTeX content to PDF.
        
        Args:
            latex_content: LaTeX source content
            output_path: Optional output path for PDF
            
        Returns:
            Path: Path to compiled PDF
            
        Raises:
            LaTeXProcessorError: If compilation fails
        """
        try:
            # Validate LaTeX content first
            self.validate_latex(latex_content)
            
            # Use existing pipeline for compilation
            result = self.pipeline.compile_latex_content(
                latex_content, 
                output_path=output_path
            )
            
            return result
            
        except (LaTeXPipelineError, ValidationError) as e:
            raise LaTeXProcessorError(f"LaTeX compilation failed: {e}")
        except Exception as e:
            raise LaTeXProcessorError(f"Unexpected error during LaTeX compilation: {e}")
    
    def validate_latex(self, latex_content: str) -> Dict[str, Any]:
        """
        Validate LaTeX content for syntax and structure.
        
        Args:
            latex_content: LaTeX content to validate
            
        Returns:
            Dict: Validation results
            
        Raises:
            LaTeXProcessorError: If validation fails
        """
        try:
            return self.validator.validate_content(latex_content)
            
        except ValidationError as e:
            raise LaTeXProcessorError(f"LaTeX validation failed: {e}")
        except Exception as e:
            raise LaTeXProcessorError(f"Unexpected error during LaTeX validation: {e}")
    
    def extract_metadata(self, latex_content: str) -> Dict[str, Any]:
        """
        Extract metadata from LaTeX content.
        
        Args:
            latex_content: LaTeX content to analyze
            
        Returns:
            Dict: Extracted metadata
        """
        try:
            # Use validator to extract metadata
            return self.validator.extract_metadata(latex_content)
            
        except Exception as e:
            logger.warning(f"Failed to extract LaTeX metadata: {e}")
            return {}
    
    def optimize_content(self, latex_content: str) -> str:
        """
        Optimize LaTeX content for better performance and compatibility.
        
        Args:
            latex_content: LaTeX content to optimize
            
        Returns:
            str: Optimized LaTeX content
        """
        try:
            # Basic optimization - remove excessive whitespace, normalize formatting
            optimized = self._normalize_whitespace(latex_content)
            optimized = self._optimize_packages(optimized)
            
            return optimized
            
        except Exception as e:
            logger.warning(f"LaTeX optimization failed: {e}")
            return latex_content
    
    def _normalize_whitespace(self, content: str) -> str:
        """Normalize whitespace in LaTeX content."""
        lines = content.split('\n')
        normalized_lines = []
        
        for line in lines:
            # Remove trailing whitespace
            line = line.rstrip()
            # Normalize multiple spaces (but preserve intentional spacing)
            if not line.strip().startswith('%'):  # Don't modify comments
                line = ' '.join(line.split())
            normalized_lines.append(line)
        
        # Remove excessive blank lines
        result_lines = []
        blank_count = 0
        
        for line in normalized_lines:
            if not line.strip():
                blank_count += 1
                if blank_count <= 2:  # Allow max 2 consecutive blank lines
                    result_lines.append(line)
            else:
                blank_count = 0
                result_lines.append(line)
        
        return '\n'.join(result_lines)
    
    def _optimize_packages(self, content: str) -> str:
        """Optimize package usage in LaTeX content."""
        # This is a placeholder for package optimization
        # Could include removing duplicate packages, optimizing package order, etc.
        return content