"""CLI command modules for Maya."""

from .database import register_database_commands
from .ingestion import register_ingestion_commands
from .generation import register_generation_commands
from .pipeline import register_pipeline_commands
from .status import register_status_commands
from .analytics import register_analytics_commands
from .local import register_local_commands

__all__ = [
    "register_database_commands",
    "register_ingestion_commands", 
    "register_generation_commands",
    "register_pipeline_commands",
    "register_status_commands",
    "register_analytics_commands",
    "register_local_commands",
]