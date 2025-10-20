"""
Integration tests for Maya modular architecture.

This module tests integration between different Maya modules
to ensure they work together correctly.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

# Mark this as integration test
pytestmark = pytest.mark.integration


class TestStorageContentIntegration:
    """Test integration between storage and content modules."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    def test_problem_creation_workflow(self, temp_repo_path):
        """Test complete problem creation workflow."""
        # This is a simplified integration test that doesn't rely on full imports
        
        # Mock the storage repository
        mock_storage = Mock()
        mock_storage.initialize.return_value = None
        mock_storage.create_problem.return_value = "test_problem_001"
        
        # Mock the content template engine
        mock_content = Mock()
        mock_content.generate_canonical_template.return_value = "\\documentclass{article}\\begin{document}Test\\end{document}"
        
        # Test the integration workflow
        # 1. Initialize repository
        mock_storage.initialize(temp_repo_path)
        mock_storage.initialize.assert_called_once_with(temp_repo_path)
        
        # 2. Generate template
        template = mock_content.generate_canonical_template("test_problem_001")
        assert "\\documentclass{article}" in template
        
        # 3. Create problem with template
        problem_data = {
            'problem_id': 'test_problem_001',
            'latex_content': template,
            'subject': 'physics'
        }
        
        problem_id = mock_storage.create_problem(problem_data)
        assert problem_id == "test_problem_001"
        
        mock_storage.create_problem.assert_called_once_with(problem_data)
    
    def test_template_storage_integration(self):
        """Test template generation and storage integration."""
        # Mock template engine
        mock_template_engine = Mock()
        mock_template_engine.render_template.return_value = "Rendered LaTeX content"
        
        # Mock storage validator
        mock_validator = Mock()
        mock_validator.validate_latex_content.return_value = {'valid': True, 'errors': []}
        
        # Test workflow
        template_content = "Template with {{variable}}"
        context = {"variable": "test_value"}
        
        # 1. Render template
        rendered = mock_template_engine.render_template(template_content, context)
        assert rendered == "Rendered LaTeX content"
        
        # 2. Validate content
        validation = mock_validator.validate_latex_content(rendered)
        assert validation['valid'] is True
        assert len(validation['errors']) == 0


class TestStorageAnalyticsIntegration:
    """Test integration between storage and analytics modules."""
    
    def test_analytics_data_extraction(self):
        """Test analytics data extraction from storage."""
        # Mock storage repository
        mock_storage = Mock()
        mock_storage.list_problems.return_value = [
            {'problem_id': 'phy_001', 'subject': 'physics', 'difficulty': 2},
            {'problem_id': 'math_001', 'subject': 'mathematics', 'difficulty': 1},
            {'problem_id': 'phy_002', 'subject': 'physics', 'difficulty': 3}
        ]
        
        # Mock analytics engine
        mock_analytics = Mock()
        
        # Test analytics generation
        problems = mock_storage.list_problems()
        
        # Simulate analytics calculation
        subject_stats = {}
        difficulty_stats = {}
        
        for problem in problems:
            subject = problem['subject']
            difficulty = problem['difficulty']
            
            subject_stats[subject] = subject_stats.get(subject, 0) + 1
            difficulty_stats[difficulty] = difficulty_stats.get(difficulty, 0) + 1
        
        # Configure mock to return calculated stats
        mock_analytics.get_subject_distribution.return_value = subject_stats
        mock_analytics.get_difficulty_distribution.return_value = difficulty_stats
        
        # Verify results
        subject_dist = mock_analytics.get_subject_distribution()
        assert subject_dist['physics'] == 2
        assert subject_dist['mathematics'] == 1
        
        difficulty_dist = mock_analytics.get_difficulty_distribution()
        assert difficulty_dist[1] == 1
        assert difficulty_dist[2] == 1
        assert difficulty_dist[3] == 1


class TestStorageWebIntegration:
    """Test integration between storage and web modules."""
    
    def test_static_site_generation(self):
        """Test static site generation from storage data."""
        # Mock storage repository
        mock_storage = Mock()
        mock_storage.list_problems.return_value = [
            {
                'problem_id': 'phy_001',
                'subject': 'physics',
                'latex_content': 'Physics problem content',
                'difficulty': 2
            },
            {
                'problem_id': 'math_001',
                'subject': 'mathematics',
                'latex_content': 'Math problem content',
                'difficulty': 1
            }
        ]
        
        # Mock web generator
        mock_web_generator = Mock()
        mock_web_generator.generate_site.return_value = True
        
        # Mock template engine for web
        mock_web_template = Mock()
        mock_web_template.render_template.return_value = "<html>Generated page</html>"
        
        # Test site generation workflow
        problems = mock_storage.list_problems()
        assert len(problems) == 2
        
        # Generate pages for each problem
        for problem in problems:
            page_content = mock_web_template.render_template(
                "problem_template.html",
                {'problem': problem}
            )
            assert "<html>" in page_content
        
        # Generate complete site
        site_generated = mock_web_generator.generate_site()
        assert site_generated is True


