"""
Unit tests for Git directory management components.

This module provides comprehensive unit tests for GitDirectoryManager,
GitDirectoryValidator, and GitDirectoryUtils classes.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.git_directory import (
    GitDirectoryManager,
    GitDirectoryValidator,
    GitDirectoryUtils
)
from maya.core.git_integration import GitRepository


class TestGitDirectoryManager:
    """Test cases for GitDirectoryManager class."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_git_repo(self, temp_repo_path):
        """Create a mock GitRepository instance."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'):
            git_repo = GitRepository(temp_repo_path)
            return git_repo
    
    @pytest.fixture
    def directory_manager(self, mock_git_repo):
        """Create a GitDirectoryManager instance."""
        return GitDirectoryManager(mock_git_repo)
    
    def test_init_sets_paths_correctly(self, directory_manager, temp_repo_path):
        """Test that GitDirectoryManager initializes paths correctly."""
        assert directory_manager.repo_root == temp_repo_path
        assert directory_manager.git_repo.path == temp_repo_path
    
    def test_create_repository_structure_success(self, directory_manager, temp_repo_path):
        """Test successful repository structure creation."""
        directory_manager.create_repository_structure()
        
        # Verify main directories were created
        assert (temp_repo_path / "canonical").exists()
        assert (temp_repo_path / "derived").exists()
        assert (temp_repo_path / "variants").exists()
        assert (temp_repo_path / ".maya").exists()
        
        # Verify Maya subdirectories were created
        assert (temp_repo_path / ".maya" / "templates").exists()
        assert (temp_repo_path / ".maya" / "hooks").exists()
        
        # Verify files were created
        assert (temp_repo_path / ".maya" / "config.yaml").exists()
        assert (temp_repo_path / "README.md").exists()
        assert (temp_repo_path / ".gitignore").exists()
    
    def test_create_repository_structure_idempotent(self, directory_manager, temp_repo_path):
        """Test that creating repository structure multiple times is safe."""
        # Create structure twice
        directory_manager.create_repository_structure()
        directory_manager.create_repository_structure()
        
        # Should still work and directories should exist
        assert (temp_repo_path / "canonical").exists()
        assert (temp_repo_path / "derived").exists()
        assert (temp_repo_path / "variants").exists()
    
    def test_create_canonical_problem_directory_success(self, directory_manager, temp_repo_path):
        """Test successful canonical problem directory creation."""
        problem_dir = directory_manager.create_canonical_problem_directory("phy_001")
        
        expected_path = temp_repo_path / "canonical" / "phy_001"
        assert problem_dir == expected_path
        assert problem_dir.exists()
        assert problem_dir.is_dir()
    
    def test_create_canonical_problem_directory_already_exists(self, directory_manager, temp_repo_path):
        """Test canonical problem directory creation when directory already exists."""
        # Create directory first
        existing_dir = temp_repo_path / "canonical" / "phy_001"
        existing_dir.mkdir(parents=True)
        
        # Should not raise error and return existing directory
        problem_dir = directory_manager.create_canonical_problem_directory("phy_001")
        
        assert problem_dir == existing_dir
        assert problem_dir.exists()
    
    def test_create_canonical_problem_directory_invalid_id(self, directory_manager):
        """Test canonical problem directory creation with invalid problem ID."""
        with pytest.raises(ValueError) as exc_info:
            directory_manager.create_canonical_problem_directory("")
        
        assert "Problem ID cannot be empty" in str(exc_info.value)
        
        with pytest.raises(ValueError) as exc_info:
            directory_manager.create_canonical_problem_directory("invalid-id")
        
        assert "must include subject prefix" in str(exc_info.value)
        
        with pytest.raises(ValueError) as exc_info:
            directory_manager.create_canonical_problem_directory("phy@001")
        
        assert "invalid characters" in str(exc_info.value)
    
    def test_create_derived_problem_directory_success(self, directory_manager, temp_repo_path):
        """Test successful derived problem directory creation."""
        # Create parent problem first
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        
        derived_dir = directory_manager.create_derived_problem_directory("phy_001", "mcq_single")
        
        expected_path = temp_repo_path / "derived" / "phy_001_mcq_single"
        assert derived_dir == expected_path
        assert derived_dir.exists()
        assert derived_dir.is_dir()
    
    def test_create_derived_problem_directory_parent_not_exists(self, directory_manager):
        """Test derived problem directory creation when parent doesn't exist."""
        with pytest.raises(ValueError) as exc_info:
            directory_manager.create_derived_problem_directory("nonexistent", "mcq_single")
        
        assert "Parent problem does not exist: nonexistent" in str(exc_info.value)
    
    def test_create_variant_problem_directory_success(self, directory_manager, temp_repo_path):
        """Test successful variant problem directory creation."""
        # Create parent problem first
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        
        variant_dir = directory_manager.create_variant_problem_directory("phy_001", 1)
        
        expected_path = temp_repo_path / "variants" / "phy_001_var_001"
        assert variant_dir == expected_path
        assert variant_dir.exists()
        assert variant_dir.is_dir()
    
    def test_create_variant_problem_directory_with_derived_parent(self, directory_manager, temp_repo_path):
        """Test variant problem directory creation with derived problem as parent."""
        # Create canonical parent first
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        
        # Create derived parent
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        
        # Should work with derived parent
        variant_dir = directory_manager.create_variant_problem_directory("phy_001_mcq_single", 1)
        
        expected_path = temp_repo_path / "variants" / "phy_001_mcq_single_var_001"
        assert variant_dir == expected_path
        assert variant_dir.exists()
    
    def test_get_next_variant_number_no_existing_variants(self, directory_manager, temp_repo_path):
        """Test getting next variant number when no variants exist."""
        next_number = directory_manager.get_next_variant_number("phy_001")
        
        assert next_number == 1
    
    def test_get_next_variant_number_with_existing_variants(self, directory_manager, temp_repo_path):
        """Test getting next variant number with existing variants."""
        # Create variants directory
        variants_dir = temp_repo_path / "variants"
        variants_dir.mkdir(parents=True)
        
        # Create existing variants
        (variants_dir / "phy_001_var_001").mkdir()
        (variants_dir / "phy_001_var_003").mkdir()  # Gap in numbering
        
        next_number = directory_manager.get_next_variant_number("phy_001")
        
        assert next_number == 4  # Should be max + 1
    
    def test_get_next_variant_number_no_variants_directory(self, directory_manager):
        """Test getting next variant number when variants directory doesn't exist."""
        next_number = directory_manager.get_next_variant_number("phy_001")
        
        assert next_number == 1
    
    def test_validate_problem_id_valid_ids(self, directory_manager):
        """Test problem ID validation with valid IDs."""
        valid_ids = ["phy_001", "chem_123", "math_abc", "bio_test_001"]
        
        for problem_id in valid_ids:
            # Should not raise exception
            directory_manager._validate_problem_id(problem_id)
    
    def test_validate_problem_id_invalid_ids(self, directory_manager):
        """Test problem ID validation with invalid IDs."""
        invalid_ids = [
            ("", "cannot be empty"),
            ("invalid", "must include subject prefix"),
            ("phy@001", "invalid characters"),
            ("phy-001", "invalid characters"),
            ("phy 001", "invalid characters")
        ]
        
        for problem_id, expected_error in invalid_ids:
            with pytest.raises(ValueError) as exc_info:
                directory_manager._validate_problem_id(problem_id)
            assert expected_error in str(exc_info.value)
    
    def test_validate_parent_exists_canonical_parent(self, directory_manager, temp_repo_path):
        """Test parent validation with canonical parent."""
        # Create canonical parent
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        
        # Should not raise exception
        directory_manager._validate_parent_exists("phy_001")
    
    def test_validate_parent_exists_derived_parent(self, directory_manager, temp_repo_path):
        """Test parent validation with derived parent."""
        # Create derived parent
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        
        # Should not raise exception when check_derived=True
        directory_manager._validate_parent_exists("phy_001_mcq_single", check_derived=True)
    
    def test_validate_parent_exists_nonexistent_parent(self, directory_manager):
        """Test parent validation with nonexistent parent."""
        with pytest.raises(ValueError) as exc_info:
            directory_manager._validate_parent_exists("nonexistent")
        
        assert "Parent problem does not exist: nonexistent" in str(exc_info.value)
    
    def test_create_initial_config_creates_file(self, directory_manager, temp_repo_path):
        """Test that initial config file is created."""
        maya_dir = temp_repo_path / ".maya"
        maya_dir.mkdir(parents=True)
        
        directory_manager._create_initial_config()
        
        config_file = maya_dir / "config.yaml"
        assert config_file.exists()
        
        # Verify content
        content = config_file.read_text()
        assert "repository:" in content
        assert "generation:" in content
        assert "templates:" in content
    
    def test_create_initial_config_skips_existing_file(self, directory_manager, temp_repo_path):
        """Test that initial config creation skips existing file."""
        maya_dir = temp_repo_path / ".maya"
        maya_dir.mkdir(parents=True)
        config_file = maya_dir / "config.yaml"
        
        # Create existing config
        existing_content = "existing: config"
        config_file.write_text(existing_content)
        
        directory_manager._create_initial_config()
        
        # Should not overwrite existing file
        assert config_file.read_text() == existing_content
    
    def test_create_initial_readme_creates_file(self, directory_manager, temp_repo_path):
        """Test that initial README file is created."""
        directory_manager._create_initial_readme()
        
        readme_file = temp_repo_path / "README.md"
        assert readme_file.exists()
        
        # Verify content
        content = readme_file.read_text()
        assert "Maya Problem Repository" in content
        assert "canonical/" in content
        assert "derived/" in content
    
    def test_create_initial_gitignore_creates_file(self, directory_manager, temp_repo_path):
        """Test that initial .gitignore file is created."""
        directory_manager._create_initial_gitignore()
        
        gitignore_file = temp_repo_path / ".gitignore"
        assert gitignore_file.exists()
        
        # Verify content
        content = gitignore_file.read_text()
        assert "*.pyc" in content
        assert "*.aux" in content
        assert ".maya/cache/" in content


