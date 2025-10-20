"""
LaTeX Content Validation and Quality Assurance System.

This module provides comprehensive validation for mathematical content,
LaTeX syntax, structure, and output quality to ensure high-quality
mathematical content in Maya problems.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from enum import Enum
import json

from maya.core.schemas import ProblemFormType, Subject


class ValidationSeverity(str, Enum):
    """Severity levels for validation issues."""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ValidationCategory(str, Enum):
    """Categories of validation checks."""
    MATHEMATICAL_NOTATION = "mathematical_notation"
    EQUATION_FORMATTING = "equation_formatting"
    TIKZ_DIAGRAMS = "tikz_diagrams"
    SYMBOL_USAGE = "symbol_usage"
    SYNTAX_STRUCTURE = "syntax_structure"
    CROSS_REFERENCES = "cross_references"
    ASSET_MANAGEMENT = "asset_management"
    OUTPUT_QUALITY = "output_quality"


@dataclass
class ValidationIssue:
    """Represents a validation issue found in LaTeX content."""
    category: ValidationCategory
    severity: ValidationSeverity
    message: str
    line_number: Optional[int] = None
    column: Optional[int] = None
    suggestion: Optional[str] = None
    code_snippet: Optional[str] = None


@dataclass
class ValidationResult:
    """Result of LaTeX content validation."""
    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    quality_score: float = 0.0
    compilation_successful: bool = False
    pdf_path: Optional[Path] = None

    def get_issues_by_category(self, category: ValidationCategory) -> List[ValidationIssue]:
        """Get all issues for a specific category."""
        return [issue for issue in self.issues if issue.category == category]

    def get_issues_by_severity(self, severity: ValidationSeverity) -> List[ValidationIssue]:
        """Get all issues for a specific severity level."""
        return [issue for issue in self.issues if issue.severity == severity]

    def has_errors(self) -> bool:
        """Check if there are any error-level issues."""
        return any(issue.severity == ValidationSeverity.ERROR for issue in self.issues)


class MathematicalContentValidator:
    """
    Validates mathematical notation and consistency in LaTeX content.

    Subtask 23.1: Analyze mathematical content validation
    - Review mathematical notation validation and consistency checks
    - Document equation formatting and rendering verification
    - Check TikZ diagram generation and validation
    - Analyze mathematical symbol usage and standardization
    """

    def __init__(self):
        """Initialize the mathematical content validator."""
        self._load_mathematical_standards()
        self._load_symbol_standards()
        self._load_equation_patterns()

    def _load_mathematical_standards(self) -> None:
        """Load mathematical notation standards and conventions."""
        # Standard mathematical notation conventions
        self.notation_standards = {
            'vectors': {
                'preferred': r'\vec{v}',
                'alternatives': [r'\mathbf{v}', r'\boldsymbol{v}'],
                'description': 'Vector notation should be consistent'
            },
            'derivatives': {
                'preferred': r'\frac{d}{dx}',
                'alternatives': [r'\frac{\partial}{\partial x}'],
                'description': 'Use appropriate derivative notation'
            },
            'integrals': {
                'preferred': r'\int_{a}^{b}',
                'alternatives': [r'\int\limits_{a}^{b}'],
                'description': 'Integral bounds should be properly formatted'
            },
            'matrices': {
                'preferred': r'\begin{pmatrix}',
                'alternatives': [r'\begin{bmatrix}', r'\begin{vmatrix}'],
                'description': 'Matrix notation should be appropriate for context'
            }
        }

        # Physics-specific notation standards
        self.physics_standards = {
            'units': {
                'pattern': r'\\,\\mathrm\{[^}]+\}',
                'description': 'Units should use \\mathrm{} with proper spacing'
            },
            'constants': {
                'g': r'g = 9.8\,\mathrm{m/s^2}',
                'c': r'c = 3 \times 10^8\,\mathrm{m/s}',
                'description': 'Physical constants should use standard values'
            }
        }

    def _load_symbol_standards(self) -> None:
        """Load mathematical symbol usage standards."""
        self.symbol_standards = {
            # Greek letters - common physics usage
            'alpha': {'contexts': ['angles', 'coefficients'], 'avoid_in': ['variables']},
            'beta': {'contexts': ['angles', 'coefficients'], 'avoid_in': ['common_variables']},
            'gamma': {'contexts': ['angles', 'ratios'], 'avoid_in': ['basic_algebra']},
            'theta': {'contexts': ['angles'], 'preferred_for': 'angular_measurements'},
            'omega': {'contexts': ['angular_frequency'], 'preferred_for': 'rotational_motion'},
            'lambda': {'contexts': ['wavelength', 'eigenvalues'], 'avoid_confusion': True},

            # Common symbols
            'times': {'use': r'\times', 'avoid': r'*', 'context': 'multiplication'},
            'cdot': {'use': r'\cdot', 'context': 'dot_product'},
            'pm': {'use': r'\pm', 'context': 'plus_minus'},

            # Comparison operators
            'leq': {'use': r'\leq', 'avoid': r'<='},
            'geq': {'use': r'\geq', 'avoid': r'>='},
            'neq': {'use': r'\neq', 'avoid': r'!='},
            'approx': {'use': r'\approx', 'avoid': r'~'},
        }

    def _load_equation_patterns(self) -> None:
        """Load equation formatting patterns and standards."""
        self.equation_patterns = {
            'align_environment': {
                'pattern': r'\\begin\{align\*?\}.*?\\end\{align\*?\}',
                'description': 'Multi-line equations should use align environment'
            },
            'equation_numbering': {
                'pattern': r'\\begin\{equation\}.*?\\end\{equation\}',
                'description': 'Important equations should be numbered'
            },
            'inline_math': {
                'pattern': r'\$[^$]+\$',
                'description': 'Inline math should use single dollar signs'
            },
            'display_math': {
                'pattern': r'\\\[.*?\\\]',
                'description': 'Display math should use \\[ \\] or equation environment'
            }
        }

    def validate_mathematical_notation(self, latex_content: str) -> List[ValidationIssue]:
        """Validate mathematical notation consistency and standards."""
        issues = []
        lines = latex_content.splitlines()

        for line_num, line in enumerate(lines, 1):
            # Check vector notation consistency
            vector_patterns = [r'\\vec\{', r'\\mathbf\{', r'\\boldsymbol\{']
            found_patterns = [p for p in vector_patterns if re.search(p, line)]

            if len(found_patterns) > 1:
                issues.append(ValidationIssue(
                    category=ValidationCategory.MATHEMATICAL_NOTATION,
                    severity=ValidationSeverity.WARNING,
                    message="Inconsistent vector notation in same line",
                    line_number=line_num,
                    suggestion="Use consistent vector notation throughout the document",
                    code_snippet=line.strip()
                ))

            # Check unit formatting
            # Numbers followed by letters not in braces
            unit_pattern = r'[0-9]+\s*[a-zA-Z]+(?![}])'
            if re.search(unit_pattern, line) and not re.search(r'\\mathrm\{', line):
                issues.append(ValidationIssue(
                    category=ValidationCategory.MATHEMATICAL_NOTATION,
                    severity=ValidationSeverity.WARNING,
                    message="Units should use \\mathrm{} formatting",
                    line_number=line_num,
                    suggestion="Use \\mathrm{unit} for proper unit formatting",
                    code_snippet=line.strip()
                ))

            # Check for deprecated symbols
            deprecated_symbols = {
                r'\*': r'\times or \cdot',
                r'<=': r'\leq',
                r'>=': r'\geq',
                r'!=': r'\neq',
                r'~': r'\approx'
            }

            for deprecated, replacement in deprecated_symbols.items():
                if re.search(deprecated, line):
                    issues.append(ValidationIssue(
                        category=ValidationCategory.MATHEMATICAL_NOTATION,
                        severity=ValidationSeverity.INFO,
                        message=f"Consider using LaTeX symbol instead of {deprecated}",
                        line_number=line_num,
                        suggestion=f"Replace with {replacement}",
                        code_snippet=line.strip()
                    ))

        return issues

    def validate_equation_formatting(self, latex_content: str) -> List[ValidationIssue]:
        """Validate equation formatting and rendering standards."""
        issues = []
        lines = latex_content.splitlines()

        # Check for proper equation environments
        in_math_mode = False
        math_env_stack = []

        for line_num, line in enumerate(lines, 1):
            # Track math environments
            begin_matches = re.findall(
                r'\\begin\{(align\*?|equation\*?|gather\*?|multline\*?)\}', line)
            end_matches = re.findall(
                r'\\end\{(align\*?|equation\*?|gather\*?|multline\*?)\}', line)

            for env in begin_matches:
                math_env_stack.append((env, line_num))

            for env in end_matches:
                if math_env_stack and math_env_stack[-1][0] == env:
                    math_env_stack.pop()
                else:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.EQUATION_FORMATTING,
                        severity=ValidationSeverity.ERROR,
                        message=f"Mismatched math environment: \\end{{{env}}}",
                        line_number=line_num,
                        suggestion="Check that all math environments are properly paired"
                    ))

            # Check for alignment in multi-line equations
            if re.search(r'\\begin\{align', line):
                # Look ahead for proper alignment
                remaining_lines = lines[line_num:]
                align_content = []
                for next_line in remaining_lines:
                    align_content.append(next_line)
                    if r'\end{align' in next_line:
                        break

                align_text = '\n'.join(align_content)
                if '&' not in align_text and len(align_content) > 2:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.EQUATION_FORMATTING,
                        severity=ValidationSeverity.WARNING,
                        message="Multi-line align environment should use & for alignment",
                        line_number=line_num,
                        suggestion="Add & before = signs for proper alignment"
                    ))

            # Check for proper fraction formatting
            if r'\frac' in line:
                # Check for nested fractions that might be hard to read
                frac_count = line.count(r'\frac')
                if frac_count > 2:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.EQUATION_FORMATTING,
                        severity=ValidationSeverity.INFO,
                        message="Complex nested fractions may be hard to read",
                        line_number=line_num,
                        suggestion="Consider using \\dfrac or breaking into multiple lines"
                    ))

            # Check for proper spacing in equations
            spacing_issues = [
                (r'[a-zA-Z][=<>]', 'Missing space before operator'),
                (r'[=<>][a-zA-Z]', 'Missing space after operator'),
                (r'[0-9][a-zA-Z]', 'Missing space between number and variable')
            ]

            for pattern, message in spacing_issues:
                if re.search(pattern, line):
                    issues.append(ValidationIssue(
                        category=ValidationCategory.EQUATION_FORMATTING,
                        severity=ValidationSeverity.INFO,
                        message=message,
                        line_number=line_num,
                        suggestion="Add appropriate spacing for better readability"
                    ))

        # Check for unclosed math environments
        for env, start_line in math_env_stack:
            issues.append(ValidationIssue(
                category=ValidationCategory.EQUATION_FORMATTING,
                severity=ValidationSeverity.ERROR,
                message=f"Unclosed math environment: {env}",
                line_number=start_line,
                suggestion=f"Add \\end{{{env}}} to close the environment"
            ))

        return issues

    def validate_tikz_diagrams(self, latex_content: str) -> List[ValidationIssue]:
        """Validate TikZ diagram generation and syntax."""
        issues = []
        lines = latex_content.splitlines()

        # Find TikZ environments
        tikz_blocks = []
        current_block = None

        for line_num, line in enumerate(lines, 1):
            if r'\begin{tikzpicture}' in line:
                current_block = {'start': line_num,
                                 'content': [line], 'options': None}
                # Extract options if present
                options_match = re.search(
                    r'\\begin\{tikzpicture\}\[(.*?)\]', line)
                if options_match:
                    current_block['options'] = options_match.group(1)
            elif current_block and r'\end{tikzpicture}' in line:
                current_block['content'].append(line)
                current_block['end'] = line_num
                tikz_blocks.append(current_block)
                current_block = None
            elif current_block:
                current_block['content'].append(line)

        # Validate each TikZ block
        for block in tikz_blocks:
            block_content = '\n'.join(block['content'])

            # Check for basic TikZ commands
            tikz_commands = [r'\\draw', r'\\node',
                             r'\\path', r'\\fill', r'\\coordinate']
            has_commands = any(re.search(cmd, block_content)
                               for cmd in tikz_commands)

            if not has_commands:
                issues.append(ValidationIssue(
                    category=ValidationCategory.TIKZ_DIAGRAMS,
                    severity=ValidationSeverity.WARNING,
                    message="TikZ environment appears to be empty or missing commands",
                    line_number=block['start'],
                    suggestion="Add \\draw, \\node, or other TikZ commands"
                ))

            # Check for coordinate syntax
            coord_pattern = r'\([^)]*\)'
            coordinates = re.findall(coord_pattern, block_content)

            for coord in coordinates:
                # Check for valid coordinate format
                if not re.match(r'\(\s*[+-]?\d*\.?\d*\s*,\s*[+-]?\d*\.?\d*\s*\)', coord):
                    # Check for named coordinates
                    if not re.match(r'\([a-zA-Z][a-zA-Z0-9]*\)', coord):
                        issues.append(ValidationIssue(
                            category=ValidationCategory.TIKZ_DIAGRAMS,
                            severity=ValidationSeverity.WARNING,
                            message=f"Potentially invalid coordinate format: {coord}",
                            line_number=block['start'],
                            suggestion="Use (x,y) format or named coordinates"
                        ))

            # Check for proper semicolon termination
            draw_lines = [line for line in block['content']
                          if r'\draw' in line]
            for line in draw_lines:
                if not line.strip().endswith(';') and not line.strip().endswith('};'):
                    line_num = block['start'] + block['content'].index(line)
                    issues.append(ValidationIssue(
                        category=ValidationCategory.TIKZ_DIAGRAMS,
                        severity=ValidationSeverity.ERROR,
                        message="TikZ draw command should end with semicolon",
                        line_number=line_num,
                        suggestion="Add ; at the end of the draw command"
                    ))

            # Check for axis labels and scaling
            if r'\draw[->]' in block_content:  # Likely coordinate system
                has_labels = any(
                    re.search(r'node\[.*?\]\s*\{.*?\}', line) for line in block['content'])
                if not has_labels:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.TIKZ_DIAGRAMS,
                        severity=ValidationSeverity.INFO,
                        message="Coordinate axes should have labels",
                        line_number=block['start'],
                        suggestion="Add node labels for axes (e.g., node[right] {$x$})"
                    ))

        return issues

    def validate_symbol_usage(self, latex_content: str) -> List[ValidationIssue]:
        """Validate mathematical symbol usage and standardization."""
        issues = []
        lines = latex_content.splitlines()

        # Track symbol usage throughout document
        symbol_usage = {}

        for line_num, line in enumerate(lines, 1):
            # Find mathematical symbols
            symbols = re.findall(r'\\([a-zA-Z]+)', line)

            for symbol in symbols:
                if symbol in self.symbol_standards:
                    if symbol not in symbol_usage:
                        symbol_usage[symbol] = []
                    symbol_usage[symbol].append(line_num)

            # Check for inconsistent usage patterns
            # Example: mixing \times and \cdot for multiplication
            mult_symbols = [r'\\times', r'\\cdot', r'\*']
            found_mult = [s for s in mult_symbols if re.search(s, line)]

            if len(found_mult) > 1:
                issues.append(ValidationIssue(
                    category=ValidationCategory.SYMBOL_USAGE,
                    severity=ValidationSeverity.WARNING,
                    message="Inconsistent multiplication symbols in same line",
                    line_number=line_num,
                    suggestion="Use consistent multiplication notation (\\times or \\cdot)",
                    code_snippet=line.strip()
                ))

            # Check for proper Greek letter usage in physics context
            physics_context_indicators = [
                'velocity', 'acceleration', 'force', 'energy', 'momentum']
            is_physics = any(indicator in line.lower()
                             for indicator in physics_context_indicators)

            if is_physics:
                # Check for appropriate symbol choices
                if r'\lambda' in line and 'wavelength' not in line.lower():
                    issues.append(ValidationIssue(
                        category=ValidationCategory.SYMBOL_USAGE,
                        severity=ValidationSeverity.INFO,
                        message="Lambda (λ) typically represents wavelength in physics",
                        line_number=line_num,
                        suggestion="Consider if lambda is the appropriate symbol here"
                    ))

                if r'\omega' in line and 'angular' not in line.lower():
                    issues.append(ValidationIssue(
                        category=ValidationCategory.SYMBOL_USAGE,
                        severity=ValidationSeverity.INFO,
                        message="Omega (ω) typically represents angular frequency",
                        line_number=line_num,
                        suggestion="Consider if omega is the appropriate symbol here"
                    ))

        # Check for symbol overuse (too many different symbols)
        if len(symbol_usage) > 15:  # Arbitrary threshold
            issues.append(ValidationIssue(
                category=ValidationCategory.SYMBOL_USAGE,
                severity=ValidationSeverity.INFO,
                message="Large number of different symbols may confuse readers",
                line_number=1,
                suggestion="Consider simplifying notation or providing a symbol glossary"
            ))

        return issues

    def calculate_mathematical_quality_score(self, latex_content: str) -> float:
        """Calculate a quality score for mathematical content."""
        score = 1.0

        # Get all validation issues
        all_issues = []
        all_issues.extend(self.validate_mathematical_notation(latex_content))
        all_issues.extend(self.validate_equation_formatting(latex_content))
        all_issues.extend(self.validate_tikz_diagrams(latex_content))
        all_issues.extend(self.validate_symbol_usage(latex_content))

        # Deduct points based on severity
        for issue in all_issues:
            if issue.severity == ValidationSeverity.ERROR:
                score -= 0.2
            elif issue.severity == ValidationSeverity.WARNING:
                score -= 0.1
            elif issue.severity == ValidationSeverity.INFO:
                score -= 0.05

        # Bonus points for good practices
        if r'\begin{align}' in latex_content:
            score += 0.05  # Good equation formatting

        if r'\mathrm{' in latex_content:
            score += 0.05  # Proper unit formatting

        if r'\begin{tikzpicture}' in latex_content:
            score += 0.1   # Includes diagrams

        return max(0.0, min(1.0, score))


if __name__ == "__main__":
    # Example usage
    validator = MathematicalContentValidator()

    sample_latex = r"""
    A particle moves with velocity $v = 10 m/s$ along the x-axis.
    The acceleration is given by:
    \begin{align}
    a &= \frac{dv}{dt} \\
    &= 5\,\mathrm{m/s^2}
    \end{align}
    
    \begin{tikzpicture}
    \draw[->] (0,0) -- (3,0) node[right] {$x$};
    \draw[->] (0,0) -- (0,2) node[above] {$v$};
    \end{tikzpicture}
    """

    issues = validator.validate_mathematical_notation(sample_latex)
    issues.extend(validator.validate_equation_formatting(sample_latex))
    issues.extend(validator.validate_tikz_diagrams(sample_latex))

    print(f"Found {len(issues)} validation issues:")
    for issue in issues:
        print(f"- {issue.severity.upper()}: {issue.message}")


class LaTeXSyntaxValidator:
    """
    Validates LaTeX syntax and document structure.

    Subtask 23.2: Examine LaTeX syntax and structure validation
    - Analyze LaTeX syntax checking and error detection
    - Document structure validation for problem templates
    - Check cross-reference validation and link integrity
    - Verify bibliography and citation management
    """

    def __init__(self):
        """Initialize the LaTeX syntax validator."""
        self._load_syntax_rules()
        self._load_structure_templates()
        self._load_reference_patterns()

    def _load_syntax_rules(self) -> None:
        """Load LaTeX syntax rules and common error patterns."""
        self.syntax_rules = {
            'balanced_braces': {
                'pattern': r'\{[^{}]*\}',
                'description': 'Braces must be balanced'
            },
            'environment_matching': {
                'pattern': r'\\begin\{([^}]+)\}.*?\\end\{\1\}',
                'description': 'Environments must have matching begin/end'
            },
            'command_syntax': {
                'pattern': r'\\[a-zA-Z]+(?:\[[^\]]*\])?(?:\{[^}]*\})*',
                'description': 'Commands must follow proper syntax'
            },
            'math_delimiters': {
                'inline': [r'\$[^$]+\$', r'\\([^)]+\\)'],
                'display': [r'\\\[[^\]]+\\\]', r'\$\$[^$]+\$\$'],
                'description': 'Math mode delimiters must be properly paired'
            }
        }

        # Common LaTeX errors and their fixes
        self.common_errors = {
            r'\\begn\{': r'\\begin{',
            r'\\ned\{': r'\\end{',
            r'\\itme\b': r'\\item',
            r'\\labal\{': r'\\label{',
            r'\\rf\{': r'\\ref{',
            r'\\ciet\{': r'\\cite{',
            r'\\includ\{': r'\\include{',
            r'\\usepackag\{': r'\\usepackage{',
            r'\\documnclass\{': r'\\documentclass{',
        }

        # Reserved characters that need escaping
        self.reserved_chars = {
            '%': r'\\%',
            '$': r'\\$',
            '&': r'\\&',
            '#': r'\\#',
            '^': r'\\textasciicircum',
            '_': r'\\_',
            '{': r'\\{',
            '}': r'\\}',
            '~': r'\\textasciitilde',
            '\\': r'\\textbackslash'
        }

    def _load_structure_templates(self) -> None:
        """Load expected document structure templates."""
        self.structure_templates = {
            'canonical_problem': {
                'required_sections': ['statement', 'solution'],
                'optional_sections': ['diagram', 'metadata'],
                'forbidden_elements': ['\\documentclass', '\\begin{document}']
            },
            'mcq_problem': {
                'required_sections': ['statement', 'options', 'solution'],
                'required_commands': ['\\ans'],
                'option_environments': ['tasks', 'enumerate'],
                'min_options': 2
            },
            'integer_problem': {
                'required_sections': ['statement', 'answer_blank', 'solution'],
                'required_patterns': [r'\\underline\{\\hspace\{[^}]+\}\}'],
                'answer_format': r'\\textbf\{Answer:\}'
            },
            'subjective_problem': {
                'required_sections': ['statement', 'solution'],
                'min_length': 200,  # characters
                'expected_environments': ['solution']
            }
        }

    def _load_reference_patterns(self) -> None:
        """Load cross-reference and citation patterns."""
        self.reference_patterns = {
            'labels': r'\\label\{([^}]+)\}',
            'refs': r'\\ref\{([^}]+)\}',
            'citations': r'\\cite(?:\[[^\]]*\])?\{([^}]+)\}',
            'equations': r'\\eqref\{([^}]+)\}',
            'figures': r'\\figref\{([^}]+)\}',
            'tables': r'\\tabref\{([^}]+)\}',
            'sections': r'\\secref\{([^}]+)\}'
        }

    def validate_syntax(self, latex_content: str) -> List[ValidationIssue]:
        """Validate basic LaTeX syntax."""
        issues = []
        lines = latex_content.splitlines()

        # Check for common typos
        for line_num, line in enumerate(lines, 1):
            for error_pattern, correction in self.common_errors.items():
                if re.search(error_pattern, line):
                    issues.append(ValidationIssue(
                        category=ValidationCategory.SYNTAX_STRUCTURE,
                        severity=ValidationSeverity.ERROR,
                        message=f"LaTeX command typo detected",
                        line_number=line_num,
                        suggestion=f"Replace {error_pattern} with {correction}",
                        code_snippet=line.strip()
                    ))

        # Check balanced braces
        brace_stack = []
        for line_num, line in enumerate(lines, 1):
            for char_pos, char in enumerate(line):
                if char == '{':
                    brace_stack.append((line_num, char_pos))
                elif char == '}':
                    if not brace_stack:
                        issues.append(ValidationIssue(
                            category=ValidationCategory.SYNTAX_STRUCTURE,
                            severity=ValidationSeverity.ERROR,
                            message="Unmatched closing brace",
                            line_number=line_num,
                            column=char_pos,
                            suggestion="Add matching opening brace"
                        ))
                    else:
                        brace_stack.pop()

        # Report unmatched opening braces
        for line_num, char_pos in brace_stack:
            issues.append(ValidationIssue(
                category=ValidationCategory.SYNTAX_STRUCTURE,
                severity=ValidationSeverity.ERROR,
                message="Unmatched opening brace",
                line_number=line_num,
                column=char_pos,
                suggestion="Add matching closing brace"
            ))

        # Check environment matching
        env_stack = []
        for line_num, line in enumerate(lines, 1):
            # Find begin environments
            begin_matches = re.finditer(r'\\begin\{([^}]+)\}', line)
            for match in begin_matches:
                env_name = match.group(1)
                env_stack.append((env_name, line_num, match.start()))

            # Find end environments
            end_matches = re.finditer(r'\\end\{([^}]+)\}', line)
            for match in end_matches:
                env_name = match.group(1)
                if not env_stack:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.SYNTAX_STRUCTURE,
                        severity=ValidationSeverity.ERROR,
                        message=f"Unmatched \\end{{{env_name}}}",
                        line_number=line_num,
                        column=match.start(),
                        suggestion=f"Add matching \\begin{{{env_name}}}"
                    ))
                else:
                    last_env, last_line, last_pos = env_stack[-1]
                    if last_env == env_name:
                        env_stack.pop()
                    else:
                        issues.append(ValidationIssue(
                            category=ValidationCategory.SYNTAX_STRUCTURE,
                            severity=ValidationSeverity.ERROR,
                            message=f"Environment mismatch: expected \\end{{{last_env}}}, found \\end{{{env_name}}}",
                            line_number=line_num,
                            column=match.start(),
                            suggestion=f"Change to \\end{{{last_env}}} or fix the begin environment"
                        ))

        # Report unclosed environments
        for env_name, line_num, pos in env_stack:
            issues.append(ValidationIssue(
                category=ValidationCategory.SYNTAX_STRUCTURE,
                severity=ValidationSeverity.ERROR,
                message=f"Unclosed environment: {env_name}",
                line_number=line_num,
                column=pos,
                suggestion=f"Add \\end{{{env_name}}}"
            ))

        # Check math mode delimiters
        issues.extend(self._validate_math_delimiters(latex_content))

        # Check for unescaped reserved characters
        issues.extend(self._validate_reserved_characters(latex_content))

        return issues

    def _validate_math_delimiters(self, latex_content: str) -> List[ValidationIssue]:
        """Validate math mode delimiter pairing."""
        issues = []
        lines = latex_content.splitlines()

        for line_num, line in enumerate(lines, 1):
            # Check inline math ($...$)
            dollar_positions = [m.start() for m in re.finditer(r'\$', line)]
            if len(dollar_positions) % 2 != 0:
                issues.append(ValidationIssue(
                    category=ValidationCategory.SYNTAX_STRUCTURE,
                    severity=ValidationSeverity.ERROR,
                    message="Unmatched inline math delimiter ($)",
                    line_number=line_num,
                    suggestion="Ensure all $ signs are paired"
                ))

            # Check for nested inline math
            if line.count('$') > 2:
                # Look for patterns like $...$ ... $...$
                math_segments = re.findall(r'\$[^$]*\$', line)
                if len(math_segments) > 1:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.SYNTAX_STRUCTURE,
                        severity=ValidationSeverity.INFO,
                        message="Multiple inline math segments in one line",
                        line_number=line_num,
                        suggestion="Consider combining or using display math"
                    ))

        # Check display math delimiters (\[...\])
        display_math_pattern = r'\\\[|\\\]'
        display_delimiters = []

        for line_num, line in enumerate(lines, 1):
            matches = re.finditer(display_math_pattern, line)
            for match in matches:
                display_delimiters.append(
                    (match.group(), line_num, match.start()))

        # Check pairing
        if len(display_delimiters) % 2 != 0:
            issues.append(ValidationIssue(
                category=ValidationCategory.SYNTAX_STRUCTURE,
                severity=ValidationSeverity.ERROR,
                message="Unmatched display math delimiters (\\[ \\])",
                line_number=display_delimiters[-1][1] if display_delimiters else 1,
                suggestion="Ensure all \\[ have matching \\]"
            ))

        return issues

    def _validate_reserved_characters(self, latex_content: str) -> List[ValidationIssue]:
        """Check for unescaped reserved characters."""
        issues = []
        lines = latex_content.splitlines()

        for line_num, line in enumerate(lines, 1):
            # Skip comment lines
            if line.strip().startswith('%'):
                continue

            # Check for unescaped reserved characters
            for char, escaped_form in self.reserved_chars.items():
                if char == '\\':  # Special handling for backslash
                    continue

                # Find unescaped occurrences
                pattern = f'(?<!\\\\){re.escape(char)}'
                matches = list(re.finditer(pattern, line))

                for match in matches:
                    # Skip if it's in a comment
                    comment_pos = line.find('%')
                    if comment_pos != -1 and match.start() > comment_pos:
                        continue

                    issues.append(ValidationIssue(
                        category=ValidationCategory.SYNTAX_STRUCTURE,
                        severity=ValidationSeverity.WARNING,
                        message=f"Unescaped reserved character: {char}",
                        line_number=line_num,
                        column=match.start(),
                        suggestion=f"Use {escaped_form} instead of {char}"
                    ))

        return issues

    def validate_document_structure(self, latex_content: str, problem_type: str) -> List[ValidationIssue]:
        """Validate document structure against expected template."""
        issues = []

        if problem_type not in self.structure_templates:
            return issues

        template = self.structure_templates[problem_type]

        # Check required sections
        for section in template.get('required_sections', []):
            if section == 'statement' and len(latex_content.strip()) < 50:
                issues.append(ValidationIssue(
                    category=ValidationCategory.SYNTAX_STRUCTURE,
                    severity=ValidationSeverity.ERROR,
                    message="Problem statement appears to be missing or too short",
                    suggestion="Add a clear problem statement"
                ))

            elif section == 'solution' and '\\begin{solution}' not in latex_content:
                issues.append(ValidationIssue(
                    category=ValidationCategory.SYNTAX_STRUCTURE,
                    severity=ValidationSeverity.WARNING,
                    message="Solution section not found",
                    suggestion="Add \\begin{solution}...\\end{solution} environment"
                ))

            elif section == 'options' and problem_type == 'mcq_problem':
                has_options = any(env in latex_content for env in [
                                  '\\begin{tasks}', '\\begin{enumerate}'])
                if not has_options:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.SYNTAX_STRUCTURE,
                        severity=ValidationSeverity.ERROR,
                        message="MCQ problem missing options",
                        suggestion="Add \\begin{tasks} or \\begin{enumerate} for options"
                    ))

        # Check required commands
        for command in template.get('required_commands', []):
            if command not in latex_content:
                issues.append(ValidationIssue(
                    category=ValidationCategory.SYNTAX_STRUCTURE,
                    severity=ValidationSeverity.WARNING,
                    message=f"Missing required command: {command}",
                    suggestion=f"Add {command} command where appropriate"
                ))

        # Check required patterns
        for pattern in template.get('required_patterns', []):
            if not re.search(pattern, latex_content):
                issues.append(ValidationIssue(
                    category=ValidationCategory.SYNTAX_STRUCTURE,
                    severity=ValidationSeverity.WARNING,
                    message=f"Missing required pattern: {pattern}",
                    suggestion="Add the required LaTeX pattern"
                ))

        # Check minimum length
        min_length = template.get('min_length', 0)
        if len(latex_content) < min_length:
            issues.append(ValidationIssue(
                category=ValidationCategory.SYNTAX_STRUCTURE,
                severity=ValidationSeverity.INFO,
                message=f"Content appears short (< {min_length} characters)",
                suggestion="Consider adding more detailed content"
            ))

        # Check forbidden elements
        for element in template.get('forbidden_elements', []):
            if element in latex_content:
                issues.append(ValidationIssue(
                    category=ValidationCategory.SYNTAX_STRUCTURE,
                    severity=ValidationSeverity.WARNING,
                    message=f"Forbidden element found: {element}",
                    suggestion="Remove document-level commands from problem content"
                ))

        return issues

    def validate_cross_references(self, latex_content: str) -> List[ValidationIssue]:
        """Validate cross-references and link integrity."""
        issues = []

        # Extract all labels and references
        labels = set()
        references = {}

        # Find all labels
        for match in re.finditer(self.reference_patterns['labels'], latex_content):
            label_name = match.group(1)
            labels.add(label_name)

        # Find all references and their types
        for ref_type, pattern in self.reference_patterns.items():
            if ref_type == 'labels':
                continue

            for match in re.finditer(pattern, latex_content):
                ref_name = match.group(1)
                if ref_type not in references:
                    references[ref_type] = set()
                references[ref_type].add(ref_name)

        # Check for undefined references
        all_refs = set()
        for ref_set in references.values():
            all_refs.update(ref_set)

        undefined_refs = all_refs - labels
        for ref in undefined_refs:
            issues.append(ValidationIssue(
                category=ValidationCategory.CROSS_REFERENCES,
                severity=ValidationSeverity.ERROR,
                message=f"Undefined reference: {ref}",
                suggestion=f"Add \\label{{{ref}}} or check reference spelling"
            ))

        # Check for unused labels
        unused_labels = labels - all_refs
        for label in unused_labels:
            issues.append(ValidationIssue(
                category=ValidationCategory.CROSS_REFERENCES,
                severity=ValidationSeverity.INFO,
                message=f"Unused label: {label}",
                suggestion="Remove unused label or add reference to it"
            ))

        # Check reference naming conventions
        for label in labels:
            if ':' not in label:
                issues.append(ValidationIssue(
                    category=ValidationCategory.CROSS_REFERENCES,
                    severity=ValidationSeverity.INFO,
                    message=f"Label lacks prefix: {label}",
                    suggestion="Use prefixes like eq:, fig:, tab: for clarity"
                ))

        return issues

    def validate_bibliography(self, latex_content: str) -> List[ValidationIssue]:
        """Validate bibliography and citation management."""
        issues = []

        # Find citations
        citations = set()
        for match in re.finditer(self.reference_patterns['citations'], latex_content):
            citation_keys = match.group(1).split(',')
            for key in citation_keys:
                citations.add(key.strip())

        # Check for bibliography environment
        has_bibliography = any(env in latex_content for env in [
            '\\begin{thebibliography}',
            '\\bibliography{',
            '\\printbibliography'
        ])

        if citations and not has_bibliography:
            issues.append(ValidationIssue(
                category=ValidationCategory.CROSS_REFERENCES,
                severity=ValidationSeverity.WARNING,
                message="Citations found but no bibliography",
                suggestion="Add bibliography environment or remove citations"
            ))

        # Check citation format
        for citation in citations:
            if not re.match(r'^[a-zA-Z][a-zA-Z0-9_-]*$', citation):
                issues.append(ValidationIssue(
                    category=ValidationCategory.CROSS_REFERENCES,
                    severity=ValidationSeverity.WARNING,
                    message=f"Non-standard citation key format: {citation}",
                    suggestion="Use alphanumeric characters, underscores, and hyphens only"
                ))

        return issues


class LaTeXStructureAnalyzer:
    """Analyzes LaTeX document structure and provides recommendations."""

    def __init__(self):
        """Initialize the structure analyzer."""
        self.syntax_validator = LaTeXSyntaxValidator()

    def analyze_structure(self, latex_content: str, problem_type: str = 'canonical_problem') -> Dict[str, Any]:
        """Perform comprehensive structure analysis."""
        analysis = {
            'syntax_issues': self.syntax_validator.validate_syntax(latex_content),
            'structure_issues': self.syntax_validator.validate_document_structure(latex_content, problem_type),
            'reference_issues': self.syntax_validator.validate_cross_references(latex_content),
            'bibliography_issues': self.syntax_validator.validate_bibliography(latex_content),
            'complexity_metrics': self._calculate_complexity_metrics(latex_content),
            'recommendations': []
        }

        # Generate recommendations based on analysis
        analysis['recommendations'] = self._generate_recommendations(analysis)

        return analysis

    def _calculate_complexity_metrics(self, latex_content: str) -> Dict[str, Any]:
        """Calculate complexity metrics for the LaTeX content."""
        lines = latex_content.splitlines()

        metrics = {
            'total_lines': len(lines),
            'non_empty_lines': len([line for line in lines if line.strip()]),
            'comment_lines': len([line for line in lines if line.strip().startswith('%')]),
            'command_count': len(re.findall(r'\\[a-zA-Z]+', latex_content)),
            'environment_count': len(re.findall(r'\\begin\{[^}]+\}', latex_content)),
            'math_expressions': len(re.findall(r'\$[^$]+\$', latex_content)),
            'display_math': len(re.findall(r'\\\[[^\]]+\\\]', latex_content)),
            'tikz_diagrams': len(re.findall(r'\\begin\{tikzpicture\}', latex_content)),
            'nested_depth': self._calculate_nesting_depth(latex_content)
        }

        # Calculate readability score
        metrics['readability_score'] = self._calculate_readability_score(
            metrics)

        return metrics

    def _calculate_nesting_depth(self, latex_content: str) -> int:
        """Calculate maximum nesting depth of environments."""
        max_depth = 0
        current_depth = 0

        for line in latex_content.splitlines():
            begin_count = len(re.findall(r'\\begin\{[^}]+\}', line))
            end_count = len(re.findall(r'\\end\{[^}]+\}', line))

            current_depth += begin_count - end_count
            max_depth = max(max_depth, current_depth)

        return max_depth

    def _calculate_readability_score(self, metrics: Dict[str, Any]) -> float:
        """Calculate a readability score based on complexity metrics."""
        score = 1.0

        # Penalize excessive complexity
        if metrics['nested_depth'] > 5:
            score -= 0.2

        if metrics['command_count'] > 50:
            score -= 0.1

        if metrics['environment_count'] > 10:
            score -= 0.1

        # Reward good practices
        comment_ratio = metrics['comment_lines'] / \
            max(metrics['total_lines'], 1)
        if comment_ratio > 0.1:  # More than 10% comments
            score += 0.1

        return max(0.0, min(1.0, score))

    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis results."""
        recommendations = []

        # Syntax recommendations
        error_count = len([issue for issue in analysis['syntax_issues']
                          if issue.severity == ValidationSeverity.ERROR])
        if error_count > 0:
            recommendations.append(
                f"Fix {error_count} syntax errors before proceeding")

        # Structure recommendations
        if analysis['structure_issues']:
            recommendations.append(
                "Review document structure against template requirements")

        # Complexity recommendations
        metrics = analysis['complexity_metrics']
        if metrics['nested_depth'] > 5:
            recommendations.append(
                "Consider simplifying nested environments for better readability")

        if metrics['readability_score'] < 0.7:
            recommendations.append(
                "Add more comments and simplify structure for better readability")

        # Reference recommendations
        if analysis['reference_issues']:
            recommendations.append(
                "Review cross-references and citations for consistency")

        return recommendations


