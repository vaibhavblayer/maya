"""
Tests for the StaticSiteGenerator class.

This module tests static site generation capabilities
for Maya web deployment features.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, mock_open

from maya.core.web.static_generator import StaticSiteGenerator, StaticSiteGeneratorError


class TestStaticSiteGenerator:
    """Test cases for StaticSiteGenerator."""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def static_generator(self, temp_dir):
        """Create StaticSiteGenerator instance for testing."""
        with patch('maya.core.web.static_generator.WebDeploymentManager'):
            return StaticSiteGenerator(repository_path=temp_dir)
    
    @pytest.fixture
    def mock_repository(self):
        """Create mock repository."""
        mock_repo = Mock()
        mock_repo.list_problems.return_value = [
            {
                'problem_id': 'phy_001',
                'subject': 'physics',
                'chapter': 'mechanics',
                'difficulty': 2,
                'latex_content': 'Test problem content',
                'type': 'canonical'
            },
            {
                'problem_id': 'math_001',
                'subject': 'mathematics',
                'chapter': 'algebra',
                'difficulty': 1,
                'latex_content': 'Math problem content',
                'type': 'canonical'
            }
        ]
        mock_repo.get_problem.return_value = {
            'problem_id': 'phy_001',
            'subject': 'physics',
            'latex_content': 'Test content'
        }
        return mock_repo
    
    def test_initialization(self, temp_dir):
        """Test StaticSiteGenerator initialization."""
        with patch('maya.core.web.static_generator.WebDeploymentManager'):
            generator = StaticSiteGenerator(repository_path=temp_dir)
            assert generator.repository_path == temp_dir
            assert generator.deployment_manager is not None
    
    def test_initialization_with_output_path(self, temp_dir):
        """Test initialization with custom output path."""
        output_path = temp_dir / "output"
        generator = StaticSiteGenerator(repository_path=temp_dir, output_path=output_path)
        assert generator.output_path == output_path
    
    def test_set_output_path(self, static_generator, temp_dir):
        """Test setting output path."""
        output_path = temp_dir / "website"
        static_generator.set_output_path(output_path)
        assert static_generator.output_path == output_path
    
    def test_generate_site_success(self, static_generator, temp_dir, mock_repository):
        """Test successful site generation."""
        static_generator.repository = mock_repository
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        
        with patch.object(static_generator, '_create_directory_structure') as mock_dirs, \
             patch.object(static_generator, '_generate_index_page') as mock_index, \
             patch.object(static_generator, '_generate_problem_pages') as mock_problems, \
             patch.object(static_generator, '_generate_subject_pages') as mock_subjects, \
             patch.object(static_generator, '_copy_assets') as mock_assets:
            
            result = static_generator.generate_site()
            
            assert result is True
            mock_dirs.assert_called_once()
            mock_index.assert_called_once()
            mock_problems.assert_called_once()
            mock_subjects.assert_called_once()
            mock_assets.assert_called_once()
    
    def test_generate_site_no_output_path(self, static_generator):
        """Test site generation without output path."""
        with pytest.raises(StaticSiteGeneratorError, match="Output path not set"):
            static_generator.generate_site()
    
    def test_generate_site_error(self, static_generator, temp_dir, mock_repository):
        """Test site generation with error."""
        static_generator.repository = mock_repository
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        
        with patch.object(static_generator, '_create_directory_structure', side_effect=Exception("Directory error")):
            
            with pytest.raises(StaticSiteGeneratorError, match="Failed to generate static site"):
                static_generator.generate_site()
    
    def test_create_directory_structure(self, static_generator, temp_dir):
        """Test directory structure creation."""
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        
        static_generator._create_directory_structure()
        
        # Check that directories were created
        assert (output_path / "problems").exists()
        assert (output_path / "subjects").exists()
        assert (output_path / "assets").exists()
        assert (output_path / "css").exists()
        assert (output_path / "js").exists()
    
    def test_generate_index_page(self, static_generator, temp_dir, mock_repository):
        """Test index page generation."""
        static_generator.repository = mock_repository
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        
        with patch.object(static_generator.template_engine, 'render_template', return_value="<html>Index</html>") as mock_render:
            
            static_generator._generate_index_page()
            
            index_file = output_path / "index.html"
            assert index_file.exists()
            
            mock_render.assert_called_once()
            call_args = mock_render.call_args
            assert 'problems' in call_args[0][1]  # Context should contain problems
    
    def test_generate_problem_pages(self, static_generator, temp_dir, mock_repository):
        """Test problem pages generation."""
        static_generator.repository = mock_repository
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        (output_path / "problems").mkdir(parents=True, exist_ok=True)
        
        with patch.object(static_generator.template_engine, 'render_template', return_value="<html>Problem</html>") as mock_render:
            
            static_generator._generate_problem_pages()
            
            # Check that problem files were created
            phy_file = output_path / "problems" / "phy_001.html"
            math_file = output_path / "problems" / "math_001.html"
            
            assert phy_file.exists()
            assert math_file.exists()
            
            # Should be called once for each problem
            assert mock_render.call_count == 2
    
    def test_generate_subject_pages(self, static_generator, temp_dir, mock_repository):
        """Test subject pages generation."""
        static_generator.repository = mock_repository
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        (output_path / "subjects").mkdir(parents=True, exist_ok=True)
        
        with patch.object(static_generator.template_engine, 'render_template', return_value="<html>Subject</html>") as mock_render:
            
            static_generator._generate_subject_pages()
            
            # Check that subject files were created
            physics_file = output_path / "subjects" / "physics.html"
            math_file = output_path / "subjects" / "mathematics.html"
            
            assert physics_file.exists()
            assert math_file.exists()
            
            # Should be called once for each subject
            assert mock_render.call_count == 2
    
    def test_copy_assets(self, static_generator, temp_dir):
        """Test asset copying."""
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        (output_path / "css").mkdir(parents=True, exist_ok=True)
        (output_path / "js").mkdir(parents=True, exist_ok=True)
        
        with patch('shutil.copy2') as mock_copy:
            
            static_generator._copy_assets()
            
            # Should copy CSS and JS files
            mock_copy.assert_called()
    
    def test_get_problems_by_subject(self, static_generator, mock_repository):
        """Test grouping problems by subject."""
        static_generator.repository = mock_repository
        
        problems_by_subject = static_generator._get_problems_by_subject()
        
        assert 'physics' in problems_by_subject
        assert 'mathematics' in problems_by_subject
        assert len(problems_by_subject['physics']) == 1
        assert len(problems_by_subject['mathematics']) == 1
        assert problems_by_subject['physics'][0]['problem_id'] == 'phy_001'
        assert problems_by_subject['mathematics'][0]['problem_id'] == 'math_001'
    
    def test_render_latex_content(self, static_generator):
        """Test LaTeX content rendering."""
        latex_content = r"\begin{equation} E = mc^2 \end{equation}"
        
        with patch('maya.core.web.static_generator.latex_to_html', return_value="<math>E = mc²</math>") as mock_latex:
            
            html_content = static_generator._render_latex_content(latex_content)
            
            assert html_content == "<math>E = mc²</math>"
            mock_latex.assert_called_once_with(latex_content)
    
    def test_render_latex_content_error(self, static_generator):
        """Test LaTeX content rendering with error."""
        latex_content = r"\invalid{latex}"
        
        with patch('maya.core.web.static_generator.latex_to_html', side_effect=Exception("LaTeX error")):
            
            html_content = static_generator._render_latex_content(latex_content)
            
            # Should return original content on error
            assert html_content == latex_content
    
    def test_generate_navigation_menu(self, static_generator, mock_repository):
        """Test navigation menu generation."""
        static_generator.repository = mock_repository
        
        nav_menu = static_generator._generate_navigation_menu()
        
        assert 'subjects' in nav_menu
        assert 'physics' in nav_menu['subjects']
        assert 'mathematics' in nav_menu['subjects']
        assert nav_menu['subjects']['physics']['count'] == 1
        assert nav_menu['subjects']['mathematics']['count'] == 1
    
    def test_generate_search_index(self, static_generator, mock_repository):
        """Test search index generation."""
        static_generator.repository = mock_repository
        output_path = Path("/tmp/output")
        static_generator.set_output_path(output_path)
        
        with patch('builtins.open', mock_open()) as mock_file, \
             patch('json.dump') as mock_json:
            
            static_generator._generate_search_index()
            
            mock_file.assert_called_once()
            mock_json.assert_called_once()
            
            # Check search index structure
            call_args = mock_json.call_args[0][0]
            assert isinstance(call_args, list)
            assert len(call_args) == 2  # Two problems
            assert call_args[0]['id'] == 'phy_001'
            assert call_args[1]['id'] == 'math_001'
    
    def test_generate_sitemap(self, static_generator, mock_repository):
        """Test sitemap generation."""
        static_generator.repository = mock_repository
        output_path = Path("/tmp/output")
        static_generator.set_output_path(output_path)
        static_generator.base_url = "https://example.com"
        
        with patch('builtins.open', mock_open()) as mock_file:
            
            static_generator._generate_sitemap()
            
            mock_file.assert_called_once()
            
            # Check that sitemap content was written
            written_content = ''.join(call.args[0] for call in mock_file().write.call_args_list)
            assert 'https://example.com' in written_content
            assert 'phy_001.html' in written_content
            assert 'math_001.html' in written_content
    
    def test_optimize_images(self, static_generator, temp_dir):
        """Test image optimization."""
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        assets_dir = output_path / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        
        # Create a dummy image file
        dummy_image = assets_dir / "test.png"
        dummy_image.write_bytes(b"dummy image data")
        
        with patch('PIL.Image.open') as mock_image_open, \
             patch('PIL.Image.Image.save') as mock_save:
            
            mock_image = Mock()
            mock_image.size = (1000, 800)
            mock_image.resize.return_value = mock_image
            mock_image_open.return_value = mock_image
            
            static_generator._optimize_images()
            
            mock_image_open.assert_called()
            mock_image.resize.assert_called()
            mock_save.assert_called()
    
    def test_generate_rss_feed(self, static_generator, mock_repository):
        """Test RSS feed generation."""
        static_generator.repository = mock_repository
        output_path = Path("/tmp/output")
        static_generator.set_output_path(output_path)
        static_generator.base_url = "https://example.com"
        
        with patch('builtins.open', mock_open()) as mock_file:
            
            static_generator._generate_rss_feed()
            
            mock_file.assert_called_once()
            
            # Check that RSS content was written
            written_content = ''.join(call.args[0] for call in mock_file().write.call_args_list)
            assert '<?xml version="1.0"' in written_content
            assert '<rss version="2.0"' in written_content
            assert 'phy_001' in written_content
    
    def test_validate_generated_site(self, static_generator, temp_dir):
        """Test generated site validation."""
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        
        # Create required files
        output_path.mkdir(parents=True, exist_ok=True)
        (output_path / "index.html").write_text("<html>Index</html>")
        (output_path / "problems").mkdir(exist_ok=True)
        (output_path / "subjects").mkdir(exist_ok=True)
        
        validation_result = static_generator._validate_generated_site()
        
        assert validation_result['valid'] is True
        assert validation_result['errors'] == []
    
    def test_validate_generated_site_missing_files(self, static_generator, temp_dir):
        """Test site validation with missing files."""
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        
        validation_result = static_generator._validate_generated_site()
        
        assert validation_result['valid'] is False
        assert len(validation_result['errors']) > 0
        assert any('index.html' in error for error in validation_result['errors'])
    
    def test_get_site_statistics(self, static_generator, temp_dir, mock_repository):
        """Test site statistics generation."""
        static_generator.repository = mock_repository
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        
        # Create some files
        output_path.mkdir(parents=True, exist_ok=True)
        (output_path / "index.html").write_text("<html>Index</html>")
        (output_path / "problems").mkdir(exist_ok=True)
        (output_path / "problems" / "phy_001.html").write_text("<html>Problem</html>")
        
        stats = static_generator.get_site_statistics()
        
        assert 'total_problems' in stats
        assert 'total_subjects' in stats
        assert 'total_files' in stats
        assert 'total_size' in stats
        assert stats['total_problems'] == 2
        assert stats['total_subjects'] == 2
    
    def test_static_site_generator_error_inheritance(self):
        """Test StaticSiteGeneratorError inheritance."""
        error = StaticSiteGeneratorError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"
    
    def test_integration_full_site_generation(self, static_generator, temp_dir, mock_repository):
        """Test complete site generation workflow."""
        static_generator.repository = mock_repository
        output_path = temp_dir / "output"
        static_generator.set_output_path(output_path)
        static_generator.base_url = "https://example.com"
        
        with patch.object(static_generator.template_engine, 'render_template', return_value="<html>Test</html>"), \
             patch('maya.core.web.static_generator.latex_to_html', return_value="<math>Test</math>"), \
             patch('shutil.copy2'):
            
            result = static_generator.generate_site()
            
            assert result is True
            
            # Check that all required directories exist
            assert (output_path / "problems").exists()
            assert (output_path / "subjects").exists()
            assert (output_path / "assets").exists()
            
            # Check that main files exist
            assert (output_path / "index.html").exists()
            
            # Validate the generated site
            validation = static_generator._validate_generated_site()
            assert validation['valid'] is True
            
            # Get statistics
            stats = static_generator.get_site_statistics()
            assert stats['total_problems'] == 2
            assert stats['total_subjects'] == 2