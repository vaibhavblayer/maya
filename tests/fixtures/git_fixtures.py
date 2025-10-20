"""
Git-related test fixtures for Maya test suite.
"""

import pytest
import subprocess
from pathlib import Path
from typing import Generator
from maya.core.storage.git_repository import GitRepository
from maya.core.storage.git_problem_repository import GitProblemRepository


@pytest.fixture
def git_repository(temp_directory: Path) -> Generator[GitRepository, None, None]:
    """Provide a Git repository for testing."""
    # Initialize git repository
    subprocess.run(['git', 'init'], cwd=temp_directory, check=True, capture_output=True)
    subprocess.run(['git', 'config', 'user.name', 'Test User'], cwd=temp_directory, check=True)
    subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=temp_directory, check=True)
    
    repo = GitRepository(temp_directory)
    yield repo


@pytest.fixture
def git_problem_repository(git_repository: GitRepository) -> Generator[GitProblemRepository, None, None]:
    """Provide a Git problem repository for testing."""
    problem_repo = GitProblemRepository(git_repository)
    yield problem_repo


@pytest.fixture
def sample_git_repo(temp_directory: Path) -> Generator[Path, None, None]:
    """Provide a sample Git repository with Maya structure."""
    # Initialize git repository
    subprocess.run(['git', 'init'], cwd=temp_directory, check=True, capture_output=True)
    subprocess.run(['git', 'config', 'user.name', 'Test User'], cwd=temp_directory, check=True)
    subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=temp_directory, check=True)
    
    # Create Maya directory structure
    (temp_directory / '.maya').mkdir()
    (temp_directory / 'canonical').mkdir()
    (temp_directory / 'derived').mkdir()
    (temp_directory / 'variants').mkdir()
    
    # Create basic config
    config_content = """
project:
  name: test-project
  version: 1.0.0

storage:
  type: git
  path: .
"""
    (temp_directory / '.maya' / 'config.yaml').write_text(config_content)
    
    # Initial commit
    subprocess.run(['git', 'add', '.'], cwd=temp_directory, check=True)
    subprocess.run(['git', 'commit', '-m', 'Initial Maya project setup'], 
                  cwd=temp_directory, check=True, capture_output=True)
    
    yield temp_directory