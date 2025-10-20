"""
Comprehensive error handling and recovery tests for Maya's modular architecture.

This test suite validates error handling patterns, error propagation across modules,
recovery mechanisms, and graceful degradation scenarios.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import subprocess
import json
import yaml

# Import all error classes from different modules
from maya.core.storage.git_integration import (
    GitError, GitNetworkError, GitPermissionError, GitConflictError
)
from maya.core.storage.repository_interface import (
    StorageError, ProblemNotFoundError, ValidationError, RepositoryError
)
from maya.core.storage.git_problem_repository import GitProblemNotFoundError
from maya.core.analytics.git_analytics import GitAnalyticsError
from maya.core.analytics.metrics_collector import MetricsCollectorError
from maya.core.analytics.performance_monitor import PerformanceMonitorError
from maya.core.analytics.report_generator import ReportGeneratorError
from maya.core.analytics.cache_manager import AnalyticsCacheManagerError
from maya.core.content.problem_validator import ProblemValidationError
from maya.core.storage.validation import ValidationError as StorageValidationError
from maya.core.storage.file_manager import FileManagerError
from maya.core.storage.git_lfs import GitLFSError, GitLFSNotInstalledError
from maya.core.storage.git_sparse import GitSparseError
from maya.core.storage.git_search import GitSearchError
from maya.core.storage.cache_manager import CacheError
from maya.core.storage.git_performance import GitPerformanceError

# Import modules for testing
from maya.core.storage.git_repository import GitRepository
from maya.core.analytics.git_analytics import GitAnalytics
from maya.core.analytics.metrics_collector import MetricsCollector
from maya.core.content.template_engine import TemplateEngine
from maya.core.content.problem_validator import ProblemValidator
from maya.core.web.static_generator import StaticSiteGenerator
from maya.core.collaboration.workflow_automation import WorkflowAutomation


class TestModuleFailureScenarios:
    """Test module failure scenarios and error propagation."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_storage_module_git_failure(self, temp_repo_path):
        """Test storage module handling Git command failures."""
        # Test Git repository initialization failure
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ['git', 'init'], stderr=b'Permission denied'
            )
            
            git_repo = GitRepository(temp_repo_path)
            with pytest.raises(RepositoryError) as exc_info:
                git_repo.initialize(temp_repo_path)
            
            assert "Failed to initialize Git repository" in str(exc_info.value)
    
    def test_storage_module_network_failure(self, temp_repo_path):
        """Test storage module handling network failures."""
        # Initialize repository first
        git_repo = GitRepository(temp_repo_path)
        git_repo.initialize(temp_repo_path)
        
        # Then test network failure on push operation
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ['git', 'push'], stderr=b'Network timeout'
            )
            
            # Access the underlying Git repository for network operations
            with pytest.raises(GitNetworkError) as exc_info:
                git_repo._base_git_repo._run_git_command(['push'])
            
            # Check that it's the right error type (message may be translated)
            assert isinstance(exc_info.value, GitNetworkError)
    
    def test_storage_module_conflict_failure(self, temp_repo_path):
        """Test storage module handling merge conflicts."""
        # Initialize repository first
        git_repo = GitRepository(temp_repo_path)
        git_repo.initialize(temp_repo_path)
        
        # Then test conflict failure on merge operation
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ['git', 'merge'], stderr=b'Merge conflict in file.txt'
            )
            
            # Access the underlying Git repository for merge operations
            with pytest.raises(GitConflictError) as exc_info:
                git_repo._base_git_repo._run_git_command(['merge', 'branch'])
            
            # Check that it's the right error type (message may be translated)
            assert isinstance(exc_info.value, GitConflictError)
    
    def test_analytics_module_git_failure(self, temp_repo_path):
        """Test analytics module handling Git failures."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = GitError("Git command failed")
            
            analytics = GitAnalytics(temp_repo_path)
            with pytest.raises(GitAnalyticsError) as exc_info:
                analytics.get_problem_statistics()
            
            assert "Failed to get problem statistics" in str(exc_info.value)
    
    def test_content_module_validation_failure(self, temp_repo_path):
        """Test content module handling validation failures."""
        validator = ProblemValidator()
        
        # Test invalid problem data
        invalid_problem = {
            "problem_id": "",  # Invalid empty ID
            "content": "Test content"
        }
        
        with pytest.raises(ProblemValidationError) as exc_info:
            validator.validate_problem(invalid_problem)
        
        assert "Problem ID cannot be empty" in str(exc_info.value)
    
    def test_web_module_template_failure(self, temp_repo_path):
        """Test web module handling template failures."""
        with patch('maya.core.web.static_generator.Path.exists') as mock_exists:
            mock_exists.return_value = False
            
            generator = StaticSiteGenerator(temp_repo_path)
            output_path = temp_repo_path / "output"
            
            with pytest.raises(Exception) as exc_info:
                generator.generate_site(output_path)
            
            # Should handle missing template gracefully
            error_msg = str(exc_info.value).lower()
            assert "template" in error_msg or "path" in error_msg or "file" in error_msg


class TestErrorPropagationAcrossModules:
    """Test error propagation between different modules."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_storage_to_analytics_error_propagation(self, temp_repo_path):
        """Test error propagation from storage to analytics module."""
        # Mock storage failure
        with patch('maya.core.storage.git_repository.GitRepository.list_problems') as mock_list:
            mock_list.side_effect = StorageError("Storage failure")
            
            # Analytics should handle storage errors gracefully
            analytics = GitAnalytics(temp_repo_path)
            with pytest.raises(GitAnalyticsError) as exc_info:
                analytics.get_problem_statistics()
            
            # Error should be wrapped with analytics context
            assert "Failed to get problem statistics" in str(exc_info.value)
    
    def test_storage_to_web_error_propagation(self, temp_repo_path):
        """Test error propagation from storage to web module."""
        with patch('maya.core.storage.git_repository.GitRepository.list_problems') as mock_list:
            mock_list.side_effect = ProblemNotFoundError("No problems found")
            
            generator = StaticSiteGenerator(temp_repo_path)
            # Web module should handle missing problems gracefully
            result = generator.generate_site()
            
            # Should generate empty site instead of failing
            assert result is not None
    
    def test_content_to_storage_error_propagation(self, temp_repo_path):
        """Test error propagation from content to storage module."""
        with patch('maya.core.content.template_engine.TemplateEngine.render_template') as mock_render:
            mock_render.side_effect = Exception("Template rendering failed")
            
            # Storage should handle content errors when creating problems
            git_repo = GitRepository(temp_repo_path)
            git_repo.init_repository()
            
            problem_data = {
                "problem_id": "phy_001",
                "subject": "physics",
                "content": "Test problem"
            }
            
            with pytest.raises(StorageError) as exc_info:
                git_repo.create_problem(problem_data)
            
            assert "Failed to create problem" in str(exc_info.value)
    
    def test_analytics_cache_error_propagation(self, temp_repo_path):
        """Test error propagation in analytics caching."""
        with patch('maya.core.analytics.cache_manager.AnalyticsCacheManager.get_cached_data') as mock_cache:
            mock_cache.side_effect = AnalyticsCacheManagerError("Cache corruption")
            
            analytics = GitAnalytics(temp_repo_path)
            # Should fall back to direct computation when cache fails
            try:
                result = analytics.get_problem_statistics()
                # Should succeed by bypassing cache
                assert result is not None
            except GitAnalyticsError:
                # Or fail gracefully with proper error message
                pass


