"""
LaTeX Template Engine for Maya Git-Based Workflow.

This module provides LaTeX templates for different problem types and handles
template rendering with context variables for the Git-based storage system.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Any, Optional, List
from enum import Enum
from dataclasses import dataclass

from maya.core.schemas import ProblemFormType, Subject


class TemplateGenerationError(Exception):
    """Exception for template generation operations."""
    pass


class TemplateType(str, Enum):
    """Types of LaTeX templates."""
    CANONICAL = "canonical"
    MCQ_SINGLE = "mcq_single"
    MCQ_MULTI = "mcq_multi"
    INTEGER = "integer"
    SUBJECTIVE = "subjective"
    ASSERTION_REASON = "assertion_reason"
    MATCH_TYPE = "match_type"
    COMPREHENSION = "comprehension"
    VARIANT_NUMERICAL = "variant_numerical"
    VARIANT_CONCEPTUAL = "variant_conceptual"
    VARIANT_CONTEXT = "variant_context"


@dataclass
class TemplateContext:
    """Context data for template rendering."""
    problem_id: str
    subject: str
    chapter: str
    topics: List[str]
    difficulty: int
    statement: str
    solution: Optional[str] = None
    answer_data: Optional[Dict[str, Any]] = None
    has_diagram: bool = False
    tikz_code: Optional[str] = None
    tags: Optional[List[str]] = None
    concepts: Optional[List[str]] = None

    # Derived problem specific
    options: Optional[Dict[str, str]] = None
    correct_answer: Optional[str] = None

    # Variant specific
    variant_strategy: Optional[str] = None
    parent_id: Optional[str] = None


class LaTeXTemplateEngine:
    """
    LaTeX template engine for generating problem templates.

    Provides base templates for canonical problems and specialized templates
    for derived problems and variants with context variable substitution.
    """

    def __init__(self):
        """Initialize the template engine."""
        self._templates = {}
        self._load_base_templates()

    def _load_base_templates(self) -> None:
        """Load all base templates into memory."""
        # Load canonical template
        self._templates[TemplateType.CANONICAL] = self._get_canonical_template()

        # Load derived problem templates
        self._templates[TemplateType.MCQ_SINGLE] = self._get_mcq_single_template()
        self._templates[TemplateType.MCQ_MULTI] = self._get_mcq_multi_template()
        self._templates[TemplateType.INTEGER] = self._get_integer_template()
        self._templates[TemplateType.SUBJECTIVE] = self._get_subjective_template()
        self._templates[TemplateType.ASSERTION_REASON] = self._get_assertion_reason_template()
        self._templates[TemplateType.MATCH_TYPE] = self._get_match_type_template()
        self._templates[TemplateType.COMPREHENSION] = self._get_comprehension_template(
        )

        # Load variant templates
        self._templates[TemplateType.VARIANT_NUMERICAL] = self._get_variant_numerical_template()
        self._templates[TemplateType.VARIANT_CONCEPTUAL] = self._get_variant_conceptual_template()
        self._templates[TemplateType.VARIANT_CONTEXT] = self._get_variant_context_template()

    def generate_canonical_template(self, context: TemplateContext) -> str:
        """
        Generate LaTeX template for canonical problems.

        Args:
            context: Template context with problem data

        Returns:
            Rendered LaTeX template
        """
        template = self._templates[TemplateType.CANONICAL]
        return self._render_template(template, context)

    def generate_derived_template(
        self,
        problem_type: ProblemFormType,
        context: TemplateContext
    ) -> str:
        """
        Generate LaTeX template for derived problems.

        Args:
            problem_type: Type of derived problem
            context: Template context with problem data

        Returns:
            Rendered LaTeX template
        """
        template_type = self._get_template_type_for_problem_type(problem_type)
        template = self._templates[template_type]
        return self._render_template(template, context)

    def generate_variant_template(
        self,
        strategy: str,
        context: TemplateContext
    ) -> str:
        """
        Generate LaTeX template for variant problems.

        Args:
            strategy: Variant generation strategy
            context: Template context with problem data

        Returns:
            Rendered LaTeX template
        """
        template_type = self._get_template_type_for_strategy(strategy)
        template = self._templates[template_type]
        return self._render_template(template, context)

    def _render_template(self, template: str, context: TemplateContext) -> str:
        """
        Render template with context variables.

        Args:
            template: LaTeX template string
            context: Template context

        Returns:
            Rendered template
        """
        # Replace context variables
        rendered = template

        # Basic substitutions with safe defaults
        substitutions = {
            '{{problem_id}}': self._safe_str(context.problem_id),
            '{{subject}}': self._safe_str(context.subject).title(),
            '{{chapter}}': self._safe_str(context.chapter),
            '{{topics}}': ', '.join(context.topics) if context.topics else 'General',
            '{{difficulty}}': str(context.difficulty) if context.difficulty else '1',
            '{{statement}}': self._safe_str(context.statement),
            '{{solution}}': self._safe_str(context.solution),
            '{{tags}}': ', '.join(context.tags) if context.tags else '',
            '{{concepts}}': ', '.join(context.concepts) if context.concepts else '',
        }

        # Add diagram if present
        if context.has_diagram and context.tikz_code:
            substitutions['{{diagram}}'] = f"""
