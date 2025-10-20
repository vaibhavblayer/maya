from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Iterable
from unittest.mock import Mock, patch

import pytest
from click.testing import CliRunner

from maya.cli.main import cli
from maya.core.storage.git_integration import GitRepository
from maya.core.storage.git_problem_repository import GitProblemRepository

# Import shared fixtures
from tests.fixtures import *


@pytest.fixture
def temp_repo_path():
    """Create a temporary directory for Git repository testing."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def git_repo(temp_repo_path):
    """Create a GitRepository instance with mocked dependencies."""
    with patch('maya.core.git_integration.GitLFS') as mock_lfs, \
         patch('maya.core.git_integration.GitSparse') as mock_sparse, \
         patch('maya.core.git_integration.GitSearchIndex') as mock_search, \
         patch('maya.core.git_integration.GitPerformanceOptimizer') as mock_perf:
        
        mock_lfs.return_value.is_lfs_available.return_value = False
        mock_lfs.return_value.auto_setup_for_maya = Mock()
        mock_sparse.return_value.get_sparse_status.return_value = {}
        mock_search.return_value.get_index_stats.return_value = {}
        mock_perf.return_value._apply_git_config_optimizations = Mock()
        
        repo = GitRepository(temp_repo_path)
        return repo


@pytest.fixture
def problem_repo(git_repo):
    """Create a GitProblemRepository instance."""
    return GitProblemRepository(git_repo)


@pytest.fixture
def cli_runner(temp_repo_path: Path, monkeypatch: pytest.MonkeyPatch) -> CliRunner:
    """Provide a Click runner bound to a fresh Git repository."""
    
    # Set up environment to use the temporary Git repository
    monkeypatch.setenv("MAYA_REPO_PATH", str(temp_repo_path))
    monkeypatch.chdir(temp_repo_path)
    
    runner = CliRunner()
    return runner


@pytest.fixture
def invoke_cli(cli_runner: CliRunner):
    """Helper to invoke the Maya CLI with assertions left to the caller."""

    def _invoke(args: Iterable[str], *, input_text: str | None = None):
        return cli_runner.invoke(cli, list(args), input=input_text)

    return _invoke


@pytest.fixture
def manifest_data() -> dict:
    manifest_path = Path("manifest.json")
    return json.loads(manifest_path.read_text())
