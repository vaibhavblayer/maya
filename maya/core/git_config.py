"""
Git-based configuration management for Maya.

This module handles loading and managing configuration from .maya/config.yaml
files in Git repositories, with support for template customization options.
"""

from __future__ import annotations

import yaml
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class TemplateEngineConfig:
    """Configuration for the LaTeX template engine."""
    auto_generate: bool = True
    validate_context: bool = True
    clean_placeholders: bool = True


@dataclass
class TemplateFilesConfig:
    """Configuration for template file locations."""
    canonical: str = "canonical_problem.tex"
    mcq_single: str = "mcq_single_problem.tex"
    mcq_multi: str = "mcq_multi_problem.tex"
    integer: str = "integer_problem.tex"
    subjective: str = "subjective_problem.tex"
    assertion_reason: str = "assertion_reason_problem.tex"
    match_type: str = "match_type_problem.tex"
    comprehension: str = "comprehension_problem.tex"


@dataclass
class VariantTemplatesConfig:
    """Configuration for variant template files."""
    numerical: str = "variant_numerical.tex"
    conceptual: str = "variant_conceptual.tex"
    context: str = "variant_context.tex"
    calculus: str = "variant_calculus.tex"
    numerical_context: str = "variant_numerical_context.tex"


@dataclass
class HeaderCustomizationConfig:
    """Configuration for template header customization."""
    include_metadata_comments: bool = True
    include_creation_date: bool = True
    include_problem_id: bool = True
    include_parent_reference: bool = True
    custom_header_text: str = ""


@dataclass
class PackagesConfig:
    """Configuration for LaTeX packages."""
    default_packages: List[str] = field(default_factory=lambda: [
        "amsmath", "amssymb", "enumerate", "tikz", "geometry"
    ])
    custom_packages: List[str] = field(default_factory=list)
    geometry_options: str = "margin=1in"


@dataclass
class FormattingConfig:
    """Configuration for problem formatting."""
    solution_environment: str = "solution"
    answer_command: str = "\\ans"
    diagram_environment: str = "center"
    options_environment: str = "enumerate"
    options_label_format: str = "(\\alph*)"


@dataclass
class PlaceholdersConfig:
    """Configuration for content placeholders and defaults."""
    default_statement: str = "% Problem statement to be added"
    default_solution: str = "% Solution to be added"
    default_options: Dict[str, str] = field(default_factory=lambda: {
        "A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"
    })
    default_answer_value: str = "42"
    default_answer_unit: str = "units"


@dataclass
class GenerationConfig:
    """Configuration for template generation behavior."""
    include_solution_by_default: bool = True
    include_metadata_in_latex: bool = True
    create_assets_directory: bool = True
    copy_parent_assets: bool = False


@dataclass
class VariantCustomizationConfig:
    """Configuration for variant-specific customizations."""
    numerical: Dict[str, Any] = field(default_factory=lambda: {
        "value_change_range": [0.2, 0.5],
        "preserve_order_of_magnitude": True,
        "use_round_numbers": True
    })
    conceptual: Dict[str, Any] = field(default_factory=lambda: {
        "remove_calculations": True,
        "focus_on_principles": True,
        "add_why_questions": True
    })
    context: Dict[str, Any] = field(default_factory=lambda: {
        "preserve_math_relationships": True,
        "change_scenario": True,
        "maintain_difficulty": True
    })


@dataclass
class TemplateCustomizationConfig:
    """Configuration for template customization options."""
    header: HeaderCustomizationConfig = field(default_factory=HeaderCustomizationConfig)
    packages: PackagesConfig = field(default_factory=PackagesConfig)
    formatting: FormattingConfig = field(default_factory=FormattingConfig)
    placeholders: PlaceholdersConfig = field(default_factory=PlaceholdersConfig)
    generation: GenerationConfig = field(default_factory=GenerationConfig)
    variant_customization: VariantCustomizationConfig = field(default_factory=VariantCustomizationConfig)


