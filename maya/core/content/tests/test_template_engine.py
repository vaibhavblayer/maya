"""
Tests for the TemplateEngine class.

This module tests template generation and rendering capabilities
for different problem types and formats.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.content.template_engine import TemplateEngine, TemplateEngineError


class TestTemplateEngine:
    """Test cases for TemplateEngine."""
    
    @pytest.fixture
    def template_engine(self):
        """Create a TemplateEngine instance for testing."""
        return TemplateEngine()
    
    @pytest.fixture
    def template_engine_with_dir(self, tmp_path):
        """Create a TemplateEngine with custom template directory."""
        return TemplateEngine(template_dir=tmp_path)
    
    def test_initialization_default(self):
        """Test TemplateEngine initialization with default settings."""
        engine = TemplateEngine()
        assert engine.template_dir is None
        assert engine.generator is not None
    
    def test_initialization_with_template_dir(self, tmp_path):
        """Test TemplateEngine initialization with custom template directory."""
        engine = TemplateEngine(template_dir=tmp_path)
        assert engine.template_dir == tmp_path
        assert engine.generator is not None
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_generate_canonical_template_success(self, mock_generator_class, template_engine):
        """Test successful canonical template generation."""
        mock_generator = Mock()
        mock_generator.generate_canonical_template.return_value = "\\documentclass{article}\\begin{document}Test\\end{document}"
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        result = engine.generate_canonical_template("test_001", subject="physics")
        
        assert "\\documentclass{article}" in result
        mock_generator.generate_canonical_template.assert_called_once_with("test_001", subject="physics")
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_generate_canonical_template_error(self, mock_generator_class, template_engine):
        """Test canonical template generation with error."""
        from maya.core.content.latex_templates import TemplateGenerationError
        
        mock_generator = Mock()
        mock_generator.generate_canonical_template.side_effect = TemplateGenerationError("Template error")
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        
        with pytest.raises(TemplateEngineError, match="Canonical template generation failed"):
            engine.generate_canonical_template("test_001")
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_generate_canonical_template_unexpected_error(self, mock_generator_class, template_engine):
        """Test canonical template generation with unexpected error."""
        mock_generator = Mock()
        mock_generator.generate_canonical_template.side_effect = ValueError("Unexpected error")
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        
        with pytest.raises(TemplateEngineError, match="Unexpected error generating canonical template"):
            engine.generate_canonical_template("test_001")
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_generate_derived_template_success(self, mock_generator_class, template_engine):
        """Test successful derived template generation."""
        mock_generator = Mock()
        mock_generator.generate_derived_template.return_value = "\\documentclass{article}\\begin{document}MCQ\\end{document}"
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        result = engine.generate_derived_template("parent_001", "mcq_single", options=4)
        
        assert "\\documentclass{article}" in result
        mock_generator.generate_derived_template.assert_called_once_with("parent_001", "mcq_single", options=4)
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_generate_derived_template_error(self, mock_generator_class, template_engine):
        """Test derived template generation with error."""
        from maya.core.content.latex_templates import TemplateGenerationError
        
        mock_generator = Mock()
        mock_generator.generate_derived_template.side_effect = TemplateGenerationError("Derived template error")
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        
        with pytest.raises(TemplateEngineError, match="Derived template generation failed"):
            engine.generate_derived_template("parent_001", "mcq_single")
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_generate_variant_template_success(self, mock_generator_class, template_engine):
        """Test successful variant template generation."""
        mock_generator = Mock()
        mock_generator.generate_variant_template.return_value = "\\documentclass{article}\\begin{document}Variant\\end{document}"
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        result = engine.generate_variant_template("parent_001", "numerical", complexity=2)
        
        assert "\\documentclass{article}" in result
        mock_generator.generate_variant_template.assert_called_once_with("parent_001", "numerical", complexity=2)
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_generate_variant_template_error(self, mock_generator_class, template_engine):
        """Test variant template generation with error."""
        from maya.core.content.latex_templates import TemplateGenerationError
        
        mock_generator = Mock()
        mock_generator.generate_variant_template.side_effect = TemplateGenerationError("Variant template error")
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        
        with pytest.raises(TemplateEngineError, match="Variant template generation failed"):
            engine.generate_variant_template("parent_001", "numerical")
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_render_template_success(self, mock_generator_class, template_engine):
        """Test successful template rendering."""
        mock_generator = Mock()
        mock_generator.render_template.return_value = "Rendered content with value: test"
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        template_content = "Content with {{variable}}"
        context = {"variable": "test"}
        
        result = engine.render_template(template_content, context)
        
        assert result == "Rendered content with value: test"
        mock_generator.render_template.assert_called_once_with(template_content, context)
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_render_template_error(self, mock_generator_class, template_engine):
        """Test template rendering with error."""
        mock_generator = Mock()
        mock_generator.render_template.side_effect = ValueError("Rendering error")
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        
        with pytest.raises(TemplateEngineError, match="Template rendering failed"):
            engine.render_template("{{invalid}}", {})
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_get_available_templates_success(self, mock_generator_class, template_engine):
        """Test getting available templates."""
        mock_generator = Mock()
        mock_generator.get_available_templates.return_value = ["canonical", "mcq_single", "integer"]
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        templates = engine.get_available_templates()
        
        assert templates == ["canonical", "mcq_single", "integer"]
        mock_generator.get_available_templates.assert_called_once()
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_get_available_templates_error(self, mock_generator_class, template_engine):
        """Test getting available templates with error."""
        mock_generator = Mock()
        mock_generator.get_available_templates.side_effect = Exception("Template list error")
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        templates = engine.get_available_templates()
        
        assert templates == []  # Should return empty list on error
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_validate_template_success(self, mock_generator_class, template_engine):
        """Test successful template validation."""
        mock_generator = Mock()
        mock_generator.validate_template.return_value = {"valid": True, "errors": []}
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        result = engine.validate_template("\\documentclass{article}")
        
        assert result["valid"] is True
        assert result["errors"] == []
        mock_generator.validate_template.assert_called_once_with("\\documentclass{article}")
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_validate_template_error(self, mock_generator_class, template_engine):
        """Test template validation with error."""
        mock_generator = Mock()
        mock_generator.validate_template.side_effect = Exception("Validation error")
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        result = engine.validate_template("invalid template")
        
        assert result["valid"] is False
        assert "Validation error" in result["errors"]
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_customize_template_success(self, mock_generator_class, template_engine):
        """Test successful template customization."""
        mock_generator = Mock()
        mock_generator.customize_template.return_value = "Customized template content"
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        base_template = "Base template"
        customizations = {"font_size": "12pt", "margins": "1in"}
        
        result = engine.customize_template(base_template, customizations)
        
        assert result == "Customized template content"
        mock_generator.customize_template.assert_called_once_with(base_template, customizations)
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_customize_template_error(self, mock_generator_class, template_engine):
        """Test template customization with error."""
        mock_generator = Mock()
        mock_generator.customize_template.side_effect = Exception("Customization error")
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        base_template = "Base template"
        customizations = {"invalid": "option"}
        
        result = engine.customize_template(base_template, customizations)
        
        # Should return original template on error
        assert result == base_template
    
    def test_template_engine_error_inheritance(self):
        """Test TemplateEngineError inheritance."""
        error = TemplateEngineError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_integration_workflow(self, mock_generator_class):
        """Test complete template workflow integration."""
        mock_generator = Mock()
        
        # Setup mock responses for workflow
        mock_generator.get_available_templates.return_value = ["canonical", "mcq_single"]
        mock_generator.generate_canonical_template.return_value = "Base template {{variable}}"
        mock_generator.render_template.return_value = "Base template rendered_value"
        mock_generator.validate_template.return_value = {"valid": True, "errors": []}
        mock_generator.customize_template.return_value = "Customized base template {{variable}}"
        
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        
        # Test complete workflow
        templates = engine.get_available_templates()
        assert "canonical" in templates
        
        base_template = engine.generate_canonical_template("test_001")
        assert "{{variable}}" in base_template
        
        validation = engine.validate_template(base_template)
        assert validation["valid"] is True
        
        customized = engine.customize_template(base_template, {"style": "modern"})
        assert "Customized" in customized
        
        rendered = engine.render_template(customized, {"variable": "rendered_value"})
        assert "rendered_value" in rendered
    
    @patch('maya.core.content.template_engine.LaTeXTemplateGenerator')
    def test_error_handling_chain(self, mock_generator_class):
        """Test error handling across multiple operations."""
        from maya.core.content.latex_templates import TemplateGenerationError
        
        mock_generator = Mock()
        mock_generator.generate_canonical_template.side_effect = TemplateGenerationError("Generation failed")
        mock_generator.generate_derived_template.side_effect = Exception("Unexpected error")
        mock_generator.render_template.side_effect = ValueError("Render error")
        
        mock_generator_class.return_value = mock_generator
        
        engine = TemplateEngine()
        
        # Test different error types are properly wrapped
        with pytest.raises(TemplateEngineError, match="Canonical template generation failed"):
            engine.generate_canonical_template("test_001")
        
        with pytest.raises(TemplateEngineError, match="Unexpected error generating derived template"):
            engine.generate_derived_template("parent_001", "mcq_single")
        
        with pytest.raises(TemplateEngineError, match="Template rendering failed"):
            engine.render_template("template", {})