if __name__ == "__main__":
    # Example usage for syntax validation
    validator = LaTeXSyntaxValidator()
    analyzer = LaTeXStructureAnalyzer()

    sample_latex = r"""
    \item A particle moves with velocity $v = 10\,\mathrm{m/s}$.
    
    \begin{align}
    F &= ma \\
    &= m \cdot \frac{dv}{dt}
    \end{align}
    
    See equation \ref{eq:force} for details.
    \label{eq:force}
    
    \begin{solution}
    The solution involves Newton's second law.
    \end{solution}
    """

    # Test syntax validation
    syntax_issues = validator.validate_syntax(sample_latex)
    structure_issues = validator.validate_document_structure(
        sample_latex, 'canonical_problem')
    reference_issues = validator.validate_cross_references(sample_latex)

    print(f"Syntax issues: {len(syntax_issues)}")
    print(f"Structure issues: {len(structure_issues)}")
    print(f"Reference issues: {len(reference_issues)}")

    # Test structure analysis
    analysis = analyzer.analyze_structure(sample_latex)
    print(
        f"Readability score: {analysis['complexity_metrics']['readability_score']:.2f}")
    print(f"Recommendations: {analysis['recommendations']}")


class LaTeXAssetManager:
    """
    Manages and validates LaTeX assets and integration.

    Subtask 23.3: Review LaTeX asset management and integration
    - Analyze image and diagram integration in LaTeX documents
    - Document asset path management and Git LFS integration
    - Check asset optimization and compression workflows
    - Verify asset versioning and dependency tracking
    """

    def __init__(self, repository_root: Path):
        """Initialize the asset manager."""
        self.repository_root = Path(repository_root)
        self.assets_dir = self.repository_root / "assets"
        self.images_dir = self.assets_dir / "images"
        self.diagrams_dir = self.assets_dir / "diagrams"
        self.temp_dir = self.assets_dir / "temp"

        # Supported asset formats
        self.supported_formats = {
            'images': ['.png', '.jpg', '.jpeg', '.pdf', '.eps', '.svg'],
            'diagrams': ['.tikz', '.tex', '.pdf', '.eps'],
            'data': ['.csv', '.json', '.txt', '.dat']
        }

        # Git LFS file patterns
        self.lfs_patterns = [
            '*.png', '*.jpg', '*.jpeg', '*.pdf', '*.eps', '*.svg',
            '*.mp4', '*.avi', '*.mov', '*.gif', '*.tiff', '*.bmp'
        ]

        # Asset optimization settings
        self.optimization_settings = {
            'png': {'max_width': 1200, 'quality': 85},
            'jpg': {'max_width': 1200, 'quality': 85},
            'pdf': {'compress': True, 'max_size_mb': 5}
        }

    def validate_asset_integration(self, latex_content: str, problem_path: Path) -> List[ValidationIssue]:
        """Validate asset integration in LaTeX content."""
        issues = []

        # Find all asset references
        asset_refs = self._extract_asset_references(latex_content)

        for ref_type, refs in asset_refs.items():
            for ref in refs:
                issues.extend(self._validate_asset_reference(
                    ref, ref_type, problem_path))

        # Check for orphaned assets
        issues.extend(self._check_orphaned_assets(latex_content, problem_path))

        # Validate asset naming conventions
        issues.extend(self._validate_asset_naming(asset_refs))

        # Check Git LFS integration
        issues.extend(self._validate_git_lfs_integration(
            asset_refs, problem_path))

        return issues

    def _extract_asset_references(self, latex_content: str) -> Dict[str, List[str]]:
        """Extract all asset references from LaTeX content."""
        references = {
            'graphics': [],
            'input_files': [],
            'tikz_external': [],
            'data_files': []
        }

        # Graphics inclusions
        graphics_patterns = [
            r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}',
            r'\\pgfimage(?:\[[^\]]*\])?\{([^}]+)\}',
            r'\\epsfig\{[^}]*file=([^,}]+)[^}]*\}'
        ]

        for pattern in graphics_patterns:
            matches = re.findall(pattern, latex_content)
            references['graphics'].extend(matches)

        # Input files
        input_patterns = [
            r'\\input\{([^}]+)\}',
            r'\\include\{([^}]+)\}',
            r'\\InputIfFileExists\{([^}]+)\}'
        ]

        for pattern in input_patterns:
            matches = re.findall(pattern, latex_content)
            references['input_files'].extend(matches)

        # TikZ external files
        tikz_patterns = [
            r'\\tikzexternalize\{([^}]+)\}',
            r'\\tikzsetnextfilename\{([^}]+)\}'
        ]

        for pattern in tikz_patterns:
            matches = re.findall(pattern, latex_content)
            references['tikz_external'].extend(matches)

        # Data files (custom commands)
        data_patterns = [
            r'\\loaddata\{([^}]+)\}',
            r'\\csvreader\{([^}]+)\}',
            r'\\pgfplotstableread\{([^}]+)\}'
        ]

        for pattern in data_patterns:
            matches = re.findall(pattern, latex_content)
            references['data_files'].extend(matches)

        return references

    def _validate_asset_reference(self, asset_path: str, ref_type: str, problem_path: Path) -> List[ValidationIssue]:
        """Validate a single asset reference."""
        issues = []

        # Resolve asset path
        if asset_path.startswith('/'):
            # Absolute path
            full_path = Path(asset_path)
        else:
            # Relative path
            full_path = problem_path.parent / asset_path

        # Check if file exists
        if not full_path.exists():
            # Try common extensions
            found = False
            if ref_type == 'graphics':
                for ext in self.supported_formats['images']:
                    if (full_path.parent / (full_path.stem + ext)).exists():
                        found = True
                        break

            if not found:
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.ERROR,
                    message=f"Asset file not found: {asset_path}",
                    suggestion="Check file path and ensure asset exists"
                ))
                return issues

        # Validate file format
        if ref_type == 'graphics':
            if full_path.suffix.lower() not in self.supported_formats['images']:
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.WARNING,
                    message=f"Unsupported image format: {full_path.suffix}",
                    suggestion=f"Use supported formats: {', '.join(self.supported_formats['images'])}"
                ))

        # Check file size
        if full_path.exists():
            file_size_mb = full_path.stat().st_size / (1024 * 1024)

            if file_size_mb > 10:  # 10MB threshold
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.WARNING,
                    message=f"Large asset file: {file_size_mb:.1f}MB",
                    suggestion="Consider optimizing or using Git LFS for large files"
                ))

            # Check if should be in Git LFS
            if file_size_mb > 1 and full_path.suffix.lower() in ['.png', '.jpg', '.jpeg', '.pdf']:
                lfs_file = self.repository_root / '.gitattributes'
                if lfs_file.exists():
                    lfs_content = lfs_file.read_text()
                    pattern_matched = any(pattern.replace('*', '.*') in full_path.name
                                          for pattern in self.lfs_patterns)
                    if not pattern_matched:
                        issues.append(ValidationIssue(
                            category=ValidationCategory.ASSET_MANAGEMENT,
                            severity=ValidationSeverity.INFO,
                            message=f"Large file not in Git LFS: {asset_path}",
                            suggestion="Add to .gitattributes for Git LFS tracking"
                        ))

        return issues

    def _check_orphaned_assets(self, latex_content: str, problem_path: Path) -> List[ValidationIssue]:
        """Check for assets in problem directory not referenced in LaTeX."""
        issues = []

        # Get all asset files in problem directory
        problem_dir = problem_path.parent
        asset_files = []

        for pattern in ['*.png', '*.jpg', '*.jpeg', '*.pdf', '*.eps', '*.svg']:
            asset_files.extend(problem_dir.glob(pattern))

        # Check if each asset is referenced
        for asset_file in asset_files:
            relative_path = asset_file.relative_to(problem_dir)

            # Check various possible references
            possible_refs = [
                str(relative_path),
                str(relative_path.with_suffix('')),  # Without extension
                asset_file.name,
                asset_file.stem
            ]

            referenced = any(ref in latex_content for ref in possible_refs)

            if not referenced:
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.INFO,
                    message=f"Orphaned asset file: {relative_path}",
                    suggestion="Remove unused asset or add reference in LaTeX"
                ))

        return issues

    def _validate_asset_naming(self, asset_refs: Dict[str, List[str]]) -> List[ValidationIssue]:
        """Validate asset naming conventions."""
        issues = []

        # Naming convention rules
        naming_rules = {
            'no_spaces': r'\s',
            'no_special_chars': r'[^a-zA-Z0-9._-]',
            'descriptive_name': r'^[a-zA-Z]',  # Should start with letter
            'reasonable_length': 50  # Max characters
        }

        all_assets = []
        for refs in asset_refs.values():
            all_assets.extend(refs)

        for asset in all_assets:
            asset_name = Path(asset).name

            # Check naming rules
            if re.search(naming_rules['no_spaces'], asset_name):
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.WARNING,
                    message=f"Asset name contains spaces: {asset_name}",
                    suggestion="Use underscores or hyphens instead of spaces"
                ))

            if re.search(naming_rules['no_special_chars'], asset_name):
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.WARNING,
                    message=f"Asset name contains special characters: {asset_name}",
                    suggestion="Use only letters, numbers, dots, underscores, and hyphens"
                ))

            if not re.match(naming_rules['descriptive_name'], asset_name):
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.INFO,
                    message=f"Asset name should start with letter: {asset_name}",
                    suggestion="Use descriptive names starting with letters"
                ))

            if len(asset_name) > naming_rules['reasonable_length']:
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.INFO,
                    message=f"Asset name is very long: {asset_name}",
                    suggestion="Use shorter, more concise names"
                ))

        return issues

    def _validate_git_lfs_integration(self, asset_refs: Dict[str, List[str]], problem_path: Path) -> List[ValidationIssue]:
        """Validate Git LFS integration for large assets."""
        issues = []

        # Check if .gitattributes exists
        gitattributes_path = self.repository_root / '.gitattributes'

        if not gitattributes_path.exists():
            # Check if there are large assets that should use LFS
            large_assets = []
            for refs in asset_refs.values():
                for ref in refs:
                    asset_path = problem_path.parent / ref
                    if asset_path.exists():
                        size_mb = asset_path.stat().st_size / (1024 * 1024)
                        if size_mb > 1:  # 1MB threshold
                            large_assets.append(ref)

            if large_assets:
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.WARNING,
                    message="Large assets found but no Git LFS configuration",
                    suggestion="Create .gitattributes file and configure Git LFS"
                ))
        else:
            # Parse .gitattributes and check coverage
            lfs_content = gitattributes_path.read_text()
            lfs_patterns = []

            for line in lfs_content.splitlines():
                if 'filter=lfs' in line:
                    pattern = line.split()[0]
                    lfs_patterns.append(pattern)

            # Check if asset patterns are covered
            uncovered_extensions = set()
            for refs in asset_refs.values():
                for ref in refs:
                    asset_path = Path(ref)
                    ext = asset_path.suffix.lower()

                    # Check if extension is covered by LFS patterns
                    covered = any(
                        f'*{ext}' in pattern for pattern in lfs_patterns)

                    if not covered and ext in ['.png', '.jpg', '.jpeg', '.pdf']:
                        uncovered_extensions.add(ext)

            for ext in uncovered_extensions:
                issues.append(ValidationIssue(
                    category=ValidationCategory.ASSET_MANAGEMENT,
                    severity=ValidationSeverity.INFO,
                    message=f"Asset type not in Git LFS: {ext}",
                    suggestion=f"Add '*{ext} filter=lfs diff=lfs merge=lfs' to .gitattributes"
                ))

        return issues

    def optimize_assets(self, problem_path: Path) -> Dict[str, Any]:
        """Optimize assets in a problem directory."""
        optimization_results = {
            'optimized_files': [],
            'size_reduction': 0,
            'errors': []
        }

        problem_dir = problem_path.parent

        # Find image files to optimize
        image_files = []
        for ext in ['.png', '.jpg', '.jpeg']:
            image_files.extend(problem_dir.glob(f'*{ext}'))

        for image_file in image_files:
            try:
                original_size = image_file.stat().st_size

                # Optimize based on file type
                if image_file.suffix.lower() == '.png':
                    optimized = self._optimize_png(image_file)
                elif image_file.suffix.lower() in ['.jpg', '.jpeg']:
                    optimized = self._optimize_jpeg(image_file)
                else:
                    continue

                if optimized:
                    new_size = image_file.stat().st_size
                    size_reduction = original_size - new_size

                    optimization_results['optimized_files'].append({
                        'file': str(image_file),
                        'original_size': original_size,
                        'new_size': new_size,
                        'reduction': size_reduction
                    })
                    optimization_results['size_reduction'] += size_reduction

            except Exception as e:
                optimization_results['errors'].append({
                    'file': str(image_file),
                    'error': str(e)
                })

        return optimization_results

    def _optimize_png(self, png_file: Path) -> bool:
        """Optimize PNG file using available tools."""
        try:
            # Try using optipng if available
            result = subprocess.run([
                'optipng', '-o2', '-strip', 'all', str(png_file)
            ], capture_output=True, timeout=30)

            return result.returncode == 0

        except (subprocess.TimeoutExpired, FileNotFoundError):
            # Fallback: basic optimization using PIL if available
            try:
                from PIL import Image

                with Image.open(png_file) as img:
                    # Resize if too large
                    max_width = self.optimization_settings['png']['max_width']
                    if img.width > max_width:
                        ratio = max_width / img.width
                        new_height = int(img.height * ratio)
                        img = img.resize((max_width, new_height),
                                         Image.Resampling.LANCZOS)

                    # Save with optimization
                    img.save(png_file, 'PNG', optimize=True)
                    return True

            except ImportError:
                return False

    def _optimize_jpeg(self, jpeg_file: Path) -> bool:
        """Optimize JPEG file."""
        try:
            from PIL import Image

            with Image.open(jpeg_file) as img:
                # Resize if too large
                max_width = self.optimization_settings['jpg']['max_width']
                if img.width > max_width:
                    ratio = max_width / img.width
                    new_height = int(img.height * ratio)
                    img = img.resize((max_width, new_height),
                                     Image.Resampling.LANCZOS)

                # Save with quality setting
                quality = self.optimization_settings['jpg']['quality']
                img.save(jpeg_file, 'JPEG', quality=quality, optimize=True)
                return True

        except ImportError:
            return False

    def generate_asset_report(self, problem_path: Path) -> Dict[str, Any]:
        """Generate comprehensive asset report for a problem."""
        latex_content = problem_path.read_text()

        report = {
            'problem_path': str(problem_path),
            'asset_references': self._extract_asset_references(latex_content),
            'validation_issues': self.validate_asset_integration(latex_content, problem_path),
            'asset_statistics': self._calculate_asset_statistics(problem_path),
            'optimization_potential': self._assess_optimization_potential(problem_path),
            'git_lfs_status': self._check_git_lfs_status(problem_path)
        }

        return report

    def _calculate_asset_statistics(self, problem_path: Path) -> Dict[str, Any]:
        """Calculate statistics about assets in problem directory."""
        problem_dir = problem_path.parent

        stats = {
            'total_assets': 0,
            'total_size_mb': 0,
            'by_type': {},
            'largest_file': None,
            'average_size_mb': 0
        }

        asset_files = []
        for pattern in ['*.png', '*.jpg', '*.jpeg', '*.pdf', '*.eps', '*.svg']:
            asset_files.extend(problem_dir.glob(pattern))

        if not asset_files:
            return stats

        stats['total_assets'] = len(asset_files)

        sizes = []
        largest_size = 0

        for asset_file in asset_files:
            size = asset_file.stat().st_size
            size_mb = size / (1024 * 1024)

            sizes.append(size_mb)
            stats['total_size_mb'] += size_mb

            if size > largest_size:
                largest_size = size
                stats['largest_file'] = {
                    'name': asset_file.name,
                    'size_mb': size_mb
                }

            # Count by type
            ext = asset_file.suffix.lower()
            if ext not in stats['by_type']:
                stats['by_type'][ext] = {'count': 0, 'total_size_mb': 0}

            stats['by_type'][ext]['count'] += 1
            stats['by_type'][ext]['total_size_mb'] += size_mb

        stats['average_size_mb'] = sum(sizes) / len(sizes) if sizes else 0

        return stats

    def _assess_optimization_potential(self, problem_path: Path) -> Dict[str, Any]:
        """Assess potential for asset optimization."""
        problem_dir = problem_path.parent

        potential = {
            'can_optimize': False,
            'estimated_reduction_mb': 0,
            'recommendations': []
        }

        # Check for large images
        large_images = []
        for pattern in ['*.png', '*.jpg', '*.jpeg']:
            for img_file in problem_dir.glob(pattern):
                size_mb = img_file.stat().st_size / (1024 * 1024)
                if size_mb > 0.5:  # 500KB threshold
                    large_images.append((img_file, size_mb))

        if large_images:
            potential['can_optimize'] = True
            potential['estimated_reduction_mb'] = sum(
                size for _, size in large_images) * 0.3  # Estimate 30% reduction
            potential['recommendations'].append(
                f"Optimize {len(large_images)} large image files")

        # Check for uncompressed formats
        uncompressed = list(problem_dir.glob('*.bmp')) + \
            list(problem_dir.glob('*.tiff'))
        if uncompressed:
            potential['recommendations'].append(
                f"Convert {len(uncompressed)} uncompressed images to PNG/JPEG")

        return potential

    def _check_git_lfs_status(self, problem_path: Path) -> Dict[str, Any]:
        """Check Git LFS status for problem assets."""
        status = {
            'lfs_configured': False,
            'tracked_files': [],
            'untracked_large_files': []
        }

        gitattributes_path = self.repository_root / '.gitattributes'

        if gitattributes_path.exists():
            status['lfs_configured'] = True

            # Check which files are tracked by LFS
            problem_dir = problem_path.parent

            try:
                # Run git lfs ls-files to see tracked files
                result = subprocess.run([
                    'git', 'lfs', 'ls-files'
                ], cwd=problem_dir, capture_output=True, text=True, timeout=10)

                if result.returncode == 0:
                    lfs_files = [line.split()[-1]
                                 for line in result.stdout.splitlines()]
                    status['tracked_files'] = [
                        f for f in lfs_files if problem_dir.name in f]

            except (subprocess.TimeoutExpired, FileNotFoundError):
                pass

            # Check for large files not in LFS
            for pattern in ['*.png', '*.jpg', '*.jpeg', '*.pdf']:
                for asset_file in problem_dir.glob(pattern):
                    size_mb = asset_file.stat().st_size / (1024 * 1024)
                    if size_mb > 1 and str(asset_file) not in status['tracked_files']:
                        status['untracked_large_files'].append({
                            'file': asset_file.name,
                            'size_mb': size_mb
                        })

        return status


