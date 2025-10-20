"""
Web deployment utilities for Maya Git-based repositories.

This module provides functionality to deploy Maya problem repositories
to web platforms like GitHub Pages, GitLab Pages, and generate static sites.
"""

import json
import shutil
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any
from jinja2 import Environment, FileSystemLoader, Template
from datetime import datetime

from ..storage.git_integration import GitRepository
from ..storage.git_problem_repository import GitProblemRepository
from ..schemas import ProblemRecord


class StaticSiteGenerator:
    """Generates static websites from Maya Git repositories."""
    
    def __init__(self, repo_path: Path, output_path: Path):
        self.repo_path = Path(repo_path)
        self.output_path = Path(output_path)
        self.git_repo = GitRepository(repo_path)
        self.problem_repo = GitProblemRepository(self.git_repo)
        
        # Setup Jinja2 environment
        template_dir = self.repo_path / ".maya" / "web_templates"
        if template_dir.exists():
            self.jinja_env = Environment(loader=FileSystemLoader(str(template_dir)))
        else:
            # Use built-in templates
            self.jinja_env = Environment(loader=FileSystemLoader(
                Path(__file__).parent / "web_templates"
            ))
    
    def generate_site(self, config: Optional[Dict] = None) -> None:
        """Generate complete static site."""
        config = config or self._load_site_config()
        
        # Create output directory
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        # Generate pages
        self._generate_index_page(config)
        self._generate_dashboard_page(config)
        self._generate_problem_pages(config)
        self._generate_api_endpoints(config)
        self._copy_assets()
        
        print(f"Static site generated at: {self.output_path}")
    
    def _load_site_config(self) -> Dict:
        """Load site configuration from .maya/web_config.yaml."""
        config_path = self.repo_path / ".maya" / "web_config.yaml"
        if config_path.exists():
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        
        # Default configuration
        return {
            "site_title": "Maya Problem Repository",
            "description": "Mathematical problem repository",
            "base_url": ".",
            "theme": "default",
            "enable_api": True,
            "enable_search": True
        }
    
    def _generate_index_page(self, config: Dict) -> None:
        """Generate the main index page."""
        problems = self.problem_repo.list_problems()
        
        # Group problems by type
        canonical_problems = [p for p in problems if p.get("type") == "canonical"]
        derived_problems = [p for p in problems if p.get("type") == "derived"]
        variant_problems = [p for p in problems if p.get("type") == "variant"]
        
        template = self.jinja_env.get_template("index.html")
        content = template.render(
            config=config,
            canonical_problems=canonical_problems,
            derived_problems=derived_problems,
            variant_problems=variant_problems,
            total_problems=len(problems),
            generated_at=datetime.now().isoformat()
        )
        
        with open(self.output_path / "index.html", 'w') as f:
            f.write(content)
    
    def _generate_dashboard_page(self, config: Dict) -> None:
        """Generate the enhanced dashboard page."""
        problems = self.problem_repo.list_problems()
        
        # Group problems by type
        canonical_problems = [p for p in problems if p.get("type") == "canonical"]
        derived_problems = [p for p in problems if p.get("type") == "derived"]
        variant_problems = [p for p in problems if p.get("type") == "variant"]
        
        try:
            # Convert problems to JSON for embedding with full content
            problems_with_content = []
            for p in problems:
                problem_dict = self._problem_to_dict(p, include_content=True)
                problems_with_content.append(problem_dict)
            
            problems_json = json.dumps(problems_with_content, indent=2)
            
            template = self.jinja_env.get_template("dashboard.html")
            content = template.render(
                config=config,
                canonical_problems=canonical_problems,
                derived_problems=derived_problems,
                variant_problems=variant_problems,
                total_problems=len(problems),
                problems_json=problems_json,
                generated_at=datetime.now().isoformat()
            )
            
            with open(self.output_path / "dashboard.html", 'w') as f:
                f.write(content)
        except Exception as e:
            print(f"Warning: Could not generate dashboard page: {e}")
            # Fallback to regular index if dashboard template fails
            pass
    
    def _generate_problem_pages(self, config: Dict) -> None:
        """Generate individual problem pages."""
        problems = self.problem_repo.list_problems()
        
        # Create problems directory
        problems_dir = self.output_path / "problems"
        problems_dir.mkdir(exist_ok=True)
        
        template = self.jinja_env.get_template("problem.html")
        
        for problem in problems:
            # Load problem content
            problem_content = self._load_problem_content(problem)
            
            # Generate page
            content = template.render(
                config=config,
                problem=problem,
                content=problem_content,
                generated_at=datetime.now().isoformat()
            )
            
            problem_file = problems_dir / f"{problem.get('problem_id')}.html"
            with open(problem_file, 'w') as f:
                f.write(content)
    
    def _generate_api_endpoints(self, config: Dict) -> None:
        """Generate JSON API endpoints."""
        if not config.get("enable_api", True):
            return
        
        api_dir = self.output_path / "api"
        api_dir.mkdir(parents=True, exist_ok=True)
        
        problems = self.problem_repo.list_problems()
        
        # Generate problems list endpoint
        problems_data = [self._problem_to_dict(p) for p in problems]
        with open(api_dir / "problems.json", 'w') as f:
            json.dump(problems_data, f, indent=2, default=str)
        
        # Generate individual problem endpoints
        for problem in problems:
            problem_data = self._problem_to_dict(problem, include_content=True)
            with open(api_dir / f"{problem.get('problem_id')}.json", 'w') as f:
                json.dump(problem_data, f, indent=2, default=str)
    
    def _copy_assets(self) -> None:
        """Copy static assets (CSS, JS, images)."""
        # Copy problem assets
        for problem_dir in (self.repo_path / "canonical").glob("*/"):
            assets_dir = problem_dir / "assets"
            if assets_dir.exists():
                dest_dir = self.output_path / "assets" / problem_dir.name
                dest_dir.mkdir(parents=True, exist_ok=True)
                shutil.copytree(assets_dir, dest_dir, dirs_exist_ok=True)
        
        # Copy web assets if they exist
        web_assets = self.repo_path / ".maya" / "web_assets"
        if web_assets.exists():
            dest_assets = self.output_path / "assets"
            shutil.copytree(web_assets, dest_assets, dirs_exist_ok=True)
    
    def _load_problem_content(self, problem: Dict) -> Dict:
        """Load problem LaTeX content and metadata."""
        problem_dir = self.repo_path / problem.get("type") / problem.get("problem_id")
        
        content = {}
        
        # Load LaTeX content
        latex_file = problem_dir / "problem.tex"
        if latex_file.exists():
            content["latex"] = latex_file.read_text()
        
        # Load solution if exists
        solution_file = problem_dir / "solution.tex"
        if solution_file.exists():
            content["solution"] = solution_file.read_text()
        
        # Load metadata
        metadata_file = problem_dir / "metadata.yaml"
        if metadata_file.exists():
            with open(metadata_file, 'r') as f:
                content["metadata"] = yaml.safe_load(f)
        
        return content
    
    def _problem_to_dict(self, problem: Dict, include_content: bool = False) -> Dict:
        """Convert problem dictionary to API format."""
        data = {
            "problem_id": problem.get("problem_id"),
            "type": problem.get("type"),
            "subject": problem.get("subject"),
            "chapter": problem.get("chapter"),
            "topics": problem.get("topics", []),
            "difficulty": problem.get("difficulty"),
            "tags": problem.get("tags", []),
            "created_at": problem.get("created_at"),
            "status": problem.get("status")
        }
        
        if include_content:
            content = self._load_problem_content(problem)
            data["content"] = content
        
        return data


