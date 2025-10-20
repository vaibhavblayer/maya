"""
Test fixtures for content module.

This module provides reusable test fixtures for LaTeX processing,
template generation, and content validation testing.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import Mock

from maya.core.content.template_engine import TemplateEngine


@pytest.fixture
def temp_content_dir():
    """Create a temporary directory for content testing."""
    temp_dir = tempfile.mkdtemp()
    content_path = Path(temp_dir)
    
    try:
        yield content_path
    finally:
        shutil.rmtree(temp_dir)


@pytest.fixture
def sample_latex_content():
    """Provide sample LaTeX content for testing."""
    return {
        'canonical_problem': r'''
\documentclass{article}
\usepackage{amsmath}
\usepackage{amsfonts}

\begin{document}

\begin{problem}
A particle of mass $m = 2 \, \text{kg}$ is moving with velocity $\vec{v} = 3\hat{i} + 4\hat{j} \, \text{m/s}$.
Calculate the kinetic energy of the particle.

Given:
\begin{itemize}
\item Mass: $m = 2 \, \text{kg}$
\item Velocity: $\vec{v} = 3\hat{i} + 4\hat{j} \, \text{m/s}$
\end{itemize}

Find: Kinetic energy $K$
\end{problem}

\end{document}
        '''.strip(),
        
        'mcq_problem': r'''
\documentclass{article}
\usepackage{amsmath}
\usepackage{multicol}

\begin{document}

\begin{problem}
A particle of mass $m = 2 \, \text{kg}$ moves with velocity $\vec{v} = 3\hat{i} + 4\hat{j} \, \text{m/s}$.
What is the kinetic energy of the particle?

\begin{choices}
\choice $12 \, \text{J}$
\choice $25 \, \text{J}$
\choice $50 \, \text{J}$
\choice $100 \, \text{J}$
\end{choices}
\end{problem}

\end{document}
        '''.strip(),
        
        'integer_problem': r'''
\documentclass{article}
\usepackage{amsmath}

\begin{document}

\begin{problem}
A particle of mass $2 \, \text{kg}$ moves with velocity $\vec{v} = 3\hat{i} + 4\hat{j} \, \text{m/s}$.
The kinetic energy of the particle is $K = \frac{1}{2}mv^2$ where $v = |\vec{v}|$.
Calculate the kinetic energy in Joules. Enter your answer as an integer.

\textbf{Answer:} \underline{\hspace{3cm}} J
\end{problem}

\end{document}
        '''.strip(),
        
        'subjective_problem': r'''
\documentclass{article}
\usepackage{amsmath}

\begin{document}

\begin{problem}
A particle of mass $m = 2 \, \text{kg}$ is moving with velocity $\vec{v} = 3\hat{i} + 4\hat{j} \, \text{m/s}$.

\begin{enumerate}
\item Calculate the magnitude of the velocity vector.
\item Derive the expression for kinetic energy and calculate its value.
\item Explain the physical significance of kinetic energy in this context.
\end{enumerate}
\end{problem}

\end{document}
        '''.strip()
    }


@pytest.fixture
def sample_latex_solutions():
    """Provide sample LaTeX solutions for testing."""
    return {
        'canonical_solution': r'''
\begin{solution}
The kinetic energy of a particle is given by:
$$K = \frac{1}{2}mv^2$$

First, we calculate the magnitude of velocity:
$$|\vec{v}| = \sqrt{v_x^2 + v_y^2} = \sqrt{3^2 + 4^2} = \sqrt{9 + 16} = \sqrt{25} = 5 \, \text{m/s}$$

Now we can calculate the kinetic energy:
$$K = \frac{1}{2} \times 2 \times 5^2 = \frac{1}{2} \times 2 \times 25 = 25 \, \text{J}$$

Therefore, the kinetic energy of the particle is $25 \, \text{J}$.
\end{solution}
        '''.strip(),
        
        'mcq_solution': r'''
\begin{solution}
Step 1: Calculate velocity magnitude
$$|\vec{v}| = \sqrt{3^2 + 4^2} = 5 \, \text{m/s}$$

Step 2: Apply kinetic energy formula
$$K = \frac{1}{2}mv^2 = \frac{1}{2} \times 2 \times 5^2 = 25 \, \text{J}$$

The correct answer is (B) $25 \, \text{J}$.
\end{solution}
        '''.strip(),
        
        'integer_solution': r'''
\begin{solution}
Velocity magnitude: $|\vec{v}| = \sqrt{3^2 + 4^2} = 5 \, \text{m/s}$
Kinetic energy: $K = \frac{1}{2} \times 2 \times 5^2 = 25 \, \text{J}$

Answer: 25
\end{solution}
        '''.strip()
    }


@pytest.fixture
def sample_template_contexts():
    """Provide sample template contexts for testing."""
    return {
        'canonical_context': {
            'problem_id': 'phy_mechanics_001',
            'subject': 'Physics',
            'chapter': 'Classical Mechanics',
            'topic': 'Kinetic Energy',
            'difficulty': 2,
            'mass': '2',
            'velocity_x': '3',
            'velocity_y': '4',
            'velocity_magnitude': '5',
            'kinetic_energy': '25'
        },
        
        'mcq_context': {
            'problem_id': 'phy_mechanics_001_mcq',
            'parent_id': 'phy_mechanics_001',
            'choices': [
                {'label': 'A', 'value': '12', 'unit': 'J'},
                {'label': 'B', 'value': '25', 'unit': 'J', 'correct': True},
                {'label': 'C', 'value': '50', 'unit': 'J'},
                {'label': 'D', 'value': '100', 'unit': 'J'}
            ],
            'correct_answer': 'B'
        },
        
        'variant_context': {
            'problem_id': 'phy_mechanics_001_var_001',
            'parent_id': 'phy_mechanics_001',
            'strategy': 'numerical',
            'parameters': {
                'mass': '3',
                'velocity_x': '2',
                'velocity_y': '6',
                'velocity_magnitude': '6.32',
                'kinetic_energy': '60'
            }
        }
    }


@pytest.fixture
def sample_latex_templates():
    """Provide sample LaTeX templates for testing."""
    return {
        'canonical_template': r'''
\documentclass{article}
\usepackage{amsmath}

\begin{document}

\begin{problem}
A particle of mass $m = {{mass}} \, \text{kg}$ is moving with velocity 
$\vec{v} = {{velocity_x}}\hat{i} + {{velocity_y}}\hat{j} \, \text{m/s}$.
Calculate the kinetic energy of the particle.
\end{problem}

\end{document}
        '''.strip(),
        
        'mcq_template': r'''
\documentclass{article}
\usepackage{amsmath}

\begin{document}

\begin{problem}
{{problem_statement}}

\begin{choices}
{% for choice in choices %}
\choice {{choice.value}} \, {{choice.unit}}
{% endfor %}
\end{choices}
\end{problem}

\end{document}
        '''.strip(),
        
        'solution_template': r'''
\begin{solution}
{{solution_steps}}

Therefore, the answer is {{final_answer}}.
\end{solution}
        '''.strip()
    }


@pytest.fixture
def mock_latex_processor():
    """Provide mock LaTeX processor for testing."""
    mock_processor = Mock()
    mock_processor.compile_latex.return_value = {
        'success': True,
        'output_file': '/tmp/output.pdf',
        'log': 'LaTeX compilation successful'
    }
    mock_processor.validate_syntax.return_value = {
        'valid': True,
        'errors': [],
        'warnings': []
    }
    mock_processor.extract_content.return_value = {
        'problems': ['Problem content'],
        'solutions': ['Solution content'],
        'metadata': {'title': 'Test Document'}
    }
    return mock_processor


@pytest.fixture
def mock_template_engine():
    """Provide mock template engine for testing."""
    mock_engine = Mock()
    mock_engine.generate_canonical_template.return_value = "Canonical template"
    mock_engine.generate_derived_template.return_value = "Derived template"
    mock_engine.generate_variant_template.return_value = "Variant template"
    mock_engine.render_template.return_value = "Rendered template"
    mock_engine.validate_template.return_value = {'valid': True, 'errors': []}
    return mock_engine


class ContentTestUtils:
    """Utility class for content testing."""
    
    @staticmethod
    def create_test_latex_file(content: str, file_path: Path) -> Path:
        """Create a test LaTeX file with given content."""
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding='utf-8')
        return file_path
    
    @staticmethod
    def validate_latex_syntax(content: str) -> Dict[str, Any]:
        """Validate LaTeX syntax (simplified for testing)."""
        errors = []
        warnings = []
        
        # Basic syntax checks
        if content.count('{') != content.count('}'):
            errors.append("Mismatched braces")
        
        if content.count('$') % 2 != 0:
            errors.append("Mismatched math delimiters")
        
        if '\\begin{document}' not in content and '\\documentclass' in content:
            errors.append("Missing \\begin{document}")
        
        if '\\end{document}' not in content and '\\begin{document}' in content:
            errors.append("Missing \\end{document}")
        
        return {
            'valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings
        }
    
    @staticmethod
    def extract_latex_environments(content: str, environment: str) -> List[str]:
        """Extract content from LaTeX environments."""
        import re
        pattern = rf'\\begin{{{environment}}}(.*?)\\end{{{environment}}}'
        matches = re.findall(pattern, content, re.DOTALL)
        return [match.strip() for match in matches]
    
    @staticmethod
    def count_latex_commands(content: str, command: str) -> int:
        """Count occurrences of a LaTeX command."""
        import re
        pattern = rf'\\{command}(?:\s|{{|\[|$)'
        return len(re.findall(pattern, content))
    
    @staticmethod
    def replace_template_variables(template: str, context: Dict[str, Any]) -> str:
        """Replace template variables with context values (simple implementation)."""
        result = template
        for key, value in context.items():
            placeholder = f'{{{{{key}}}}}'
            result = result.replace(placeholder, str(value))
        return result
    
    @staticmethod
    def create_problem_with_assets(content_dir: Path, problem_id: str, 
                                 latex_content: str, assets: List[str] = None) -> Dict[str, Path]:
        """Create a problem with LaTeX content and assets."""
        problem_dir = content_dir / problem_id
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Create LaTeX file
        latex_file = problem_dir / "problem.tex"
        latex_file.write_text(latex_content, encoding='utf-8')
        
        # Create asset files
        asset_files = {}
        if assets:
            assets_dir = problem_dir / "assets"
            assets_dir.mkdir(exist_ok=True)
            
            for asset in assets:
                asset_file = assets_dir / asset
                asset_file.write_text(f"Mock asset content for {asset}", encoding='utf-8')
                asset_files[asset] = asset_file
        
        return {
            'problem_dir': problem_dir,
            'latex_file': latex_file,
            **asset_files
        }
    
    @staticmethod
    def compare_latex_content(content1: str, content2: str, ignore_whitespace: bool = True) -> bool:
        """Compare LaTeX content, optionally ignoring whitespace differences."""
        if ignore_whitespace:
            import re
            # Normalize whitespace
            content1 = re.sub(r'\s+', ' ', content1.strip())
            content2 = re.sub(r'\s+', ' ', content2.strip())
        
        return content1 == content2
    
    @staticmethod
    def generate_test_problems(count: int, base_template: str, 
                             context_generator) -> List[Dict[str, Any]]:
        """Generate multiple test problems from a template."""
        problems = []
        
        for i in range(count):
            context = context_generator(i)
            content = ContentTestUtils.replace_template_variables(base_template, context)
            
            problem = {
                'problem_id': f'test_problem_{i:03d}',
                'latex_content': content,
                'context': context,
                'index': i
            }
            problems.append(problem)
        
        return problems


@pytest.fixture
def content_test_utils():
    """Provide content test utilities."""
    return ContentTestUtils


class LaTeXValidationUtils:
    """Utility class for LaTeX validation testing."""
    
    @staticmethod
    def validate_document_structure(content: str) -> Dict[str, Any]:
        """Validate LaTeX document structure."""
        issues = []
        
        # Check for document class
        if '\\documentclass' not in content:
            issues.append("Missing \\documentclass declaration")
        
        # Check for document environment
        if '\\begin{document}' not in content:
            issues.append("Missing \\begin{document}")
        
        if '\\end{document}' not in content:
            issues.append("Missing \\end{document}")
        
        # Check for balanced environments
        import re
        begin_pattern = r'\\begin\{([^}]+)\}'
        end_pattern = r'\\end\{([^}]+)\}'
        
        begins = re.findall(begin_pattern, content)
        ends = re.findall(end_pattern, content)
        
        for env in begins:
            if begins.count(env) != ends.count(env):
                issues.append(f"Unbalanced environment: {env}")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'environments': list(set(begins))
        }
    
    @staticmethod
    def validate_math_environments(content: str) -> Dict[str, Any]:
        """Validate mathematical environments and syntax."""
        issues = []
        
        # Check for balanced math delimiters
        dollar_count = content.count('$')
        if dollar_count % 2 != 0:
            issues.append("Unbalanced $ delimiters")
        
        # Check for balanced braces in math mode
        import re
        math_sections = re.findall(r'\$([^$]+)\$', content)
        
        for math in math_sections:
            if math.count('{') != math.count('}'):
                issues.append(f"Unbalanced braces in math: {math[:20]}...")
        
        # Check for common math environments
        math_envs = ['equation', 'align', 'gather', 'multline']
        used_envs = []
        
        for env in math_envs:
            if f'\\begin{{{env}}}' in content:
                used_envs.append(env)
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'math_environments': used_envs,
            'math_sections_count': len(math_sections)
        }
    
    @staticmethod
    def extract_problem_metadata(content: str) -> Dict[str, Any]:
        """Extract metadata from LaTeX problem content."""
        metadata = {}
        
        # Extract title if present
        import re
        title_match = re.search(r'\\title\{([^}]+)\}', content)
        if title_match:
            metadata['title'] = title_match.group(1)
        
        # Extract author if present
        author_match = re.search(r'\\author\{([^}]+)\}', content)
        if author_match:
            metadata['author'] = author_match.group(1)
        
        # Count problems and solutions
        problem_count = len(re.findall(r'\\begin\{problem\}', content))
        solution_count = len(re.findall(r'\\begin\{solution\}', content))
        
        metadata['problem_count'] = problem_count
        metadata['solution_count'] = solution_count
        
        # Extract packages
        packages = re.findall(r'\\usepackage(?:\[[^\]]*\])?\{([^}]+)\}', content)
        metadata['packages'] = packages
        
        return metadata


@pytest.fixture
def latex_validation_utils():
    """Provide LaTeX validation utilities."""
    return LaTeXValidationUtils


class PerformanceContentUtils:
    """Utility class for content performance testing."""
    
    @staticmethod
    def benchmark_template_rendering(template_engine: TemplateEngine, 
                                   template: str, contexts: List[Dict], 
                                   iterations: int = 10) -> Dict[str, Any]:
        """Benchmark template rendering performance."""
        import time
        
        times = []
        for _ in range(iterations):
            start_time = time.time()
            
            for context in contexts:
                template_engine.render_template(template, context)
            
            end_time = time.time()
            times.append(end_time - start_time)
        
        return {
            'min_time': min(times),
            'max_time': max(times),
            'avg_time': sum(times) / len(times),
            'total_contexts': len(contexts),
            'contexts_per_second': len(contexts) / (sum(times) / iterations)
        }
    
    @staticmethod
    def create_large_latex_document(num_problems: int = 100) -> str:
        """Create a large LaTeX document for performance testing."""
        header = r'''
\documentclass{article}
\usepackage{amsmath}
\usepackage{amsfonts}
\begin{document}
        '''.strip()
        
        footer = r'''
\end{document}
        '''.strip()
        
        problems = []
        for i in range(num_problems):
            problem = f'''
\\begin{{problem}}
This is test problem number {i + 1}. 
Calculate the value of $x$ when $x^2 + {i}x + {i * 2} = 0$.
\\end{{problem}}

\\begin{{solution}}
Using the quadratic formula: $x = \\frac{{-{i} \\pm \\sqrt{{{i}^2 - 4 \\cdot 1 \\cdot {i * 2}}}}}{{2}}$
\\end{{solution}}
            '''.strip()
            problems.append(problem)
        
        return header + '\n\n' + '\n\n'.join(problems) + '\n\n' + footer


@pytest.fixture
def performance_content_utils():
    """Provide performance content utilities."""
    return PerformanceContentUtils