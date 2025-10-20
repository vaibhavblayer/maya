"""
Template engine for Maya content module.

This module provides template generation and rendering capabilities,
wrapping the existing latex_templates functionality.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional, List

# Import existing template functionality
from .latex_templates import LaTeXTemplateEngine, TemplateGenerationError

logger = logging.getLogger(__name__)


class TemplateEngineError(Exception):
    """Exception for template engine operations."""
    pass


class TemplateEngine:
    """
    Template engine for Maya content operations.
    
    Provides template generation and rendering for different problem types
    and formats.
    """
    
    def __init__(self, template_dir: Optional[Path] = None):
        """
        Initialize template engine.
        
        Args:
            template_dir: Optional custom template directory
        """
        self.template_dir = template_dir
        self.generator = LaTeXTemplateEngine()
    
    def generate_canonical_template(self, problem_id: str, **kwargs) -> str:
        """
        Generate LaTeX template for canonical problem.
        
        Args:
            problem_id: Problem identifier
            **kwargs: Additional template parameters
            
        Returns:
            str: Generated LaTeX template
            
        Raises:
            TemplateEngineError: If template generation fails
        """
        try:
            return self.generator.generate_canonical_template(problem_id, **kwargs)
            
        except TemplateGenerationError as e:
            raise TemplateEngineError(f"Canonical template generation failed: {e}")
        except Exception as e:
            raise TemplateEngineError(f"Unexpected error generating canonical template: {e}")
    
    def generate_derived_template(self, parent_id: str, form_type: str, **kwargs) -> str:
        """
        Generate LaTeX template for derived problem.
        
        Args:
            parent_id: Parent problem identifier
            form_type: Type of derived problem (mcq_single, integer, etc.)
            **kwargs: Additional template parameters
            
        Returns:
            str: Generated LaTeX template
            
        Raises:
            TemplateEngineError: If template generation fails
        """
        try:
            return self.generator.generate_derived_template(parent_id, form_type, **kwargs)
            
        except TemplateGenerationError as e:
            raise TemplateEngineError(f"Derived template generation failed: {e}")
        except Exception as e:
            raise TemplateEngineError(f"Unexpected error generating derived template: {e}")
    
    def generate_variant_template(self, parent_id: str, strategy: str, **kwargs) -> str:
        """
        Generate LaTeX template for variant problem.
        
        Args:
            parent_id: Parent problem identifier
            strategy: Variant generation strategy
            **kwargs: Additional template parameters
            
        Returns:
            str: Generated LaTeX template
            
        Raises:
            TemplateEngineError: If template generation fails
        """
        try:
            return self.generator.generate_variant_template(parent_id, strategy, **kwargs)
            
        except TemplateGenerationError as e:
            raise TemplateEngineError(f"Variant template generation failed: {e}")
        except Exception as e:
            raise TemplateEngineError(f"Unexpected error generating variant template: {e}")
    
    def render_template(self, template_content: str, context: Dict[str, Any]) -> str:
        """
        Render a template with given context variables.
        
        Args:
            template_content: Template content with placeholders
            context: Context variables for rendering
            
        Returns:
            str: Rendered template content
            
        Raises:
            TemplateEngineError: If rendering fails
        """
        try:
            return self.generator.render_template(template_content, context)
            
        except Exception as e:
            raise TemplateEngineError(f"Template rendering failed: {e}")
    
    def get_available_templates(self) -> List[str]:
        """
        Get list of available template types.
        
        Returns:
            List[str]: Available template names
        """
        try:
            return self.generator.get_available_templates()
            
        except Exception as e:
            logger.warning(f"Failed to get available templates: {e}")
            return []
    
    def validate_template(self, template_content: str) -> Dict[str, Any]:
        """
        Validate template syntax and structure.
        
        Args:
            template_content: Template content to validate
            
        Returns:
            Dict: Validation results
        """
        try:
            return self.generator.validate_template(template_content)
            
        except Exception as e:
            logger.warning(f"Template validation failed: {e}")
            return {'valid': False, 'errors': [str(e)]}
    
    def customize_template(self, base_template: str, customizations: Dict[str, Any]) -> str:
        """
        Customize a base template with specific modifications.
        
        Args:
            base_template: Base template content
            customizations: Customization parameters
            
        Returns:
            str: Customized template content
        """
        try:
            return self.generator.customize_template(base_template, customizations)
            
        except Exception as e:
            logger.warning(f"Template customization failed: {e}")
            return base_template