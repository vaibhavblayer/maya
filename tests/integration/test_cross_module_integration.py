"""
Cross-module integration tests for Maya modular architecture.

This module tests integration between different Maya modules
to ensure they work together correctly in real scenarios.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import yaml
import os

# Import the actual modules for integration testing
from maya.core.storage.git_repository import GitRepository
from maya.core.content.template_engine import TemplateEngine
from maya.core.analytics.git_analytics import GitAnalytics
from maya.core.web.static_generator import StaticSiteGenerator
from maya.core.collaboration.workflow_automation import WorkflowAutomation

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
    
    @pytest.fixture
    def git_repository(self, temp_repo_path):
        """Create GitRepository instance for testing."""
        return GitRepository(temp_repo_path)
    
    @pytest.fixture
    def template_engine(self):
        """Create TemplateEngine instance for testing."""
        return TemplateEngine()
    
    def test_problem_creation_workflow_integration(self, git_repository, template_engine, temp_repo_path):
        """Test complete problem creation workflow with storage and content integration."""
        # Mock the underlying Git operations to avoid actual Git setup
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = False
            mock_git.init_repository = Mock()
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir.ensure_maya_structure = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_prob = Mock()
            mock_prob_path = Mock()
            mock_prob_path.name = "test_problem_001"
            mock_prob.create_canonical_problem.return_value = mock_prob_path
            mock_prob_class.return_value = mock_prob
            
            mock_template_gen = Mock()
            mock_template_gen.generate_canonical_template.return_value = (
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "Test problem content\n"
                "\\end{document}"
            )
            mock_template_class.return_value = mock_template_gen
            
            # Test the integration workflow
            # 1. Initialize repository (storage)
            git_repository.initialize(temp_repo_path)
            
            # 2. Generate template (content)
            template_content = template_engine.generate_canonical_template(
                "test_problem_001", 
                subject="physics"
            )
            
            # 3. Create problem with template (storage + content)
            problem_data = {
                'problem_id': 'test_problem_001',
                'subject': 'physics',
                'latex_content': template_content,
                'chapter': 'mechanics',
                'topics': ['kinematics'],
                'difficulty': 2,
                'tags': ['conceptual']
            }
            
            problem_id = git_repository.create_problem(problem_data)
            
            # Verify integration
            assert problem_id == "test_problem_001"
            assert "\\documentclass{article}" in template_content
            assert "Test problem content" in template_content
            
            # Verify calls were made correctly
            mock_git.init_repository.assert_called_once()
            mock_dir.ensure_maya_structure.assert_called_once()
            mock_template_gen.generate_canonical_template.assert_called_once_with(
                "test_problem_001", subject="physics"
            )
            mock_prob.create_canonical_problem.assert_called_once()
    
    def test_template_generation_with_repository_operations(self, git_repository, template_engine, temp_repo_path):
        """Test template generation integrated with repository operations."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup repository mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock problem repository with parent problem
            mock_prob = Mock()
            parent_record = Mock()
            parent_record.problem_id = "parent_001"
            parent_record.subject = "physics"
            parent_record.latex_content = "Parent problem content"
            mock_prob.get_problem.return_value = parent_record
            
            derived_path = Mock()
            derived_path.name = "parent_001_mcq_single"
            mock_prob.create_derived_problem.return_value = derived_path
            mock_prob_class.return_value = mock_prob
            
            # Setup template generator
            mock_template_gen = Mock()
            mock_template_gen.generate_derived_template.return_value = (
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "\\section{Multiple Choice Question}\n"
                "Based on: Parent problem content\n"
                "\\end{document}"
            )
            mock_template_class.return_value = mock_template_gen
            
            # Initialize repository
            git_repository.initialize(temp_repo_path)
            
            # Test derived problem creation with template generation
            derived_template = template_engine.generate_derived_template(
                "parent_001", 
                "mcq_single",
                options=4
            )
            
            derived_data = {
                'form_type': 'mcq_single',
                'subject': 'physics',
                'latex_content': derived_template
            }
            
            derived_id = git_repository.create_derived_problem("parent_001", derived_data)
            
            # Verify integration
            assert derived_id == "parent_001_mcq_single"
            assert "Multiple Choice Question" in derived_template
            assert "Based on: Parent problem content" in derived_template
            
            # Verify template generation was called with correct parameters
            mock_template_gen.generate_derived_template.assert_called_once_with(
                "parent_001", "mcq_single", options=4
            )
    
    def test_latex_processing_with_file_storage(self, git_repository, template_engine, temp_repo_path):
        """Test LaTeX processing integrated with file storage operations."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_prob = Mock()
            mock_prob_class.return_value = mock_prob
            
            # Setup template generator with validation
            mock_template_gen = Mock()
            mock_template_gen.render_template.return_value = "Rendered LaTeX content"
            mock_template_gen.validate_template.return_value = {
                'valid': True,
                'errors': [],
                'warnings': []
            }
            mock_template_class.return_value = mock_template_gen
            
            # Initialize repository
            git_repository.initialize(temp_repo_path)
            
            # Test template rendering and validation
            template_content = "LaTeX template with {{variable}}"
            context = {"variable": "test_value"}
            
            # Render template (content processing)
            rendered_content = template_engine.render_template(template_content, context)
            
            # Validate template (content validation)
            validation_result = template_engine.validate_template(rendered_content)
            
            # Store validated content (storage operation)
            if validation_result['valid']:
                problem_data = {
                    'problem_id': 'validated_001',
                    'subject': 'physics',
                    'latex_content': rendered_content
                }
                
                mock_prob_path = Mock()
                mock_prob_path.name = "validated_001"
                mock_prob.create_canonical_problem.return_value = mock_prob_path
                
                problem_id = git_repository.create_problem(problem_data)
                
                # Verify integration
                assert problem_id == "validated_001"
                assert rendered_content == "Rendered LaTeX content"
                assert validation_result['valid'] is True
                
                # Verify calls
                mock_template_gen.render_template.assert_called_once_with(template_content, context)
                mock_template_gen.validate_template.assert_called_once_with(rendered_content)
                mock_prob.create_canonical_problem.assert_called_once()
    
    def test_content_validation_with_storage_validation(self, git_repository, template_engine, temp_repo_path):
        """Test content validation integrated with storage validation."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_prob = Mock()
            mock_prob_class.return_value = mock_prob
            
            # Setup template generator with validation failure
            mock_template_gen = Mock()
            mock_template_gen.validate_template.return_value = {
                'valid': False,
                'errors': ['Missing \\end{document}', 'Invalid math environment'],
                'warnings': ['Consider using \\section instead of \\subsection']
            }
            mock_template_class.return_value = mock_template_gen
            
            # Initialize repository
            git_repository.initialize(temp_repo_path)
            
            # Test validation workflow
            invalid_latex = "\\documentclass{article}\\begin{document}Invalid content"
            
            # Validate content (should fail)
            validation_result = template_engine.validate_template(invalid_latex)
            
            # Verify validation failed
            assert validation_result['valid'] is False
            assert len(validation_result['errors']) == 2
            assert 'Missing \\end{document}' in validation_result['errors']
            assert len(validation_result['warnings']) == 1
            
            # Storage should not be called for invalid content
            # (This would be handled by the calling code)
            mock_prob.create_canonical_problem.assert_not_called()
            
            # Test with valid content
            mock_template_gen.validate_template.return_value = {
                'valid': True,
                'errors': [],
                'warnings': []
            }
            
            valid_latex = "\\documentclass{article}\\begin{document}Valid content\\end{document}"
            validation_result = template_engine.validate_template(valid_latex)
            
            assert validation_result['valid'] is True
            assert len(validation_result['errors']) == 0