@dataclass
class TemplatesConfig:
    """Configuration for LaTeX templates."""
    engine: TemplateEngineConfig = field(default_factory=TemplateEngineConfig)
    files: TemplateFilesConfig = field(default_factory=TemplateFilesConfig)
    variants: VariantTemplatesConfig = field(default_factory=VariantTemplatesConfig)
    customization: TemplateCustomizationConfig = field(default_factory=TemplateCustomizationConfig)


@dataclass
class WorkflowConfig:
    """Configuration for Git workflow settings."""
    default_branch: str = "main"
    draft_branch: str = "draft"
    review_branch: str = "review"
    auto_commit_templates: bool = False
    commit_message_template: str = "Add {problem_type} problem: {problem_id}"


@dataclass
class ValidationConfig:
    """Configuration for validation settings."""
    require_metadata: bool = True
    require_latex: bool = True
    validate_on_commit: bool = True
    validate_template_syntax: bool = True
    check_placeholder_completion: bool = False


@dataclass
class GitRepositoryConfig:
    """Complete Git repository configuration."""
    repository: Dict[str, str] = field(default_factory=lambda: {
        "name": "Maya Problem Repository",
        "description": "Git-based storage for Maya mathematical problems",
        "version": "1.0.0"
    })
    generation: Dict[str, str] = field(default_factory=lambda: {
        "default_model": "gpt-4",
        "prompt_version": "v2.1"
    })
    templates: TemplatesConfig = field(default_factory=TemplatesConfig)
    workflow: WorkflowConfig = field(default_factory=WorkflowConfig)
    validation: ValidationConfig = field(default_factory=ValidationConfig)


