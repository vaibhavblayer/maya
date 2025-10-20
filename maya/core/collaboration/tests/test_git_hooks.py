"""
Tests for the Git hooks classes.

This module tests Git hook functionality for Maya problem validation
and collaboration features.
"""

import pytest
import yaml
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
import subprocess

from maya.core.collaboration.git_hooks import (
    ValidationError, ProblemValidator, GitHookManager
)


class TestValidationError:
    """Test ValidationError dataclass."""
    
    def test_validation_error_creation(self):
        """Test ValidationError creation."""
        error = ValidationError(
            file_path="test.yaml",
            error_type="missing_field",
            message="Required field missing",
            line_number=5
        )
        
        assert error.file_path == "test.yaml"
        assert error.error_type == "missing_field"
        assert error.message == "Required field missing"
        assert error.line_number == 5


class TestProblemValidator:
    """Test ProblemValidator class."""
    
    @pytest.fixture
    def temp_repo_path(self, tmp_path):
        """Create temporary repository path."""
        return tmp_path / "test_repo"
    
    @pytest.fixture
    def validator(self, temp_repo_path):
        """Create ProblemValidator instance."""
        temp_repo_path.mkdir(parents=True, exist_ok=True)
        return ProblemValidator(temp_repo_path)
    
    @pytest.fixture
    def sample_metadata(self):
        """Sample valid metadata."""
        return {
            'problem_id': 'phy_001',
            'type': 'canonical',
            'created_at': '2024-01-15T10:30:00Z',
            'difficulty': 3,
            'tags': ['physics', 'mechanics']
        }
    
    def test_initialization(self, temp_repo_path):
        """Test ProblemValidator initialization."""
        validator = ProblemValidator(temp_repo_path)
        
        assert validator.repo_path == temp_repo_path
        assert validator.maya_config_path == temp_repo_path / ".maya" / "config.yaml"
        assert isinstance(validator.config, dict)
    
    def test_load_config_success(self, temp_repo_path):
        """Test successful config loading."""
        config_dir = temp_repo_path / ".maya"
        config_dir.mkdir(parents=True, exist_ok=True)
        config_file = config_dir / "config.yaml"
        
        config_data = {'project_name': 'test', 'version': '1.0'}
        with open(config_file, 'w') as f:
            yaml.dump(config_data, f)
        
        validator = ProblemValidator(temp_repo_path)
        assert validator.config == config_data
    
    def test_load_config_missing_file(self, temp_repo_path):
        """Test config loading with missing file."""
        validator = ProblemValidator(temp_repo_path)
        assert validator.config == {}
    
    def test_load_config_invalid_yaml(self, temp_repo_path):
        """Test config loading with invalid YAML."""
        config_dir = temp_repo_path / ".maya"
        config_dir.mkdir(parents=True, exist_ok=True)
        config_file = config_dir / "config.yaml"
        
        with open(config_file, 'w') as f:
            f.write("invalid: yaml: content:")
        
        validator = ProblemValidator(temp_repo_path)
        assert validator.config == {}
    
    def test_validate_metadata_yaml_success(self, validator, sample_metadata):
        """Test successful metadata validation."""
        yaml_content = yaml.dump(sample_metadata)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 0
    
    def test_validate_metadata_yaml_missing_required_fields(self, validator):
        """Test metadata validation with missing required fields."""
        incomplete_metadata = {'problem_id': 'phy_001'}  # Missing type and created_at
        yaml_content = yaml.dump(incomplete_metadata)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 2  # Missing 'type' and 'created_at'
            error_types = [error.error_type for error in errors]
            assert 'missing_field' in error_types
    
    def test_validate_metadata_yaml_invalid_problem_id(self, validator, sample_metadata):
        """Test metadata validation with invalid problem ID."""
        sample_metadata['problem_id'] = 'invalid-id-with-dashes!'
        yaml_content = yaml.dump(sample_metadata)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'invalid_format'
            assert 'problem_id' in errors[0].message
    
    def test_validate_metadata_yaml_invalid_type(self, validator, sample_metadata):
        """Test metadata validation with invalid type."""
        sample_metadata['type'] = 'invalid_type'
        yaml_content = yaml.dump(sample_metadata)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'invalid_value'
            assert 'type must be one of' in errors[0].message
    
    def test_validate_metadata_yaml_invalid_difficulty(self, validator, sample_metadata):
        """Test metadata validation with invalid difficulty."""
        sample_metadata['difficulty'] = 6  # Out of range
        yaml_content = yaml.dump(sample_metadata)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'invalid_value'
            assert 'difficulty must be an integer between 1 and 5' in errors[0].message
    
    def test_validate_metadata_yaml_invalid_tags(self, validator, sample_metadata):
        """Test metadata validation with invalid tags."""
        sample_metadata['tags'] = 'not_a_list'
        yaml_content = yaml.dump(sample_metadata)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'invalid_type'
            assert 'tags must be a list' in errors[0].message
    
    def test_validate_metadata_yaml_syntax_error(self, validator):
        """Test metadata validation with YAML syntax error."""
        invalid_yaml = "invalid: yaml: content:"
        
        with patch('builtins.open', mock_open(read_data=invalid_yaml)):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'yaml_syntax'
    
    def test_validate_metadata_yaml_file_error(self, validator):
        """Test metadata validation with file read error."""
        with patch('builtins.open', side_effect=Exception("File not found")):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'file_error'
    
    def test_validate_metadata_yaml_not_dict(self, validator):
        """Test metadata validation when YAML is not a dictionary."""
        yaml_content = "- item1\n- item2"  # List instead of dict
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_metadata_yaml(Path('metadata.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'structure'
    
    def test_validate_parent_yaml_success(self, validator):
        """Test successful parent.yaml validation."""
        parent_data = {
            'parent_id': 'phy_001',
            'relationship_type': 'derived',
            'derived_type': 'mcq_single'
        }
        yaml_content = yaml.dump(parent_data)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_parent_yaml(Path('parent.yaml'))
            
            assert len(errors) == 0
    
    def test_validate_parent_yaml_missing_fields(self, validator):
        """Test parent.yaml validation with missing required fields."""
        incomplete_parent = {'parent_id': 'phy_001'}  # Missing relationship_type
        yaml_content = yaml.dump(incomplete_parent)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_parent_yaml(Path('parent.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'missing_field'
            assert 'relationship_type' in errors[0].message
    
    def test_validate_parent_yaml_invalid_relationship_type(self, validator):
        """Test parent.yaml validation with invalid relationship type."""
        parent_data = {
            'parent_id': 'phy_001',
            'relationship_type': 'invalid_type'
        }
        yaml_content = yaml.dump(parent_data)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_parent_yaml(Path('parent.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'invalid_value'
    
    def test_validate_parent_yaml_derived_missing_type(self, validator):
        """Test parent.yaml validation for derived problem missing derived_type."""
        parent_data = {
            'parent_id': 'phy_001',
            'relationship_type': 'derived'
            # Missing derived_type
        }
        yaml_content = yaml.dump(parent_data)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_parent_yaml(Path('parent.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'missing_field'
            assert 'derived_type' in errors[0].message
    
    def test_validate_parent_yaml_variant_missing_strategy(self, validator):
        """Test parent.yaml validation for variant problem missing variant_strategy."""
        parent_data = {
            'parent_id': 'phy_001',
            'relationship_type': 'variant'
            # Missing variant_strategy
        }
        yaml_content = yaml.dump(parent_data)
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            errors = validator.validate_parent_yaml(Path('parent.yaml'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'missing_field'
            assert 'variant_strategy' in errors[0].message
    
    def test_validate_latex_file_success(self, validator):
        """Test successful LaTeX file validation."""
        latex_content = """\\documentclass{article}
\\begin{document}
Hello world!
\\end{document}"""
        
        with patch('builtins.open', mock_open(read_data=latex_content)):
            errors = validator.validate_latex_file(Path('problem.tex'))
            
            assert len(errors) == 0
    
    def test_validate_latex_file_missing_document_structure(self, validator):
        """Test LaTeX validation with missing document structure."""
        latex_content = "Just some text without document structure"
        
        with patch('builtins.open', mock_open(read_data=latex_content)):
            errors = validator.validate_latex_file(Path('problem.tex'))
            
            assert len(errors) == 2  # Missing begin and end document
            error_messages = [error.message for error in errors]
            assert any('missing \\begin{document}' in msg for msg in error_messages)
            assert any('missing \\end{document}' in msg for msg in error_messages)
    
    def test_validate_latex_file_unbalanced_braces(self, validator):
        """Test LaTeX validation with unbalanced braces."""
        latex_content = """\\documentclass{article}
\\begin{document}
\\textbf{unbalanced braces
\\end{document}"""
        
        with patch('builtins.open', mock_open(read_data=latex_content)):
            errors = validator.validate_latex_file(Path('problem.tex'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'latex_syntax'
            assert 'Unbalanced braces' in errors[0].message
    
    def test_validate_latex_file_unmatched_environment(self, validator):
        """Test LaTeX validation with unmatched environment."""
        latex_content = """\\documentclass{article}
\\begin{document}
\\begin{equation}
E = mc^2
\\end{align}
\\end{document}"""
        
        with patch('builtins.open', mock_open(read_data=latex_content)):
            errors = validator.validate_latex_file(Path('problem.tex'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'latex_syntax'
            assert 'Environment mismatch' in errors[0].message
    
    def test_validate_latex_file_unclosed_environment(self, validator):
        """Test LaTeX validation with unclosed environment."""
        latex_content = """\\documentclass{article}
\\begin{document}
\\begin{equation}
E = mc^2
\\end{document}"""
        
        with patch('builtins.open', mock_open(read_data=latex_content)):
            errors = validator.validate_latex_file(Path('problem.tex'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'latex_syntax'
            assert 'Unclosed environment' in errors[0].message
    
    def test_validate_latex_file_read_error(self, validator):
        """Test LaTeX validation with file read error."""
        with patch('builtins.open', side_effect=Exception("File not found")):
            errors = validator.validate_latex_file(Path('problem.tex'))
            
            assert len(errors) == 1
            assert errors[0].error_type == 'file_error'
    
    def test_validate_directory_structure_success(self, validator, tmp_path):
        """Test successful directory structure validation."""
        problem_dir = tmp_path / "canonical" / "phy_001"
        problem_dir.mkdir(parents=True)
        
        # Create required files
        (problem_dir / "metadata.yaml").touch()
        (problem_dir / "problem.tex").touch()
        
        errors = validator.validate_directory_structure(problem_dir)
        assert len(errors) == 0
    
    def test_validate_directory_structure_missing_directory(self, validator, tmp_path):
        """Test directory structure validation with missing directory."""
        nonexistent_dir = tmp_path / "nonexistent"
        
        errors = validator.validate_directory_structure(nonexistent_dir)
        
        assert len(errors) == 1
        assert errors[0].error_type == 'missing_directory'
    
    def test_validate_directory_structure_missing_files(self, validator, tmp_path):
        """Test directory structure validation with missing required files."""
        problem_dir = tmp_path / "canonical" / "phy_001"
        problem_dir.mkdir(parents=True)
        # Don't create required files
        
        errors = validator.validate_directory_structure(problem_dir)
        
        assert len(errors) == 2  # Missing metadata.yaml and problem.tex
        error_types = [error.error_type for error in errors]
        assert 'missing_file' in error_types
    
    def test_validate_directory_structure_derived_missing_parent(self, validator, tmp_path):
        """Test directory structure validation for derived problem missing parent.yaml."""
        problem_dir = tmp_path / "derived" / "phy_001_mcq_single"
        problem_dir.mkdir(parents=True)
        
        # Create required files but not parent.yaml
        (problem_dir / "metadata.yaml").touch()
        (problem_dir / "problem.tex").touch()
        
        errors = validator.validate_directory_structure(problem_dir)
        
        assert len(errors) == 1
        assert errors[0].error_type == 'missing_file'
        assert 'parent.yaml' in errors[0].message
    
    def test_validate_problem_files_success(self, validator, tmp_path):
        """Test successful problem files validation."""
        # Create test files
        problem_dir = tmp_path / "canonical" / "phy_001"
        problem_dir.mkdir(parents=True)
        
        metadata_file = problem_dir / "metadata.yaml"
        problem_file = problem_dir / "problem.tex"
        
        # Create valid content
        metadata_content = yaml.dump({
            'problem_id': 'phy_001',
            'type': 'canonical',
            'created_at': '2024-01-15T10:30:00Z'
        })
        
        latex_content = """\\documentclass{article}
\\begin{document}
Test problem
\\end{document}"""
        
        with open(metadata_file, 'w') as f:
            f.write(metadata_content)
        
        with open(problem_file, 'w') as f:
            f.write(latex_content)
        
        file_paths = [str(metadata_file), str(problem_file)]
        errors = validator.validate_problem_files(file_paths)
        
        assert len(errors) == 0
    
    def test_validate_problem_files_skip_non_maya_files(self, validator):
        """Test problem files validation skipping non-Maya files."""
        file_paths = [
            'README.md',
            'src/main.py',
            'canonical/phy_001/metadata.yaml'
        ]
        
        # Mock the validation methods to return no errors
        with patch.object(validator, 'validate_directory_structure', return_value=[]):
            with patch.object(validator, 'validate_metadata_yaml', return_value=[]):
                
                errors = validator.validate_problem_files(file_paths)
                
                # Should only process the Maya file
                assert len(errors) == 0


class TestGitHookManager:
    """Test GitHookManager class."""
    
    @pytest.fixture
    def temp_repo_path(self, tmp_path):
        """Create temporary repository path."""
        repo_path = tmp_path / "test_repo"
        repo_path.mkdir(parents=True)
        
        # Create .git directory
        git_dir = repo_path / ".git"
        git_dir.mkdir()
        
        return repo_path
    
    @pytest.fixture
    def hook_manager(self, temp_repo_path):
        """Create GitHookManager instance."""
        return GitHookManager(temp_repo_path)
    
    def test_initialization(self, temp_repo_path):
        """Test GitHookManager initialization."""
        manager = GitHookManager(temp_repo_path)
        
        assert manager.repo_path == temp_repo_path
        assert manager.hooks_dir == temp_repo_path / ".git" / "hooks"
        assert isinstance(manager.validator, ProblemValidator)
    
    def test_install_hooks_success(self, hook_manager):
        """Test successful hook installation."""
        hook_manager.install_hooks()
        
        # Check that hook files were created
        pre_commit_hook = hook_manager.hooks_dir / "pre-commit"
        commit_msg_hook = hook_manager.hooks_dir / "commit-msg"
        
        assert pre_commit_hook.exists()
        assert commit_msg_hook.exists()
        
        # Check that hooks are executable
        assert pre_commit_hook.stat().st_mode & 0o111  # Has execute permission
        assert commit_msg_hook.stat().st_mode & 0o111
    
    def test_install_hooks_creates_directory(self, temp_repo_path):
        """Test hook installation creates hooks directory if missing."""
        # Remove hooks directory
        hooks_dir = temp_repo_path / ".git" / "hooks"
        if hooks_dir.exists():
            hooks_dir.rmdir()
        
        manager = GitHookManager(temp_repo_path)
        manager.install_hooks()
        
        assert hooks_dir.exists()
    
    def test_uninstall_hooks_success(self, hook_manager):
        """Test successful hook uninstallation."""
        # First install hooks
        hook_manager.install_hooks()
        
        pre_commit_hook = hook_manager.hooks_dir / "pre-commit"
        commit_msg_hook = hook_manager.hooks_dir / "commit-msg"
        
        assert pre_commit_hook.exists()
        assert commit_msg_hook.exists()
        
        # Then uninstall
        hook_manager.uninstall_hooks()
        
        assert not pre_commit_hook.exists()
        assert not commit_msg_hook.exists()
    
    def test_uninstall_hooks_missing_files(self, hook_manager):
        """Test hook uninstallation when hooks don't exist."""
        # Should not raise error even if hooks don't exist
        hook_manager.uninstall_hooks()
    
    def test_validate_staged_files_success(self, hook_manager):
        """Test successful staged files validation."""
        mock_result = Mock()
        mock_result.stdout = "canonical/phy_001/metadata.yaml\ncanonical/phy_001/problem.tex"
        mock_result.returncode = 0
        
        with patch('subprocess.run', return_value=mock_result):
            with patch.object(hook_manager.validator, 'validate_problem_files', return_value=[]):
                
                is_valid, errors = hook_manager.validate_staged_files()
                
                assert is_valid is True
                assert len(errors) == 0
    
    def test_validate_staged_files_with_errors(self, hook_manager):
        """Test staged files validation with validation errors."""
        mock_result = Mock()
        mock_result.stdout = "canonical/phy_001/metadata.yaml"
        mock_result.returncode = 0
        
        validation_errors = [
            ValidationError(
                file_path="canonical/phy_001/metadata.yaml",
                error_type="missing_field",
                message="Required field missing"
            )
        ]
        
        with patch('subprocess.run', return_value=mock_result):
            with patch.object(hook_manager.validator, 'validate_problem_files', return_value=validation_errors):
                
                is_valid, errors = hook_manager.validate_staged_files()
                
                assert is_valid is False
                assert len(errors) == 1
                assert errors[0].error_type == "missing_field"
    
    def test_validate_staged_files_no_staged_files(self, hook_manager):
        """Test staged files validation with no staged files."""
        mock_result = Mock()
        mock_result.stdout = ""
        mock_result.returncode = 0
        
        with patch('subprocess.run', return_value=mock_result):
            is_valid, errors = hook_manager.validate_staged_files()
            
            assert is_valid is True
            assert len(errors) == 0
    
    def test_validate_staged_files_git_error(self, hook_manager):
        """Test staged files validation with Git error."""
        with patch('subprocess.run', side_effect=subprocess.CalledProcessError(1, 'git')):
            is_valid, errors = hook_manager.validate_staged_files()
            
            assert is_valid is False
            assert len(errors) == 1
            assert errors[0].error_type == "git_error"
    
    def test_validate_staged_files_system_error(self, hook_manager):
        """Test staged files validation with system error."""
        mock_result = Mock()
        mock_result.stdout = "file.yaml"
        
        with patch('subprocess.run', return_value=mock_result):
            with patch.object(hook_manager.validator, 'validate_problem_files', side_effect=Exception("System error")):
                
                is_valid, errors = hook_manager.validate_staged_files()
                
                assert is_valid is False
                assert len(errors) == 1
                assert errors[0].error_type == "system_error"
    
    def test_pre_commit_hook_content(self, hook_manager):
        """Test pre-commit hook content is correct."""
        hook_manager.install_hooks()
        
        pre_commit_hook = hook_manager.hooks_dir / "pre-commit"
        content = pre_commit_hook.read_text()
        
        # Check that hook contains expected elements
        assert "#!/usr/bin/env python3" in content
        assert "Maya pre-commit hook" in content
        assert "git diff --cached --name-only" in content
        assert "maya.core.git_hooks" in content
        assert "validate_problem_files" in content
    
    def test_commit_msg_hook_content(self, hook_manager):
        """Test commit-msg hook content is correct."""
        hook_manager.install_hooks()
        
        commit_msg_hook = hook_manager.hooks_dir / "commit-msg"
        content = commit_msg_hook.read_text()
        
        # Check that hook contains expected elements
        assert "#!/usr/bin/env python3" in content
        assert "Maya commit-msg hook" in content
        assert "validate_commit_message" in content
        assert "feat|fix|docs|style|refactor|test|chore" in content
    
    def test_hook_integration(self, hook_manager):
        """Test complete hook workflow integration."""
        # Install hooks
        hook_manager.install_hooks()
        
        # Simulate staged files with validation
        mock_result = Mock()
        mock_result.stdout = "canonical/phy_001/metadata.yaml"
        
        with patch('subprocess.run', return_value=mock_result):
            with patch.object(hook_manager.validator, 'validate_problem_files') as mock_validate:
                mock_validate.return_value = []  # No errors
                
                is_valid, errors = hook_manager.validate_staged_files()
                
                assert is_valid is True
                assert len(errors) == 0
                mock_validate.assert_called_once()
                
                # Check that the right files were passed to validator
                call_args = mock_validate.call_args[0][0]
                assert "canonical/phy_001/metadata.yaml" in call_args