if __name__ == "__main__":
    # Example usage for asset management
    from pathlib import Path

    # Mock repository root
    repo_root = Path("/tmp/maya_test_repo")
    asset_manager = LaTeXAssetManager(repo_root)

    sample_latex = r"""
    \includegraphics[width=0.8\textwidth]{diagram.png}
    \input{solution_steps.tex}
    
    \begin{tikzpicture}
    \draw (0,0) -- (1,1);
    \end{tikzpicture}
    """

    # Mock problem path
    problem_path = repo_root / "canonical" / "phy_001" / "problem.tex"

    # Test asset reference extraction
    asset_refs = asset_manager._extract_asset_references(sample_latex)
    print(f"Asset references: {asset_refs}")

    # Test validation (would need actual files for full test)
    issues = asset_manager.validate_asset_integration(
        sample_latex, problem_path)
    print(f"Asset validation issues: {len(issues)}")


class LaTeXOutputQualityValidator:
    """
    Validates LaTeX output quality and consistency.

    Subtask 23.4: Validate LaTeX output quality and consistency
    - Check PDF output quality and formatting consistency
    - Analyze font usage and mathematical rendering quality
    - Review layout and spacing consistency across problem types
    - Verify accessibility features in LaTeX output
    """

    def __init__(self, temp_dir: Optional[Path] = None):
        """Initialize the output quality validator."""
        self.temp_dir = temp_dir or Path(
            tempfile.gettempdir()) / "maya_latex_quality"
        self.temp_dir.mkdir(exist_ok=True)

        # Quality standards
        self.quality_standards = {
            'font_consistency': {
                'math_font': 'Computer Modern',
                'text_font': 'Computer Modern',
                'min_font_size': 10,
                'max_font_size': 14
            },
            'spacing_standards': {
                'line_spacing': 1.2,
                'paragraph_spacing': '6pt plus 2pt minus 2pt',
                'equation_spacing': '12pt plus 3pt minus 9pt'
            },
            'layout_standards': {
                'margin_min': '2cm',
                'text_width_max': '16cm',
                'page_height_max': '25cm'
            },
            'accessibility': {
                'alt_text_required': True,
                'color_contrast_min': 4.5,
                'font_size_min': 10
            }
        }

        # PDF analysis tools availability
        self.tools_available = self._check_available_tools()

    def _check_available_tools(self) -> Dict[str, bool]:
        """Check availability of PDF analysis tools."""
        tools = {}

        # Check for pdflatex
        try:
            subprocess.run(['pdflatex', '--version'],
                           capture_output=True, timeout=5)
            tools['pdflatex'] = True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            tools['pdflatex'] = False

        # Check for pdfinfo (from poppler-utils)
        try:
            subprocess.run(['pdfinfo', '--help'],
                           capture_output=True, timeout=5)
            tools['pdfinfo'] = True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            tools['pdfinfo'] = False

        # Check for pdffonts
        try:
            subprocess.run(['pdffonts', '--help'],
                           capture_output=True, timeout=5)
            tools['pdffonts'] = True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            tools['pdffonts'] = False

        return tools

    def validate_output_quality(self, latex_content: str, problem_type: str = 'canonical') -> ValidationResult:
        """Perform comprehensive output quality validation."""
        issues = []

        # Compile LaTeX to PDF
        pdf_path, compilation_issues = self._compile_to_pdf(latex_content)
        issues.extend(compilation_issues)

        compilation_successful = pdf_path is not None and pdf_path.exists()

        if compilation_successful:
            # Analyze PDF quality
            issues.extend(self._analyze_pdf_quality(pdf_path))
            issues.extend(self._check_font_consistency(pdf_path))
            issues.extend(self._validate_layout_consistency(pdf_path))
            issues.extend(self._check_accessibility_features(
                latex_content, pdf_path))

        # Analyze LaTeX source for quality indicators
        issues.extend(self._analyze_source_quality(
            latex_content, problem_type))

        # Calculate quality score
        quality_score = self._calculate_quality_score(
            issues, compilation_successful)

        return ValidationResult(
            is_valid=not any(issue.severity ==
                             ValidationSeverity.ERROR for issue in issues),
            issues=issues,
            quality_score=quality_score,
            compilation_successful=compilation_successful,
            pdf_path=pdf_path
        )

    def _compile_to_pdf(self, latex_content: str) -> Tuple[Optional[Path], List[ValidationIssue]]:
        """Compile LaTeX content to PDF and return path and issues."""
        issues = []

        if not self.tools_available.get('pdflatex', False):
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.WARNING,
                message="pdflatex not available - cannot validate PDF output",
                suggestion="Install LaTeX distribution with pdflatex"
            ))
            return None, issues

        # Create complete LaTeX document
        full_latex = self._wrap_with_quality_template(latex_content)

        # Create temporary file
        tex_file = self.temp_dir / f"quality_test_{hash(latex_content)}.tex"
        tex_file.write_text(full_latex, encoding='utf-8')

        try:
            # Compile with pdflatex
            result = subprocess.run([
                'pdflatex',
                '-interaction=nonstopmode',
                '-output-directory', str(self.temp_dir),
                str(tex_file)
            ], capture_output=True, text=True, timeout=60)

            pdf_file = tex_file.with_suffix('.pdf')

            if result.returncode != 0:
                # Parse compilation errors
                error_lines = result.stdout.splitlines()
                for line in error_lines:
                    if 'Error:' in line or '!' in line:
                        issues.append(ValidationIssue(
                            category=ValidationCategory.OUTPUT_QUALITY,
                            severity=ValidationSeverity.ERROR,
                            message=f"LaTeX compilation error: {line.strip()}",
                            suggestion="Fix LaTeX syntax errors"
                        ))

                return None, issues

            if pdf_file.exists():
                return pdf_file, issues
            else:
                issues.append(ValidationIssue(
                    category=ValidationCategory.OUTPUT_QUALITY,
                    severity=ValidationSeverity.ERROR,
                    message="PDF compilation succeeded but output file not found",
                    suggestion="Check LaTeX installation and permissions"
                ))
                return None, issues

        except subprocess.TimeoutExpired:
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.ERROR,
                message="LaTeX compilation timed out",
                suggestion="Simplify LaTeX content or check for infinite loops"
            ))
            return None, issues

        except Exception as e:
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.ERROR,
                message=f"Compilation failed: {str(e)}",
                suggestion="Check LaTeX installation and content"
            ))
            return None, issues

    def _wrap_with_quality_template(self, content: str) -> str:
        """Wrap content with high-quality LaTeX template."""
        if "\\documentclass" in content:
            return content

        template = r"""\documentclass[11pt,a4paper]{article}

% High-quality packages
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}  % Better fonts
\usepackage{microtype}  % Better typography
\usepackage{amsmath,amssymb,amsfonts}
\usepackage{enumitem}
\usepackage{geometry}
\usepackage{xcolor}
\usepackage{tikz}
\usepackage{tasks}
\usepackage{graphicx}

% Quality settings
\geometry{
    a4paper,
    margin=2.5cm,
    top=3cm,
    bottom=3cm
}

% Better spacing
\setlength{\parskip}{6pt plus 2pt minus 2pt}
\setlength{\parindent}{0pt}
\linespread{1.2}

% Math spacing
\setlength{\abovedisplayskip}{12pt plus 3pt minus 9pt}
\setlength{\belowdisplayskip}{12pt plus 3pt minus 9pt}

% Define commands
\newcommand{\ans}{\textbf{*}}

% Solution environment
\newenvironment{solution}{%
    \par\medskip\noindent\textbf{Solution:}\par\nopagebreak%
}{%
    \par\medskip%
}

% Tasks environment settings
\settasks{
    label=(\alph*),
    label-width=2em,
    item-indent=2em,
    column-sep=1em,
    after-item-skip=0.5ex
}

\begin{document}

""" + content + r"""

\end{document}
"""
        return template

    def _analyze_pdf_quality(self, pdf_path: Path) -> List[ValidationIssue]:
        """Analyze PDF output quality."""
        issues = []

        if not self.tools_available.get('pdfinfo', False):
            return issues

        try:
            # Get PDF info
            result = subprocess.run([
                'pdfinfo', str(pdf_path)
            ], capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                pdf_info = result.stdout

                # Check page size
                if 'Page size:' in pdf_info:
                    size_line = [line for line in pdf_info.splitlines()
                                 if 'Page size:' in line][0]

                    # Extract dimensions (basic parsing)
                    if 'x' in size_line:
                        try:
                            dimensions = size_line.split(
                                'Page size:')[1].strip()
                            width_str = dimensions.split('x')[0].strip()
                            width = float(width_str.split()[0])

                            # Check if page is too wide (might indicate formatting issues)
                            if width > 600:  # Points (roughly 21cm)
                                issues.append(ValidationIssue(
                                    category=ValidationCategory.OUTPUT_QUALITY,
                                    severity=ValidationSeverity.WARNING,
                                    message="Page width seems excessive",
                                    suggestion="Check margins and text width settings"
                                ))
                        except (ValueError, IndexError):
                            pass

                # Check if PDF is optimized
                if 'Optimized:' in pdf_info:
                    opt_line = [line for line in pdf_info.splitlines()
                                if 'Optimized:' in line][0]
                    if 'no' in opt_line.lower():
                        issues.append(ValidationIssue(
                            category=ValidationCategory.OUTPUT_QUALITY,
                            severity=ValidationSeverity.INFO,
                            message="PDF is not optimized",
                            suggestion="Consider optimizing PDF for smaller file size"
                        ))

        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        # Check file size
        file_size_mb = pdf_path.stat().st_size / (1024 * 1024)

        if file_size_mb > 5:  # 5MB threshold for a single problem
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.WARNING,
                message=f"Large PDF file: {file_size_mb:.1f}MB",
                suggestion="Optimize images or reduce content complexity"
            ))

        return issues

    def _check_font_consistency(self, pdf_path: Path) -> List[ValidationIssue]:
        """Check font usage consistency in PDF."""
        issues = []

        if not self.tools_available.get('pdffonts', False):
            return issues

        try:
            # Get font information
            result = subprocess.run([
                'pdffonts', str(pdf_path)
            ], capture_output=True, text=True, timeout=10)

            if result.returncode == 0:
                font_lines = result.stdout.splitlines()[2:]  # Skip header

                fonts_used = []
                for line in font_lines:
                    if line.strip():
                        parts = line.split()
                        if len(parts) > 0:
                            font_name = parts[0]
                            fonts_used.append(font_name)

                # Check for too many different fonts
                unique_fonts = set(fonts_used)
                if len(unique_fonts) > 5:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.OUTPUT_QUALITY,
                        severity=ValidationSeverity.WARNING,
                        message=f"Many different fonts used: {len(unique_fonts)}",
                        suggestion="Use consistent font families for better appearance"
                    ))

                # Check for bitmap fonts (should be avoided)
                bitmap_fonts = [
                    font for font in fonts_used if 'pk' in font.lower()]
                if bitmap_fonts:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.OUTPUT_QUALITY,
                        severity=ValidationSeverity.WARNING,
                        message="Bitmap fonts detected",
                        suggestion="Use vector fonts for better quality"
                    ))

        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass

        return issues

    def _validate_layout_consistency(self, pdf_path: Path) -> List[ValidationIssue]:
        """Validate layout consistency in PDF output."""
        issues = []

        # This would require more sophisticated PDF analysis
        # For now, we'll do basic checks based on file characteristics

        try:
            file_size = pdf_path.stat().st_size

            # Very small files might indicate layout problems
            if file_size < 1024:  # Less than 1KB
                issues.append(ValidationIssue(
                    category=ValidationCategory.OUTPUT_QUALITY,
                    severity=ValidationSeverity.WARNING,
                    message="PDF file is very small - possible layout issues",
                    suggestion="Check if all content is properly rendered"
                ))

            # Very large files for simple content might indicate inefficiency
            elif file_size > 10 * 1024 * 1024:  # More than 10MB
                issues.append(ValidationIssue(
                    category=ValidationCategory.OUTPUT_QUALITY,
                    severity=ValidationSeverity.INFO,
                    message="PDF file is very large - possible inefficiency",
                    suggestion="Optimize images and check for unnecessary content"
                ))

        except Exception:
            pass

        return issues

    def _check_accessibility_features(self, latex_content: str, pdf_path: Path) -> List[ValidationIssue]:
        """Check accessibility features in LaTeX and PDF output."""
        issues = []

        # Check for alt text on images
        image_refs = re.findall(
            r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}', latex_content)

        for img_ref in image_refs:
            # Look for alt text in the vicinity
            img_context = latex_content[max(0, latex_content.find(img_ref) - 200):
                                        latex_content.find(img_ref) + 200]

            if 'alt=' not in img_context and 'caption' not in img_context.lower():
                issues.append(ValidationIssue(
                    category=ValidationCategory.OUTPUT_QUALITY,
                    severity=ValidationSeverity.INFO,
                    message=f"Image lacks alt text or caption: {img_ref}",
                    suggestion="Add descriptive alt text or caption for accessibility"
                ))

        # Check for proper heading structure
        headings = re.findall(
            r'\\(section|subsection|subsubsection)\{([^}]+)\}', latex_content)

        if len(headings) > 1:
            # Check heading hierarchy
            heading_levels = [h[0] for h in headings]

            for i in range(1, len(heading_levels)):
                current_level = ['section', 'subsection',
                                 'subsubsection'].index(heading_levels[i])
                prev_level = ['section', 'subsection',
                              'subsubsection'].index(heading_levels[i-1])

                if current_level > prev_level + 1:
                    issues.append(ValidationIssue(
                        category=ValidationCategory.OUTPUT_QUALITY,
                        severity=ValidationSeverity.INFO,
                        message="Heading hierarchy skip detected",
                        suggestion="Use proper heading hierarchy for accessibility"
                    ))

        # Check for color-only information
        color_commands = re.findall(r'\\textcolor\{([^}]+)\}', latex_content)

        if color_commands:
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.INFO,
                message="Color used for information - ensure accessibility",
                suggestion="Don't rely solely on color to convey information"
            ))

        # Check for proper math markup
        inline_math = re.findall(r'\$([^$]+)\$', latex_content)

        for math_expr in inline_math:
            # Check for single letters that might need proper markup
            if len(math_expr.strip()) == 1 and math_expr.isalpha():
                issues.append(ValidationIssue(
                    category=ValidationCategory.OUTPUT_QUALITY,
                    severity=ValidationSeverity.INFO,
                    message=f"Single letter in math mode: ${math_expr}$",
                    suggestion="Consider if this should be in text mode for accessibility"
                ))

        return issues

    def _analyze_source_quality(self, latex_content: str, problem_type: str) -> List[ValidationIssue]:
        """Analyze LaTeX source for quality indicators."""
        issues = []

        # Check for proper spacing commands
        spacing_commands = ['\\,', '\\:', '\\;', '\\quad', '\\qquad']
        has_spacing = any(cmd in latex_content for cmd in spacing_commands)

        if '\\mathrm{' in latex_content and not has_spacing:
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.INFO,
                message="Consider adding proper spacing around units",
                suggestion="Use \\, for thin space before units"
            ))

        # Check for proper equation environments
        if '$$' in latex_content:
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.WARNING,
                message="Deprecated $$ delimiter used",
                suggestion="Use \\[ \\] or equation environment instead"
            ))

        # Check for proper list environments
        if '\\item' in latex_content and not any(env in latex_content for env in
                                                 ['\\begin{enumerate}', '\\begin{itemize}', '\\begin{tasks}']):
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.WARNING,
                message="\\item used without proper list environment",
                suggestion="Wrap \\item commands in appropriate list environment"
            ))

        # Check for consistent quotation marks
        if '"' in latex_content:
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.INFO,
                message="Straight quotes used",
                suggestion="Use `` and '' for proper typographic quotes"
            ))

        # Check for proper emphasis
        if '\\bf' in latex_content or '\\it' in latex_content:
            issues.append(ValidationIssue(
                category=ValidationCategory.OUTPUT_QUALITY,
                severity=ValidationSeverity.INFO,
                message="Deprecated font commands used",
                suggestion="Use \\textbf{} and \\textit{} instead of \\bf and \\it"
            ))

        return issues

    def _calculate_quality_score(self, issues: List[ValidationIssue], compilation_successful: bool) -> float:
        """Calculate overall quality score."""
        if not compilation_successful:
            return 0.0

        score = 1.0

        # Deduct points based on issues
        for issue in issues:
            if issue.severity == ValidationSeverity.ERROR:
                score -= 0.3
            elif issue.severity == ValidationSeverity.WARNING:
                score -= 0.1
            elif issue.severity == ValidationSeverity.INFO:
                score -= 0.05

        return max(0.0, min(1.0, score))

    def generate_quality_report(self, latex_content: str, problem_type: str = 'canonical') -> Dict[str, Any]:
        """Generate comprehensive quality report."""
        validation_result = self.validate_output_quality(
            latex_content, problem_type)

        report = {
            'overall_score': validation_result.quality_score,
            'compilation_successful': validation_result.compilation_successful,
            'total_issues': len(validation_result.issues),
            'issues_by_category': {},
            'issues_by_severity': {},
            'recommendations': [],
            'pdf_path': str(validation_result.pdf_path) if validation_result.pdf_path else None
        }

        # Group issues by category and severity
        for issue in validation_result.issues:
            # By category
            if issue.category not in report['issues_by_category']:
                report['issues_by_category'][issue.category] = []
            report['issues_by_category'][issue.category].append({
                'message': issue.message,
                'severity': issue.severity,
                'suggestion': issue.suggestion
            })

            # By severity
            if issue.severity not in report['issues_by_severity']:
                report['issues_by_severity'][issue.severity] = 0
            report['issues_by_severity'][issue.severity] += 1

        # Generate recommendations
        if validation_result.quality_score < 0.7:
            report['recommendations'].append(
                "Address quality issues to improve output")

        if not validation_result.compilation_successful:
            report['recommendations'].append(
                "Fix compilation errors before proceeding")

        error_count = report['issues_by_severity'].get(
            ValidationSeverity.ERROR, 0)
        if error_count > 0:
            report['recommendations'].append(
                f"Fix {error_count} critical errors")

        warning_count = report['issues_by_severity'].get(
            ValidationSeverity.WARNING, 0)
        if warning_count > 3:
            report['recommendations'].append(
                f"Review {warning_count} warnings for better quality")

        return report


