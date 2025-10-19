#!/usr/bin/env python3
"""
Demo script for testing Maya web deployment in a browser.

This script creates a sample Maya repository with problems and demonstrates
both static site generation and REST API server functionality.
"""

import os
import sys
import tempfile
import webbrowser
from pathlib import Path
from datetime import datetime
import yaml
import json
import subprocess
import time

# Add Maya to path for demo
sys.path.insert(0, str(Path(__file__).parent.parent))

from maya.core.web_deployment import WebDeploymentManager, StaticSiteGenerator
from maya.core.rest_api import MayaRestAPI


class MayaWebDemo:
    """Demo class for Maya web deployment testing."""
    
    def __init__(self, demo_dir: Path = None):
        if demo_dir is None:
            self.demo_dir = Path.cwd() / "maya_web_demo"
        else:
            self.demo_dir = Path(demo_dir)
        
        self.repo_path = self.demo_dir / "sample_repository"
        self.static_site_path = self.demo_dir / "static_site"
        
    def setup_demo_repository(self):
        """Create a complete Maya repository with sample problems."""
        print("🏗️  Setting up demo Maya repository...")
        
        # Create directory structure
        self.repo_path.mkdir(parents=True, exist_ok=True)
        
        # Create Maya configuration
        maya_dir = self.repo_path / ".maya"
        maya_dir.mkdir(exist_ok=True)
        
        # Create Git directory (mock)
        git_dir = self.repo_path / ".git"
        git_dir.mkdir(exist_ok=True)
        
        # Create problem directories
        canonical_dir = self.repo_path / "canonical"
        derived_dir = self.repo_path / "derived"
        variants_dir = self.repo_path / "variants"
        
        canonical_dir.mkdir(exist_ok=True)
        derived_dir.mkdir(exist_ok=True)
        variants_dir.mkdir(exist_ok=True)
        
        # Create sample problems
        self._create_sample_problems()
        
        # Create web configuration
        self._create_web_config()
        
        print(f"✅ Demo repository created at: {self.repo_path}")
    
    def _create_sample_problems(self):
        """Create sample problems for demonstration."""
        problems = [
            {
                "id": "phy_mechanics_001",
                "type": "canonical",
                "subject": "physics",
                "chapter": "Classical Mechanics",
                "topics": ["kinematics", "motion"],
                "difficulty": 2,
                "tags": ["conceptual", "basic"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>A car starts from rest and accelerates uniformly at $2 \, \text{m/s}^2$ for $10$ seconds. 
Find the distance traveled during this time.</p>

<p><strong>Given:</strong></p>
<ul>
<li>Initial velocity: $u = 0 \, \text{m/s}$</li>
<li>Acceleration: $a = 2 \, \text{m/s}^2$</li>
<li>Time: $t = 10 \, \text{s}$</li>
</ul>

<p><strong>Find:</strong> Distance traveled ($s$)</p>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p>Using the kinematic equation: $s = ut + \frac{1}{2}at^2$</p>

<p>Substituting the given values:</p>
\begin{align}
s &= (0)(10) + \frac{1}{2}(2)(10)^2 \\
s &= 0 + \frac{1}{2}(2)(100) \\
s &= 100 \, \text{m}
\end{align}

<p>Therefore, the car travels $100$ meters in $10$ seconds.</p>
</div>
"""
            },
            {
                "id": "math_algebra_001",
                "type": "canonical",
                "subject": "mathematics",
                "chapter": "Quadratic Equations",
                "topics": ["quadratic", "factoring"],
                "difficulty": 1,
                "tags": ["algebraic", "basic"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>Solve the quadratic equation: $x^2 - 5x + 6 = 0$</p>
<p>Find all real solutions for $x$.</p>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p>We can solve this by factoring:</p>
<p>$$x^2 - 5x + 6 = 0$$</p>
<p>Looking for two numbers that multiply to $6$ and add to $-5$:<br>
The numbers are $-2$ and $-3$.</p>
<p>$$(x - 2)(x - 3) = 0$$</p>
<p>Therefore: $x = 2$ or $x = 3$</p>
<p><strong>The solutions are $x = 2$ and $x = 3$.</strong></p>
</div>
"""
            },
            {
                "id": "chem_stoichiometry_001",
                "type": "canonical",
                "subject": "chemistry",
                "chapter": "Stoichiometry",
                "topics": ["molar mass", "chemical equations"],
                "difficulty": 3,
                "tags": ["quantitative", "calculations"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>How many grams of water ($\text{H}_2\text{O}$) are produced when $32.0$ g of methane ($\text{CH}_4$) 
burns completely in oxygen?</p>

<p>The balanced chemical equation is:</p>
<p>$$\text{CH}_4 + 2\text{O}_2 \rightarrow \text{CO}_2 + 2\text{H}_2\text{O}$$</p>

<p><strong>Given:</strong></p>
<ul>
<li>Molar mass of $\text{CH}_4 = 16.0$ g/mol</li>
<li>Molar mass of $\text{H}_2\text{O} = 18.0$ g/mol</li>
</ul>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p><strong>Step 1:</strong> Calculate moles of methane</p>
<p>$$\text{moles of CH}_4 = \frac{32.0 \text{ g}}{16.0 \text{ g/mol}} = 2.0 \text{ mol}$$</p>

<p><strong>Step 2:</strong> Use stoichiometry from balanced equation</p>
<p>From the equation: $1$ mol $\text{CH}_4$ produces $2$ mol $\text{H}_2\text{O}$</p>
<p>$$\text{moles of H}_2\text{O} = 2.0 \text{ mol CH}_4 \times \frac{2 \text{ mol H}_2\text{O}}{1 \text{ mol CH}_4} = 4.0 \text{ mol H}_2\text{O}$$</p>

<p><strong>Step 3:</strong> Convert to grams</p>
<p>$$\text{mass of H}_2\text{O} = 4.0 \text{ mol} \times 18.0 \text{ g/mol} = 72.0 \text{ g}$$</p>

<p><strong>Therefore, $72.0$ grams of water are produced.</strong></p>
</div>
"""
            }
        ]
        
        # Create derived problems
        derived_problems = [
            {
                "id": "phy_mechanics_001_mcq_single",
                "parent": "phy_mechanics_001",
                "type": "derived",
                "subject": "physics",
                "chapter": "Classical Mechanics",
                "topics": ["kinematics", "motion"],
                "difficulty": 2,
                "tags": ["mcq", "multiple-choice"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>A car starts from rest and accelerates uniformly at $2 \, \text{m/s}^2$ for $10$ seconds. 
What is the distance traveled during this time?</p>

<div class="choices">
<p><strong>Choices:</strong></p>
<ol type="A">
<li>$50$ m</li>
<li>$100$ m</li>
<li>$150$ m</li>
<li>$200$ m</li>
</ol>
</div>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p>Using $s = ut + \frac{1}{2}at^2$ with $u = 0$, $a = 2 \, \text{m/s}^2$, $t = 10$ s:</p>
<p>$$s = 0 + \frac{1}{2}(2)(10)^2 = 100 \text{ m}$$</p>
<p><strong>The correct answer is (B) $100$ m.</strong></p>
</div>
"""
            },
            {
                "id": "phy_mechanics_001_integer",
                "parent": "phy_mechanics_001",
                "type": "derived",
                "subject": "physics",
                "chapter": "Classical Mechanics",
                "topics": ["kinematics", "motion"],
                "difficulty": 2,
                "tags": ["integer", "numerical"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>A car starts from rest and accelerates uniformly at $2 \, \text{m/s}^2$ for $10$ seconds.</p>
<p><strong>Find the distance traveled during this time (in meters).</strong></p>
<p><em>Enter your answer as an integer.</em></p>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p>Using the kinematic equation: $s = ut + \frac{1}{2}at^2$</p>
<p>Given: $u = 0$, $a = 2 \, \text{m/s}^2$, $t = 10$ s</p>
<p>$$s = 0 + \frac{1}{2}(2)(10)^2 = 100 \text{ m}$$</p>
<p><strong>Answer: 100</strong></p>
</div>
"""
            },
            {
                "id": "math_algebra_001_mcq_single",
                "parent": "math_algebra_001",
                "type": "derived",
                "subject": "mathematics",
                "chapter": "Quadratic Equations",
                "topics": ["quadratic", "factoring"],
                "difficulty": 1,
                "tags": ["mcq", "multiple-choice"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>What are the solutions to the quadratic equation $x^2 - 5x + 6 = 0$?</p>

<div class="choices">
<p><strong>Choices:</strong></p>
<ol type="A">
<li>$x = 1, x = 6$</li>
<li>$x = 2, x = 3$</li>
<li>$x = -2, x = -3$</li>
<li>$x = 5, x = 6$</li>
</ol>
</div>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p>Factoring: $x^2 - 5x + 6 = (x - 2)(x - 3) = 0$</p>
<p>Therefore: $x = 2$ or $x = 3$</p>
<p><strong>The correct answer is (B) $x = 2, x = 3$.</strong></p>
</div>
"""
            }
        ]
        
        # Create variant problems
        variant_problems = [
            {
                "id": "phy_mechanics_001_var_001",
                "parent": "phy_mechanics_001",
                "type": "variant",
                "subject": "physics",
                "chapter": "Classical Mechanics",
                "topics": ["kinematics", "motion"],
                "difficulty": 2,
                "tags": ["variant", "numerical"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>A motorcycle starts from rest and accelerates uniformly at $3 \, \text{m/s}^2$ for $8$ seconds. 
Find the distance traveled during this time.</p>

<p><strong>Given:</strong></p>
<ul>
<li>Initial velocity: $u = 0 \, \text{m/s}$</li>
<li>Acceleration: $a = 3 \, \text{m/s}^2$</li>
<li>Time: $t = 8 \, \text{s}$</li>
</ul>

<p><strong>Find:</strong> Distance traveled ($s$)</p>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p>Using the kinematic equation: $s = ut + \frac{1}{2}at^2$</p>

<p>Substituting the given values:</p>
\begin{align}
s &= (0)(8) + \frac{1}{2}(3)(8)^2 \\
s &= 0 + \frac{1}{2}(3)(64) \\
s &= 96 \, \text{m}
\end{align}

<p>Therefore, the motorcycle travels $96$ meters in $8$ seconds.</p>
</div>
"""
            },
            {
                "id": "phy_mechanics_001_var_002",
                "parent": "phy_mechanics_001",
                "type": "variant",
                "subject": "physics",
                "chapter": "Classical Mechanics",
                "topics": ["kinematics", "motion"],
                "difficulty": 3,
                "tags": ["variant", "challenging"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>A train starts from rest and accelerates uniformly at $1.5 \, \text{m/s}^2$ for $12$ seconds. 
Find the distance traveled during this time.</p>

<p><strong>Given:</strong></p>
<ul>
<li>Initial velocity: $u = 0 \, \text{m/s}$</li>
<li>Acceleration: $a = 1.5 \, \text{m/s}^2$</li>
<li>Time: $t = 12 \, \text{s}$</li>
</ul>

<p><strong>Find:</strong> Distance traveled ($s$)</p>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p>Using the kinematic equation: $s = ut + \frac{1}{2}at^2$</p>

<p>Substituting the given values:</p>
\begin{align}
s &= (0)(12) + \frac{1}{2}(1.5)(12)^2 \\
s &= 0 + \frac{1}{2}(1.5)(144) \\
s &= 108 \, \text{m}
\end{align}

<p>Therefore, the train travels $108$ meters in $12$ seconds.</p>
</div>
"""
            },
            {
                "id": "math_algebra_001_var_001",
                "parent": "math_algebra_001",
                "type": "variant",
                "subject": "mathematics",
                "chapter": "Quadratic Equations",
                "topics": ["quadratic", "factoring"],
                "difficulty": 1,
                "tags": ["variant", "algebraic"],
                "problem_text": r"""
<div class="problem-statement">
<h4>Problem:</h4>
<p>Solve the quadratic equation: $x^2 - 7x + 12 = 0$</p>
<p>Find all real solutions for $x$.</p>
</div>
""",
                "solution_text": r"""
<div class="solution-content">
<h4>Solution:</h4>
<p>We can solve this by factoring:</p>
<p>$$x^2 - 7x + 12 = 0$$</p>
<p>Looking for two numbers that multiply to $12$ and add to $-7$:<br>
The numbers are $-3$ and $-4$.</p>
<p>$$(x - 3)(x - 4) = 0$$</p>
<p>Therefore: $x = 3$ or $x = 4$</p>
<p><strong>The solutions are $x = 3$ and $x = 4$.</strong></p>
</div>
"""
            }
        ]
        
        # Create canonical problems
        for problem in problems:
            self._create_problem_files(problem, "canonical")
        
        # Create derived problems
        for problem in derived_problems:
            self._create_problem_files(problem, "derived")
        
        # Create variant problems
        for problem in variant_problems:
            self._create_problem_files(problem, "variants")
    
    def _create_problem_files(self, problem_data: dict, problem_type: str):
        """Create files for a single problem."""
        problem_dir = self.repo_path / problem_type / problem_data["id"]
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Create metadata.yaml
        metadata = {
            "problem_id": problem_data["id"],
            "type": problem_type,
            "subject": problem_data["subject"],
            "chapter": problem_data["chapter"],
            "topics": problem_data["topics"],
            "difficulty": problem_data["difficulty"],
            "tags": problem_data["tags"],
            "status": "approved",
            "created_at": datetime.now().isoformat(),
            "created_by": "demo_script"
        }
        
        if "parent" in problem_data:
            metadata["parent_id"] = problem_data["parent"]
        
        with open(problem_dir / "metadata.yaml", 'w') as f:
            yaml.dump(metadata, f, default_flow_style=False)
        
        # Create problem.tex
        with open(problem_dir / "problem.tex", 'w') as f:
            f.write(problem_data["problem_text"])
        
        # Create solution.tex
        with open(problem_dir / "solution.tex", 'w') as f:
            f.write(problem_data["solution_text"])
    
    def _create_web_config(self):
        """Create web configuration for the demo."""
        config = {
            "site_title": "Maya Demo Repository",
            "description": "A demonstration of Maya's web deployment capabilities",
            "theme": "default",
            "enable_api": True,
            "enable_search": True,
            "show_solutions": True,
            "base_url": ".",
            "navigation": [
                {"title": "Home", "url": "/"},
                {"title": "Documentation", "url": "/documentation.html"},
                {"title": "API", "url": "/api/problems.json"}
            ]
        }
        
        config_file = self.repo_path / ".maya" / "web_config.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
    
    def generate_static_site(self):
        """Generate static site for browser testing."""
        print("🌐 Generating static site...")
        
        # Mock the Git components since we don't have a real Git repo
        from unittest.mock import Mock, patch
        
        with patch('maya.core.web_deployment.GitRepository'), \
             patch('maya.core.web_deployment.GitProblemRepository') as mock_problem_repo_class:
            
            # Create mock problem repository
            mock_problem_repo = Mock()
            
            # Load problems from our demo repository
            problems = self._load_demo_problems()
            mock_problem_repo.list_problems.return_value = problems
            mock_problem_repo_class.return_value = mock_problem_repo
            
            # Generate static site
            manager = WebDeploymentManager(self.repo_path)
            manager.problem_repo = mock_problem_repo
            
            # Override the _load_problem_content method to read our demo files
            def mock_load_content(problem):
                problem_dir = self.repo_path / problem.get("type") / problem.get("problem_id")
                content = {}
                
                latex_file = problem_dir / "problem.tex"
                if latex_file.exists():
                    content["latex"] = latex_file.read_text()
                
                solution_file = problem_dir / "solution.tex"
                if solution_file.exists():
                    content["solution"] = solution_file.read_text()
                
                return content
            
            # Patch the content loading
            generator = StaticSiteGenerator(self.repo_path, self.static_site_path)
            generator.problem_repo = mock_problem_repo
            generator._load_problem_content = mock_load_content
            
            generator.generate_site()
            
        print(f"✅ Static site generated at: {self.static_site_path}")
        return self.static_site_path
    
    def _load_demo_problems(self):
        """Load problems from the demo repository structure."""
        problems = []
        
        for problem_type in ["canonical", "derived", "variants"]:
            type_dir = self.repo_path / problem_type
            if not type_dir.exists():
                continue
            
            for problem_dir in type_dir.iterdir():
                if not problem_dir.is_dir():
                    continue
                
                metadata_file = problem_dir / "metadata.yaml"
                if metadata_file.exists():
                    with open(metadata_file, 'r') as f:
                        metadata = yaml.safe_load(f)
                    problems.append(metadata)
        
        return problems
    
    def start_api_server(self, port: int = 5000):
        """Start the REST API server for browser testing."""
        print(f"🚀 Starting REST API server on port {port}...")
        
        # Mock the Git components
        from unittest.mock import Mock, patch
        
        with patch('maya.core.rest_api.GitRepository'), \
             patch('maya.core.rest_api.GitProblemRepository') as mock_problem_repo_class:
            
            # Create mock problem repository
            mock_problem_repo = Mock()
            problems = self._load_demo_problems()
            mock_problem_repo.list_problems.return_value = problems
            mock_problem_repo_class.return_value = mock_problem_repo
            
            # Create API server
            api = MayaRestAPI(self.repo_path, host="localhost", port=port)
            api.problem_repo = mock_problem_repo
            
            # Override content loading
            def mock_load_content(problem):
                problem_dir = self.repo_path / problem.get("type") / problem.get("problem_id")
                content = {}
                
                latex_file = problem_dir / "problem.tex"
                if latex_file.exists():
                    content["latex"] = latex_file.read_text()
                
                solution_file = problem_dir / "solution.tex"
                if solution_file.exists():
                    content["solution"] = solution_file.read_text()
                
                return content
            
            api._load_problem_content = mock_load_content
            
            print(f"🌐 API server running at: http://localhost:{port}")
            print("📋 Available endpoints:")
            print(f"   • http://localhost:{port}/api/health")
            print(f"   • http://localhost:{port}/api/problems")
            print(f"   • http://localhost:{port}/api/problems/phy_mechanics_001")
            print(f"   • http://localhost:{port}/api/search?q=physics")
            print("\n💡 Press Ctrl+C to stop the server")
            
            try:
                api.run(debug=True)
            except KeyboardInterrupt:
                print("\n👋 API server stopped")
    
    def open_in_browser(self, path_type: str = "static"):
        """Open the generated site in browser."""
        if path_type == "static":
            index_file = self.static_site_path / "index.html"
            if index_file.exists():
                url = f"file://{index_file.absolute()}"
                print(f"🌐 Opening static site in browser: {url}")
                webbrowser.open(url)
            else:
                print("❌ Static site not found. Run generate_static_site() first.")
        elif path_type == "api":
            url = "http://localhost:5000/api/health"
            print(f"🌐 Opening API endpoint in browser: {url}")
            webbrowser.open(url)
    
    def cleanup(self):
        """Clean up demo files."""
        import shutil
        if self.demo_dir.exists():
            shutil.rmtree(self.demo_dir)
            print(f"🧹 Cleaned up demo directory: {self.demo_dir}")


def main():
    """Main demo function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Maya Web Deployment Demo")
    parser.add_argument("--mode", choices=["static", "api", "both"], default="both",
                       help="Demo mode: static site, API server, or both")
    parser.add_argument("--port", type=int, default=5000,
                       help="Port for API server (default: 5000)")
    parser.add_argument("--no-browser", action="store_true",
                       help="Don't automatically open browser")
    parser.add_argument("--cleanup", action="store_true",
                       help="Clean up demo files and exit")
    
    args = parser.parse_args()
    
    demo = MayaWebDemo()
    
    if args.cleanup:
        demo.cleanup()
        return
    
    try:
        # Setup demo repository
        demo.setup_demo_repository()
        
        if args.mode in ["static", "both"]:
            # Generate static site
            static_path = demo.generate_static_site()
            
            if not args.no_browser:
                demo.open_in_browser("static")
            
            print(f"\n📁 Static site files:")
            print(f"   • Main page: {static_path / 'index.html'}")
            print(f"   • Documentation: {static_path / 'documentation.html'}")
            print(f"   • API data: {static_path / 'api' / 'problems.json'}")
            print(f"   • Problem pages: {static_path / 'problems'}/*.html")
        
        if args.mode in ["api", "both"]:
            if args.mode == "both":
                input("\n⏸️  Press Enter to start API server (or Ctrl+C to exit)...")
            
            if not args.no_browser:
                # Open browser after a short delay
                import threading
                def open_browser_delayed():
                    time.sleep(2)
                    demo.open_in_browser("api")
                
                threading.Thread(target=open_browser_delayed, daemon=True).start()
            
            # Start API server (this will block)
            demo.start_api_server(args.port)
    
    except KeyboardInterrupt:
        print("\n👋 Demo interrupted")
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()