\\begin{{center}}
\\begin{{tikzpicture}}
{context.tikz_code}
\\end{{tikzpicture}}
\\end{{center}}
"""
        else:
            substitutions['{{diagram}}'] = ''

        # Add options for MCQ problems
        if context.options:
            options_latex = self._format_options(
                context.options, context.correct_answer)
            substitutions['{{options}}'] = options_latex
        else:
            substitutions['{{options}}'] = ''

        # Add answer data with safe handling
        self._add_answer_data_substitutions(substitutions, context.answer_data)

        # Add variant-specific data
        if context.variant_strategy:
            substitutions['{{variant_strategy}}'] = self._safe_str(
                context.variant_strategy)
        else:
            substitutions['{{variant_strategy}}'] = ''

        if context.parent_id:
            substitutions['{{parent_id}}'] = self._safe_str(context.parent_id)
        else:
            substitutions['{{parent_id}}'] = ''

        # Apply all substitutions
        for placeholder, value in substitutions.items():
            rendered = rendered.replace(placeholder, value)

        # Clean up any remaining placeholders
        rendered = self._clean_remaining_placeholders(rendered)

        return rendered

    def _safe_str(self, value: Any) -> str:
        """Safely convert value to string, handling None values."""
        if value is None:
            return ''
        return str(value)

    def _add_answer_data_substitutions(self, substitutions: Dict[str, str], answer_data: Optional[Dict[str, Any]]) -> None:
        """Add answer data substitutions safely."""
        if not answer_data:
            # Set default values for all answer-related placeholders
            substitutions.update({
                '{{answer_value}}': '',
                '{{answer_unit}}': '',
                '{{assertion}}': 'Assertion statement here',
                '{{reason}}': 'Reason statement here',
                '{{column_a_content}}': '',
                '{{column_b_content}}': '',
                '{{matching_options}}': '',
                '{{passage_text}}': '',
                '{{questions}}': ''
            })
            return

        # Handle specific answer data types
        substitutions['{{answer_value}}'] = str(answer_data.get('value', ''))
        substitutions['{{answer_unit}}'] = str(answer_data.get('unit', ''))

        # Handle assertion-reason specific data
        substitutions['{{assertion}}'] = str(
            answer_data.get('assertion', 'Assertion statement here'))
        substitutions['{{reason}}'] = str(
            answer_data.get('reason', 'Reason statement here'))

        # Handle match-type specific data
        if 'column_a' in answer_data:
            substitutions['{{column_a_content}}'] = self._format_column_content(
                answer_data['column_a'])
        else:
            substitutions['{{column_a_content}}'] = ''

        if 'column_b' in answer_data:
            substitutions['{{column_b_content}}'] = self._format_column_content(
                answer_data['column_b'])
        else:
            substitutions['{{column_b_content}}'] = ''

        if 'matching_options' in answer_data:
            substitutions['{{matching_options}}'] = self._format_matching_options(
                answer_data['matching_options'])
        else:
            substitutions['{{matching_options}}'] = ''

        # Handle comprehension specific data
        substitutions['{{passage_text}}'] = str(
            answer_data.get('passage_text', ''))
        if 'questions' in answer_data:
            substitutions['{{questions}}'] = self._format_questions(
                answer_data['questions'])
        else:
            substitutions['{{questions}}'] = ''

    def _clean_remaining_placeholders(self, template: str) -> str:
        """Remove any remaining unreplaced placeholders."""
        # Find all remaining placeholders
        remaining_placeholders = re.findall(r'\{\{[^}]+\}\}', template)

        # Replace them with empty strings or appropriate defaults
        for placeholder in remaining_placeholders:
            if 'diagram' in placeholder.lower():
                template = template.replace(placeholder, '')
            elif 'solution' in placeholder.lower():
                template = template.replace(
                    placeholder, '% Solution to be added')
            elif 'statement' in placeholder.lower():
                template = template.replace(
                    placeholder, '% Problem statement to be added')
            else:
                template = template.replace(placeholder, '')

        return template

    def render_with_custom_context(self, template: str, custom_context: Dict[str, Any]) -> str:
        """
        Render template with custom context dictionary.

        Args:
            template: LaTeX template string
            custom_context: Dictionary of custom context variables

        Returns:
            Rendered template
        """
        rendered = template

        # Apply custom substitutions
        for key, value in custom_context.items():
            placeholder = f"{{{{{key}}}}}"
            rendered = rendered.replace(placeholder, str(value))

        return rendered

    def get_template_placeholders(self, template_type: TemplateType) -> List[str]:
        """
        Get all placeholders used in a specific template.

        Args:
            template_type: Type of template

        Returns:
            List of placeholder names
        """
        if template_type not in self._templates:
            return []

        template = self._templates[template_type]
        return TemplateValidator.extract_placeholders(template)

    def validate_context_for_template(self, template_type: TemplateType, context: TemplateContext) -> tuple[bool, List[str]]:
        """
        Validate that context has all required data for a template.

        Args:
            template_type: Type of template
            context: Template context to validate

        Returns:
            Tuple of (is_valid, list_of_missing_fields)
        """
        required_fields = self.get_template_placeholders(template_type)
        missing_fields = []

        # Check basic required fields
        basic_fields = {
            'problem_id': context.problem_id,
            'subject': context.subject,
            'chapter': context.chapter,
            'statement': context.statement,
            'difficulty': context.difficulty
        }

        for field, value in basic_fields.items():
            if field in required_fields and not value:
                missing_fields.append(field)

        # Check template-specific requirements
        if template_type in [TemplateType.MCQ_SINGLE, TemplateType.MCQ_MULTI]:
            if 'options' in required_fields and not context.options:
                missing_fields.append('options')

        if template_type == TemplateType.INTEGER:
            if context.answer_data and 'value' not in context.answer_data:
                missing_fields.append('answer_value')

        if template_type == TemplateType.ASSERTION_REASON:
            if not context.answer_data or 'assertion' not in context.answer_data:
                missing_fields.append('assertion')
            if not context.answer_data or 'reason' not in context.answer_data:
                missing_fields.append('reason')

        return len(missing_fields) == 0, missing_fields

    def create_sample_context(self, template_type: TemplateType) -> TemplateContext:
        """
        Create a sample context for testing templates.

        Args:
            template_type: Type of template

        Returns:
            Sample template context
        """
        base_context = TemplateContext(
            problem_id="phy_001",
            subject="Physics",
            chapter="Mechanics",
            topics=["Force", "Motion"],
            difficulty=2,
            statement="A sample physics problem statement.",
            solution="Sample solution steps.",
            tags=["mechanics", "force"],
            concepts=["Newton's laws"]
        )

        # Add template-specific data
        if template_type in [TemplateType.MCQ_SINGLE, TemplateType.MCQ_MULTI]:
            base_context.options = {
                "A": "Option A",
                "B": "Option B",
                "C": "Option C",
                "D": "Option D"
            }
            base_context.correct_answer = "A"

        elif template_type == TemplateType.INTEGER:
            base_context.answer_data = {
                "value": 42,
                "unit": "m/s"
            }

        elif template_type == TemplateType.ASSERTION_REASON:
            base_context.answer_data = {
                "assertion": "Force is proportional to acceleration",
                "reason": "This follows from Newton's second law"
            }

        elif template_type == TemplateType.MATCH_TYPE:
            base_context.answer_data = {
                "column_a": {"A": "Force", "B": "Mass", "C": "Acceleration"},
                "column_b": {"1": "Newton", "2": "kg", "3": "m/s²"},
                "matching_options": ["A-1, B-2, C-3", "A-2, B-1, C-3", "A-3, B-2, C-1"]
            }

        elif template_type == TemplateType.COMPREHENSION:
            base_context.answer_data = {
                "passage_text": "A sample passage about physics concepts.",
                "questions": [
                    {"text": "What is the main concept?", "options": {
                        "A": "Force", "B": "Energy"}, "correct_answer": "A"}
                ]
            }

        # Add variant-specific data for variant templates
        if template_type.value.startswith('variant'):
            base_context.variant_strategy = template_type.value.split('_')[1]
            base_context.parent_id = "phy_001"

        return base_context

    def _format_options(self, options: Dict[str, str], correct_answer: Optional[str]) -> str:
        """Format options for MCQ problems."""
        if not options:
            return ''

        options_latex = "\\begin{enumerate}[label=(\\alph*)]\n"
        for key, value in options.items():
            ans_mark = " \\ans" if key == correct_answer else ""
            options_latex += f"\\item {value}{ans_mark}\n"
        options_latex += "\\end{enumerate}"

        return options_latex

    def _format_column_content(self, column_data: Dict[str, str]) -> str:
        """Format column content for match-type problems."""
        if not column_data:
            return ''

        content = ""
        for key, value in column_data.items():
            content += f"{key} & {value} \\\\\n"
        return content

    def _format_matching_options(self, options: List[str]) -> str:
        """Format matching options for match-type problems."""
        if not options:
            return ''

        formatted = ""
        for i, option in enumerate(options):
            ans_mark = " \\ans" if i == 0 else ""  # First option is correct by default
            formatted += f"\\item {option}{ans_mark}\n"
        return formatted

    def _format_questions(self, questions: List[Dict[str, Any]]) -> str:
        """Format questions for comprehension problems."""
        if not questions:
            return ''

        formatted = "\\begin{enumerate}\n"
        for i, question in enumerate(questions, 1):
            formatted += f"\\item {question.get('text', '')}\n"
            if 'options' in question:
                formatted += self._format_options(
                    question['options'], question.get('correct_answer'))
            formatted += "\n"
        formatted += "\\end{enumerate}"
        return formatted

    def _get_template_type_for_problem_type(self, problem_type: ProblemFormType) -> TemplateType:
        """Map ProblemFormType to TemplateType."""
        mapping = {
            ProblemFormType.MCQ_SINGLE: TemplateType.MCQ_SINGLE,
            ProblemFormType.MCQ_MULTI: TemplateType.MCQ_MULTI,
            ProblemFormType.INTEGER: TemplateType.INTEGER,
            ProblemFormType.SUBJECTIVE: TemplateType.SUBJECTIVE,
            ProblemFormType.ASSERTION_REASON: TemplateType.ASSERTION_REASON,
            ProblemFormType.MATCH_TYPE: TemplateType.MATCH_TYPE,
            ProblemFormType.COMPREHENSION: TemplateType.COMPREHENSION,
        }
        return mapping.get(problem_type, TemplateType.CANONICAL)

    def _get_template_type_for_strategy(self, strategy: str) -> TemplateType:
        """Map variant strategy to TemplateType."""
        mapping = {
            'numerical': TemplateType.VARIANT_NUMERICAL,
            'conceptual': TemplateType.VARIANT_CONCEPTUAL,
            'context': TemplateType.VARIANT_CONTEXT,
            'calculus': TemplateType.VARIANT_CONCEPTUAL,
            'numerical_context': TemplateType.VARIANT_CONTEXT,
        }
        return mapping.get(strategy, TemplateType.VARIANT_NUMERICAL)

    # Template definitions
    def _get_canonical_template(self) -> str:
        """Base template for canonical problems."""
        return """% Canonical Problem: {{problem_id}}
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3
% Tags: {{tags}}
% Concepts: {{concepts}}