# Main comprehensive validator class
class ComprehensiveLaTeXValidator:
    """
    Comprehensive LaTeX content validation system combining all validators.

    This class orchestrates all validation subtasks:
    - Mathematical content validation (23.1)
    - Syntax and structure validation (23.2)  
    - Asset management validation (23.3)
    - Output quality validation (23.4)
    """

    def __init__(self, repository_root: Optional[Path] = None):
        """Initialize the comprehensive validator."""
        self.repository_root = repository_root or Path.cwd()

        # Initialize all validators
        self.math_validator = MathematicalContentValidator()
        self.syntax_validator = LaTeXSyntaxValidator()
        self.asset_manager = LaTeXAssetManager(self.repository_root)
        self.quality_validator = LaTeXOutputQualityValidator()
        self.structure_analyzer = LaTeXStructureAnalyzer()

    def validate_complete_problem(self, problem_path: Path, problem_type: str = 'canonical') -> Dict[str, Any]:
        """Perform complete validation of a LaTeX problem."""
        latex_content = problem_path.read_text(encoding='utf-8')

        # Run all validation components
        validation_results = {
            'problem_path': str(problem_path),
            'problem_type': problem_type,
            'mathematical_validation': self._run_mathematical_validation(latex_content),
            'syntax_validation': self._run_syntax_validation(latex_content, problem_type),
            'asset_validation': self._run_asset_validation(latex_content, problem_path),
            'quality_validation': self._run_quality_validation(latex_content, problem_type),
            'structure_analysis': self.structure_analyzer.analyze_structure(latex_content, problem_type)
        }

        # Calculate overall scores and summary
        validation_results['summary'] = self._generate_validation_summary(
            validation_results)

        return validation_results

    def _run_mathematical_validation(self, latex_content: str) -> Dict[str, Any]:
        """Run mathematical content validation."""
        return {
            'notation_issues': self.math_validator.validate_mathematical_notation(latex_content),
            'equation_issues': self.math_validator.validate_equation_formatting(latex_content),
            'tikz_issues': self.math_validator.validate_tikz_diagrams(latex_content),
            'symbol_issues': self.math_validator.validate_symbol_usage(latex_content),
            'quality_score': self.math_validator.calculate_mathematical_quality_score(latex_content)
        }

    def _run_syntax_validation(self, latex_content: str, problem_type: str) -> Dict[str, Any]:
        """Run syntax and structure validation."""
        return {
            'syntax_issues': self.syntax_validator.validate_syntax(latex_content),
            'structure_issues': self.syntax_validator.validate_document_structure(latex_content, problem_type),
            'reference_issues': self.syntax_validator.validate_cross_references(latex_content),
            'bibliography_issues': self.syntax_validator.validate_bibliography(latex_content)
        }

    def _run_asset_validation(self, latex_content: str, problem_path: Path) -> Dict[str, Any]:
        """Run asset management validation."""
        return {
            'integration_issues': self.asset_manager.validate_asset_integration(latex_content, problem_path),
            'asset_report': self.asset_manager.generate_asset_report(problem_path)
        }

    def _run_quality_validation(self, latex_content: str, problem_type: str) -> Dict[str, Any]:
        """Run output quality validation."""
        quality_result = self.quality_validator.validate_output_quality(
            latex_content, problem_type)

        return {
            'validation_result': quality_result,
            'quality_report': self.quality_validator.generate_quality_report(latex_content, problem_type)
        }

    def _generate_validation_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate overall validation summary."""
        # Count total issues by severity
        total_errors = 0
        total_warnings = 0
        total_info = 0

        # Collect all issues from different validators
        all_issues = []

        # Mathematical validation issues
        math_results = results['mathematical_validation']
        for issue_list in ['notation_issues', 'equation_issues', 'tikz_issues', 'symbol_issues']:
            all_issues.extend(math_results[issue_list])

        # Syntax validation issues
        syntax_results = results['syntax_validation']
        for issue_list in ['syntax_issues', 'structure_issues', 'reference_issues', 'bibliography_issues']:
            all_issues.extend(syntax_results[issue_list])

        # Asset validation issues
        asset_results = results['asset_validation']
        all_issues.extend(asset_results['integration_issues'])

        # Quality validation issues
        quality_results = results['quality_validation']
        all_issues.extend(quality_results['validation_result'].issues)

        # Count by severity
        for issue in all_issues:
            if issue.severity == ValidationSeverity.ERROR:
                total_errors += 1
            elif issue.severity == ValidationSeverity.WARNING:
                total_warnings += 1
            elif issue.severity == ValidationSeverity.INFO:
                total_info += 1

        # Calculate overall score
        math_score = results['mathematical_validation']['quality_score']
        quality_score = results['quality_validation']['quality_report']['overall_score']
        structure_score = results['structure_analysis']['complexity_metrics']['readability_score']

        overall_score = (math_score + quality_score + structure_score) / 3

        # Determine overall status
        if total_errors > 0:
            status = "FAILED"
        elif total_warnings > 5:
            status = "NEEDS_IMPROVEMENT"
        elif overall_score > 0.8:
            status = "EXCELLENT"
        elif overall_score > 0.6:
            status = "GOOD"
        else:
            status = "FAIR"

        return {
            'overall_status': status,
            'overall_score': overall_score,
            'total_issues': len(all_issues),
            'errors': total_errors,
            'warnings': total_warnings,
            'info': total_info,
            'compilation_successful': results['quality_validation']['validation_result'].compilation_successful,
            'recommendations': self._generate_overall_recommendations(results, status)
        }

    def _generate_overall_recommendations(self, results: Dict[str, Any], status: str) -> List[str]:
        """Generate overall recommendations based on validation results."""
        recommendations = []

        if status == "FAILED":
            recommendations.append("Fix critical errors before proceeding")

        # Mathematical recommendations
        math_score = results['mathematical_validation']['quality_score']
        if math_score < 0.7:
            recommendations.append("Improve mathematical notation consistency")

        # Quality recommendations
        if not results['quality_validation']['validation_result'].compilation_successful:
            recommendations.append("Fix LaTeX compilation errors")

        quality_score = results['quality_validation']['quality_report']['overall_score']
        if quality_score < 0.7:
            recommendations.append("Improve LaTeX output quality")

        # Structure recommendations
        structure_score = results['structure_analysis']['complexity_metrics']['readability_score']
        if structure_score < 0.7:
            recommendations.append(
                "Simplify document structure for better readability")

        # Asset recommendations
        asset_issues = len(results['asset_validation']['integration_issues'])
        if asset_issues > 0:
            recommendations.append("Review asset integration and management")

        return recommendations


if __name__ == "__main__":
    # Example usage of comprehensive validator
    from pathlib import Path

    # Initialize comprehensive validator
    validator = ComprehensiveLaTeXValidator()

    # Mock problem path
    problem_path = Path("/tmp/test_problem.tex")

    # Create sample LaTeX content
    sample_content = r"""
    A particle moves with velocity $v = 10\,\mathrm{m/s}$ along the x-axis.
    
    \begin{align}
    F &= ma \\
    &= m \cdot \frac{dv}{dt}
    \end{align}
    
    \begin{tikzpicture}
    \draw[->] (0,0) -- (3,0) node[right] {$x$};
    \draw[->] (0,0) -- (0,2) node[above] {$v$};
    \end{tikzpicture}
    
    \begin{solution}
    Using Newton's second law, we can calculate the force.
    \end{solution}
    """

    # Write sample content
    problem_path.write_text(sample_content)

    # Run comprehensive validation
    results = validator.validate_complete_problem(problem_path, 'canonical')

    print(f"Overall Status: {results['summary']['overall_status']}")
    print(f"Overall Score: {results['summary']['overall_score']:.2f}")
    print(f"Total Issues: {results['summary']['total_issues']}")
    print(f"Recommendations: {results['summary']['recommendations']}")

    # Clean up
    problem_path.unlink(missing_ok=True)