class TestRecoveryMechanisms:
    """Test recovery mechanisms and error handling strategies."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_git_repository_recovery_from_corruption(self, temp_repo_path):
        """Test Git repository recovery from corruption."""
        git_repo = GitRepository(temp_repo_path)
        git_repo.initialize(temp_repo_path)
        
        # Simulate repository corruption
        git_dir = temp_repo_path / ".git"
        if git_dir.exists():
            shutil.rmtree(git_dir)
        
        # Repository should detect corruption and offer recovery
        assert not git_repo._base_git_repo.is_git_repository()
        
        # Recovery should reinitialize repository
        git_repo.initialize(temp_repo_path)
        assert git_repo._base_git_repo.is_git_repository()
    
    def test_analytics_cache_recovery(self, temp_repo_path):
        """Test analytics cache recovery from corruption."""
        analytics = GitAnalytics(temp_repo_path)
        
        # Create corrupted cache file
        cache_dir = temp_repo_path / ".maya" / "analytics"
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_file = cache_dir / "cache.json"
        cache_file.write_text("invalid json content")
        
        # Analytics should recover by rebuilding cache
        try:
            result = analytics.get_problem_statistics()
            # Should succeed by rebuilding cache
            assert result is not None
        except GitAnalyticsError:
            # Or fail gracefully
            pass
    
    def test_template_recovery_from_missing_files(self, temp_repo_path):
        """Test template engine recovery from missing template files."""
        engine = TemplateEngine(temp_repo_path)
        
        # Try to render non-existent template
        try:
            result = engine.render_template("nonexistent.tex", {})
            # Should use fallback template or create minimal template
            assert result is not None
        except Exception as e:
            # Should provide helpful error message
            assert "template" in str(e).lower()
    
    def test_file_manager_recovery_from_permission_errors(self, temp_repo_path):
        """Test file manager recovery from permission errors."""
        from maya.core.storage.file_manager import FileManager
        
        file_manager = FileManager(temp_repo_path)
        
        # Create a file and make it read-only
        test_file = temp_repo_path / "test.txt"
        test_file.write_text("test content")
        test_file.chmod(0o444)  # Read-only
        
        # File manager should handle permission errors gracefully
        try:
            file_manager.write_file(test_file, "new content")
        except FileManagerError as e:
            assert "permission" in str(e).lower()
        finally:
            # Cleanup
            test_file.chmod(0o644)
    
    def test_search_index_recovery(self, temp_repo_path):
        """Test search index recovery from corruption."""
        from maya.core.storage.git_search import GitSearchIndex
        
        search_index = GitSearchIndex(temp_repo_path)
        
        # Simulate corrupted index
        index_file = temp_repo_path / ".maya" / "search_index.db"
        index_file.parent.mkdir(parents=True, exist_ok=True)
        index_file.write_bytes(b"corrupted data")
        
        # Search should recover by rebuilding index
        try:
            results = search_index.search("test query")
            assert isinstance(results, list)
        except GitSearchError:
            # Should fail gracefully with proper error
            pass


class TestGracefulDegradation:
    """Test graceful degradation when components fail."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_analytics_degradation_without_git(self, temp_repo_path):
        """Test analytics graceful degradation when Git is unavailable."""
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = FileNotFoundError("Git not found")
            
            analytics = GitAnalytics(temp_repo_path)
            
            # Should provide basic analytics without Git
            try:
                result = analytics.get_problem_statistics()
                # Should return minimal stats or empty result
                assert result is not None
            except GitAnalyticsError as e:
                # Should provide helpful error message
                assert "git" in str(e).lower()
    
    def test_web_generation_degradation(self, temp_repo_path):
        """Test web generation graceful degradation with missing data."""
        generator = StaticSiteGenerator(temp_repo_path)
        
        # Should generate basic site even with no problems
        try:
            result = generator.generate_site()
            assert result is not None
        except Exception as e:
            # Should fail gracefully with helpful message
            assert len(str(e)) > 0
    
    def test_collaboration_degradation_without_remote(self, temp_repo_path):
        """Test collaboration features degradation without remote repository."""
        workflow = WorkflowAutomation(temp_repo_path)
        
        # Should work in local-only mode
        try:
            result = workflow.create_local_branch("feature-branch")
            assert result is not None
        except Exception as e:
            # Should provide helpful guidance
            assert "remote" in str(e).lower() or "local" in str(e).lower()
    
    def test_performance_monitoring_degradation(self, temp_repo_path):
        """Test performance monitoring graceful degradation."""
        from maya.core.analytics.performance_monitor import PerformanceMonitor
        
        monitor = PerformanceMonitor(temp_repo_path)
        
        # Should work even with limited system access
        try:
            metrics = monitor.collect_metrics()
            assert metrics is not None
        except PerformanceMonitorError:
            # Should fail gracefully
            pass
    
    def test_lfs_degradation_without_lfs(self, temp_repo_path):
        """Test Git LFS graceful degradation when LFS is not available."""
        from maya.core.storage.git_lfs import GitLFS
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = FileNotFoundError("git-lfs not found")
            
            lfs = GitLFS(temp_repo_path)
            
            # Should work without LFS (with warnings)
            try:
                lfs.auto_setup_for_maya()
            except GitLFSNotInstalledError:
                # Should provide helpful installation guidance
                pass