class GitHubPagesDeployer:
    """Deploy Maya repositories to GitHub Pages."""
    
    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)
        self.git_repo = GitRepository(repo_path)
    
    def setup_github_pages(self, branch: str = "gh-pages") -> None:
        """Setup GitHub Pages deployment branch."""
        # Create gh-pages branch if it doesn't exist
        try:
            self.git_repo.create_branch(branch)
            print(f"Created {branch} branch for GitHub Pages")
        except Exception:
            print(f"{branch} branch already exists")
        
        # Create GitHub Actions workflow
        self._create_github_workflow()
        
        # Create deployment configuration
        self._create_deployment_config()
    
    def _create_github_workflow(self) -> None:
        """Create GitHub Actions workflow for automatic deployment."""
        workflow_dir = self.repo_path / ".github" / "workflows"
        workflow_dir.mkdir(parents=True, exist_ok=True)
        
        workflow_content = """name: Deploy Maya Site to GitHub Pages

on:
  push:
    branches: [ main, master ]
  pull_request:
    branches: [ main, master ]

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: "pages"
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Setup Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install Maya
      run: |
        pip install -e .
    
    - name: Generate static site
      run: |
        maya local deploy --platform github-pages --output _site
    
    - name: Upload artifact
      uses: actions/upload-pages-artifact@v2
      with:
        path: _site

  deploy:
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    runs-on: ubuntu-latest
    needs: build
    steps:
    - name: Deploy to GitHub Pages
      id: deployment
      uses: actions/deploy-pages@v2
"""
        
        workflow_file = workflow_dir / "deploy.yml"
        with open(workflow_file, 'w') as f:
            f.write(workflow_content)
        
        print(f"Created GitHub Actions workflow: {workflow_file}")
    
    def _create_deployment_config(self) -> None:
        """Create deployment configuration file."""
        config = {
            "platform": "github-pages",
            "branch": "gh-pages",
            "site_config": {
                "enable_api": True,
                "enable_search": True,
                "theme": "github"
            }
        }
        
        config_file = self.repo_path / ".maya" / "deploy_config.yaml"
        config_file.parent.mkdir(exist_ok=True)
        
        with open(config_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
        
        print(f"Created deployment config: {config_file}")


class GitLabPagesDeployer:
    """Deploy Maya repositories to GitLab Pages."""
    
    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)
        self.git_repo = GitRepository(repo_path)
    
    def setup_gitlab_pages(self) -> None:
        """Setup GitLab Pages deployment."""
        self._create_gitlab_ci()
        self._create_deployment_config()
    
    def _create_gitlab_ci(self) -> None:
        """Create GitLab CI configuration for Pages deployment."""
        ci_content = """image: python:3.9

stages:
  - build
  - deploy

variables:
  PIP_CACHE_DIR: "$CI_PROJECT_DIR/.cache/pip"

cache:
  paths:
    - .cache/pip/
    - venv/

before_script:
  - python -m venv venv
  - source venv/bin/activate
  - pip install -e .

build:
  stage: build
  script:
    - maya local deploy --platform gitlab-pages --output public
  artifacts:
    paths:
      - public
  only:
    - main
    - master

pages:
  stage: deploy
  script:
    - echo "Deploying to GitLab Pages"
  artifacts:
    paths:
      - public
  only:
    - main
    - master
"""
        
        ci_file = self.repo_path / ".gitlab-ci.yml"
        with open(ci_file, 'w') as f:
            f.write(ci_content)
        
        print(f"Created GitLab CI configuration: {ci_file}")
    
    def _create_deployment_config(self) -> None:
        """Create GitLab Pages deployment configuration."""
        config = {
            "platform": "gitlab-pages",
            "output_dir": "public",
            "site_config": {
                "enable_api": True,
                "enable_search": True,
                "theme": "gitlab"
            }
        }
        
        config_file = self.repo_path / ".maya" / "deploy_config.yaml"
        config_file.parent.mkdir(exist_ok=True)
        
        with open(config_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
        
        print(f"Created GitLab deployment config: {config_file}")


class WebDeploymentManager:
    """Main interface for web deployment operations."""
    
    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)
        self.git_repo = GitRepository(repo_path)
    
    def deploy(self, platform: str, output_path: Optional[Path] = None, 
               config: Optional[Dict] = None) -> None:
        """Deploy to specified platform."""
        if output_path is None:
            output_path = self.repo_path / "_site"
        
        # Generate static site
        generator = StaticSiteGenerator(self.repo_path, output_path)
        generator.generate_site(config)
        
        # Platform-specific deployment
        if platform == "github-pages":
            deployer = GitHubPagesDeployer(self.repo_path)
            deployer.setup_github_pages()
        elif platform == "gitlab-pages":
            deployer = GitLabPagesDeployer(self.repo_path)
            deployer.setup_gitlab_pages()
        elif platform == "static":
            print(f"Static site generated at: {output_path}")
        else:
            raise ValueError(f"Unsupported platform: {platform}")
    
    def create_documentation_site(self, output_path: Optional[Path] = None) -> None:
        """Generate documentation website for the repository."""
        if output_path is None:
            output_path = self.repo_path / "docs_site"
        
        # Create documentation-focused configuration
        config = {
            "site_title": "Maya Repository Documentation",
            "description": "Documentation for Maya problem repository",
            "theme": "documentation",
            "enable_api": True,
            "enable_search": True,
            "show_solutions": False,  # Hide solutions in public docs
            "show_metadata": True
        }
        
        generator = StaticSiteGenerator(self.repo_path, output_path)
        generator.generate_site(config)
        
        # Generate additional documentation pages
        self._generate_documentation_pages(generator, config, output_path)
        
        print(f"Documentation site generated at: {output_path}")
    
    def _generate_documentation_pages(self, generator: 'StaticSiteGenerator', 
                                    config: Dict, output_path: Path) -> None:
        """Generate additional documentation pages."""
        problems = generator.problem_repo.list_problems()
        
        # Group problems by type
        canonical_problems = [p for p in problems if p.get("type") == "canonical"]
        derived_problems = [p for p in problems if p.get("type") == "derived"]
        variant_problems = [p for p in problems if p.get("type") == "variant"]
        
        # Generate documentation page
        try:
            template = generator.jinja_env.get_template("documentation.html")
            content = template.render(
                config=config,
                canonical_problems=canonical_problems,
                derived_problems=derived_problems,
                variant_problems=variant_problems,
                total_problems=len(problems),
                generated_at=datetime.now().isoformat()
            )
            
            with open(output_path / "documentation.html", 'w') as f:
                f.write(content)
        except Exception as e:
            print(f"Warning: Could not generate documentation page: {e}")
        
        # Generate README.md for the site
        readme_content = self._generate_site_readme(problems, config)
        with open(output_path / "README.md", 'w') as f:
            f.write(readme_content)
        
        # Generate API documentation
        if config.get("enable_api", True):
            api_docs = self._generate_api_documentation(config)
            with open(output_path / "api-docs.html", 'w') as f:
                f.write(api_docs)
    
    def _generate_site_readme(self, problems: List, config: Dict) -> str:
        """Generate README.md for the documentation site."""
        canonical_count = len([p for p in problems if p.get("type") == "canonical"])
        derived_count = len([p for p in problems if p.get("type") == "derived"])
        variant_count = len([p for p in problems if p.get("type") == "variant"])
        
        return f"""# {config['site_title']}

{config['description']}

## Repository Statistics

- **Total Problems**: {len(problems)}
- **Canonical Problems**: {canonical_count}
- **Derived Problems**: {derived_count}
- **Variant Problems**: {variant_count}

## Structure

This is a Maya-generated static site from a Git-based problem repository.

### Problem Types

- **Canonical**: Original problems that serve as the foundation
- **Derived**: Problems generated in different formats (MCQ, integer, etc.)
- **Variants**: Variations with different contexts or numerical values

### API Access

{f"JSON API endpoints are available at `/api/` for programmatic access." if config.get('enable_api') else "API access is disabled for this site."}

### Search

{f"Client-side search is available on the main page." if config.get('enable_search') else "Search functionality is disabled for this site."}

## Generated

This site was generated by Maya on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}.

For more information about Maya, visit: https://github.com/your-org/maya
"""
    
    def _generate_api_documentation(self, config: Dict) -> str:
        """Generate API documentation page."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>API Documentation - {config['site_title']}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-4">
        <h1>API Documentation</h1>
        <p class="lead">JSON API endpoints for {config['site_title']}</p>
        
        <div class="card">
            <div class="card-header">
                <h3>Available Endpoints</h3>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Endpoint</th>
                                <th>Method</th>
                                <th>Description</th>
                                <th>Response Format</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td><code>/api/problems.json</code></td>
                                <td>GET</td>
                                <td>List all problems with basic metadata</td>
                                <td>Array of problem objects</td>
                            </tr>
                            <tr>
                                <td><code>/api/problems/{{id}}.json</code></td>
                                <td>GET</td>
                                <td>Get detailed problem data including content</td>
                                <td>Single problem object with content</td>
                            </tr>
                            <tr>
                                <td><code>/api/subjects.json</code></td>
                                <td>GET</td>
                                <td>List all subjects in the repository</td>
                                <td>Array of subject strings</td>
                            </tr>
                            <tr>
                                <td><code>/api/tags.json</code></td>
                                <td>GET</td>
                                <td>List all tags used in problems</td>
                                <td>Array of tag strings</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
        
        <div class="card mt-4">
            <div class="card-header">
                <h3>Example Responses</h3>
            </div>
            <div class="card-body">
                <h4>Problem List Response</h4>
                <pre class="bg-light p-3 rounded"><code>[
  {{
    "problem_id": "phy_001",
    "type": "canonical",
    "subject": "physics",
    "chapter": "Mechanics",
    "topics": ["kinematics", "motion"],
    "difficulty": 2,
    "tags": ["conceptual"],
    "status": "approved",
    "created_at": "2024-01-15T10:30:00Z"
  }}
]</code></pre>
                
                <h4>Individual Problem Response</h4>
                <pre class="bg-light p-3 rounded"><code>{{
  "problem_id": "phy_001",
  "type": "canonical",
  "metadata": {{
    "subject": "physics",
    "chapter": "Mechanics",
    "topics": ["kinematics", "motion"],
    "difficulty": 2,
    "tags": ["conceptual"],
    "status": "approved",
    "created_at": "2024-01-15T10:30:00Z"
  }},
  "content": {{
    "latex": "\\\\begin{{problem}}...\\\\end{{problem}}",
    "solution": "\\\\begin{{solution}}...\\\\end{{solution}}"
  }}
}}</code></pre>
            </div>
        </div>
    </div>
</body>
</html>"""