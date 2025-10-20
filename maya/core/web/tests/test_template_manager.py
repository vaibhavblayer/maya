"""
Tests for the WebTemplateManager class.

This module tests web template management capabilities
for Maya web deployment features.
"""

import pytest
import tempfile
from pathlib import Path

from maya.core.web.template_manager import WebTemplateManager, WebTemplateManagerError


class TestWebTemplateManager:
    """Test cases for WebTemplateManager."""
    
    @pytest.fixture
    def temp_template_dir(self):
        """Create temporary template directory for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            template_dir = Path(temp_dir)
            
            # Create sample templates
            (template_dir / "base.html").write_text("""
<!DOCTYPE html>
<html>
<head>
    <title>{{title}}</title>
</head>
<body>
    <h1>{{heading}}</h1>
    <div>{{content}}</div>
</body>
</html>
""")
            
            (template_dir / "problem.html").write_text("""
<div class="problem">
    <h2>{{problem_title}}</h2>
    <div class="content">{{problem_content}}</div>
    <div class="metadata">
        <span>Subject: {{subject}}</span>
        <span>Difficulty: {{difficulty}}</span>
    </div>
</div>
""")
            
            yield template_dir
    
    @pytest.fixture
    def template_manager(self, temp_template_dir):
        """Create WebTemplateManager instance for testing."""
        return WebTemplateManager(template_dir=temp_template_dir)
    
    def test_initialization_default(self):
        """Test WebTemplateManager initialization with default template dir."""
        manager = WebTemplateManager()
        
        expected_dir = Path(__file__).parent.parent / "web_templates"
        assert manager.template_dir == expected_dir
        assert manager.custom_templates == {}
        assert manager.template_cache == {}
    
    def test_initialization_custom_dir(self, temp_template_dir):
        """Test initialization with custom template directory."""
        manager = WebTemplateManager(template_dir=temp_template_dir)
        
        assert manager.template_dir == temp_template_dir
    
    def test_load_template_from_file(self, template_manager):
        """Test loading template from file."""
        template_content = template_manager.load_template("base")
        
        assert "<!DOCTYPE html>" in template_content
        assert "{{title}}" in template_content
        assert "{{heading}}" in template_content
        assert "{{content}}" in template_content
    
    def test_load_template_caching(self, template_manager):
        """Test template caching."""
        # Load template first time
        content1 = template_manager.load_template("base")
        
        # Load template second time (should use cache)
        content2 = template_manager.load_template("base")
        
        assert content1 == content2
        assert "base" in template_manager.template_cache
    
    def test_load_template_not_found(self, template_manager):
        """Test loading non-existent template."""
        with pytest.raises(WebTemplateManagerError, match="Template not found"):
            template_manager.load_template("nonexistent")
    
    def test_load_custom_template(self, template_manager):
        """Test loading custom template."""
        custom_content = "<div>{{message}}</div>"
        template_manager.register_custom_template("custom", custom_content)
        
        loaded_content = template_manager.load_template("custom")
        
        assert loaded_content == custom_content
    
    def test_render_template(self, template_manager):
        """Test template rendering with context."""
        context = {
            "title": "Test Page",
            "heading": "Welcome",
            "content": "This is test content"
        }
        
        rendered = template_manager.render_template("base", context)
        
        assert "<title>Test Page</title>" in rendered
        assert "<h1>Welcome</h1>" in rendered
        assert "<div>This is test content</div>" in rendered
        assert "{{" not in rendered  # No unresolved placeholders
    
    def test_render_template_partial_context(self, template_manager):
        """Test template rendering with partial context."""
        context = {"title": "Partial Test"}
        
        rendered = template_manager.render_template("base", context)
        
        assert "<title>Partial Test</title>" in rendered
        assert "{{heading}}" in rendered  # Unresolved placeholder
        assert "{{content}}" in rendered  # Unresolved placeholder
    
    def test_render_template_error(self, template_manager):
        """Test template rendering with error."""
        with pytest.raises(WebTemplateManagerError, match="Failed to render template"):
            template_manager.render_template("nonexistent", {})
    
    def test_register_custom_template(self, template_manager):
        """Test registering custom template."""
        template_name = "custom_test"
        template_content = "<p>{{message}}</p>"
        
        template_manager.register_custom_template(template_name, template_content)
        
        assert template_name in template_manager.custom_templates
        assert template_manager.custom_templates[template_name] == template_content
    
    def test_register_custom_template_clears_cache(self, template_manager):
        """Test that registering custom template clears cache."""
        # Load and cache a template
        template_manager.load_template("base")
        assert "base" in template_manager.template_cache
        
        # Register custom template with same name
        template_manager.register_custom_template("base", "<div>Custom</div>")
        
        # Cache should be cleared for this template
        assert "base" not in template_manager.template_cache
    
    def test_list_available_templates(self, template_manager):
        """Test listing available templates."""
        # Register a custom template
        template_manager.register_custom_template("custom", "<div>Custom</div>")
        
        templates = template_manager.list_available_templates()
        
        assert "base" in templates
        assert "problem" in templates
        assert "custom" in templates
        assert isinstance(templates, list)
        assert templates == sorted(templates)  # Should be sorted
    
    def test_list_available_templates_error_handling(self):
        """Test listing templates with non-existent directory."""
        manager = WebTemplateManager(template_dir=Path("/nonexistent"))
        
        templates = manager.list_available_templates()
        
        # Should return empty list on error
        assert templates == []
    
    def test_get_template_info_file_template(self, template_manager):
        """Test getting template info for file-based template."""
        info = template_manager.get_template_info("base")
        
        assert info['name'] == "base"
        assert info['exists'] is True
        assert info['source'] == "file"
        assert info['size'] > 0
        assert 'path' in info
    
    def test_get_template_info_custom_template(self, template_manager):
        """Test getting template info for custom template."""
        template_content = "<div>{{message}}</div>"
        template_manager.register_custom_template("custom", template_content)
        
        info = template_manager.get_template_info("custom")
        
        assert info['name'] == "custom"
        assert info['exists'] is True
        assert info['source'] == "custom"
        assert info['size'] == len(template_content)
    
    def test_get_template_info_nonexistent(self, template_manager):
        """Test getting template info for non-existent template."""
        info = template_manager.get_template_info("nonexistent")
        
        assert info['name'] == "nonexistent"
        assert info['exists'] is False
        assert info['source'] is None
    
    def test_validate_template_valid(self, template_manager):
        """Test template validation with valid template."""
        template_content = """