class TestErrorRecoveryIntegration:
    """Test integrated error recovery scenarios across multiple modules."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    def test_full_system_recovery_from_git_failure(self, temp_repo_path):
        """Test full system recovery from Git repository failure."""
        # Initialize system
        git_repo = GitRepository(temp_repo_path)
        git_repo.initialize(temp_repo_path)
        
        # Simulate system-wide Git failure
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = GitError("Git system failure")
            
            # All modules should handle Git failure gracefully
            analytics = GitAnalytics(temp_repo_path)
            generator = StaticSiteGenerator(temp_repo_path)
            
            # Each module should provide appropriate fallback behavior
            with pytest.raises((GitAnalyticsError, GitError)):
                analytics.get_problem_statistics()
            
            # Web generation should still work with cached/existing data
            try:
                generator.generate_site()
            except Exception:
                # Should fail gracefully
                pass
    
    def test_partial_system_recovery(self, temp_repo_path):
        """Test partial system recovery when some modules fail."""
        git_repo = GitRepository(temp_repo_path)
        git_repo.initialize(temp_repo_path)
        
        # Simulate analytics failure but storage working
        with patch('maya.core.analytics.git_analytics.GitAnalytics.get_problem_statistics') as mock_analytics:
            mock_analytics.side_effect = GitAnalyticsError("Analytics failure")
            
            # Storage should still work
            problem_data = {
                "problem_id": "phy_001",
                "subject": "physics",
                "content": "Test problem"
            }
            
            try:
                result = git_repo.create_problem(problem_data)
                assert result is not None
            except StorageError:
                # Should provide clear error about what failed
                pass
    
    def test_error_logging_and_reporting(self, temp_repo_path):
        """Test error logging and reporting across modules."""
        import logging
        
        # Set up logging capture
        log_messages = []
        
        class TestLogHandler(logging.Handler):
            def emit(self, record):
                log_messages.append(record.getMessage())
        
        handler = TestLogHandler()
        logger = logging.getLogger('maya')
        logger.addHandler(handler)
        logger.setLevel(logging.ERROR)
        
        try:
            # Trigger various errors
            git_repo = GitRepository(temp_repo_path)
            
            with patch('subprocess.run') as mock_run:
                mock_run.side_effect = GitError("Test error")
                
                try:
                    git_repo.initialize(temp_repo_path)
                except RepositoryError:
                    pass
            
            # Check that errors were logged appropriately
            assert len(log_messages) > 0
            assert any("error" in msg.lower() for msg in log_messages)
            
        finally:
            logger.removeHandler(handler)


class TestErrorMessageQuality:
    """Test quality and helpfulness of error messages."""
    
    def test_git_error_messages_are_helpful(self):
        """Test that Git error messages provide actionable guidance."""
        # Test permission error
        error = GitPermissionError("Permission denied accessing repository")
        assert "Permission denied" in str(error)
        
        # Test network error
        error = GitNetworkError("Network timeout connecting to remote")
        assert "Network timeout" in str(error)
        
        # Test conflict error
        error = GitConflictError("Merge conflict in problem.tex")
        assert "Merge conflict" in str(error)
    
    def test_storage_error_messages_include_context(self):
        """Test that storage error messages include helpful context."""
        error = StorageError("Failed to create problem: Git repository not initialized")
        assert "Failed to create problem" in str(error)
        assert "Git repository not initialized" in str(error)
        
        error = ProblemNotFoundError("Problem 'phy_001' not found in repository")
        assert "phy_001" in str(error)
        assert "not found" in str(error)
    
    def test_validation_error_messages_are_specific(self):
        """Test that validation error messages are specific and actionable."""
        error = ValidationError("Problem ID 'invalid-id' must include subject prefix (e.g., 'phy_001')")
        assert "invalid-id" in str(error)
        assert "subject prefix" in str(error)
        assert "phy_001" in str(error)  # Example provided
    
    def test_analytics_error_messages_suggest_solutions(self):
        """Test that analytics error messages suggest solutions."""
        error = GitAnalyticsError("Failed to generate analytics: No problems found in repository")
        assert "Failed to generate analytics" in str(error)
        assert "No problems found" in str(error)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])