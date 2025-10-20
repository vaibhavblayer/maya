"""
Tests for the WebAssetOptimizer class.

This module tests web asset optimization capabilities
for Maya web deployment features.
"""

import pytest
import tempfile
from pathlib import Path

from maya.core.web.asset_optimizer import WebAssetOptimizer, WebAssetOptimizerError


class TestWebAssetOptimizer:
    """Test cases for WebAssetOptimizer."""
    
    @pytest.fixture
    def optimizer(self):
        """Create WebAssetOptimizer instance for testing."""
        return WebAssetOptimizer()
    
    @pytest.fixture
    def temp_site_dir(self):
        """Create temporary site directory for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            site_path = Path(temp_dir)
            
            # Create CSS file
            css_dir = site_path / "css"
            css_dir.mkdir()
            (css_dir / "style.css").write_text("""
/* This is a comment */
body {
    margin: 0 ;
    padding: 10px ;
    background-color: white ;
}

.container {
    width: 100% ;
    height: auto ;
}
""")
            
            # Create JavaScript file
            js_dir = site_path / "js"
            js_dir.mkdir()
            (js_dir / "script.js").write_text("""
// This is a comment
function init() {
    console.log('Initializing') ;
    var container = document.getElementById('container') ;
    
    /* Multi-line
       comment */
    if (container) {
        container.style.display = 'block' ;
    }
}
""")
            
            # Create HTML file
            (site_path / "index.html").write_text("""
<!DOCTYPE html>
<html>
    <head>
        <!-- This is a comment -->
        <title>Test Page</title>
    </head>
    <body>
        <div id="container">
            <h1>Welcome</h1>
            <p>This is a test page.</p>
        </div>
    </body>
</html>
""")
            
            yield site_path
    
    def test_optimize_css(self, optimizer):
        """Test CSS optimization."""
        css_content = """
/* This is a comment */
body {
    margin: 0 ;
    padding: 10px ;
    background-color: white ;
}

.container {
    width: 100% ;
    height: auto ;
}
"""
        
        optimized = optimizer.optimize_css(css_content)
        
        # Should remove comments and unnecessary whitespace
        assert "/* This is a comment */" not in optimized
        assert "margin:0" in optimized
        assert "padding:10px" in optimized
        assert optimized.count('\n') < css_content.count('\n')
    
    def test_optimize_css_error_handling(self, optimizer):
        """Test CSS optimization error handling."""
        # Test with None input (should handle gracefully)
        result = optimizer.optimize_css("")
        assert result == ""
    
    def test_optimize_javascript(self, optimizer):
        """Test JavaScript optimization."""
        js_content = """
// This is a comment
function init() {
    console.log('Initializing') ;
    var container = document.getElementById('container') ;
    
    /* Multi-line
       comment */
    if (container) {
        container.style.display = 'block' ;
    }
}
"""
        
        optimized = optimizer.optimize_javascript(js_content)
        
        # Should remove comments and unnecessary whitespace
        assert "// This is a comment" not in optimized
        assert "/* Multi-line" not in optimized
        assert "comment */" not in optimized
        assert optimized.count('\n') < js_content.count('\n')
    
    def test_optimize_javascript_preserve_urls(self, optimizer):
        """Test JavaScript optimization preserves URLs."""
        js_content = """
var url = 'https://example.com/api';
// This comment should be removed
var path = '/path/to/resource';
"""
        
        optimized = optimizer.optimize_javascript(js_content)
        
        # Should preserve URLs but remove comments
        assert "https://example.com/api" in optimized
        assert "/path/to/resource" in optimized
        assert "// This comment" not in optimized
    
    def test_optimize_html(self, optimizer):
        """Test HTML optimization."""
        html_content = """
<!DOCTYPE html>
<html>
    <head>
        <!-- This is a comment -->
        <title>Test Page</title>
    </head>
    <body>
        <div id="container">
            <h1>Welcome</h1>
            <p>This is a test page.</p>
        </div>
    </body>
</html>
"""
        
        optimized = optimizer.optimize_html(html_content)
        
        # Should remove comments and unnecessary whitespace
        assert "<!-- This is a comment -->" not in optimized
        assert "><" in optimized  # Tags should be adjacent
        assert optimized.count('\n') < html_content.count('\n')
    
    def test_optimize_html_preserve_conditional_comments(self, optimizer):
        """Test HTML optimization preserves conditional comments."""
        html_content = """
<!DOCTYPE html>
<html>
    <head>
        <!--[if IE]><link rel="stylesheet" href="ie.css"><![endif]-->
        <!-- Regular comment -->
        <title>Test</title>
    </head>