<!DOCTYPE html>
<html>
<head>
    <title>{{title}}</title>
</head>
<body>
    <h1>{{heading}}</h1>
</body>
</html>
"""
        
        results = template_manager.validate_template(template_content)
        
        assert results['valid'] is True
        assert len(results['errors']) == 0
        assert 'title' in results['variables']
        assert 'heading' in results['variables']
    
    def test_validate_template_invalid(self, template_manager):
        """Test template validation with invalid template."""
        template_content = """
<html>
<head>
    <title>Test</title>
<body>
    <h1>Missing closing tags</h1>
</html>
"""
        
        results = template_manager.validate_template(template_content)
        
        assert results['valid'] is False
        assert len(results['errors']) > 0
        assert any("</head>" in error for error in results['errors'])
        assert any("</body>" in error for error in results['errors'])
    
    def test_validate_template_empty(self, template_manager):
        """Test template validation with empty template."""
        results = template_manager.validate_template("")
        
        assert results['valid'] is False
        assert any("empty" in error.lower() for error in results['errors'])
    
    def test_clear_template_cache(self, template_manager):
        """Test clearing template cache."""
        # Load templates to populate cache
        template_manager.load_template("base")
        template_manager.load_template("problem")
        
        assert len(template_manager.template_cache) == 2
        
        # Clear cache
        template_manager.clear_template_cache()
        
        assert len(template_manager.template_cache) == 0
    
    def test_export_template(self, template_manager):
        """Test exporting template to file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "exported" / "base.html"
            
            template_manager.export_template("base", output_path)
            
            assert output_path.exists()
            
            # Check content matches
            exported_content = output_path.read_text(encoding='utf-8')
            original_content = template_manager.load_template("base")
            assert exported_content == original_content
    
    def test_export_template_error(self, template_manager):
        """Test exporting non-existent template."""
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "nonexistent.html"
            
            with pytest.raises(WebTemplateManagerError, match="Failed to export template"):
                template_manager.export_template("nonexistent", output_path)
    
    def test_import_template(self, template_manager):
        """Test importing template from file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create template file to import
            template_path = Path(temp_dir) / "imported.html"
            template_content = "<div>Imported template with {{variable}}</div>"
            template_path.write_text(template_content, encoding='utf-8')
            
            # Import template
            template_name = template_manager.import_template(template_path)
            
            assert template_name == "imported"
            assert template_name in template_manager.custom_templates
            
            # Verify content
            loaded_content = template_manager.load_template(template_name)
            assert loaded_content == template_content
    
    def test_import_template_custom_name(self, template_manager):
        """Test importing template with custom name."""
        with tempfile.TemporaryDirectory() as temp_dir:
            template_path = Path(temp_dir) / "source.html"
            template_content = "<div>Custom named template</div>"
            template_path.write_text(template_content, encoding='utf-8')
            
            # Import with custom name
            template_name = template_manager.import_template(template_path, "custom_name")
            
            assert template_name == "custom_name"
            assert "custom_name" in template_manager.custom_templates
    
    def test_import_template_not_found(self, template_manager):
        """Test importing non-existent template file."""
        non_existent_path = Path("/nonexistent/template.html")
        
        with pytest.raises(WebTemplateManagerError, match="Template file not found"):
            template_manager.import_template(non_existent_path)
    
    def test_web_template_manager_error_inheritance(self):
        """Test WebTemplateManagerError inheritance."""
        error = WebTemplateManagerError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"
    
    def test_template_rendering_with_complex_context(self, template_manager):
        """Test template rendering with complex context data."""
        context = {
            "problem_title": "Physics Problem #1",
            "problem_content": "Calculate the velocity of an object...",
            "subject": "Physics",
            "difficulty": 3
        }
        
        rendered = template_manager.render_template("problem", context)
        
        assert "Physics Problem #1" in rendered
        assert "Calculate the velocity" in rendered
        assert "Subject: Physics" in rendered
        assert "Difficulty: 3" in rendered
    
    def test_template_variable_extraction(self, template_manager):
        """Test extraction of template variables."""
        template_content = """
<div>
    <h1>{{title}}</h1>
    <p>{{description}}</p>
    <span>{{author}}</span>
    <div>{{content}}</div>
</div>
"""
        
        results = template_manager.validate_template(template_content)
        
        expected_variables = {'title', 'description', 'author', 'content'}
        actual_variables = set(results['variables'])
        
        assert actual_variables == expected_variables