{{diagram}}

{{statement}}

\\begin{solution}
{{solution}}
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Canonical
% Created: \\today
"""

    def _get_mcq_single_template(self) -> str:
        """Template for single-choice MCQ problems."""
        return """% MCQ Single Choice Problem (Derived from {{parent_id}})
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

{{diagram}}

{{statement}}

{{options}}

\\begin{solution}
{{solution}}
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: MCQ Single Choice
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_mcq_multi_template(self) -> str:
        """Template for multiple-choice MCQ problems."""
        return """% MCQ Multiple Choice Problem (Derived from {{parent_id}})
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

{{diagram}}

{{statement}}

\\textbf{Select all correct options:}

{{options}}

\\begin{solution}
{{solution}}
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: MCQ Multiple Choice
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_integer_template(self) -> str:
        """Template for integer-type problems."""
        return """% Integer Type Problem (Derived from {{parent_id}})
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

{{diagram}}

{{statement}} \\underline{\\hspace{3cm}} {{answer_unit}}.

\\textbf{Answer:} {{answer_value}} {{answer_unit}}

\\begin{solution}
{{solution}}
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Integer
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_subjective_template(self) -> str:
        """Template for subjective problems."""
        return """% Subjective Problem (Derived from {{parent_id}})
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

{{diagram}}

{{statement}}

\\vspace{5cm}

\\begin{solution}
{{solution}}
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Subjective
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_assertion_reason_template(self) -> str:
        """Template for assertion-reason problems."""
        return """% Assertion-Reason Problem (Derived from {{parent_id}})
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

