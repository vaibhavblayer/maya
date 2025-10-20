"""
Web template manager for Maya web module.

This module provides web template management capabilities,
handling HTML templates and web assets.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class WebTemplateManagerError(Exception):
    """Exception for web template manager operations."""
    pass


class WebTemplateManager:
    """
    Web template manager for Maya web operations.
    
    Provides management of HTML templates, CSS, JavaScript,
    and other web assets for Maya web deployments.
    """
    
    def __init__(self, template_dir: Optional[Path] = None):
        """
        Initialize web template manager.
        
        Args:
            template_dir: Optional custom template directory
        """
        self.template_dir = template_dir or Path(__file__).parent / "web_templates"
        self.custom_templates = {}
        self.template_cache = {}
    
    def load_template(self, template_name: str) -> str:
        """
        Load a web template.
        
        Args:
            template_name: Name of the template to load
            
        Returns:
            str: Template content
        """
        try:
            # Check cache first
            if template_name in self.template_cache:
                return self.template_cache[template_name]
            
            # Check custom templates
            if template_name in self.custom_templates:
                content = self.custom_templates[template_name]
                self.template_cache[template_name] = content
                return content
            
            # Load from file
            template_path = self.template_dir / f"{template_name}.html"
            if template_path.exists():
                content = template_path.read_text(encoding='utf-8')
                self.template_cache[template_name] = content
                return content
            
            raise WebTemplateManagerError(f"Template not found: {template_name}")
            
        except Exception as e:
            raise WebTemplateManagerError(f"Failed to load template {template_name}: {e}")
    
    def render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """
        Render a template with context variables.
        
        Args:
            template_name: Name of the template
            context: Context variables for rendering
            
        Returns:
            str: Rendered template content
        """
        try:
            template_content = self.load_template(template_name)
            
            # Simple template rendering (replace {{variable}} with values)
            rendered = template_content
            for key, value in context.items():
                placeholder = f"{{{{{key}}}}}"
                rendered = rendered.replace(placeholder, str(value))
            
            return rendered
            
        except Exception as e:
            raise WebTemplateManagerError(f"Failed to render template {template_name}: {e}")
    
    def register_custom_template(self, template_name: str, template_content: str) -> None:
        """
        Register a custom template.
        
        Args:
            template_name: Name for the template
            template_content: Template content
        """
        try:
            self.custom_templates[template_name] = template_content
            
            # Clear cache for this template
            if template_name in self.template_cache:
                del self.template_cache[template_name]
            
            logger.info(f"Registered custom template: {template_name}")
            
        except Exception as e:
            raise WebTemplateManagerError(f"Failed to register template {template_name}: {e}")
    
    def list_available_templates(self) -> List[str]:
        """
        List all available templates.
        
        Returns:
            List[str]: Available template names
        """
        try:
            templates = set()
            
            # Add custom templates
            templates.update(self.custom_templates.keys())
            
            # Add file-based templates
            if self.template_dir.exists():
                for template_file in self.template_dir.glob("*.html"):
                    templates.add(template_file.stem)
            
            return sorted(list(templates))
            
        except Exception as e:
            logger.warning(f"Failed to list templates: {e}")
            return []
    
    def get_template_info(self, template_name: str) -> Dict[str, Any]:
        """
        Get information about a template.
        
        Args:
            template_name: Template name
            
        Returns:
            Dict: Template information
        """
        try:
            info = {
                'name': template_name,
                'exists': False,
                'source': None,
                'size': 0
            }
            
            # Check custom templates
            if template_name in self.custom_templates:
                info['exists'] = True
                info['source'] = 'custom'
                info['size'] = len(self.custom_templates[template_name])
                return info
            
            # Check file-based templates
            template_path = self.template_dir / f"{template_name}.html"
            if template_path.exists():
                info['exists'] = True
                info['source'] = 'file'
                info['size'] = template_path.stat().st_size
                info['path'] = str(template_path)
            
            return info
            
        except Exception as e:
            logger.warning(f"Failed to get template info for {template_name}: {e}")
            return {'name': template_name, 'exists': False, 'error': str(e)}
    
    def validate_template(self, template_content: str) -> Dict[str, Any]:
        """
        Validate template syntax and structure.
        
        Args:
            template_content: Template content to validate
            
        Returns:
            Dict: Validation results
        """
        try:
            results = {
                'valid': True,
                'errors': [],
                'warnings': [],
                'variables': []
            }
            
            # Extract template variables
            import re
            variables = re.findall(r'\{\{(\w+)\}\}', template_content)
            results['variables'] = list(set(variables))
            
            # Basic HTML validation
            if '<html>' in template_content and '</html>' not in template_content:
                results['errors'].append("Missing closing </html> tag")
                results['valid'] = False
            
            if '<head>' in template_content and '</head>' not in template_content:
                results['errors'].append("Missing closing </head> tag")
                results['valid'] = False
            
            if '<body>' in template_content and '</body>' not in template_content:
                results['errors'].append("Missing closing </body> tag")
                results['valid'] = False
            
            # Check for common issues
            if not template_content.strip():
                results['errors'].append("Template is empty")
                results['valid'] = False
            
            return results
            
        except Exception as e:
            return {
                'valid': False,
                'errors': [f"Validation error: {e}"],
                'warnings': [],
                'variables': []
            }
    
    def clear_template_cache(self) -> None:
        """Clear the template cache."""
        self.template_cache.clear()
        logger.info("Template cache cleared")
    
    def export_template(self, template_name: str, output_path: Path) -> None:
        """
        Export a template to file.
        
        Args:
            template_name: Template name to export
            output_path: Output file path
        """
        try:
            template_content = self.load_template(template_name)
            
            # Ensure output directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write template to file
            output_path.write_text(template_content, encoding='utf-8')
            
            logger.info(f"Exported template {template_name} to {output_path}")
            
        except Exception as e:
            raise WebTemplateManagerError(f"Failed to export template {template_name}: {e}")
    
    def import_template(self, template_path: Path, template_name: Optional[str] = None) -> str:
        """
        Import a template from file.
        
        Args:
            template_path: Path to template file
            template_name: Optional name for the template (uses filename if not provided)
            
        Returns:
            str: Template name
        """
        try:
            if not template_path.exists():
                raise WebTemplateManagerError(f"Template file not found: {template_path}")
            
            template_content = template_path.read_text(encoding='utf-8')
            name = template_name or template_path.stem
            
            self.register_custom_template(name, template_content)
            
            logger.info(f"Imported template {name} from {template_path}")
            return name
            
        except Exception as e:
            raise WebTemplateManagerError(f"Failed to import template from {template_path}: {e}")