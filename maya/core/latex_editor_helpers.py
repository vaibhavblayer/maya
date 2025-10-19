"""
LaTeX Editor Helper Functions for Content Creators.

This module provides utilities to make LaTeX editing more effective for content creators,
including syntax highlighting, auto-completion suggestions, and common error fixes.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum

from maya.core.latex_templates import LaTeXTemplateEngine, TemplateContext
from maya.core.schemas import ProblemFormType, Subject


class LaTeXElementType(str, Enum):
    """Types of LaTeX elements for editing assistance."""
    ENVIRONMENT = "environment"
    COMMAND = "command"
    MATH = "math"
    OPTION = "option"
    PACKAGE = "package"


@dataclass
class LaTeXSuggestion:
    """Suggestion for LaTeX editing."""
    text: str
    description: str
    element_type: LaTeXElementType
    insert_text: str
    cursor_position: int = 0  # Position to place cursor after insertion


@dataclass
class LaTeXError:
    """LaTeX error with suggested fix."""
    line_number: int
    column: int
    error_type: str
    message: str
    suggested_fix: Optional[str] = None


class LaTeXEditingAssistant:
    """
    Provides editing assistance for LaTeX content creators.
    
    Features:
    - Auto-completion suggestions
    - Common error detection and fixes
    - Template insertion
    - Syntax validation
    """
    
    def __init__(self):
        """Initialize the editing assistant."""
        self.template_engine = LaTeXTemplateEngine()
        self._load_common_patterns()
    
    def _load_common_patterns(self) -> None:
        """Load common LaTeX patterns and suggestions."""
        
        # Common environments
        self.environments = {
            'enumerate': {
                'description': 'Numbered list',
                'template': '\\begin{enumerate}\n\\item \n\\end{enumerate}',
                'cursor_offset': -17  # Position after \item
            },
            'itemize': {
                'description': 'Bulleted list',
                'template': '\\begin{itemize}\n\\item \n\\end{itemize}',
                'cursor_offset': -15
            },
            'tasks': {
                'description': 'MCQ options (Maya specific)',
                'template': '\\begin{tasks}(4)\n\\task Option A\n\\task Option B \\ans\n\\task Option C\n\\task Option D\n\\end{tasks}',
                'cursor_offset': -50
            },
            'solution': {
                'description': 'Solution environment',
                'template': '\\begin{solution}\n\n\\end{solution}',
                'cursor_offset': -15
            },
            'tikzpicture': {
                'description': 'TikZ diagram',
                'template': '\\begin{tikzpicture}\n\\draw (0,0) -- (1,1);\n\\end{tikzpicture}',
                'cursor_offset': -20
            },
            'align': {
                'description': 'Aligned equations',
                'template': '\\begin{align}\n &= \\\\\n &= \n\\end{align}',
                'cursor_offset': -20
            }
        }
        
        # Common commands
        self.commands = {
            'frac': {
                'description': 'Fraction',
                'template': '\\frac{}{}',
                'cursor_offset': -3
            },
            'sqrt': {
                'description': 'Square root',
                'template': '\\sqrt{}',
                'cursor_offset': -1
            },
            'textbf': {
                'description': 'Bold text',
                'template': '\\textbf{}',
                'cursor_offset': -1
            },
            'underline': {
                'description': 'Underlined text/blank',
                'template': '\\underline{\\hspace{3cm}}',
                'cursor_offset': 0
            },
            'ans': {
                'description': 'Mark correct answer (Maya specific)',
                'template': '\\ans',
                'cursor_offset': 0
            }
        }
        
        # Math symbols
        self.math_symbols = {
            'alpha': '\\alpha',
            'beta': '\\beta',
            'gamma': '\\gamma',
            'delta': '\\delta',
            'epsilon': '\\epsilon',
            'theta': '\\theta',
            'lambda': '\\lambda',
            'mu': '\\mu',
            'pi': '\\pi',
            'sigma': '\\sigma',
            'phi': '\\phi',
            'omega': '\\omega',
            'infty': '\\infty',
            'sum': '\\sum',
            'int': '\\int',
            'partial': '\\partial',
            'nabla': '\\nabla',
            'pm': '\\pm',
            'times': '\\times',
            'cdot': '\\cdot',
            'leq': '\\leq',
            'geq': '\\geq',
            'neq': '\\neq',
            'approx': '\\approx',
            'rightarrow': '\\rightarrow',
            'leftarrow': '\\leftarrow',
            'Rightarrow': '\\Rightarrow',
            'Leftarrow': '\\Leftarrow'
        }
    
    def get_suggestions(self, text: str, cursor_position: int) -> List[LaTeXSuggestion]:
        """
        Get auto-completion suggestions based on current text and cursor position.
        
        Args:
            text: Current LaTeX text
            cursor_position: Current cursor position
            
        Returns:
            List of suggestions
        """
        suggestions = []
        
        # Get text before cursor
        before_cursor = text[:cursor_position]
        
        # Check if we're in a command context
        if before_cursor.endswith('\\'):
            # Suggest commands
            for cmd, info in self.commands.items():
                suggestions.append(LaTeXSuggestion(
                    text=cmd,
                    description=info['description'],
                    element_type=LaTeXElementType.COMMAND,
                    insert_text=info['template'][1:],  # Remove leading backslash
                    cursor_position=len(info['template']) + info['cursor_offset']
                ))
                
            # Suggest math symbols
            for symbol, latex in self.math_symbols.items():
                suggestions.append(LaTeXSuggestion(
                    text=symbol,
                    description=f'Math symbol: {latex}',
                    element_type=LaTeXElementType.MATH,
                    insert_text=latex[1:],  # Remove leading backslash
                    cursor_position=len(latex)
                ))
        
        # Check if we're starting an environment
        elif before_cursor.endswith('\\begin{'):
            for env, info in self.environments.items():
                suggestions.append(LaTeXSuggestion(
                    text=env,
                    description=info['description'],
                    element_type=LaTeXElementType.ENVIRONMENT,
                    insert_text=f"{env}}}\n{info['template'].split('}', 1)[1]}",
                    cursor_position=len(env) + 2 + info['cursor_offset']
                ))
        
        # Check for partial matches
        elif '\\' in before_cursor:
            # Find the last backslash
            last_backslash = before_cursor.rfind('\\')
            partial = before_cursor[last_backslash + 1:]
            
            # Suggest matching commands
            for cmd, info in self.commands.items():
                if cmd.startswith(partial):
                    suggestions.append(LaTeXSuggestion(
                        text=cmd,
                        description=info['description'],
                        element_type=LaTeXElementType.COMMAND,
                        insert_text=cmd[len(partial):] + info['template'][len(cmd) + 1:],
                        cursor_position=len(cmd) - len(partial) + len(info['template']) - len(cmd) - 1 + info['cursor_offset']
                    ))
        
        return suggestions[:10]  # Limit to top 10 suggestions
    
    def detect_errors(self, text: str) -> List[LaTeXError]:
        """
        Detect common LaTeX errors and suggest fixes.
        
        Args:
            text: LaTeX text to analyze
            
        Returns:
            List of detected errors with suggested fixes
        """
        errors = []
        lines = text.splitlines()
        
        for line_num, line in enumerate(lines, 1):
            # Check for unbalanced braces
            open_braces = line.count('{')
            close_braces = line.count('}')
            if open_braces != close_braces:
                errors.append(LaTeXError(
                    line_number=line_num,
                    column=0,
                    error_type="unbalanced_braces",
                    message=f"Unbalanced braces: {open_braces} open, {close_braces} close",
                    suggested_fix="Add missing braces to balance the line"
                ))
            
            # Check for common typos
            if '\\begn{' in line:
                errors.append(LaTeXError(
                    line_number=line_num,
                    column=line.find('\\begn{'),
                    error_type="typo",
                    message="Typo in \\begin command",
                    suggested_fix="Change \\begn{ to \\begin{"
                ))
            
            if '\\ned{' in line:
                errors.append(LaTeXError(
                    line_number=line_num,
                    column=line.find('\\ned{'),
                    error_type="typo",
                    message="Typo in \\end command",
                    suggested_fix="Change \\ned{ to \\end{"
                ))
            
            # Check for missing $ in math mode
            if re.search(r'[^$]\\frac[^$]', line) or re.search(r'[^$]\\sqrt[^$]', line):
                errors.append(LaTeXError(
                    line_number=line_num,
                    column=0,
                    error_type="missing_math_mode",
                    message="Math commands outside math mode",
                    suggested_fix="Wrap math commands in $ or \\[ \\]"
                ))
            
            # Check for unclosed environments
            begin_matches = re.findall(r'\\begin\{([^}]+)\}', line)
            end_matches = re.findall(r'\\end\{([^}]+)\}', line)
            
            for env in begin_matches:
                if env not in end_matches:
                    # Check if it's closed in subsequent lines (simple check)
                    remaining_text = '\n'.join(lines[line_num:])
                    if f'\\end{{{env}}}' not in remaining_text:
                        errors.append(LaTeXError(
                            line_number=line_num,
                            column=line.find(f'\\begin{{{env}}}'),
                            error_type="unclosed_environment",
                            message=f"Environment '{env}' not closed",
                            suggested_fix=f"Add \\end{{{env}}} to close the environment"
                        ))
        
        return errors
    
    def format_code(self, text: str) -> str:
        """
        Format LaTeX code for better readability.
        
        Args:
            text: LaTeX text to format
            
        Returns:
            Formatted LaTeX text
        """
        lines = text.splitlines()
        formatted_lines = []
        indent_level = 0
        
        for line in lines:
            stripped = line.strip()
            
            # Decrease indent for \end commands
            if stripped.startswith('\\end{'):
                indent_level = max(0, indent_level - 1)
            
            # Add indentation
            if stripped:
                formatted_lines.append('  ' * indent_level + stripped)
            else:
                formatted_lines.append('')
            
            # Increase indent for \begin commands
            if stripped.startswith('\\begin{'):
                indent_level += 1
        
        return '\n'.join(formatted_lines)
    
    def insert_template_snippet(self, problem_type: str, context_data: Dict[str, Any]) -> str:
        """
        Generate a template snippet for a specific problem type.
        
        Args:
            problem_type: Type of problem (mcq, integer, etc.)
            context_data: Context data for template generation
            
        Returns:
            Generated template snippet
        """
        # Create template context
        context = TemplateContext(
            problem_id=context_data.get('problem_id', 'new_problem'),
            subject=context_data.get('subject', 'Physics'),
            chapter=context_data.get('chapter', 'General'),
            topics=context_data.get('topics', []),
            difficulty=context_data.get('difficulty', 2),
            statement=context_data.get('statement', 'Problem statement here'),
            solution=context_data.get('solution', 'Solution steps here')
        )
        
        # Generate appropriate template
        if problem_type == 'mcq_single':
            context.options = {
                'A': 'Option A',
                'B': 'Option B', 
                'C': 'Option C',
                'D': 'Option D'
            }
            context.correct_answer = 'A'
            return self.template_engine.generate_derived_template(
                ProblemFormType.MCQ_SINGLE, context
            )
        elif problem_type == 'integer':
            context.answer_data = {'value': 42, 'unit': 'units'}
            return self.template_engine.generate_derived_template(
                ProblemFormType.INTEGER, context
            )
        elif problem_type == 'subjective':
            return self.template_engine.generate_derived_template(
                ProblemFormType.SUBJECTIVE, context
            )
        else:
            return self.template_engine.generate_canonical_template(context)
    
    def get_editing_tips(self, problem_type: Optional[str] = None) -> List[str]:
        """
        Get editing tips for LaTeX content creators.
        
        Args:
            problem_type: Specific problem type for targeted tips
            
        Returns:
            List of editing tips
        """
        general_tips = [
            "Use \\textbf{} for bold text instead of {\\bf }",
            "Wrap math expressions in $ for inline math or \\[ \\] for display math",
            "Use \\frac{numerator}{denominator} for fractions",
            "Use \\begin{solution} ... \\end{solution} for solution sections",
            "Mark correct answers with \\ans in MCQ problems",
            "Use \\underline{\\hspace{3cm}} for fill-in-the-blank spaces",
            "Always close environments with matching \\end{} commands",
            "Use % for comments to document your LaTeX code",
            "Keep lines reasonably short for better readability",
            "Use consistent indentation for nested environments"
        ]
        
        if problem_type == 'mcq':
            return general_tips + [
                "Use \\begin{tasks}(4) for 4-column MCQ layout",
                "Use \\task for each option",
                "Mark the correct answer with \\ans after the option text",
                "Keep options concise and parallel in structure"
            ]
        elif problem_type == 'integer':
            return general_tips + [
                "Use \\underline{\\hspace{3cm}} for the answer blank",
                "Include units after the blank space",
                "Use \\textbf{Answer:} to clearly mark the answer section",
                "Ensure numerical answers are reasonable and realistic"
            ]
        elif problem_type == 'tikz':
            return general_tips + [
                "Start with \\begin{tikzpicture} and end with \\end{tikzpicture}",
                "Use \\draw for lines and shapes",
                "Use \\node for text labels",
                "Specify coordinates as (x,y) pairs",
                "Use -- for straight lines and .. for curves",
                "Add [->] for arrows: \\draw[->] (0,0) -- (1,1);"
            ]
        
        return general_tips
    
    def validate_problem_structure(self, text: str, problem_type: str) -> Tuple[bool, List[str]]:
        """
        Validate that a problem has the required structure for its type.
        
        Args:
            text: LaTeX text to validate
            problem_type: Expected problem type
            
        Returns:
            Tuple of (is_valid, list_of_issues)
        """
        issues = []
        
        if problem_type == 'mcq_single':
            if '\\begin{tasks}' not in text and '\\begin{enumerate}' not in text:
                issues.append("MCQ problem should have options (use \\begin{tasks} or \\begin{enumerate})")
            if '\\ans' not in text:
                issues.append("MCQ problem should mark correct answer with \\ans")
                
        elif problem_type == 'integer':
            if '\\underline{' not in text:
                issues.append("Integer problem should have answer blank (use \\underline{\\hspace{3cm}})")
            if '\\textbf{Answer:}' not in text:
                issues.append("Integer problem should have answer section")
                
        elif problem_type == 'subjective':
            if len(text.strip()) < 100:
                issues.append("Subjective problem seems too short")
                
        # Common checks for all types
        if '\\begin{solution}' not in text and 'solution' in text.lower():
            issues.append("Consider using \\begin{solution} environment for solutions")
            
        if text.count('{') != text.count('}'):
            issues.append("Unbalanced braces in LaTeX code")
            
        return len(issues) == 0, issues


class LaTeXSnippetManager:
    """Manages reusable LaTeX snippets for common patterns."""
    
    def __init__(self):
        """Initialize snippet manager with common snippets."""
        self.snippets = {
            'physics_diagram': {
                'name': 'Physics Diagram Template',
                'content': '''\\begin{center}
\\begin{tikzpicture}
% Add your diagram here
\\draw[->] (0,0) -- (3,0) node[right] {$x$};
\\draw[->] (0,0) -- (0,2) node[above] {$y$};
\\end{tikzpicture}
\\end{center}''',
                'description': 'Basic coordinate system for physics diagrams'
            },
            
            'mcq_template': {
                'name': 'MCQ Problem Template',
                'content': '''Problem statement here.

\\begin{tasks}(2)
\\task Option A
\\task Option B \\ans
\\task Option C  
\\task Option D
\\end{tasks}''',
                'description': 'Standard MCQ format with 2-column layout'
            },
            
            'equation_steps': {
                'name': 'Step-by-step Equations',
                'content': '''\\begin{align}
\\text{Starting equation:} \\quad & \\text{equation here} \\\\
\\text{Substitute values:} \\quad & \\text{substitution} \\\\
\\text{Simplify:} \\quad & \\text{result}
\\end{align}''',
                'description': 'Template for showing equation solving steps'
            },
            
            'solution_template': {
                'name': 'Solution Template',
                'content': '''\\begin{solution}
\\textbf{Given:} List given information

\\textbf{Find:} What we need to find

\\textbf{Solution:}
Step 1: First step explanation
Step 2: Second step explanation
Step 3: Final calculation

\\textbf{Answer:} Final answer with units
\\end{solution}''',
                'description': 'Structured solution format'
            }
        }
    
    def get_snippet(self, snippet_name: str) -> Optional[str]:
        """Get a snippet by name."""
        return self.snippets.get(snippet_name, {}).get('content')
    
    def list_snippets(self) -> Dict[str, str]:
        """List all available snippets with descriptions."""
        return {name: info['description'] for name, info in self.snippets.items()}
    
    def add_custom_snippet(self, name: str, content: str, description: str) -> None:
        """Add a custom snippet."""
        self.snippets[name] = {
            'name': name,
            'content': content,
            'description': description
        }