{{diagram}}

\\textbf{Assertion (A):} {{assertion}}

\\textbf{Reason (R):} {{reason}}

\\begin{enumerate}[label=(\\alph*)]
\\item Both A and R are true, and R is the correct explanation of A \\ans
\\item Both A and R are true, but R is not the correct explanation of A
\\item A is true, but R is false
\\item A is false, but R is true
\\end{enumerate}

\\begin{solution}
{{solution}}
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Assertion-Reason
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_match_type_template(self) -> str:
        """Template for match-type problems."""
        return """% Match Type Problem (Derived from {{parent_id}})
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

{{diagram}}

{{statement}}

\\begin{center}
\\begin{tabular}{|c|c||c|c|}
\\hline
\\multicolumn{2}{|c||}{\\textbf{Column I}} & \\multicolumn{2}{c|}{\\textbf{Column II}} \\\\
\\hline
{{column_a_content}}
\\hline
\\end{tabular}
\\end{center}

\\begin{enumerate}[label=(\\alph*)]
{{matching_options}}
\\end{enumerate}

\\begin{solution}
{{solution}}
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Match Type
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_comprehension_template(self) -> str:
        """Template for comprehension problems."""
        return """% Comprehension Problem (Derived from {{parent_id}})
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

{{diagram}}

\\textbf{Passage:}