class TestGitDirectoryValidator:
    """Test cases for GitDirectoryValidator class."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def validator(self, temp_repo_path):
        """Create a GitDirectoryValidator instance."""
        return GitDirectoryValidator(temp_repo_path)
    
    def test_validate_repository_structure_valid_repo(self, validator, temp_repo_path):
        """Test repository structure validation with valid repository."""
        # Create Git repository structure
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / "derived").mkdir()
        (temp_repo_path / "variants").mkdir()
        maya_dir = temp_repo_path / ".maya"
        maya_dir.mkdir()
        (maya_dir / "templates").mkdir()
        (maya_dir / "hooks").mkdir()
        (maya_dir / "config.yaml").write_text("test config")
        
        is_valid, errors = validator.validate_repository_structure()
        
        assert is_valid is True
        assert len(errors) == 0
    
    def test_validate_repository_structure_not_git_repo(self, validator):
        """Test repository structure validation when not a Git repository."""
        is_valid, errors = validator.validate_repository_structure()
        
        assert is_valid is False
        assert any("Not a Git repository" in error for error in errors)
    
    def test_validate_repository_structure_missing_directories(self, validator, temp_repo_path):
        """Test repository structure validation with missing directories."""
        # Create only .git directory
        (temp_repo_path / ".git").mkdir()
        
        is_valid, errors = validator.validate_repository_structure()
        
        assert is_valid is False
        assert any("Missing required directory: canonical" in error for error in errors)
        assert any("Missing required directory: derived" in error for error in errors)
        assert any("Missing required directory: variants" in error for error in errors)
        assert any("Missing required directory: .maya" in error for error in errors)
    
    def test_validate_repository_structure_missing_config(self, validator, temp_repo_path):
        """Test repository structure validation with missing config file."""
        # Create all directories but no config file
        (temp_repo_path / ".git").mkdir()
        (temp_repo_path / "canonical").mkdir()
        (temp_repo_path / "derived").mkdir()
        (temp_repo_path / "variants").mkdir()
        maya_dir = temp_repo_path / ".maya"
        maya_dir.mkdir()
        (maya_dir / "templates").mkdir()
        (maya_dir / "hooks").mkdir()
        
        is_valid, errors = validator.validate_repository_structure()
        
        assert is_valid is False
        assert any("Missing Maya configuration file" in error for error in errors)
    
    def test_validate_problem_directories_valid_problems(self, validator, temp_repo_path):
        """Test problem directory validation with valid problems."""
        # Create canonical problem
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        (canonical_dir / "metadata.yaml").write_text("problem_id: phy_001")
        (canonical_dir / "problem.tex").write_text("problem content")
        
        with patch('maya.core.git_schemas.GitProblemValidator.validate_problem_directory') as mock_validate:
            mock_validate.return_value = (True, [])
            
            validation_results = validator.validate_problem_directories()
            
            assert len(validation_results) == 0  # No errors
    
    def test_validate_problem_directories_invalid_problems(self, validator, temp_repo_path):
        """Test problem directory validation with invalid problems."""
        # Create canonical problem
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        
        with patch('maya.core.git_schemas.GitProblemValidator.validate_problem_directory') as mock_validate:
            mock_validate.return_value = (False, ["Missing metadata.yaml"])
            
            validation_results = validator.validate_problem_directories()
            
            assert len(validation_results) == 1
            assert str(canonical_dir) in validation_results
            assert "Missing metadata.yaml" in validation_results[str(canonical_dir)]
    
    def test_find_orphaned_problems_no_orphans(self, validator, temp_repo_path):
        """Test finding orphaned problems when none exist."""
        # Create canonical problem
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        
        # Create derived problem with valid parent
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        
        orphaned = validator.find_orphaned_problems()
        
        assert len(orphaned) == 0
    
    def test_find_orphaned_problems_orphaned_derived(self, validator, temp_repo_path):
        """Test finding orphaned derived problems."""
        # Create derived problem without parent
        derived_dir = temp_repo_path / "derived" / "nonexistent_001_mcq_single"
        derived_dir.mkdir(parents=True)
        
        orphaned = validator.find_orphaned_problems()
        
        assert len(orphaned) == 1
        assert str(derived_dir) in orphaned
    
    def test_find_orphaned_problems_orphaned_variant(self, validator, temp_repo_path):
        """Test finding orphaned variant problems."""
        # Create variant problem without parent
        variant_dir = temp_repo_path / "variants" / "nonexistent_001_var_001"
        variant_dir.mkdir(parents=True)
        
        orphaned = validator.find_orphaned_problems()
        
        assert len(orphaned) == 1
        assert str(variant_dir) in orphaned
    
    def test_cleanup_empty_directories_removes_empty_dirs(self, validator, temp_repo_path):
        """Test cleanup of empty directories."""
        # Create empty directories
        empty_canonical = temp_repo_path / "canonical" / "empty_dir"
        empty_canonical.mkdir(parents=True)
        
        empty_derived = temp_repo_path / "derived" / "empty_dir"
        empty_derived.mkdir(parents=True)
        
        removed = validator.cleanup_empty_directories()
        
        assert len(removed) == 2
        assert not empty_canonical.exists()
        assert not empty_derived.exists()
    
    def test_cleanup_empty_directories_preserves_non_empty(self, validator, temp_repo_path):
        """Test cleanup preserves non-empty directories."""
        # Create non-empty directory
        non_empty_dir = temp_repo_path / "canonical" / "phy_001"
        non_empty_dir.mkdir(parents=True)
        (non_empty_dir / "metadata.yaml").write_text("content")
        
        removed = validator.cleanup_empty_directories()
        
        assert str(non_empty_dir) not in removed
        assert non_empty_dir.exists()


class TestGitDirectoryUtils:
    """Test cases for GitDirectoryUtils class."""
    
    def test_get_problem_type_from_path_canonical(self):
        """Test problem type detection for canonical problems."""
        path = Path("/repo/canonical/phy_001")
        problem_type = GitDirectoryUtils.get_problem_type_from_path(path)
        
        assert problem_type == "canonical"
    
    def test_get_problem_type_from_path_derived(self):
        """Test problem type detection for derived problems."""
        path = Path("/repo/derived/phy_001_mcq_single")
        problem_type = GitDirectoryUtils.get_problem_type_from_path(path)
        
        assert problem_type == "derived"
    
    def test_get_problem_type_from_path_variant(self):
        """Test problem type detection for variant problems."""
        path = Path("/repo/variants/phy_001_var_001")
        problem_type = GitDirectoryUtils.get_problem_type_from_path(path)
        
        assert problem_type == "variant"
    
    def test_get_problem_type_from_path_unknown(self):
        """Test problem type detection for unknown paths."""
        path = Path("/repo/other/phy_001")
        problem_type = GitDirectoryUtils.get_problem_type_from_path(path)
        
        assert problem_type == "unknown"
    
    def test_extract_parent_id_from_derived_valid(self):
        """Test parent ID extraction from valid derived problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_derived("phy_001_mcq_single")
        
        assert parent_id == "phy_001"
    
    def test_extract_parent_id_from_derived_complex(self):
        """Test parent ID extraction from complex derived problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_derived("phy_complex_001_mcq_single")
        
        assert parent_id == "phy_complex_001"
    
    def test_extract_parent_id_from_derived_invalid(self):
        """Test parent ID extraction from invalid derived problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_derived("invalid")
        
        assert parent_id is None
        
        parent_id = GitDirectoryUtils.extract_parent_id_from_derived("phy_001")
        
        assert parent_id is None
    
    def test_extract_parent_id_from_variant_valid(self):
        """Test parent ID extraction from valid variant problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_variant("phy_001_var_001")
        
        assert parent_id == "phy_001"
    
    def test_extract_parent_id_from_variant_complex(self):
        """Test parent ID extraction from complex variant problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_variant("phy_complex_001_mcq_single_var_001")
        
        assert parent_id == "phy_complex_001_mcq_single"
    
    def test_extract_parent_id_from_variant_invalid(self):
        """Test parent ID extraction from invalid variant problem name."""
        parent_id = GitDirectoryUtils.extract_parent_id_from_variant("invalid")
        
        assert parent_id is None
    
    def test_extract_variant_number_from_name_valid(self):
        """Test variant number extraction from valid variant name."""
        variant_number = GitDirectoryUtils.extract_variant_number_from_name("phy_001_var_001")
        
        assert variant_number == 1
        
        variant_number = GitDirectoryUtils.extract_variant_number_from_name("phy_001_var_042")
        
        assert variant_number == 42
    
    def test_extract_variant_number_from_name_invalid(self):
        """Test variant number extraction from invalid variant name."""
        variant_number = GitDirectoryUtils.extract_variant_number_from_name("invalid")
        
        assert variant_number is None
        
        variant_number = GitDirectoryUtils.extract_variant_number_from_name("phy_001_var_abc")
        
        assert variant_number is None
    
    def test_list_problems_by_type(self, temp_repo_path):
        """Test listing problems organized by type."""
        # Create problem directories
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        
        variant_dir = temp_repo_path / "variants" / "phy_001_var_001"
        variant_dir.mkdir(parents=True)
        
        problems = GitDirectoryUtils.list_problems_by_type(temp_repo_path)
        
        assert len(problems["canonical"]) == 1
        assert len(problems["derived"]) == 1
        assert len(problems["variant"]) == 1
        assert canonical_dir in problems["canonical"]
        assert derived_dir in problems["derived"]
        assert variant_dir in problems["variant"]
    
    def test_get_problem_relationships(self, temp_repo_path):
        """Test building problem relationship map."""
        # Create canonical problem
        canonical_dir = temp_repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)
        
        # Create derived problem
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        
        # Create variant problem
        variant_dir = temp_repo_path / "variants" / "phy_001_var_001"
        variant_dir.mkdir(parents=True)
        
        relationships = GitDirectoryUtils.get_problem_relationships(temp_repo_path)
        
        assert "phy_001" in relationships
        assert "phy_001_mcq_single" in relationships["phy_001"]["derived"]
        assert "phy_001_var_001" in relationships["phy_001"]["variants"]
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    def test_move_problem_directory(self, temp_repo_path):
        """Test moving problem directory to new location."""
        # Create source directory with content
        source_dir = temp_repo_path / "source" / "phy_001"
        source_dir.mkdir(parents=True)
        (source_dir / "metadata.yaml").write_text("test content")
        
        # Create target parent directory
        target_parent = temp_repo_path / "target"
        target_parent.mkdir()
        target_dir = target_parent / "phy_001"
        
        GitDirectoryUtils.move_problem_directory(source_dir, target_dir)
        
        # Verify move
        assert not source_dir.exists()
        assert target_dir.exists()
        assert (target_dir / "metadata.yaml").exists()
        assert (target_dir / "metadata.yaml").read_text() == "test content"