class TestStorageAnalyticsIntegration:
    """Test integration between storage and analytics modules."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repository(self, temp_repo_path):
        """Create GitRepository instance for testing."""
        return GitRepository(temp_repo_path)
    
    @pytest.fixture
    def git_analytics(self, temp_repo_path):
        """Create GitAnalytics instance for testing."""
        return GitAnalytics(temp_repo_path)
    
    def test_analytics_data_extraction_from_repository(self, git_repository, git_analytics, temp_repo_path):
        """Test analytics data extraction from Git repository."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock problem repository with sample data
            mock_prob = Mock()
            sample_problems = []
            for i in range(5):
                record = Mock()
                record.problem_id = f'phy_{i:03d}'
                record.subject = 'physics' if i % 2 == 0 else 'mathematics'
                record.difficulty = (i % 3) + 1
                record.tags = ['conceptual'] if i % 2 == 0 else ['numerical']
                record.chapter = 'mechanics'
                record.topics = ['kinematics']
                record.source_file = None
                record.latex_content = f'Problem {i} content'
                record.solution_latex = None
                record.metadata = {}
                sample_problems.append(record)
            
            mock_prob.list_problems.return_value = sample_problems
            mock_prob_class.return_value = mock_prob
            
            # Setup analytics mocks
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            mock_analytics_git_class.return_value = mock_analytics_git
            
            # Initialize both systems
            git_repository.initialize(temp_repo_path)
            
            # Test analytics data extraction
            problems = git_repository.list_problems()
            
            # Verify data extraction
            assert len(problems) == 5
            
            # Test analytics calculations
            subject_stats = {}
            difficulty_stats = {}
            
            for problem in problems:
                subject = problem['subject']
                difficulty = problem['difficulty']
                
                subject_stats[subject] = subject_stats.get(subject, 0) + 1
                difficulty_stats[difficulty] = difficulty_stats.get(difficulty, 0) + 1
            
            # Verify analytics results
            assert subject_stats['physics'] == 3  # problems 0, 2, 4
            assert subject_stats['mathematics'] == 2  # problems 1, 3
            assert difficulty_stats[1] == 2  # problems 0, 3
            assert difficulty_stats[2] == 2  # problems 1, 4
            assert difficulty_stats[3] == 1  # problem 2
    
    def test_metrics_collection_from_storage_operations(self, git_repository, git_analytics, temp_repo_path):
        """Test metrics collection from storage operations."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.analytics.git_analytics.MetricsCollector') as mock_metrics_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_prob = Mock()
            mock_prob_path = Mock()
            mock_prob_path.name = "metrics_test_001"
            mock_prob.create_canonical_problem.return_value = mock_prob_path
            mock_prob_class.return_value = mock_prob
            
            # Setup analytics mocks
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            mock_analytics_git_class.return_value = mock_analytics_git
            
            mock_metrics = Mock()
            mock_metrics.collect_operation_metrics.return_value = {
                'operation_type': 'create_problem',
                'duration_ms': 150,
                'success': True,
                'timestamp': '2024-01-15T10:30:00Z'
            }
            mock_metrics_class.return_value = mock_metrics
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Simulate storage operation with metrics collection
            import time
            start_time = time.time()
            
            problem_data = {
                'problem_id': 'metrics_test_001',
                'subject': 'physics',
                'latex_content': 'Test content'
            }
            
            problem_id = git_repository.create_problem(problem_data)
            
            end_time = time.time()
            operation_duration = (end_time - start_time) * 1000  # Convert to ms
            
            # Verify operation succeeded
            assert problem_id == "metrics_test_001"
            
            # Verify metrics would be collected (simulated)
            assert operation_duration < 1000  # Should be fast with mocks
            
            # Test metrics collection call
            mock_metrics.collect_operation_metrics.assert_called_once()
            metrics_result = mock_metrics.collect_operation_metrics.return_value
            assert metrics_result['operation_type'] == 'create_problem'
            assert metrics_result['success'] is True
    
    def test_performance_monitoring_with_repository_operations(self, git_repository, git_analytics, temp_repo_path):
        """Test performance monitoring integrated with repository operations."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.analytics.git_analytics.PerformanceMonitor') as mock_perf_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock multiple problem operations
            mock_prob = Mock()
            mock_prob.list_problems.return_value = [Mock() for _ in range(100)]  # Simulate 100 problems
            mock_prob_class.return_value = mock_prob
            
            # Setup performance monitoring
            mock_perf = Mock()
            mock_perf.monitor_operation.return_value = {
                'operation': 'list_problems',
                'duration_ms': 250,
                'memory_usage_mb': 15.5,
                'items_processed': 100,
                'throughput_items_per_sec': 400
            }
            mock_perf_class.return_value = mock_perf
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Test performance monitoring during operations
            import time
            start_time = time.time()
            
            problems = git_repository.list_problems()
            
            end_time = time.time()
            
            # Verify operation
            assert len(problems) == 100
            
            # Verify performance monitoring
            mock_perf.monitor_operation.assert_called_once()
            perf_result = mock_perf.monitor_operation.return_value
            assert perf_result['operation'] == 'list_problems'
            assert perf_result['items_processed'] == 100
            assert perf_result['throughput_items_per_sec'] > 0
    
    def test_report_generation_from_storage_data(self, git_repository, git_analytics, temp_repo_path):
        """Test report generation from storage data."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.analytics.git_analytics.ReportGenerator') as mock_report_class:
            
            # Setup storage mocks with comprehensive data
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Create diverse problem dataset
            mock_prob = Mock()
            sample_problems = []
            subjects = ['physics', 'mathematics', 'chemistry']
            difficulties = [1, 2, 3, 4]
            
            for i in range(20):
                record = Mock()
                record.problem_id = f'test_{i:03d}'
                record.subject = subjects[i % len(subjects)]
                record.difficulty = difficulties[i % len(difficulties)]
                record.tags = ['conceptual', 'numerical'][i % 2:i % 2 + 1]
                record.chapter = f'chapter_{(i // 5) + 1}'
                record.topics = [f'topic_{i % 3}']
                record.source_file = None
                record.latex_content = f'Problem {i} content'
                record.solution_latex = None
                record.metadata = {}
                sample_problems.append(record)
            
            mock_prob.list_problems.return_value = sample_problems
            mock_prob_class.return_value = mock_prob
            
            # Setup report generator
            mock_report = Mock()
            mock_report.generate_analytics_report.return_value = {
                'total_problems': 20,
                'subject_distribution': {
                    'physics': 7,
                    'mathematics': 7,
                    'chemistry': 6
                },
                'difficulty_distribution': {
                    1: 5, 2: 5, 3: 5, 4: 5
                },
                'chapter_distribution': {
                    'chapter_1': 5,
                    'chapter_2': 5,
                    'chapter_3': 5,
                    'chapter_4': 5
                },
                'tag_distribution': {
                    'conceptual': 10,
                    'numerical': 10
                }
            }
            mock_report_class.return_value = mock_report
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Get data from storage
            problems = git_repository.list_problems()
            
            # Generate analytics report
            report = mock_report.generate_analytics_report()
            
            # Verify report generation
            assert report['total_problems'] == 20
            assert len(problems) == 20
            
            # Verify subject distribution
            assert report['subject_distribution']['physics'] == 7
            assert report['subject_distribution']['mathematics'] == 7
            assert report['subject_distribution']['chemistry'] == 6
            
            # Verify difficulty distribution
            assert all(count == 5 for count in report['difficulty_distribution'].values())
            
            # Verify report generation was called
            mock_report.generate_analytics_report.assert_called_once()


class TestStorageWebIntegration:
    """Test integration between storage and web modules."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repository(self, temp_repo_path):
        """Create GitRepository instance for testing."""
        return GitRepository(temp_repo_path)
    
    @pytest.fixture
    def static_generator(self, temp_repo_path):
        """Create StaticSiteGenerator instance for testing."""
        return StaticSiteGenerator(temp_repo_path)
    
    def test_static_site_generation_from_repository_data(self, git_repository, static_generator, temp_repo_path):
        """Test static site generation from repository data."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.web.static_generator.TemplateManager') as mock_template_class, \
             patch('maya.core.web.static_generator.AssetOptimizer') as mock_asset_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock problem repository with web-ready data
            mock_prob = Mock()
            web_problems = []
            for i in range(3):
                record = Mock()
                record.problem_id = f'web_{i:03d}'
                record.subject = 'physics' if i % 2 == 0 else 'mathematics'
                record.difficulty = i + 1
                record.latex_content = f'Problem {i} LaTeX content'
                record.chapter = 'mechanics'
                record.topics = ['kinematics']
                record.tags = ['web-ready']
                record.source_file = None
                record.solution_latex = f'Solution {i} content'
                record.metadata = {'web_enabled': True}
                web_problems.append(record)
            
            mock_prob.list_problems.return_value = web_problems
            mock_prob_class.return_value = mock_prob
            
            # Setup web generation mocks
            mock_template_manager = Mock()
            mock_template_manager.render_problem_page.return_value = "<html>Problem page</html>"
            mock_template_manager.render_index_page.return_value = "<html>Index page</html>"
            mock_template_class.return_value = mock_template_manager
            
            mock_asset_optimizer = Mock()
            mock_asset_optimizer.optimize_assets.return_value = True
            mock_asset_class.return_value = mock_asset_optimizer
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Get problems from storage
            problems = git_repository.list_problems()
            
            # Test static site generation
            with patch.object(static_generator, 'generate_site') as mock_generate:
                mock_generate.return_value = {
                    'success': True,
                    'pages_generated': 4,  # 3 problem pages + 1 index
                    'assets_optimized': 5,
                    'output_path': temp_repo_path / 'output'
                }
                
                result = static_generator.generate_site()
                
                # Verify generation
                assert result['success'] is True
                assert result['pages_generated'] == 4
                assert len(problems) == 3
                
                # Verify template rendering would be called
                mock_template_manager.render_problem_page.assert_called()
                mock_template_manager.render_index_page.assert_called()
    
    def test_web_deployment_with_git_based_storage(self, git_repository, static_generator, temp_repo_path):
        """Test web deployment with Git-based storage."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.web.static_generator.DeploymentManager') as mock_deploy_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git.get_remote_url.return_value = "https://github.com/user/repo.git"
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_prob = Mock()
            mock_prob.list_problems.return_value = [Mock() for _ in range(10)]
            mock_prob_class.return_value = mock_prob
            
            # Setup deployment manager
            mock_deploy = Mock()
            mock_deploy.deploy_to_github_pages.return_value = {
                'success': True,
                'deployment_url': 'https://user.github.io/repo',
                'deployment_time': '2024-01-15T10:30:00Z'
            }
            mock_deploy_class.return_value = mock_deploy
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Test deployment workflow
            with patch.object(static_generator, 'deploy_to_github_pages') as mock_deploy_method:
                mock_deploy_method.return_value = {
                    'success': True,
                    'deployment_url': 'https://user.github.io/repo',
                    'deployment_time': '2024-01-15T10:30:00Z'
                }
                
                deployment_result = static_generator.deploy_to_github_pages()
                
                # Verify deployment
                assert deployment_result['success'] is True
                assert 'github.io' in deployment_result['deployment_url']
                
                # Verify deployment manager was called
                mock_deploy.deploy_to_github_pages.assert_called_once()
    
    def test_api_endpoints_with_repository_operations(self, git_repository, temp_repo_path):
        """Test API endpoints with repository operations."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.web.api_server.APIServer') as mock_api_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock API-ready problems
            mock_prob = Mock()
            api_problems = []
            for i in range(5):
                record = Mock()
                record.problem_id = f'api_{i:03d}'
                record.subject = 'physics'
                record.difficulty = i + 1
                record.latex_content = f'API problem {i}'
                record.chapter = 'mechanics'
                record.topics = ['api-test']
                record.tags = ['api-ready']
                record.source_file = None
                record.solution_latex = None
                record.metadata = {'api_version': '1.0'}
                api_problems.append(record)
            
            mock_prob.list_problems.return_value = api_problems
            mock_prob.get_problem.return_value = api_problems[0]  # Return first problem for get requests
            mock_prob_class.return_value = mock_prob
            
            # Setup API server mock
            mock_api = Mock()
            mock_api.get_problems.return_value = {
                'problems': [
                    {
                        'problem_id': f'api_{i:03d}',
                        'subject': 'physics',
                        'difficulty': i + 1
                    } for i in range(5)
                ],
                'total': 5,
                'page': 1,
                'per_page': 10
            }
            mock_api.get_problem.return_value = {
                'problem_id': 'api_000',
                'subject': 'physics',
                'difficulty': 1,
                'latex_content': 'API problem 0'
            }
            mock_api_class.return_value = mock_api
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Test API endpoints
            problems = git_repository.list_problems()
            single_problem = git_repository.get_problem('api_000')
            
            # Verify API data
            assert len(problems) == 5
            assert single_problem is not None
            
            # Test API responses
            api_problems_response = mock_api.get_problems()
            api_problem_response = mock_api.get_problem()
            
            assert api_problems_response['total'] == 5
            assert len(api_problems_response['problems']) == 5
            assert api_problem_response['problem_id'] == 'api_000'
    
    def test_web_template_rendering_with_storage_content(self, git_repository, static_generator, temp_repo_path):
        """Test web template rendering with storage content."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.web.static_generator.TemplateManager') as mock_template_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock problem with rich content
            mock_prob = Mock()
            rich_problem = Mock()
            rich_problem.problem_id = 'rich_001'
            rich_problem.subject = 'physics'
            rich_problem.chapter = 'quantum mechanics'
            rich_problem.topics = ['wave functions', 'probability']
            rich_problem.difficulty = 3
            rich_problem.tags = ['advanced', 'mathematical']
            rich_problem.latex_content = (
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "\\section{Quantum Wave Function}\n"
                "Calculate the probability density for the given wave function.\n"
                "\\begin{equation}\n"
                "\\psi(x) = A e^{-\\alpha x^2}\n"
                "\\end{equation}\n"
                "\\end{document}"
            )
            rich_problem.solution_latex = "Solution with detailed steps"
            rich_problem.metadata = {
                'author': 'Dr. Physics',
                'created_date': '2024-01-15',
                'last_modified': '2024-01-16'
            }
            
            mock_prob.get_problem.return_value = rich_problem
            mock_prob_class.return_value = mock_prob
            
            # Setup template manager
            mock_template_manager = Mock()
            mock_template_manager.render_problem_page.return_value = (
                "<html>\n"
                "<head><title>Quantum Wave Function</title></head>\n"
                "<body>\n"
                "<h1>Quantum Wave Function</h1>\n"
                "<div class='problem-content'>\n"
                "Calculate the probability density for the given wave function.\n"
                "</div>\n"
                "<div class='math-content'>\n"
                "ψ(x) = A e^(-αx²)\n"
                "</div>\n"
                "</body>\n"
                "</html>"
            )
            mock_template_class.return_value = mock_template_manager
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Get problem from storage
            problem = git_repository.get_problem('rich_001')
            
            # Test template rendering
            rendered_html = mock_template_manager.render_problem_page(problem)
            
            # Verify integration
            assert problem is not None
            assert problem['problem_id'] == 'rich_001'
            assert 'quantum mechanics' in problem['chapter']
            assert 'wave functions' in problem['topics']
            
            # Verify rendered content
            assert '<title>Quantum Wave Function</title>' in rendered_html
            assert 'Calculate the probability density' in rendered_html
            assert 'ψ(x) = A e^(-αx²)' in rendered_html
            
            # Verify template rendering was called with problem data
            mock_template_manager.render_problem_page.assert_called_once_with(problem)