{{passage_text}}

\\textbf{Questions:}

{{questions}}

\\begin{solution}
{{solution}}
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Comprehension
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_variant_numerical_template(self) -> str:
        """Template for numerical variants."""
        return """% Numerical Variant Problem ({{variant_strategy}})
% Parent: {{parent_id}}
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

% VARIANT STRATEGY: Numerical
% Guidelines for numerical variants:
% - Change numerical values by 20-50% from original
% - Keep the same units and order of magnitude
% - Maintain problem difficulty level
% - Ensure answer remains reasonable and realistic
% - Preserve the mathematical relationships
% - Use round numbers when possible for easier calculation

{{diagram}}

{{statement}}

{{options}}

\\begin{solution}
{{solution}}

\\textbf{Variant Notes:}
This problem uses different numerical values from the parent problem {{parent_id}} 
while maintaining the same conceptual approach and difficulty level. The numerical 
changes preserve the mathematical relationships and ensure the answer remains 
within a reasonable range.
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Numerical Variant
% Strategy: {{variant_strategy}}
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_variant_conceptual_template(self) -> str:
        """Template for conceptual variants."""
        return """% Conceptual Variant Problem ({{variant_strategy}})
% Parent: {{parent_id}}
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

% VARIANT STRATEGY: Conceptual
% Guidelines for conceptual variants:
% - Focus on conceptual understanding over numerical calculation
% - Remove complex calculations while keeping core concepts
% - Ask "why" and "how" questions instead of "what is the value"
% - Emphasize physical principles, relationships, and reasoning
% - Use qualitative comparisons (greater/less, increases/decreases)
% - Test understanding of underlying physics/math principles
% - May convert numerical problems to multiple choice conceptual questions

{{diagram}}

{{statement}}

{{options}}

\\begin{solution}
{{solution}}

\\textbf{Variant Notes:}
This problem emphasizes conceptual understanding of the same principles 
as the parent problem {{parent_id}}, with reduced computational complexity.
The focus is on testing understanding of the underlying concepts rather 
than calculation skills.
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Conceptual Variant
% Strategy: {{variant_strategy}}
% Parent: {{parent_id}}
% Created: \\today
"""

    def _get_variant_context_template(self) -> str:
        """Template for context variants."""
        return """% Context Variant Problem ({{variant_strategy}})
