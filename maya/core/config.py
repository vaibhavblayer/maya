"""Centralized configuration for Maya CLI."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class LLMConfig:
    """Configuration for LLM models and parameters."""
    
    # Default models
    classification_model: str = "gpt-5-mini"
    transcription_model: str = "gpt-5" 
    generation_model: str = "gpt-5"
    
    # Reasoning effort levels
    classification_effort: str = "medium"
    transcription_effort: str = "medium"
    generation_effort: Optional[str] = None  # Not all models support reasoning
    
    # Temperature settings
    classification_temperature: float = 0.1
    transcription_temperature: float = 0.2
    generation_temperature: float = 0.3
    
    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Create config from environment variables."""
        return cls(
            classification_model=os.getenv("MAYA_CLASSIFICATION_MODEL", "gpt-5-mini"),
            transcription_model=os.getenv("MAYA_TRANSCRIPTION_MODEL", "gpt-5"),
            generation_model=os.getenv("MAYA_GENERATION_MODEL", "gpt-5"),
            classification_effort=os.getenv("MAYA_CLASSIFICATION_EFFORT", "medium"),
            transcription_effort=os.getenv("MAYA_TRANSCRIPTION_EFFORT", "medium"),
            generation_effort=os.getenv("MAYA_GENERATION_EFFORT"),
            classification_temperature=float(os.getenv("MAYA_CLASSIFICATION_TEMP", "0.1")),
            transcription_temperature=float(os.getenv("MAYA_TRANSCRIPTION_TEMP", "0.2")),
            generation_temperature=float(os.getenv("MAYA_GENERATION_TEMP", "0.3")),
        )


@dataclass
class IngestionConfig:
    """Configuration for ingestion workflow."""
    
    # Default behavior
    auto_classify: bool = True
    auto_transcribe: bool = True
    interactive_mode: bool = True
    
    # Batch processing
    batch_size: int = 10
    parallel_processing: bool = False
    
    # Validation
    validate_curriculum: bool = True
    require_solutions: bool = False
    
    @classmethod
    def from_env(cls) -> "IngestionConfig":
        """Create config from environment variables."""
        return cls(
            auto_classify=os.getenv("MAYA_AUTO_CLASSIFY", "true").lower() == "true",
            auto_transcribe=os.getenv("MAYA_AUTO_TRANSCRIBE", "true").lower() == "true",
            interactive_mode=os.getenv("MAYA_INTERACTIVE", "true").lower() == "true",
            batch_size=int(os.getenv("MAYA_BATCH_SIZE", "10")),
            parallel_processing=os.getenv("MAYA_PARALLEL", "false").lower() == "true",
            validate_curriculum=os.getenv("MAYA_VALIDATE_CURRICULUM", "true").lower() == "true",
            require_solutions=os.getenv("MAYA_REQUIRE_SOLUTIONS", "false").lower() == "true",
        )


# Global configuration instances
llm_config = LLMConfig.from_env()
ingestion_config = IngestionConfig.from_env()


def get_llm_config() -> LLMConfig:
    """Get the current LLM configuration."""
    return llm_config


def get_ingestion_config() -> IngestionConfig:
    """Get the current ingestion configuration."""
    return ingestion_config


def update_llm_config(**kwargs) -> None:
    """Update LLM configuration at runtime."""
    global llm_config
    for key, value in kwargs.items():
        if hasattr(llm_config, key):
            setattr(llm_config, key, value)


def update_ingestion_config(**kwargs) -> None:
    """Update ingestion configuration at runtime."""
    global ingestion_config
    for key, value in kwargs.items():
        if hasattr(ingestion_config, key):
            setattr(ingestion_config, key, value)