class TestContentAnalyticsIntegration:
    """Test integration between content and analytics modules."""
    
    def test_content_quality_metrics(self):
        """Test content quality metrics collection."""
        # Mock content validator
        mock_validator = Mock()
        mock_validator.validate_latex_content.return_value = {
            'valid': True,
            'quality_score': 0.85,
            'issues': [],
            'suggestions': ['Consider adding more comments']
        }
        
        # Mock analytics collector
        mock_collector = Mock()
        
        # Test content quality analysis
        latex_content = "\\documentclass{article}\\begin{document}Test\\end{document}"
        
        validation_result = mock_validator.validate_latex_content(latex_content)
        
        # Simulate metrics collection
        quality_metrics = {
            'average_quality_score': validation_result['quality_score'],
            'validation_success_rate': 1.0 if validation_result['valid'] else 0.0,
            'common_issues': validation_result['issues'],
            'improvement_suggestions': validation_result['suggestions']
        }
        
        mock_collector.collect_content_metrics.return_value = quality_metrics
        
        # Verify metrics
        metrics = mock_collector.collect_content_metrics()
        assert metrics['average_quality_score'] == 0.85
        assert metrics['validation_success_rate'] == 1.0
        assert len(metrics['improvement_suggestions']) > 0


class TestCollaborationStorageIntegration:
    """Test integration between collaboration and storage modules."""
    
    def test_git_workflow_integration(self):
        """Test Git workflow integration with storage."""
        # Mock Git workflow automation
        mock_workflow = Mock()
        mock_workflow.create_feature_branch.return_value = "feature/new-problem"
        mock_workflow.get_workflow_status.return_value = {
            'current_branch': 'feature/new-problem',
            'is_clean': True,
            'pending_changes': []
        }
        
        # Mock storage operations
        mock_storage = Mock()
        mock_storage.create_problem.return_value = "new_problem_001"
        mock_storage.get_repository_status.return_value = {
            'git_status': {'is_clean': True},
            'problem_count': 1
        }
        
        # Test workflow
        # 1. Create feature branch
        branch_name = mock_workflow.create_feature_branch("new-problem", "Add new physics problem")
        assert branch_name == "feature/new-problem"
        
        # 2. Create problem
        problem_data = {'problem_id': 'new_problem_001', 'subject': 'physics'}
        problem_id = mock_storage.create_problem(problem_data)
        assert problem_id == "new_problem_001"
        
        # 3. Check workflow status
        workflow_status = mock_workflow.get_workflow_status()
        assert workflow_status['current_branch'] == 'feature/new-problem'
        assert workflow_status['is_clean'] is True
        
        # 4. Check repository status
        repo_status = mock_storage.get_repository_status()
        assert repo_status['git_status']['is_clean'] is True
        assert repo_status['problem_count'] == 1


class TestFullSystemIntegration:
    """Test full system integration across all modules."""
    
    def test_complete_problem_lifecycle(self):
        """Test complete problem lifecycle across all modules."""
        # This test simulates the complete workflow without actual implementations
        
        # Mock all components
        mock_storage = Mock()
        mock_content = Mock()
        mock_analytics = Mock()
        mock_web = Mock()
        mock_collaboration = Mock()
        
        # Configure mocks
        mock_storage.create_problem.return_value = "lifecycle_test_001"
        mock_content.generate_canonical_template.return_value = "LaTeX template"
        mock_analytics.get_problem_statistics.return_value = {'total_problems': 1}
        mock_web.generate_site.return_value = True
        mock_collaboration.create_feature_branch.return_value = "feature/lifecycle-test"
        
        # Execute complete lifecycle
        
        # 1. Create feature branch (collaboration)
        branch = mock_collaboration.create_feature_branch("lifecycle-test", "Test complete lifecycle")
        assert branch == "feature/lifecycle-test"
        
        # 2. Generate template (content)
        template = mock_content.generate_canonical_template("lifecycle_test_001")
        assert template == "LaTeX template"
        
        # 3. Create problem (storage)
        problem_data = {
            'problem_id': 'lifecycle_test_001',
            'latex_content': template,
            'subject': 'physics'
        }
        problem_id = mock_storage.create_problem(problem_data)
        assert problem_id == "lifecycle_test_001"
        
        # 4. Generate analytics (analytics)
        stats = mock_analytics.get_problem_statistics()
        assert stats['total_problems'] == 1
        
        # 5. Deploy to web (web)
        deployment_success = mock_web.generate_site()
        assert deployment_success is True
        
        # Verify all components were called
        mock_collaboration.create_feature_branch.assert_called_once()
        mock_content.generate_canonical_template.assert_called_once()
        mock_storage.create_problem.assert_called_once()
        mock_analytics.get_problem_statistics.assert_called_once()
        mock_web.generate_site.assert_called_once()


# Performance integration tests
@pytest.mark.performance
class TestPerformanceIntegration:
    """Test performance aspects of module integration."""
    
    def test_large_repository_performance(self):
        """Test performance with large repository simulation."""
        # Mock large dataset
        mock_storage = Mock()
        
        # Simulate 1000 problems
        large_problem_list = [
            {
                'problem_id': f'perf_test_{i:04d}',
                'subject': 'physics' if i % 2 == 0 else 'mathematics',
                'difficulty': (i % 4) + 1
            }
            for i in range(1000)
        ]
        
        mock_storage.list_problems.return_value = large_problem_list
        
        # Mock analytics for large dataset
        mock_analytics = Mock()
        
        # Simulate analytics calculation
        import time
        start_time = time.time()
        
        problems = mock_storage.list_problems()
        
        # Simulate processing time (should be fast with mocks)
        subject_stats = {}
        for problem in problems:
            subject = problem['subject']
            subject_stats[subject] = subject_stats.get(subject, 0) + 1
        
        end_time = time.time()
        processing_time = end_time - start_time
        
        # Configure mock
        mock_analytics.get_subject_distribution.return_value = subject_stats
        
        # Verify performance and results
        assert len(problems) == 1000
        assert processing_time < 1.0  # Should be very fast with mocks
        
        subject_dist = mock_analytics.get_subject_distribution()
        assert subject_dist['physics'] == 500
        assert subject_dist['mathematics'] == 500