"""Integration tests for web deployment functionality."""

import json
import tempfile
import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.web_deployment import WebDeploymentManager, StaticSiteGenerator


class TestWebDeploymentIntegration:
    """Integration tests for complete web deployment workflow."""
    
    def test_complete_deployment_workflow(self):
        """Test the complete deployment workflow from repository to static site."""
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir)
            output_path = repo_path / "_site"
            
            # Create Maya repository structure
            self._create_test_repository(repo_path)
            
            # Mock the Git components
            with patch('maya.core.web_deployment.GitRepository'), \
                 patch('maya.core.web_deployment.GitProblemRepository') as mock_problem_repo_class:
                
                # Setup mock problem repository
                mock_problem_repo = Mock()
                mock_problems = [
                    {
                        "problem_id": "phy_001",
                        "type": "canonical",
                        "subject": "physics",
                        "chapter": "Mechanics",
                        "topics": ["kinematics"],
                        "difficulty": 2,
                        "tags": ["conceptual"],
                        "status": "approved",
                        "created_at": "2024-01-01T00:00:00Z"
                    },
                    {
                        "problem_id": "phy_001_mcq_single",
                        "type": "derived",
                        "subject": "physics",
                        "chapter": "Mechanics",
                        "topics": ["kinematics"],
                        "difficulty": 2,
                        "tags": ["mcq"],
                        "status": "approved",
                        "created_at": "2024-01-02T00:00:00Z"
                    }
                ]
                mock_problem_repo.list_problems.return_value = mock_problems
                mock_problem_repo_class.return_value = mock_problem_repo
                
                # Initialize deployment manager
                manager = WebDeploymentManager(repo_path)
                manager.problem_repo = mock_problem_repo
                
                # Deploy static site
                manager.deploy("static", output_path)
                
                # Verify site structure
                assert output_path.exists()
                assert (output_path / "index.html").exists()
                assert (output_path / "problems").exists()
                assert (output_path / "api").exists()
                
                # Verify API endpoints
                api_dir = output_path / "api"
                assert (api_dir / "problems.json").exists()
                
                # Check API content
                with open(api_dir / "problems.json") as f:
                    api_data = json.load(f)
                    assert len(api_data) == 2
                    assert api_data[0]["problem_id"] == "phy_001"
                    assert api_data[1]["problem_id"] == "phy_001_mcq_single"
    
    def test_github_pages_deployment_setup(self):
        """Test GitHub Pages deployment configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir)
            
            # Create Maya repository structure
            self._create_test_repository(repo_path)
            
            # Mock the Git components
            with patch('maya.core.web_deployment.GitRepository'), \
                 patch('maya.core.web_deployment.GitProblemRepository'):
                
                # Initialize deployment manager
                manager = WebDeploymentManager(repo_path)
                
                # Deploy to GitHub Pages
                manager.deploy("github-pages")
                
                # Verify GitHub Actions workflow was created
                workflow_file = repo_path / ".github" / "workflows" / "deploy.yml"
                assert workflow_file.exists()
                
                # Verify deployment config was created
                config_file = repo_path / ".maya" / "deploy_config.yaml"
                assert config_file.exists()
                
                # Check workflow content
                workflow_content = workflow_file.read_text()
                assert "Deploy Maya Site to GitHub Pages" in workflow_content
                assert "maya local deploy --platform github-pages" in workflow_content
    
    def test_gitlab_pages_deployment_setup(self):
        """Test GitLab Pages deployment configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir)
            
            # Create Maya repository structure
            self._create_test_repository(repo_path)
            
            # Mock the Git components
            with patch('maya.core.web_deployment.GitRepository'), \
                 patch('maya.core.web_deployment.GitProblemRepository'):
                
                # Initialize deployment manager
                manager = WebDeploymentManager(repo_path)
                
                # Deploy to GitLab Pages
                manager.deploy("gitlab-pages")
                
                # Verify GitLab CI configuration was created
                ci_file = repo_path / ".gitlab-ci.yml"
                assert ci_file.exists()
                
                # Verify deployment config was created
                config_file = repo_path / ".maya" / "deploy_config.yaml"
                assert config_file.exists()
                
                # Check CI content
                ci_content = ci_file.read_text()
                assert "image: python:3.9" in ci_content
                assert "maya local deploy --platform gitlab-pages" in ci_content
    
    def test_documentation_site_generation(self):
        """Test documentation site generation."""
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_path = Path(temp_dir)
            docs_path = repo_path / "docs_site"
            
            # Create Maya repository structure
            self._create_test_repository(repo_path)
            
            # Mock the Git components
            with patch('maya.core.web_deployment.GitRepository'), \
                 patch('maya.core.web_deployment.GitProblemRepository') as mock_problem_repo_class:
                
                # Setup mock problem repository
                mock_problem_repo = Mock()
                mock_problems = [
                    {
                        "problem_id": "math_001",
                        "type": "canonical",
                        "subject": "mathematics",
                        "chapter": "Algebra",
                        "topics": ["equations"],
                        "difficulty": 1,
                        "tags": ["basic"],
                        "status": "approved"
                    }
                ]
                mock_problem_repo.list_problems.return_value = mock_problems
                mock_problem_repo_class.return_value = mock_problem_repo
                
                # Initialize deployment manager
                manager = WebDeploymentManager(repo_path)
                manager.problem_repo = mock_problem_repo
                
                # Generate documentation site
                manager.create_documentation_site(docs_path)
                
                # Verify documentation structure
                assert docs_path.exists()
                assert (docs_path / "index.html").exists()
                assert (docs_path / "README.md").exists()
                assert (docs_path / "api-docs.html").exists()
                
                # Check README content
                readme_content = (docs_path / "README.md").read_text()
                assert "Maya Repository Documentation" in readme_content
                assert "Total Problems**: 1" in readme_content
    
    def _create_test_repository(self, repo_path: Path):
        """Create a test Maya repository structure."""
        # Create Maya directory
        maya_dir = repo_path / ".maya"
        maya_dir.mkdir()
        
        # Create Git directory
        git_dir = repo_path / ".git"
        git_dir.mkdir()
        
        # Create problem directories
        canonical_dir = repo_path / "canonical"
        canonical_dir.mkdir()
        
        derived_dir = repo_path / "derived"
        derived_dir.mkdir()
        
        variants_dir = repo_path / "variants"
        variants_dir.mkdir()
        
        # Create a sample problem
        problem_dir = canonical_dir / "test_001"
        problem_dir.mkdir()
        
        # Create problem files
        (problem_dir / "problem.tex").write_text("\\begin{problem}Test problem\\end{problem}")
        (problem_dir / "metadata.yaml").write_text("""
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


if __name__ == "__main__":
    pytest.main([__file__])