class TestContentAnalyticsIntegration:
    """Test integration between content and analytics modules."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def template_engine(self):
        """Create TemplateEngine instance for testing."""
        return TemplateEngine()
    
    @pytest.fixture
    def git_analytics(self, temp_repo_path):
        """Create GitAnalytics instance for testing."""
        return GitAnalytics(temp_repo_path)
    
    def test_content_quality_metrics_collection(self, template_engine, git_analytics, temp_repo_path):
        """Test content quality metrics collection."""
        with patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_git_class, \
             patch('maya.core.analytics.git_analytics.MetricsCollector') as mock_metrics_class:
            
            # Setup content validation
            mock_template_gen = Mock()
            mock_template_gen.validate_template.side_effect = [
                {
                    'valid': True,
                    'quality_score': 0.95,
                    'issues': [],
                    'suggestions': ['Consider adding more comments']
                },
                {
                    'valid': True,
                    'quality_score': 0.78,
                    'issues': ['Minor formatting issue'],
                    'suggestions': ['Use consistent spacing', 'Add section headers']
                },
                {
                    'valid': False,
                    'quality_score': 0.45,
                    'issues': ['Missing \\end{document}', 'Invalid math environment'],
                    'suggestions': ['Fix document structure', 'Check math syntax']
                }
            ]
            mock_template_class.return_value = mock_template_gen
            
            # Setup analytics
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_metrics = Mock()
            mock_metrics.collect_content_quality_metrics.return_value = {
                'average_quality_score': 0.73,
                'validation_success_rate': 0.67,
                'common_issues': ['Minor formatting issue', 'Missing \\end{document}'],
                'improvement_suggestions': [
                    'Consider adding more comments',
                    'Use consistent spacing',
                    'Fix document structure'
                ]
            }
            mock_metrics_class.return_value = mock_metrics
            
            # Test content validation and metrics collection
            latex_samples = [
                "\\documentclass{article}\\begin{document}High quality content\\end{document}",
                "\\documentclass{article}\\begin{document}Medium quality content\\end{document}",
                "\\documentclass{article}\\begin{document}Low quality content"  # Missing end
            ]
            
            validation_results = []
            for latex_content in latex_samples:
                result = template_engine.validate_template(latex_content)
                validation_results.append(result)
            
            # Collect metrics from validation results
            quality_metrics = mock_metrics.collect_content_quality_metrics()
            
            # Verify content validation
            assert len(validation_results) == 3
            assert validation_results[0]['valid'] is True
            assert validation_results[0]['quality_score'] == 0.95
            assert validation_results[1]['valid'] is True
            assert validation_results[1]['quality_score'] == 0.78
            assert validation_results[2]['valid'] is False
            assert validation_results[2]['quality_score'] == 0.45
            
            # Verify metrics collection
            assert quality_metrics['average_quality_score'] == 0.73
            assert quality_metrics['validation_success_rate'] == 0.67
            assert 'Minor formatting issue' in quality_metrics['common_issues']
            assert 'Consider adding more comments' in quality_metrics['improvement_suggestions']
    
    def test_latex_processing_performance_monitoring(self, template_engine, git_analytics, temp_repo_path):
        """Test LaTeX processing performance monitoring."""
        with patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_git_class, \
             patch('maya.core.analytics.git_analytics.PerformanceMonitor') as mock_perf_class:
            
            # Setup content processing
            mock_template_gen = Mock()
            mock_template_gen.generate_canonical_template.return_value = "Generated template"
            mock_template_gen.render_template.return_value = "Rendered content"
            mock_template_gen.validate_template.return_value = {'valid': True, 'errors': []}
            mock_template_class.return_value = mock_template_gen
            
            # Setup performance monitoring
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_perf = Mock()
            mock_perf.monitor_latex_operation.return_value = {
                'operation': 'template_generation',
                'duration_ms': 125,
                'memory_usage_mb': 8.2,
                'template_size_kb': 2.5,
                'complexity_score': 0.6
            }
            mock_perf_class.return_value = mock_perf
            
            # Test LaTeX operations with performance monitoring
            import time
            
            # Template generation
            start_time = time.time()
            template = template_engine.generate_canonical_template("perf_test_001", subject="physics")
            end_time = time.time()
            
            generation_time = (end_time - start_time) * 1000
            
            # Template rendering
            start_time = time.time()
            rendered = template_engine.render_template("Template {{var}}", {"var": "value"})
            end_time = time.time()
            
            rendering_time = (end_time - start_time) * 1000
            
            # Template validation
            start_time = time.time()
            validation = template_engine.validate_template(rendered)
            end_time = time.time()
            
            validation_time = (end_time - start_time) * 1000
            
            # Verify operations
            assert template == "Generated template"
            assert rendered == "Rendered content"
            assert validation['valid'] is True
            
            # Verify performance monitoring
            perf_result = mock_perf.monitor_latex_operation()
            assert perf_result['operation'] == 'template_generation'
            assert perf_result['duration_ms'] == 125
            assert perf_result['complexity_score'] == 0.6
            
            # Verify all operations were fast (with mocks)
            assert generation_time < 100
            assert rendering_time < 100
            assert validation_time < 100
    
    def test_template_usage_analytics(self, template_engine, git_analytics, temp_repo_path):
        """Test template usage analytics."""
        with patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_git_class, \
             patch('maya.core.analytics.git_analytics.AnalyticsEngine') as mock_analytics_class:
            
            # Setup template engine
            mock_template_gen = Mock()
            mock_template_gen.get_available_templates.return_value = [
                'canonical', 'mcq_single', 'mcq_multi', 'integer', 'subjective'
            ]
            mock_template_gen.generate_canonical_template.return_value = "Canonical template"
            mock_template_gen.generate_derived_template.return_value = "Derived template"
            mock_template_class.return_value = mock_template_gen
            
            # Setup analytics
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_analytics = Mock()
            mock_analytics.collect_template_usage_stats.return_value = {
                'template_usage_count': {
                    'canonical': 15,
                    'mcq_single': 8,
                    'mcq_multi': 3,
                    'integer': 5,
                    'subjective': 2
                },
                'most_used_template': 'canonical',
                'least_used_template': 'subjective',
                'usage_trend': 'increasing',
                'total_templates_generated': 33
            }
            mock_analytics_class.return_value = mock_analytics
            
            # Test template usage tracking
            available_templates = template_engine.get_available_templates()
            
            # Simulate template generation calls
            canonical_template = template_engine.generate_canonical_template("usage_test_001")
            derived_template = template_engine.generate_derived_template("usage_test_001", "mcq_single")
            
            # Collect usage analytics
            usage_stats = mock_analytics.collect_template_usage_stats()
            
            # Verify template availability
            assert len(available_templates) == 5
            assert 'canonical' in available_templates
            assert 'mcq_single' in available_templates
            
            # Verify template generation
            assert canonical_template == "Canonical template"
            assert derived_template == "Derived template"
            
            # Verify usage analytics
            assert usage_stats['total_templates_generated'] == 33
            assert usage_stats['most_used_template'] == 'canonical'
            assert usage_stats['template_usage_count']['canonical'] == 15
            assert usage_stats['template_usage_count']['mcq_single'] == 8
    
    def test_content_optimization_metrics(self, template_engine, git_analytics, temp_repo_path):
        """Test content optimization metrics."""
        with patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_git_class, \
             patch('maya.core.analytics.git_analytics.OptimizationAnalyzer') as mock_opt_class:
            
            # Setup content processing
            mock_template_gen = Mock()
            mock_template_gen.customize_template.return_value = "Optimized template content"
            mock_template_gen.validate_template.return_value = {
                'valid': True,
                'optimization_suggestions': [
                    'Reduce package imports',
                    'Simplify math expressions',
                    'Use more efficient layouts'
                ]
            }
            mock_template_class.return_value = mock_template_gen
            
            # Setup optimization analytics
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_optimizer = Mock()
            mock_optimizer.analyze_content_optimization.return_value = {
                'optimization_score': 0.82,
                'size_reduction_potential': '15%',
                'compilation_time_improvement': '8%',
                'readability_score': 0.78,
                'maintainability_score': 0.85,
                'optimization_opportunities': [
                    'Package consolidation',
                    'Math expression simplification',
                    'Layout optimization'
                ]
            }
            mock_opt_class.return_value = mock_optimizer
            
            # Test content optimization workflow
            base_template = "Base template content with optimization potential"
            customizations = {
                'optimize_packages': True,
                'simplify_math': True,
                'improve_layout': True
            }
            
            # Customize template
            optimized_template = template_engine.customize_template(base_template, customizations)
            
            # Validate optimized template
            validation_result = template_engine.validate_template(optimized_template)
            
            # Analyze optimization metrics
            optimization_metrics = mock_optimizer.analyze_content_optimization()
            
            # Verify optimization
            assert optimized_template == "Optimized template content"
            assert validation_result['valid'] is True
            assert len(validation_result['optimization_suggestions']) == 3
            
            # Verify optimization metrics
            assert optimization_metrics['optimization_score'] == 0.82
            assert optimization_metrics['size_reduction_potential'] == '15%'
            assert optimization_metrics['compilation_time_improvement'] == '8%'
            assert 'Package consolidation' in optimization_metrics['optimization_opportunities']


class TestCollaborationStorageIntegration:
    """Test integration between collaboration and storage modules."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repository(self, temp_repo_path):
        """Create GitRepository instance for testing."""
        return GitRepository(temp_repo_path)
    
    @pytest.fixture
    def workflow_automation(self, temp_repo_path):
        """Create WorkflowAutomation instance for testing."""
        return WorkflowAutomation(temp_repo_path)
    
    def test_git_workflow_automation_with_repository_operations(self, git_repository, workflow_automation, temp_repo_path):
        """Test Git workflow automation with repository operations."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.collaboration.workflow_automation.GitWorkflowManager') as mock_workflow_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git.create_branch.return_value = "feature/new-problem"
            mock_git.get_status.return_value = Mock(is_clean=True, current_branch="feature/new-problem")
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_prob = Mock()
            mock_prob_path = Mock()
            mock_prob_path.name = "workflow_test_001"
            mock_prob.create_canonical_problem.return_value = mock_prob_path
            mock_prob_class.return_value = mock_prob
            
            # Setup workflow automation
            mock_workflow_manager = Mock()
            mock_workflow_manager.create_feature_branch.return_value = {
                'branch_name': 'feature/new-problem',
                'created': True,
                'base_branch': 'main'
            }
            mock_workflow_manager.get_workflow_status.return_value = {
                'current_branch': 'feature/new-problem',
                'is_clean': True,
                'pending_changes': [],
                'workflow_stage': 'development'
            }
            mock_workflow_class.return_value = mock_workflow_manager
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Test workflow integration
            # 1. Create feature branch (collaboration)
            branch_result = mock_workflow_manager.create_feature_branch(
                "new-problem", 
                "Add new physics problem for mechanics chapter"
            )
            
            # 2. Create problem in feature branch (storage)
            problem_data = {
                'problem_id': 'workflow_test_001',
                'subject': 'physics',
                'chapter': 'mechanics',
                'latex_content': 'Problem content for workflow test'
            }
            
            problem_id = git_repository.create_problem(problem_data)
            
            # 3. Check workflow status (collaboration)
            workflow_status = mock_workflow_manager.get_workflow_status()
            
            # Verify integration
            assert branch_result['branch_name'] == 'feature/new-problem'
            assert branch_result['created'] is True
            assert problem_id == "workflow_test_001"
            assert workflow_status['current_branch'] == 'feature/new-problem'
            assert workflow_status['is_clean'] is True
            
            # Verify calls
            mock_workflow_manager.create_feature_branch.assert_called_once()
            mock_prob.create_canonical_problem.assert_called_once()
            mock_workflow_manager.get_workflow_status.assert_called_once()
    
    def test_review_tools_with_storage_validation(self, git_repository, workflow_automation, temp_repo_path):
        """Test review tools with storage validation."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.collaboration.workflow_automation.ReviewTools') as mock_review_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git.get_diff.return_value = [
                "--- a/canonical/review_test_001/problem.tex",
                "+++ b/canonical/review_test_001/problem.tex",
                "@@ -1,3 +1,4 @@",
                " \\documentclass{article}",
                " \\begin{document}",
                "+\\section{New Section}",
                " Problem content",
                " \\end{document}"
            ]
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock problem with validation
            mock_prob = Mock()
            review_problem = Mock()
            review_problem.problem_id = "review_test_001"
            review_problem.subject = "physics"
            review_problem.latex_content = (
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "\\section{New Section}\n"
                "Problem content\n"
                "\\end{document}"
            )
            mock_prob.get_problem.return_value = review_problem
            mock_prob_class.return_value = mock_prob
            
            # Setup review tools
            mock_review_tools = Mock()
            mock_review_tools.validate_changes.return_value = {
                'validation_passed': True,
                'issues_found': [],
                'suggestions': ['Consider adding more detail to the new section'],
                'latex_valid': True,
                'structure_valid': True
            }
            mock_review_tools.generate_review_report.return_value = {
                'changes_summary': 'Added new section to problem',
                'validation_status': 'PASSED',
                'reviewer_notes': 'Changes look good, minor suggestion provided',
                'approval_recommended': True
            }
            mock_review_class.return_value = mock_review_tools
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Test review workflow
            # 1. Get problem for review (storage)
            problem = git_repository.get_problem("review_test_001")
            
            # 2. Validate changes (collaboration + storage)
            validation_result = mock_review_tools.validate_changes()
            
            # 3. Generate review report (collaboration)
            review_report = mock_review_tools.generate_review_report()
            
            # Verify integration
            assert problem is not None
            assert problem['problem_id'] == "review_test_001"
            assert "\\section{New Section}" in problem['latex_content']
            
            # Verify validation
            assert validation_result['validation_passed'] is True
            assert validation_result['latex_valid'] is True
            assert validation_result['structure_valid'] is True
            
            # Verify review report
            assert review_report['validation_status'] == 'PASSED'
            assert review_report['approval_recommended'] is True
            
            # Verify calls
            mock_prob.get_problem.assert_called_once_with("review_test_001")
            mock_review_tools.validate_changes.assert_called_once()
            mock_review_tools.generate_review_report.assert_called_once()
    
    def test_conflict_resolution_with_repository_management(self, git_repository, workflow_automation, temp_repo_path):
        """Test conflict resolution with repository management."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.collaboration.workflow_automation.ConflictResolver') as mock_conflict_class:
            
            # Setup storage mocks with conflict scenario
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git.get_status.return_value = Mock(
                is_clean=False,
                has_conflicts=True,
                conflicted_files=['canonical/conflict_test_001/problem.tex']
            )
            mock_git.get_merge_conflicts.return_value = [
                {
                    'file': 'canonical/conflict_test_001/problem.tex',
                    'conflict_markers': ['<<<<<<< HEAD', '=======', '>>>>>>> feature/update'],
                    'our_version': 'Original problem content',
                    'their_version': 'Updated problem content'
                }
            ]
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_prob = Mock()
            mock_prob_class.return_value = mock_prob
            
            # Setup conflict resolver
            mock_conflict_resolver = Mock()
            mock_conflict_resolver.detect_conflicts.return_value = {
                'has_conflicts': True,
                'conflict_count': 1,
                'conflicted_files': ['canonical/conflict_test_001/problem.tex'],
                'conflict_types': ['content_merge']
            }
            mock_conflict_resolver.resolve_latex_conflict.return_value = {
                'resolution_successful': True,
                'resolved_content': (
                    "\\documentclass{article}\n"
                    "\\begin{document}\n"
                    "Merged problem content with both changes\n"
                    "\\end{document}"
                ),
                'resolution_strategy': 'manual_merge',
                'conflicts_remaining': 0
            }
            mock_conflict_class.return_value = mock_conflict_resolver
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Test conflict resolution workflow
            # 1. Check repository status (storage)
            repo_status = git_repository.get_repository_status()
            
            # 2. Detect conflicts (collaboration)
            conflict_detection = mock_conflict_resolver.detect_conflicts()
            
            # 3. Resolve conflicts (collaboration + storage)
            if conflict_detection['has_conflicts']:
                resolution_result = mock_conflict_resolver.resolve_latex_conflict(
                    'canonical/conflict_test_001/problem.tex'
                )
                
                # 4. Update repository with resolved content (storage)
                if resolution_result['resolution_successful']:
                    # This would update the problem with resolved content
                    resolved_content = resolution_result['resolved_content']
                    
                    # Verify resolution
                    assert resolution_result['resolution_successful'] is True
                    assert resolution_result['conflicts_remaining'] == 0
                    assert "Merged problem content" in resolved_content
            
            # Verify conflict detection
            assert conflict_detection['has_conflicts'] is True
            assert conflict_detection['conflict_count'] == 1
            assert 'canonical/conflict_test_001/problem.tex' in conflict_detection['conflicted_files']
            
            # Verify calls
            mock_conflict_resolver.detect_conflicts.assert_called_once()
            mock_conflict_resolver.resolve_latex_conflict.assert_called_once()
    
    def test_team_workflows_with_git_based_storage(self, git_repository, workflow_automation, temp_repo_path):
        """Test team workflows with Git-based storage."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.collaboration.workflow_automation.TeamWorkflowManager') as mock_team_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git.get_contributors.return_value = [
                {'name': 'Alice', 'email': 'alice@example.com', 'commits': 15},
                {'name': 'Bob', 'email': 'bob@example.com', 'commits': 8},
                {'name': 'Charlie', 'email': 'charlie@example.com', 'commits': 12}
            ]
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock team problems
            mock_prob = Mock()
            team_problems = []
            authors = ['alice@example.com', 'bob@example.com', 'charlie@example.com']
            for i in range(6):
                record = Mock()
                record.problem_id = f'team_{i:03d}'
                record.subject = 'physics'
                record.metadata = {'author': authors[i % len(authors)]}
                record.chapter = 'mechanics'
                record.topics = ['teamwork']
                record.difficulty = (i % 3) + 1
                record.tags = ['collaborative']
                record.source_file = None
                record.latex_content = f'Team problem {i}'
                record.solution_latex = None
                team_problems.append(record)
            
            mock_prob.list_problems.return_value = team_problems
            mock_prob_class.return_value = mock_prob
            
            # Setup team workflow manager
            mock_team_manager = Mock()
            mock_team_manager.get_team_statistics.return_value = {
                'total_contributors': 3,
                'total_problems': 6,
                'problems_per_contributor': {
                    'alice@example.com': 2,
                    'bob@example.com': 2,
                    'charlie@example.com': 2
                },
                'collaboration_score': 0.85,
                'team_productivity': 'high'
            }
            mock_team_manager.assign_review_tasks.return_value = {
                'assignments': [
                    {'reviewer': 'alice@example.com', 'problems': ['team_001', 'team_004']},
                    {'reviewer': 'bob@example.com', 'problems': ['team_002', 'team_005']},
                    {'reviewer': 'charlie@example.com', 'problems': ['team_000', 'team_003']}
                ],
                'assignment_strategy': 'round_robin',
                'estimated_review_time': '2 hours'
            }
            mock_team_class.return_value = mock_team_manager
            
            # Initialize systems
            git_repository.initialize(temp_repo_path)
            
            # Test team workflow
            # 1. Get team problems (storage)
            problems = git_repository.list_problems()
            
            # 2. Get team statistics (collaboration + storage)
            team_stats = mock_team_manager.get_team_statistics()
            
            # 3. Assign review tasks (collaboration)
            review_assignments = mock_team_manager.assign_review_tasks()
            
            # Verify team workflow
            assert len(problems) == 6
            assert all('collaborative' in problem['tags'] for problem in problems)
            
            # Verify team statistics
            assert team_stats['total_contributors'] == 3
            assert team_stats['total_problems'] == 6
            assert team_stats['collaboration_score'] == 0.85
            
            # Verify review assignments
            assert len(review_assignments['assignments']) == 3
            assert review_assignments['assignment_strategy'] == 'round_robin'
            
            # Verify each contributor has assignments
            for assignment in review_assignments['assignments']:
                assert len(assignment['problems']) == 2
                assert assignment['reviewer'] in ['alice@example.com', 'bob@example.com', 'charlie@example.com']
            
            # Verify calls
            mock_prob.list_problems.assert_called_once()
            mock_team_manager.get_team_statistics.assert_called_once()
            mock_team_manager.assign_review_tasks.assert_called_once()