class GitConfigLoader:
    """
    Loader for Git repository configuration from .maya/config.yaml files.
    
    Handles loading, parsing, and providing access to configuration options
    with proper defaults and validation.
    """
    
    def __init__(self, repo_path: Path):
        """
        Initialize configuration loader.
        
        Args:
            repo_path: Path to the Git repository root
        """
        self.repo_path = Path(repo_path)
        self.config_file = self.repo_path / ".maya" / "config.yaml"
        self._config: Optional[GitRepositoryConfig] = None
    
    def load_config(self) -> GitRepositoryConfig:
        """
        Load configuration from .maya/config.yaml file.
        
        Returns:
            GitRepositoryConfig object with loaded or default configuration
        """
        if self._config is not None:
            return self._config
        
        if not self.config_file.exists():
            logger.warning(f"Config file not found: {self.config_file}, using defaults")
            self._config = GitRepositoryConfig()
            return self._config
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f)
            
            self._config = self._parse_config_data(config_data)
            logger.info(f"Loaded configuration from {self.config_file}")
            
        except Exception as e:
            logger.error(f"Failed to load config from {self.config_file}: {e}")
            logger.info("Using default configuration")
            self._config = GitRepositoryConfig()
        
        return self._config
    
    def get_template_config(self) -> TemplatesConfig:
        """Get template configuration."""
        config = self.load_config()
        return config.templates
    
    def get_template_file_path(self, template_type: str) -> Path:
        """
        Get the full path to a template file.
        
        Args:
            template_type: Type of template (canonical, mcq_single, etc.)
            
        Returns:
            Path to the template file
        """
        config = self.get_template_config()
        templates_dir = self.repo_path / ".maya" / "templates"
        
        # Get template filename from config
        if hasattr(config.files, template_type):
            filename = getattr(config.files, template_type)
        elif hasattr(config.variants, template_type):
            filename = getattr(config.variants, template_type)
        else:
            filename = f"{template_type}_problem.tex"
        
        return templates_dir / filename
    
    def get_customization_config(self) -> TemplateCustomizationConfig:
        """Get template customization configuration."""
        config = self.get_template_config()
        return config.customization
    
    def get_variant_config(self, strategy: str) -> Dict[str, Any]:
        """
        Get configuration for a specific variant strategy.
        
        Args:
            strategy: Variant strategy name
            
        Returns:
            Configuration dictionary for the strategy
        """
        customization = self.get_customization_config()
        variant_config = customization.variant_customization
        
        if hasattr(variant_config, strategy):
            return getattr(variant_config, strategy)
        else:
            return {}
    
    def update_config(self, updates: Dict[str, Any]) -> None:
        """
        Update configuration with new values.
        
        Args:
            updates: Dictionary of configuration updates
        """
        config = self.load_config()
        
        # Apply updates (this is a simplified implementation)
        # In a full implementation, you'd want to handle nested updates properly
        for key, value in updates.items():
            if hasattr(config, key):
                setattr(config, key, value)
        
        self._save_config(config)
    
    def _parse_config_data(self, config_data: Dict[str, Any]) -> GitRepositoryConfig:
        """
        Parse configuration data from YAML into structured config objects.
        
        Args:
            config_data: Raw configuration data from YAML
            
        Returns:
            Parsed GitRepositoryConfig object
        """
        config = GitRepositoryConfig()
        
        # Parse repository metadata
        if "repository" in config_data:
            config.repository = config_data["repository"]
        
        # Parse generation settings
        if "generation" in config_data:
            config.generation = config_data["generation"]
        
        # Parse templates configuration
        if "templates" in config_data:
            templates_data = config_data["templates"]
            config.templates = self._parse_templates_config(templates_data)
        
        # Parse workflow settings
        if "workflow" in config_data:
            workflow_data = config_data["workflow"]
            config.workflow = WorkflowConfig(**workflow_data)
        
        # Parse validation settings
        if "validation" in config_data:
            validation_data = config_data["validation"]
            config.validation = ValidationConfig(**validation_data)
        
        return config
    
    def _parse_templates_config(self, templates_data: Dict[str, Any]) -> TemplatesConfig:
        """Parse templates configuration section."""
        templates_config = TemplatesConfig()
        
        # Parse engine settings
        if "engine" in templates_data:
            engine_data = templates_data["engine"]
            templates_config.engine = TemplateEngineConfig(**engine_data)
        
        # Parse file settings
        if "files" in templates_data:
            files_data = templates_data["files"]
            templates_config.files = TemplateFilesConfig(**files_data)
        
        # Parse variant settings
        if "variants" in templates_data:
            variants_data = templates_data["variants"]
            templates_config.variants = VariantTemplatesConfig(**variants_data)
        
        # Parse customization settings
        if "customization" in templates_data:
            customization_data = templates_data["customization"]
            templates_config.customization = self._parse_customization_config(customization_data)
        
        return templates_config
    
    def _parse_customization_config(self, customization_data: Dict[str, Any]) -> TemplateCustomizationConfig:
        """Parse template customization configuration."""
        customization_config = TemplateCustomizationConfig()
        
        # Parse header settings
        if "header" in customization_data:
            header_data = customization_data["header"]
            customization_config.header = HeaderCustomizationConfig(**header_data)
        
        # Parse packages settings
        if "packages" in customization_data:
            packages_data = customization_data["packages"]
            customization_config.packages = PackagesConfig(**packages_data)
        
        # Parse formatting settings
        if "formatting" in customization_data:
            formatting_data = customization_data["formatting"]
            customization_config.formatting = FormattingConfig(**formatting_data)
        
        # Parse placeholders settings
        if "placeholders" in customization_data:
            placeholders_data = customization_data["placeholders"]
            customization_config.placeholders = PlaceholdersConfig(**placeholders_data)
        
        # Parse generation settings
        if "generation" in customization_data:
            generation_data = customization_data["generation"]
            customization_config.generation = GenerationConfig(**generation_data)
        
        # Parse variant customization settings
        if "variant_customization" in customization_data:
            variant_data = customization_data["variant_customization"]
            customization_config.variant_customization = VariantCustomizationConfig(**variant_data)
        
        return customization_config
    
    def _save_config(self, config: GitRepositoryConfig) -> None:
        """
        Save configuration back to .maya/config.yaml file.
        
        Args:
            config: Configuration to save
        """
        # Ensure .maya directory exists
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert config to dictionary (simplified implementation)
        config_dict = {
            "repository": config.repository,
            "generation": config.generation,
            "templates": self._templates_config_to_dict(config.templates),
            "workflow": {
                "default_branch": config.workflow.default_branch,
                "draft_branch": config.workflow.draft_branch,
                "review_branch": config.workflow.review_branch,
                "auto_commit_templates": config.workflow.auto_commit_templates,
                "commit_message_template": config.workflow.commit_message_template,
            },
            "validation": {
                "require_metadata": config.validation.require_metadata,
                "require_latex": config.validation.require_latex,
                "validate_on_commit": config.validation.validate_on_commit,
                "validate_template_syntax": config.validation.validate_template_syntax,
                "check_placeholder_completion": config.validation.check_placeholder_completion,
            }
        }
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(config_dict, f, default_flow_style=False, indent=2)
        
        logger.info(f"Saved configuration to {self.config_file}")
    
    def _templates_config_to_dict(self, templates: TemplatesConfig) -> Dict[str, Any]:
        """Convert templates config to dictionary for YAML serialization."""
        return {
            "engine": {
                "auto_generate": templates.engine.auto_generate,
                "validate_context": templates.engine.validate_context,
                "clean_placeholders": templates.engine.clean_placeholders,
            },
            "files": {
                "canonical": templates.files.canonical,
                "mcq_single": templates.files.mcq_single,
                "mcq_multi": templates.files.mcq_multi,
                "integer": templates.files.integer,
                "subjective": templates.files.subjective,
                "assertion_reason": templates.files.assertion_reason,
                "match_type": templates.files.match_type,
                "comprehension": templates.files.comprehension,
            },
            "variants": {
                "numerical": templates.variants.numerical,
                "conceptual": templates.variants.conceptual,
                "context": templates.variants.context,
                "calculus": templates.variants.calculus,
                "numerical_context": templates.variants.numerical_context,
            },
            "customization": {
                "header": {
                    "include_metadata_comments": templates.customization.header.include_metadata_comments,
                    "include_creation_date": templates.customization.header.include_creation_date,
                    "include_problem_id": templates.customization.header.include_problem_id,
                    "include_parent_reference": templates.customization.header.include_parent_reference,
                    "custom_header_text": templates.customization.header.custom_header_text,
                },
                "packages": {
                    "default_packages": templates.customization.packages.default_packages,
                    "custom_packages": templates.customization.packages.custom_packages,
                    "geometry_options": templates.customization.packages.geometry_options,
                },
                "formatting": {
                    "solution_environment": templates.customization.formatting.solution_environment,
                    "answer_command": templates.customization.formatting.answer_command,
                    "diagram_environment": templates.customization.formatting.diagram_environment,
                    "options_environment": templates.customization.formatting.options_environment,
                    "options_label_format": templates.customization.formatting.options_label_format,
                },
                "placeholders": {
                    "default_statement": templates.customization.placeholders.default_statement,
                    "default_solution": templates.customization.placeholders.default_solution,
                    "default_options": templates.customization.placeholders.default_options,
                    "default_answer_value": templates.customization.placeholders.default_answer_value,
                    "default_answer_unit": templates.customization.placeholders.default_answer_unit,
                },
                "generation": {
                    "include_solution_by_default": templates.customization.generation.include_solution_by_default,
                    "include_metadata_in_latex": templates.customization.generation.include_metadata_in_latex,
                    "create_assets_directory": templates.customization.generation.create_assets_directory,
                    "copy_parent_assets": templates.customization.generation.copy_parent_assets,
                },
                "variant_customization": {
                    "numerical": templates.customization.variant_customization.numerical,
                    "conceptual": templates.customization.variant_customization.conceptual,
                    "context": templates.customization.variant_customization.context,
                }
            }
        }


def load_git_config(repo_path: Path) -> GitRepositoryConfig:
    """
    Convenience function to load Git repository configuration.
    
    Args:
        repo_path: Path to the Git repository root
        
    Returns:
        GitRepositoryConfig object
    """
    loader = GitConfigLoader(repo_path)
    return loader.load_config()


def get_template_customization(repo_path: Path) -> TemplateCustomizationConfig:
    """
    Convenience function to get template customization configuration.
    
    Args:
        repo_path: Path to the Git repository root
        
    Returns:
        TemplateCustomizationConfig object
    """
    loader = GitConfigLoader(repo_path)
    return loader.get_customization_config()