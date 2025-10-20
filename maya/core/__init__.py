"""
Maya Core Module - Modular architecture for Maya functionality.

This module provides organized access to Maya's core functionality
through clean, modular interfaces.
"""

# Import modular interfaces
from . import storage
from . import content
from . import collaboration
from . import analytics
from . import web

# Import remaining core functionality
from . import config
from . import ingestion
from . import llm_service
from . import migration
from . import pipeline
from . import repository
from . import schemas

__all__ = [
    # Modular interfaces
    'storage',
    'content', 
    'collaboration',
    'analytics',
    'web',
    
    # Core functionality
    'config',
    'ingestion',
    'llm_service',
    'migration',
    'pipeline',
    'repository',
    'schemas'
]