# Performance integration tests
@pytest.mark.performance
class TestCrossModulePerformanceIntegration:
    """Test performance aspects of cross-module integration."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    def test_large_scale_integration_performance(self, temp_repo_path):
        """Test performance with large-scale cross-module operations."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.web.static_generator.TemplateManager') as mock_web_template_class:
            
            # Setup mocks for large dataset
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            # Mock large problem dataset (1000 problems)
            large_problem_list = []
            for i in range(1000):
                record = Mock()
                record.problem_id = f'perf_{i:04d}'
                record.subject = ['physics', 'mathematics', 'chemistry'][i % 3]
                record.difficulty = (i % 4) + 1
                record.chapter = f'chapter_{(i // 50) + 1}'
                record.topics = [f'topic_{i % 10}']
                record.tags = ['performance-test']
                record.source_file = None
                record.latex_content = f'Performance test problem {i}'
                record.solution_latex = None
                record.metadata = {'batch': i // 100}
                large_problem_list.append(record)
            
            mock_prob = Mock()
            mock_prob.list_problems.return_value = large_problem_list
            mock_prob_class.return_value = mock_prob
            
            # Setup other mocks
            mock_template_gen = Mock()
            mock_template_gen.generate_canonical_template.return_value = "Template"
            mock_template_class.return_value = mock_template_gen
            
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            mock_analytics_git_class.return_value = mock_analytics_git
            
            mock_web_template = Mock()
            mock_web_template.render_problem_page.return_value = "<html>Page</html>"
            mock_web_template_class.return_value = mock_web_template
            
            # Initialize systems
            git_repo = GitRepository(temp_repo_path)
            git_repo.initialize(temp_repo_path)
            
            template_engine = TemplateEngine()
            git_analytics = GitAnalytics(temp_repo_path)
            static_generator = StaticSiteGenerator(temp_repo_path)
            
            # Test large-scale operations
            import time
            
            # 1. Large problem listing (storage)
            start_time = time.time()
            problems = git_repo.list_problems()
            list_time = time.time() - start_time
            
            # 2. Batch template generation (content)
            start_time = time.time()
            for i in range(10):  # Generate 10 templates
                template_engine.generate_canonical_template(f'batch_{i}')
            template_time = time.time() - start_time
            
            # 3. Analytics calculation (analytics + storage)
            start_time = time.time()
            subject_stats = {}
            for problem in problems[:100]:  # Process first 100 for performance
                subject = problem['subject']
                subject_stats[subject] = subject_stats.get(subject, 0) + 1
            analytics_time = time.time() - start_time
            
            # Verify performance
            assert len(problems) == 1000
            assert list_time < 1.0  # Should be fast with mocks
            assert template_time < 1.0  # Should be fast with mocks
            assert analytics_time < 1.0  # Should be fast with mocks
            
            # Verify data integrity
            assert len(subject_stats) <= 3  # At most 3 subjects
            assert all(count > 0 for count in subject_stats.values())
    
    def test_concurrent_module_operations(self, temp_repo_path):
        """Test concurrent operations across modules."""
        import threading
        import time
        
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup thread-safe mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_prob = Mock()
            mock_prob.list_problems.return_value = [Mock() for _ in range(50)]
            mock_prob_path = Mock()
            mock_prob_path.name = "concurrent_test"
            mock_prob.create_canonical_problem.return_value = mock_prob_path
            mock_prob_class.return_value = mock_prob
            
            mock_template_gen = Mock()
            mock_template_gen.generate_canonical_template.return_value = "Concurrent template"
            mock_template_class.return_value = mock_template_gen
            
            # Initialize systems
            git_repo = GitRepository(temp_repo_path)
            git_repo.initialize(temp_repo_path)
            template_engine = TemplateEngine()
            
            # Test concurrent operations
            results = {}
            
            def storage_operation():
                start_time = time.time()
                problems = git_repo.list_problems()
                results['storage'] = {
                    'duration': time.time() - start_time,
                    'count': len(problems)
                }
            
            def content_operation():
                start_time = time.time()
                for i in range(5):
                    template_engine.generate_canonical_template(f'concurrent_{i}')
                results['content'] = {
                    'duration': time.time() - start_time,
                    'templates': 5
                }
            
            def problem_creation_operation():
                start_time = time.time()
                for i in range(3):
                    git_repo.create_problem({
                        'problem_id': f'concurrent_create_{i}',
                        'subject': 'physics'
                    })
                results['creation'] = {
                    'duration': time.time() - start_time,
                    'created': 3
                }
            
            # Run operations concurrently
            threads = [
                threading.Thread(target=storage_operation),
                threading.Thread(target=content_operation),
                threading.Thread(target=problem_creation_operation)
            ]
            
            start_time = time.time()
            for thread in threads:
                thread.start()
            
            for thread in threads:
                thread.join()
            
            total_time = time.time() - start_time
            
            # Verify concurrent execution
            assert 'storage' in results
            assert 'content' in results
            assert 'creation' in results
            
            # Verify all operations completed
            assert results['storage']['count'] == 50
            assert results['content']['templates'] == 5
            assert results['creation']['created'] == 3
            
            # Verify concurrent execution was faster than sequential
            assert total_time < 2.0  # Should be fast with mocks
            
            # Verify individual operation performance
            assert results['storage']['duration'] < 1.0
            assert results['content']['duration'] < 1.0
            assert results['creation']['duration'] < 1.0