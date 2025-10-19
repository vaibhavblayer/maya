"""Tests for web deployment functionality."""

import json
import tempfile
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.web_deployment import (
    StaticSiteGenerator, 
    GitHubPagesDeployer, 
    GitLabPagesDeployer,
    WebDeploymentManager
)
from maya.core.git_integration import GitRepository
from maya.core.schemas import ProblemRecord


@pytest.fixture
def temp_repo():
    """Create a temporary repository for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        repo_path = Path(temp_dir)
        
        # Create Maya directory structure
        maya_dir = repo_path / ".maya"
        maya_dir.mkdir()
        
        # Create problem directories
        canonical_dir = repo_path / "canonical" / "test_001"
        canonical_dir.mkdir(parents=True)
        
        # Create test problem files
        (canonical_dir / "problem.tex").write_text("\\begin{problem}Test problem\\end{problem}")
        (canonical_dir / "metadata.yaml").write_text("""
problem_id: test_001
type: canonical
subject: mathematics
chapter: "Algebra"
topics: ["equations"]
difficulty: 1
tags: ["basic"]
status: "approved"
created_at: "2024-01-01T00:00:00Z"
""")
        
        yield repo_path


@pytest.fixture
def mock_git_repo():
    """Mock GitRepository for testing."""
    mock_repo = Mock(spec=GitRepository)
    mock_repo.repo_path = Path("/test/repo")
    return mock_repo


@pytest.fixture
def mock_problem_repo():
    """Mock GitProblemRepository for testing."""
    mock_repo = Mock()
    # Mock problem as dictionary (as returned by git_problem_repository)
    mock_problem = {
        "problem_id": "test_001",
        "type": "canonical",
        "subject": "mathematics",
        "chapter": "Algebra",
        "topics": ["equations"],
        "difficulty": 1,
        "tags": ["basic"],
        "status": "approved"
    }
    mock_repo.list_problems.return_value = [mock_problem]
    return mock_repo


class TestStaticSiteGenerator:
    """Test static site generation functionality."""
    
    def test_init(self, temp_repo):
        """Test StaticSiteGenerator initialization."""
        output_path = temp_repo / "output"
        
        with patch('maya.core.web_deployment.GitRepository'), \
             patch('maya.core.web_deployment.GitProblemRepository'):
            generator = StaticSiteGenerator(temp_repo, output_path)
            
            assert generator.repo_path == temp_repo
            assert generator.output_path == output_path
    
    def test_load_site_config_default(self, temp_repo):
        """Test loading default site configuration."""
        output_path = temp_repo / "output"
        
        with patch('maya.core.web_deployment.GitRepository'), \
             patch('maya.core.web_deployment.GitProblemRepository'):
            generator = StaticSiteGenerator(temp_repo, output_path)
            config = generator._load_site_config()
            
            assert config["site_title"] == "Maya Problem Repository"
            assert config["enable_api"] is True
            assert config["enable_search"] is True
    
    def test_load_site_config_custom(self, temp_repo):
        """Test loading custom site configuration."""
        # Create custom config
        config_path = temp_repo / ".maya" / "web_config.yaml"
        config_path.write_text("""