% Parent: {{parent_id}}
% Subject: {{subject}} - {{chapter}}
% Topics: {{topics}}
% Difficulty: {{difficulty}}/3

% VARIANT STRATEGY: Context Change
% Guidelines for context variants:
% - Apply same physics/math concepts in different real-world context
% - Change the scenario while keeping mathematical relationships
% - Use different objects, situations, or applications
% - Maintain conceptual and computational difficulty level
% - Examples: car → satellite, spring → pendulum, circuit → fluid flow
% - Keep the same underlying equations and principles
% - Ensure new context is realistic and relatable
% - May require different diagrams or visual representations

{{diagram}}

{{statement}}

{{options}}

\\begin{solution}
{{solution}}

\\textbf{Variant Notes:}
This problem applies the same concepts as {{parent_id}} in a different 
context or scenario, demonstrating the versatility of the underlying principles.
The mathematical relationships and solution approach remain the same, but 
the physical situation has been changed to show broader applicability.
\\end{solution}

% Problem Metadata
% ID: {{problem_id}}
% Type: Context Variant
% Strategy: {{variant_strategy}}
% Parent: {{parent_id}}
% Created: \\today
"""

    def get_variant_strategy_guidelines(self, strategy: str) -> str:
        """
        Get detailed guidelines for a specific variant strategy.

        Args:
            strategy: Variant strategy name

        Returns:
            Detailed guidelines text
        """
        guidelines = {
            'numerical': """
NUMERICAL VARIANT STRATEGY GUIDELINES:

