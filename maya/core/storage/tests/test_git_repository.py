"""
Tests for the GitRepository implementation.

This module tests the Git-based repository implementation
and its integration with existing Git functionality.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from maya.core.storage.git_repository import GitRepository
from maya.core.storage.repository_interface import (
    StorageError,
    ProblemNotFoundError,
    RepositoryError
)


class TestGitRepository:
    """Test cases for GitRepository implementation."""
    
    @pytest.fixture
    def temp_path(self):
        """Create temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_git_repo(self):
        """Create mock Git repository."""
        mock_repo = Mock()
        mock_repo.is_git_repository.return_value = True
        mock_repo.init_repository = Mock()
        mock_repo.get_status = Mock()
        mock_repo.search_index = Mock()
        return mock_repo
    
    @pytest.fixture
    def mock_problem_repo(self):
        """Create mock problem repository."""
        mock_repo = Mock()
        mock_repo.create_canonical_problem = Mock()
        mock_repo.get_problem = Mock()
        mock_repo.list_problems = Mock()
        mock_repo.create_derived_problem = Mock()
        mock_repo.create_variant_problem = Mock()
        mock_repo.get_problem_relationships = Mock()
        return mock_repo
    
    @pytest.fixture
    def mock_directory_manager(self):
        """Create mock directory manager."""
        mock_manager = Mock()
        mock_manager.ensure_maya_structure = Mock()
        return mock_manager
    
    def test_initialization(self, temp_path):
        """Test GitRepository initialization."""
        git_repo = GitRepository(temp_path)
        assert git_repo.path == temp_path.resolve()
        assert git_repo._problem_repo is None
        assert git_repo._directory_manager is None
    
    @patch('maya.core.storage.git_repository.BaseGitRepository')
    @patch('maya.core.storage.git_repository.GitDirectoryManager')
    @patch('maya.core.storage.git_repository.GitProblemRepository')
    def test_initialize_new_repository(self, mock_problem_repo_class, mock_dir_manager_class, 
                                     mock_git_repo_class, temp_path):
        """Test initializing a new Git repository."""
        # Setup mocks
        mock_git_repo = Mock()
        mock_git_repo.is_git_repository.return_value = False
        mock_git_repo.init_repository = Mock()
        mock_git_repo_class.return_value = mock_git_repo
        
        mock_dir_manager = Mock()
        mock_dir_manager.ensure_maya_structure = Mock()
        mock_dir_manager_class.return_value = mock_dir_manager
        
        mock_problem_repo = Mock()
        mock_problem_repo_class.return_value = mock_problem_repo
        
        # Test initialization
        git_repo = GitRepository(temp_path)
        git_repo.initialize(temp_path, enable_lfs=True)
        
        # Verify calls
        mock_git_repo.init_repository.assert_called_once_with(enable_lfs=True)
        mock_dir_manager.ensure_maya_structure.assert_called_once()
        assert git_repo._problem_repo is not None
        assert git_repo._directory_manager is not None
    
    @patch('maya.core.storage.git_repository.BaseGitRepository')
    @patch('maya.core.storage.git_repository.GitDirectoryManager')
    @patch('maya.core.storage.git_repository.GitProblemRepository')
    def test_initialize_existing_repository(self, mock_problem_repo_class, mock_dir_manager_class,
                                          mock_git_repo_class, temp_path):
        """Test initializing an existing Git repository."""
        # Setup mocks
        mock_git_repo = Mock()
        mock_git_repo.is_git_repository.return_value = True
        mock_git_repo_class.return_value = mock_git_repo
        
        mock_dir_manager = Mock()
        mock_dir_manager_class.return_value = mock_dir_manager
        
        mock_problem_repo = Mock()
        mock_problem_repo_class.return_value = mock_problem_repo
        
        # Test initialization
        git_repo = GitRepository(temp_path)
        git_repo.initialize(temp_path)
        
        # Verify Git repo was not re-initialized
        mock_git_repo.init_repository.assert_not_called()
        mock_dir_manager.ensure_maya_structure.assert_called_once()
    
    @patch('maya.core.storage.git_repository.BaseGitRepository')
    def test_initialize_git_error(self, mock_git_repo_class, temp_path):
        """Test initialization with Git error."""
        from maya.core.storage.git_integration import GitError
        
        mock_git_repo = Mock()
        mock_git_repo.is_git_repository.side_effect = GitError("Git error")
        mock_git_repo_class.return_value = mock_git_repo
        
        git_repo = GitRepository(temp_path)
        
        with pytest.raises(RepositoryError, match="Failed to initialize Git repository"):
            git_repo.initialize(temp_path)
    
    def test_ensure_initialized_not_initialized(self, temp_path):
        """Test _ensure_initialized when repository is not initialized."""
        git_repo = GitRepository(temp_path)
        git_repo._base_git_repo = Mock()
        git_repo._base_git_repo.is_git_repository.return_value = False
        
        with pytest.raises(RepositoryError, match="Repository not initialized"):
            git_repo._ensure_initialized()
    
    @patch('maya.core.storage.git_repository.GitDirectoryManager')
    @patch('maya.core.storage.git_repository.GitProblemRepository')
    def test_ensure_initialized_success(self, mock_problem_repo_class, mock_dir_manager_class, temp_path):
        """Test successful _ensure_initialized."""
        git_repo = GitRepository(temp_path)
        git_repo._base_git_repo = Mock()
        git_repo._base_git_repo.is_git_repository.return_value = True
        
        mock_dir_manager = Mock()
        mock_dir_manager_class.return_value = mock_dir_manager
        
        mock_problem_repo = Mock()
        mock_problem_repo_class.return_value = mock_problem_repo
        
        git_repo._ensure_initialized()
        
        assert git_repo._problem_repo is not None
        assert git_repo._directory_manager is not None
    
    def test_create_problem_success(self, temp_path):
        """Test successful problem creation."""
        git_repo = GitRepository(temp_path)
        
        # Mock the problem repository
        mock_problem_repo = Mock()
        mock_problem_path = Mock()
        mock_problem_path.name = "test_problem_001"
        mock_problem_repo.create_canonical_problem.return_value = mock_problem_path
        git_repo._problem_repo = mock_problem_repo
        
        problem_data = {
            'problem_id': 'test_problem_001',
            'subject': 'physics',
            'content': 'Test problem'
        }
        
        problem_id = git_repo.create_problem(problem_data)
        
        assert problem_id == "test_problem_001"
        mock_problem_repo.create_canonical_problem.assert_called_once()
    
    def test_create_problem_git_error(self, temp_path):
        """Test problem creation with Git error."""
        from maya.core.storage.git_integration import GitError
        
        git_repo = GitRepository(temp_path)
        
        mock_problem_repo = Mock()
        mock_problem_repo.create_canonical_problem.side_effect = GitError("Git error")
        git_repo._problem_repo = mock_problem_repo
        
        problem_data = {'problem_id': 'test_001'}
        
        with pytest.raises(StorageError, match="Failed to create problem"):
            git_repo.create_problem(problem_data)
    
    def test_get_problem_success(self, temp_path):
        """Test successful problem retrieval."""
        git_repo = GitRepository(temp_path)
        
        # Mock problem record
        mock_problem_record = Mock()
        mock_problem_record.problem_id = "test_001"
        mock_problem_record.subject = "physics"
        mock_problem_record.chapter = "mechanics"
        mock_problem_record.topics = ["kinematics"]
        mock_problem_record.difficulty = 2
        mock_problem_record.tags = ["conceptual"]
        mock_problem_record.source_file = None
        mock_problem_record.latex_content = "Test content"
        mock_problem_record.solution_latex = None
        mock_problem_record.metadata = {}
        
        mock_problem_repo = Mock()
        mock_problem_repo.get_problem.return_value = mock_problem_record
        git_repo._problem_repo = mock_problem_repo
        
        result = git_repo.get_problem("test_001")
        
        assert result is not None
        assert result['problem_id'] == "test_001"
        assert result['subject'] == "physics"
        assert result['latex_content'] == "Test content"
    
    def test_get_problem_not_found(self, temp_path):
        """Test getting non-existent problem."""
        git_repo = GitRepository(temp_path)
        
        mock_problem_repo = Mock()
        mock_problem_repo.get_problem.return_value = None
        git_repo._problem_repo = mock_problem_repo
        
        result = git_repo.get_problem("nonexistent")
        assert result is None
    
    def test_get_problem_git_error(self, temp_path):
        """Test problem retrieval with Git error."""
        from maya.core.storage.git_integration import GitError
        
        git_repo = GitRepository(temp_path)
        
        mock_problem_repo = Mock()
        mock_problem_repo.get_problem.side_effect = GitError("Git error")
        git_repo._problem_repo = mock_problem_repo
        
        with pytest.raises(StorageError, match="Failed to retrieve problem"):
            git_repo.get_problem("test_001")
    
    def test_list_problems_success(self, temp_path):
        """Test successful problem listing."""
        git_repo = GitRepository(temp_path)
        
        # Mock problem records
        mock_records = []
        for i in range(3):
            record = Mock()
            record.problem_id = f"test_{i:03d}"
            record.subject = "physics"
            record.chapter = "mechanics"
            record.topics = ["kinematics"]
            record.difficulty = i + 1
            record.tags = ["test"]
            record.source_file = None
            record.latex_content = f"Content {i}"
            record.solution_latex = None
            record.metadata = {}
            mock_records.append(record)
        
        mock_problem_repo = Mock()
        mock_problem_repo.list_problems.return_value = mock_records
        git_repo._problem_repo = mock_problem_repo
        
        results = git_repo.list_problems()
        
        assert len(results) == 3
        assert all('problem_id' in result for result in results)
        assert results[0]['problem_id'] == "test_000"
        assert results[1]['difficulty'] == 2
    
    def test_list_problems_with_filters(self, temp_path):
        """Test problem listing with filters."""
        git_repo = GitRepository(temp_path)
        
        mock_problem_repo = Mock()
        mock_problem_repo.list_problems.return_value = []
        git_repo._problem_repo = mock_problem_repo
        
        filters = {'type': 'canonical', 'subject': 'physics'}
        git_repo.list_problems(filters)
        
        # Verify type filter was passed to problem repo
        mock_problem_repo.list_problems.assert_called_once_with(problem_type='canonical')
    
    def test_update_problem_not_implemented(self, temp_path):
        """Test that update_problem raises NotImplementedError."""
        git_repo = GitRepository(temp_path)
        
        mock_problem_repo = Mock()
        mock_problem_repo.get_problem.return_value = Mock()  # Problem exists
        git_repo._problem_repo = mock_problem_repo
        
        with pytest.raises(NotImplementedError, match="Problem updates not yet implemented"):
            git_repo.update_problem("test_001", {'difficulty': 3})
    
    def test_delete_problem_not_implemented(self, temp_path):
        """Test that delete_problem raises NotImplementedError."""
        git_repo = GitRepository(temp_path)
        git_repo._problem_repo = Mock()
        
        with pytest.raises(NotImplementedError, match="Problem deletion not yet implemented"):
            git_repo.delete_problem("test_001")
    
    def test_create_derived_problem_success(self, temp_path):
        """Test successful derived problem creation."""
        git_repo = GitRepository(temp_path)
        
        mock_problem_repo = Mock()
        mock_problem_path = Mock()
        mock_problem_path.name = "parent_001_mcq_single"
        mock_problem_repo.create_derived_problem.return_value = mock_problem_path
        git_repo._problem_repo = mock_problem_repo
        
        derived_data = {
            'form_type': 'mcq_single',
            'subject': 'physics'
        }
        
        derived_id = git_repo.create_derived_problem("parent_001", derived_data)
        
        assert derived_id == "parent_001_mcq_single"
        mock_problem_repo.create_derived_problem.assert_called_once()
    
    def test_create_variant_problem_success(self, temp_path):
        """Test successful variant problem creation."""
        git_repo = GitRepository(temp_path)
        
        mock_problem_repo = Mock()
        mock_problem_path = Mock()
        mock_problem_path.name = "parent_001_var_001"
        mock_problem_repo.create_variant_problem.return_value = mock_problem_path
        git_repo._problem_repo = mock_problem_repo
        
        variant_data = {'strategy': 'numerical'}
        
        variant_id = git_repo.create_variant_problem("parent_001", variant_data)
        
        assert variant_id == "parent_001_var_001"
        mock_problem_repo.create_variant_problem.assert_called_once_with("parent_001", "numerical")
    
    def test_get_problem_relationships_success(self, temp_path):
        """Test getting problem relationships."""
        git_repo = GitRepository(temp_path)
        
        mock_problem_repo = Mock()
        mock_problem_repo.get_problem_relationships.return_value = Mock()
        git_repo._problem_repo = mock_problem_repo
        
        relationships = git_repo.get_problem_relationships("test_001")
        
        # Should return empty relationships structure
        assert 'derived' in relationships
        assert 'variants' in relationships
        assert 'parent' in relationships
        assert isinstance(relationships['derived'], list)
        assert isinstance(relationships['variants'], list)
        assert isinstance(relationships['parent'], list)
    
    def test_search_problems_success(self, temp_path):
        """Test problem search."""
        git_repo = GitRepository(temp_path)
        
        # Mock search results
        mock_search_result = Mock()
        mock_search_result.problem_id = "test_001"
        
        mock_search_index = Mock()
        mock_search_index.search_problems.return_value = [mock_search_result]
        
        git_repo._base_git_repo = Mock()
        git_repo._base_git_repo.search_index = mock_search_index
        
        # Mock get_problem to return problem data
        git_repo.get_problem = Mock(return_value={'problem_id': 'test_001', 'content': 'test'})
        
        results = git_repo.search_problems("test query")
        
        assert len(results) == 1
        assert results[0]['problem_id'] == 'test_001'
        mock_search_index.search_problems.assert_called_once_with("test query")
    
    def test_get_repository_status_success(self, temp_path):
        """Test getting repository status."""
        git_repo = GitRepository(temp_path)
        
        # Mock Git status
        mock_git_status = Mock()
        mock_git_status.current_branch = "main"
        mock_git_status.is_clean = True
        mock_git_status.modified = []
        mock_git_status.untracked = []
        
        git_repo._base_git_repo = Mock()
        git_repo._base_git_repo.get_status.return_value = mock_git_status
        
        # Mock list_problems
        git_repo.list_problems = Mock(return_value=[
            {'type': 'canonical'},
            {'type': 'derived'},
            {'type': 'variant'}
        ])
        
        status = git_repo.get_repository_status()
        
        assert status['git_status']['current_branch'] == "main"
        assert status['git_status']['is_clean'] is True
        assert status['problem_counts']['total'] == 3
        assert status['problem_counts']['canonical'] == 1
        assert status['problem_counts']['derived'] == 1
        assert status['problem_counts']['variants'] == 1
    
    def test_dict_to_problem_record_conversion(self, temp_path):
        """Test conversion from dict to ProblemRecord."""
        git_repo = GitRepository(temp_path)
        
        problem_data = {
            'problem_id': 'test_001',
            'subject': 'physics',
            'chapter': 'mechanics',
            'topics': ['kinematics'],
            'difficulty': 2,
            'tags': ['conceptual'],
            'source_file': 'test.png',
            'latex_content': 'Test content',
            'solution_latex': 'Test solution',
            'metadata': {'key': 'value'}
        }
        
        record = git_repo._dict_to_problem_record(problem_data)
        
        assert record.problem_id == 'test_001'
        assert record.subject == 'physics'
        assert record.chapter == 'mechanics'
        assert record.topics == ['kinematics']
        assert record.difficulty == 2
        assert record.tags == ['conceptual']
        assert record.source_file == 'test.png'
        assert record.latex_content == 'Test content'
        assert record.solution_latex == 'Test solution'
        assert record.metadata == {'key': 'value'}
    
    def test_problem_record_to_dict_conversion(self, temp_path):
        """Test conversion from ProblemRecord to dict."""
        git_repo = GitRepository(temp_path)
        
        # Mock problem record
        mock_record = Mock()
        mock_record.problem_id = 'test_001'
        mock_record.subject = 'physics'
        mock_record.chapter = 'mechanics'
        mock_record.topics = ['kinematics']
        mock_record.difficulty = 2
        mock_record.tags = ['conceptual']
        mock_record.source_file = 'test.png'
        mock_record.latex_content = 'Test content'
        mock_record.solution_latex = 'Test solution'
        mock_record.metadata = {'key': 'value'}
        
        result = git_repo._problem_record_to_dict(mock_record)
        
        assert result['problem_id'] == 'test_001'
        assert result['subject'] == 'physics'
        assert result['chapter'] == 'mechanics'
        assert result['topics'] == ['kinematics']
        assert result['difficulty'] == 2
        assert result['tags'] == ['conceptual']
        assert result['source_file'] == 'test.png'
        assert result['latex_content'] == 'Test content'
        assert result['solution_latex'] == 'Test solution'
        assert result['metadata'] == {'key': 'value'}
        assert result['type'] == 'canonical'  # Default type
    
    def test_apply_filters(self, temp_path):
        """Test filter application."""
        git_repo = GitRepository(temp_path)
        
        problems = [
            {'subject': 'physics', 'difficulty': 1, 'tags': ['easy']},
            {'subject': 'physics', 'difficulty': 2, 'tags': ['medium']},
            {'subject': 'mathematics', 'difficulty': 1, 'tags': ['easy']},
            {'subject': 'physics', 'difficulty': 3, 'tags': ['hard', 'advanced']}
        ]
        
        # Test subject filter
        filtered = git_repo._apply_filters(problems, {'subject': 'physics'})
        assert len(filtered) == 3
        
        # Test difficulty filter
        filtered = git_repo._apply_filters(problems, {'difficulty': 1})
        assert len(filtered) == 2
        
        # Test tags filter
        filtered = git_repo._apply_filters(problems, {'tags': ['easy']})
        assert len(filtered) == 2
        
        # Test multiple filters
        filtered = git_repo._apply_filters(problems, {'subject': 'physics', 'difficulty': 1})
        assert len(filtered) == 1
        assert filtered[0]['subject'] == 'physics'
        assert filtered[0]['difficulty'] == 1