site_title: "Custom Title"
description: "Custom description"
enable_api: false
""")
        
        output_path = temp_repo / "output"
        
        with patch('maya.core.web_deployment.GitRepository'), \
             patch('maya.core.web_deployment.GitProblemRepository'):
            generator = StaticSiteGenerator(temp_repo, output_path)
            config = generator._load_site_config()
            
            assert config["site_title"] == "Custom Title"
            assert config["description"] == "Custom description"
            assert config["enable_api"] is False
    
    @patch('maya.core.web_deployment.GitProblemRepository')
    @patch('maya.core.web_deployment.GitRepository')
    def test_generate_api_endpoints(self, mock_git_repo_class, mock_problem_repo_class, temp_repo):
        """Test API endpoint generation."""
        output_path = temp_repo / "output"
        
        # Setup mocks
        mock_problem = {"problem_id": "test_001", "type": "canonical"}
        mock_problem_repo = Mock()
        mock_problem_repo.list_problems.return_value = [mock_problem]
        mock_problem_repo_class.return_value = mock_problem_repo
        
        generator = StaticSiteGenerator(temp_repo, output_path)
        generator.problem_repo = mock_problem_repo
        
        # Mock the problem content loading
        generator._load_problem_content = Mock(return_value={"latex": "test content"})
        generator._problem_to_dict = Mock(return_value={"problem_id": "test_001", "type": "canonical"})
        
        config = {"enable_api": True}
        generator._generate_api_endpoints(config)
        
        # Check that API directory was created
        api_dir = output_path / "api"
        assert api_dir.exists()
        
        # Check that problems.json was created
        problems_file = api_dir / "problems.json"
        assert problems_file.exists()
        
        # Check content
        with open(problems_file) as f:
            data = json.load(f)
            assert len(data) == 1
            assert data[0]["problem_id"] == "test_001"


class TestGitHubPagesDeployer:
    """Test GitHub Pages deployment functionality."""
    
    def test_init(self, temp_repo):
        """Test GitHubPagesDeployer initialization."""
        with patch('maya.core.web_deployment.GitRepository'):
            deployer = GitHubPagesDeployer(temp_repo)
            assert deployer.repo_path == temp_repo
    
    def test_create_github_workflow(self, temp_repo):
        """Test GitHub Actions workflow creation."""
        with patch('maya.core.web_deployment.GitRepository'):
            deployer = GitHubPagesDeployer(temp_repo)
            deployer._create_github_workflow()
            
            workflow_file = temp_repo / ".github" / "workflows" / "deploy.yml"
            assert workflow_file.exists()
            
            content = workflow_file.read_text()
            assert "Deploy Maya Site to GitHub Pages" in content
            assert "maya local deploy --platform github-pages" in content
    
    def test_create_deployment_config(self, temp_repo):
        """Test deployment configuration creation."""
        with patch('maya.core.web_deployment.GitRepository'):
            deployer = GitHubPagesDeployer(temp_repo)
            deployer._create_deployment_config()
            
            config_file = temp_repo / ".maya" / "deploy_config.yaml"
            assert config_file.exists()
            
            import yaml
            with open(config_file) as f:
                config = yaml.safe_load(f)
                assert config["platform"] == "github-pages"
                assert config["branch"] == "gh-pages"


class TestGitLabPagesDeployer:
    """Test GitLab Pages deployment functionality."""
    
    def test_init(self, temp_repo):
        """Test GitLabPagesDeployer initialization."""
        with patch('maya.core.web_deployment.GitRepository'):
            deployer = GitLabPagesDeployer(temp_repo)
            assert deployer.repo_path == temp_repo
    
    def test_create_gitlab_ci(self, temp_repo):
        """Test GitLab CI configuration creation."""
        with patch('maya.core.web_deployment.GitRepository'):
            deployer = GitLabPagesDeployer(temp_repo)
            deployer._create_gitlab_ci()
            
            ci_file = temp_repo / ".gitlab-ci.yml"
            assert ci_file.exists()
            
            content = ci_file.read_text()
            assert "image: python:3.9" in content
            assert "maya local deploy --platform gitlab-pages" in content
            assert "public" in content


class TestWebDeploymentManager:
    """Test web deployment manager functionality."""
    
    def test_init(self, temp_repo):
        """Test WebDeploymentManager initialization."""
        with patch('maya.core.web_deployment.GitRepository'):
            manager = WebDeploymentManager(temp_repo)
            assert manager.repo_path == temp_repo
    
    @patch('maya.core.web_deployment.StaticSiteGenerator')
    @patch('maya.core.web_deployment.GitHubPagesDeployer')
    @patch('maya.core.web_deployment.GitRepository')
    def test_deploy_github_pages(self, mock_git_repo, mock_deployer, mock_generator, temp_repo):
        """Test GitHub Pages deployment."""
        manager = WebDeploymentManager(temp_repo)
        
        # Mock the generator
        mock_gen_instance = Mock()
        mock_generator.return_value = mock_gen_instance
        
        # Mock the deployer
        mock_deploy_instance = Mock()
        mock_deployer.return_value = mock_deploy_instance
        
        manager.deploy("github-pages")
        
        # Verify generator was called
        mock_generator.assert_called_once()
        mock_gen_instance.generate_site.assert_called_once()
        
        # Verify deployer was called
        mock_deployer.assert_called_once_with(temp_repo)
        mock_deploy_instance.setup_github_pages.assert_called_once()
    
    @patch('maya.core.web_deployment.StaticSiteGenerator')
    @patch('maya.core.web_deployment.GitLabPagesDeployer')
    @patch('maya.core.web_deployment.GitRepository')
    def test_deploy_gitlab_pages(self, mock_git_repo, mock_deployer, mock_generator, temp_repo):
        """Test GitLab Pages deployment."""
        manager = WebDeploymentManager(temp_repo)
        
        # Mock the generator
        mock_gen_instance = Mock()
        mock_generator.return_value = mock_gen_instance
        
        # Mock the deployer
        mock_deploy_instance = Mock()
        mock_deployer.return_value = mock_deploy_instance
        
        manager.deploy("gitlab-pages")
        
        # Verify generator was called
        mock_generator.assert_called_once()
        mock_gen_instance.generate_site.assert_called_once()
        
        # Verify deployer was called
        mock_deployer.assert_called_once_with(temp_repo)
        mock_deploy_instance.setup_gitlab_pages.assert_called_once()
    
    @patch('maya.core.web_deployment.StaticSiteGenerator')
    @patch('maya.core.web_deployment.GitRepository')
    def test_deploy_static(self, mock_git_repo, mock_generator, temp_repo):
        """Test static site deployment."""
        manager = WebDeploymentManager(temp_repo)
        
        # Mock the generator
        mock_gen_instance = Mock()
        mock_generator.return_value = mock_gen_instance
        
        manager.deploy("static")
        
        # Verify generator was called
        mock_generator.assert_called_once()
        mock_gen_instance.generate_site.assert_called_once()
    
    def test_deploy_unsupported_platform(self, temp_repo):
        """Test deployment with unsupported platform."""
        with patch('maya.core.web_deployment.GitRepository'):
            manager = WebDeploymentManager(temp_repo)
            
            with pytest.raises(ValueError, match="Unsupported platform"):
                manager.deploy("unsupported-platform")


if __name__ == "__main__":
    pytest.main([__file__])