1. Value Changes:
   - Modify numerical values by 20-50% from original
   - Keep the same order of magnitude (don't change 10 to 1000)
   - Use round numbers when possible for easier calculation
   - Maintain realistic physical values

2. Units and Dimensions:
   - Keep the same units unless specifically changing unit systems
   - Preserve dimensional consistency
   - Ensure all derived quantities remain physically meaningful

3. Mathematical Relationships:
   - Preserve the same mathematical relationships between variables
   - Keep the same solution method and approach
   - Maintain the same level of computational complexity

4. Answer Validation:
   - Ensure the final answer is reasonable and realistic
   - Check that intermediate steps remain manageable
   - Verify that the answer has appropriate significant figures
""",

            'conceptual': """
CONCEPTUAL VARIANT STRATEGY GUIDELINES:

1. Focus Areas:
   - Emphasize understanding of principles over calculation
   - Test knowledge of relationships between variables
   - Ask about physical meaning and interpretation

2. Question Types:
   - "What happens if..." scenarios
   - Qualitative comparisons (greater/less, increases/decreases)
   - Cause-and-effect relationships
   - Graphical interpretation questions

3. Simplification:
   - Remove complex numerical calculations
   - Use simple round numbers if calculations are needed
   - Focus on one concept at a time
   - Eliminate unnecessary computational steps

4. Assessment Goals:
   - Test conceptual understanding
   - Evaluate reasoning skills
   - Check knowledge of fundamental principles
   - Assess ability to apply concepts in new situations
""",

            'context': """
CONTEXT VARIANT STRATEGY GUIDELINES:

1. Context Selection:
   - Choose realistic, relatable scenarios
   - Maintain the same underlying physics/mathematics
   - Use contexts familiar to the target audience
   - Ensure the new context makes physical sense

2. Adaptation Process:
   - Identify the core mathematical relationships
   - Find analogous situations in different domains
   - Adapt variable names and descriptions
   - Modify diagrams and visual representations

3. Common Context Changes:
   - Mechanical → Electrical → Thermal systems
   - Laboratory → Real-world applications
   - Abstract → Concrete examples
   - Different scales (microscopic ↔ macroscopic)

4. Validation:
   - Ensure new context is physically accurate
   - Check that all parameters make sense in new setting
   - Verify that solution method remains the same
   - Confirm that difficulty level is preserved
""",

            'calculus': """
CALCULUS VARIANT STRATEGY GUIDELINES:

1. Mathematical Enhancement:
   - Add calculus-based derivations to algebraic problems
   - Include rate of change and optimization aspects
   - Introduce differential or integral formulations
   - Add graphical analysis components

2. Complexity Management:
   - Ensure calculus additions are appropriate for level
   - Don't overwhelm the core physics concept
   - Provide clear mathematical setup
   - Include step-by-step calculus procedures

3. Applications:
   - Convert discrete problems to continuous ones
   - Add time-dependent or spatial variations
   - Include optimization problems
   - Incorporate related rates scenarios

4. Solution Structure:
   - Show both algebraic and calculus approaches when relevant
   - Explain when and why calculus is needed
   - Provide clear mathematical justification
   - Connect calculus results to physical meaning
""",

            'numerical_context': """
NUMERICAL-CONTEXT COMBINED STRATEGY GUIDELINES:

1. Dual Modification:
   - Change both numerical values AND context simultaneously
   - Ensure both changes are consistent and realistic
   - Maintain the same mathematical complexity
   - Preserve the core learning objectives

2. Coordination:
   - New numbers should fit naturally in new context
   - Context should justify the numerical ranges used
   - Avoid unrealistic combinations
   - Ensure dimensional consistency in new setting

3. Validation Process:
   - Check numerical values are appropriate for new context
   - Verify context makes sense with new numbers
   - Ensure solution method remains the same
   - Confirm answer is reasonable in new scenario

4. Quality Control:
   - Both modifications should enhance the problem
   - Avoid changes that make problem artificial
   - Maintain educational value of original
   - Ensure clarity is not compromised
"""
        }

        return guidelines.get(strategy, "No specific guidelines available for this strategy.")


class TemplateValidator:
    """Validates LaTeX templates for correctness and completeness."""

    @staticmethod
    def validate_template(template: str) -> tuple[bool, List[str]]:
        """
        Validate a LaTeX template.

        Args:
            template: LaTeX template string

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        # Check for balanced braces
        if template.count('{') != template.count('}'):
            errors.append("Unbalanced braces in template")

        # Check for balanced environments
        begin_count = len(re.findall(r'\\begin\{[^}]+\}', template))
        end_count = len(re.findall(r'\\end\{[^}]+\}', template))
        if begin_count != end_count:
            errors.append("Unbalanced LaTeX environments")

        # Check for required placeholders
        required_placeholders = ['{{problem_id}}', '{{statement}}']
        for placeholder in required_placeholders:
            if placeholder not in template:
                errors.append(f"Missing required placeholder: {placeholder}")

        # Check for valid LaTeX structure
        if '\\begin{solution}' in template and '\\end{solution}' not in template:
            errors.append("Solution environment not properly closed")

        return len(errors) == 0, errors

    @staticmethod
    def extract_placeholders(template: str) -> List[str]:
        """
        Extract all placeholders from a template.

        Args:
            template: LaTeX template string

        Returns:
            List of placeholder names
        """
        placeholders = re.findall(r'\{\{([^}]+)\}\}', template)
        return list(set(placeholders))


# Template file management utilities
class TemplateFileManager:
    """Manages template files in the .maya/templates directory."""

    def __init__(self, maya_dir: Path):
        """
        Initialize template file manager.

        Args:
            maya_dir: Path to .maya directory
        """
        self.templates_dir = maya_dir / "templates"
        self.templates_dir.mkdir(exist_ok=True)

    def save_template(self, template_type: TemplateType, content: str) -> Path:
        """
        Save a template to file.

        Args:
            template_type: Type of template
            content: Template content

        Returns:
            Path to saved template file
        """
        filename = f"{template_type.value}.tex"
        template_path = self.templates_dir / filename

        with open(template_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return template_path

    def load_template(self, template_type: TemplateType) -> Optional[str]:
        """
        Load a template from file.

        Args:
            template_type: Type of template

        Returns:
            Template content or None if not found
        """
        filename = f"{template_type.value}.tex"
        template_path = self.templates_dir / filename

        if template_path.exists():
            return template_path.read_text(encoding='utf-8')
        return None

    def list_templates(self) -> List[str]:
        """
        List all available template files.

        Returns:
            List of template filenames
        """
        if not self.templates_dir.exists():
            return []

        return [f.name for f in self.templates_dir.glob("*.tex")]

    def create_default_templates(self) -> None:
        """Create default template files in the templates directory."""
        engine = LaTeXTemplateEngine()

        # Save all default templates
        for template_type in TemplateType:
            if template_type in engine._templates:
                content = engine._templates[template_type]
                self.save_template(template_type, content)