</html>
"""
        
        optimized = optimizer.optimize_html(html_content)
        
        # Should preserve conditional comments but remove regular ones
        assert "<!--[if IE]>" in optimized
        assert "<!-- Regular comment -->" not in optimized
    
    def test_optimize_site_assets(self, optimizer, temp_site_dir):
        """Test site-wide asset optimization."""
        results = optimizer.optimize_site_assets(temp_site_dir)
        
        # Check results structure
        assert 'optimized_files' in results
        assert 'total_size_before' in results
        assert 'total_size_after' in results
        assert 'files_processed' in results
        assert 'errors' in results
        assert 'total_savings' in results
        assert 'savings_percentage' in results
        
        # Should have processed CSS, JS, and HTML files
        assert results['optimized_files'] >= 3
        
        # Check that files were actually optimized
        processed_types = {f['type'] for f in results['files_processed']}
        assert 'css' in processed_types
        assert 'javascript' in processed_types
        assert 'html' in processed_types
        
        # Should have some savings
        assert results['total_savings'] >= 0
    
    def test_compress_images(self, optimizer, temp_site_dir):
        """Test image compression."""
        # Create dummy image files
        images_dir = temp_site_dir / "images"
        images_dir.mkdir()
        (images_dir / "test.jpg").write_bytes(b"dummy jpeg data")
        (images_dir / "test.png").write_bytes(b"dummy png data")
        (images_dir / "test.gif").write_bytes(b"dummy gif data")
        
        results = optimizer.compress_images(temp_site_dir)
        
        # Check results structure
        assert 'compressed_files' in results
        assert 'total_size_before' in results
        assert 'total_size_after' in results
        assert 'files_processed' in results
        assert 'errors' in results
        
        # Should have found image files
        assert len(results['files_processed']) >= 3
        
        # Check that image files were processed
        processed_files = {f['file'] for f in results['files_processed']}
        assert any('test.jpg' in f for f in processed_files)
        assert any('test.png' in f for f in processed_files)
        assert any('test.gif' in f for f in processed_files)
    
    def test_generate_asset_manifest(self, optimizer, temp_site_dir):
        """Test asset manifest generation."""
        manifest = optimizer.generate_asset_manifest(temp_site_dir)
        
        # Check manifest structure
        assert 'generated_at' in manifest
        assert 'site_path' in manifest
        assert 'assets' in manifest
        assert 'total_files' in manifest
        assert 'total_size' in manifest
        
        # Check asset categories
        assets = manifest['assets']
        assert 'css' in assets
        assert 'javascript' in assets
        assert 'html' in assets
        assert 'images' in assets
        assert 'other' in assets
        
        # Should have found files
        assert manifest['total_files'] > 0
        assert manifest['total_size'] > 0
        
        # Should have categorized files correctly
        assert len(assets['css']) >= 1
        assert len(assets['javascript']) >= 1
        assert len(assets['html']) >= 1
    
    def test_optimize_site_assets_error_handling(self, optimizer):
        """Test error handling in site optimization."""
        # Test with non-existent directory
        non_existent_path = Path("/non/existent/path")
        
        # The method should handle errors gracefully and return results
        results = optimizer.optimize_site_assets(non_existent_path)
        assert 'errors' in results
        # Should return empty results for non-existent path
        assert results['optimized_files'] == 0
    
    def test_compress_images_error_handling(self, optimizer):
        """Test error handling in image compression."""
        # Test with non-existent directory
        non_existent_path = Path("/non/existent/path")
        
        # The method should handle errors gracefully and return results
        results = optimizer.compress_images(non_existent_path)
        assert 'errors' in results
        # Should return empty results for non-existent path
        assert results['compressed_files'] == 0
    
    def test_generate_asset_manifest_error_handling(self, optimizer):
        """Test error handling in manifest generation."""
        # Test with non-existent directory
        non_existent_path = Path("/non/existent/path")
        
        # The method should handle errors gracefully and return empty manifest
        manifest = optimizer.generate_asset_manifest(non_existent_path)
        assert 'assets' in manifest
        assert manifest['total_files'] == 0
    
    def test_web_asset_optimizer_error_inheritance(self):
        """Test WebAssetOptimizerError inheritance."""
        error = WebAssetOptimizerError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"
    
    def test_optimization_preserves_functionality(self, optimizer):
        """Test that optimization preserves code functionality."""
        # Test CSS with important functionality
        css_content = """
@media (max-width: 768px) {
    .mobile-menu {
        display: block;
    }
}
"""
        
        optimized_css = optimizer.optimize_css(css_content)
        assert "@media" in optimized_css
        assert "max-width:768px" in optimized_css
        assert ".mobile-menu" in optimized_css
        
        # Test JavaScript with important functionality
        js_content = """
function calculateTotal(items) {
    return items.reduce((sum, item) => sum + item.price, 0);
}
"""
        
        optimized_js = optimizer.optimize_javascript(js_content)
        assert "function calculateTotal" in optimized_js
        assert "reduce" in optimized_js
        assert "=>" in optimized_js
    
    def test_optimization_statistics(self, optimizer, temp_site_dir):
        """Test optimization statistics calculation."""
        results = optimizer.optimize_site_assets(temp_site_dir)
        
        # Verify statistics are calculated correctly
        calculated_savings = results['total_size_before'] - results['total_size_after']
        assert results['total_savings'] == calculated_savings
        
        if results['total_size_before'] > 0:
            expected_percentage = (calculated_savings / results['total_size_before']) * 100
            assert abs(results['savings_percentage'] - expected_percentage) < 0.1
        else:
            assert results['savings_percentage'] == 0