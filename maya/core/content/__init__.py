"""
Content module for Maya - LaTeX and problem content processing.

This module handles LaTeX processing, template generation, problem validation,
and content optimization for mathematical problems.
"""

# LaTeX processing
from .latex_processor import LaTeXProcessor, LaTeXProcessorError
from .template_engine import TemplateEngine, TemplateEngineError
from .problem_validator import ProblemValidator, ProblemValidationError

# Content utilities
from .content_optimizer import ContentOptimizer, ContentOptimizerError
from .asset_manager import AssetManager, AssetManagerError

# Existing LaTeX functionality
from .latex_pipeline import EnhancedLaTeXPipeline
from .latex_templates import LaTeXTemplateEngine, TemplateGenerationError
from .latex_content_validator import ComprehensiveLaTeXValidator
from .latex_editor_helpers import LaTeXEditingAssistant
from .multimodal_pipeline import MultiModalProcessor

__all__ = [
    # New modular interfaces
    'LaTeXProcessor',
    'TemplateEngine', 
    'ProblemValidator',
    'ContentOptimizer',
    'AssetManager',
    
    # Exceptions
    'LaTeXProcessorError',
    'TemplateEngineError',
    'ProblemValidationError',
    'ContentOptimizerError',
    'AssetManagerError',
    
    # Existing functionality
    'EnhancedLaTeXPipeline',
    'LaTeXTemplateEngine',
    'TemplateGenerationError',
    'ComprehensiveLaTeXValidator',
    'LaTeXEditingAssistant',
    'MultiModalProcessor'
]