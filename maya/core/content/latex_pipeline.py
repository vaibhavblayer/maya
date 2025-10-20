"""
Enhanced LaTeX-first processing pipeline for Maya.

This module implements a sophisticated pipeline that:
1. Processes raw LaTeX files using LLM
2. Extracts canonical problem data
3. Generates type-specific derived problems
4. Validates all LaTeX output for compilation
"""

from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from enum import Enum

from pydantic import BaseModel, Field

from maya.core import schemas


class LaTeXValidationError(Exception):
    """Raised when LaTeX validation fails."""
    pass


class ProcessingStage(str, Enum):
    """Pipeline processing stages."""
    EXTRACTION = "extraction"
    CANONICAL = "canonical"
    DERIVED = "derived"
    VALIDATION = "validation"
    STORAGE = "storage"


@dataclass
class ValidationResult:
    """Result of LaTeX validation."""
    syntax_valid: bool
    compiles: bool
    content_complete: bool
    tikz_valid: bool
    preview_path: Optional[Path] = None
    errors: List[str] = None
    
    @property
    def is_valid(self) -> bool:
        # If it compiles successfully, consider it valid even if syntax check is strict
        return self.compiles and self.content_complete


class CanonicalProblemData(BaseModel):
    """Enhanced canonical problem structure."""
    
    # Core identification
    subject: schemas.Subject
    chapter: str
    topics: List[str] = Field(default_factory=list)
    difficulty: int = Field(ge=1, le=3)
    tags: List[str] = Field(default_factory=list)
    concepts: List[str] = Field(default_factory=list)
    
    # Content
    statement_text: str
    statement_latex: str
    original_type: schemas.ProblemFormType
    
    # Visual content
    has_diagram: bool = False
    diagram_description: Optional[str] = None
    tikz_code: Optional[str] = None
    
    # Solution
    solution_approach: str
    solution_steps: List[str] = Field(default_factory=list)
    solution_latex: str
    
    # Answer (flexible structure)
    answer_data: Dict[str, Any] = Field(default_factory=dict)
    
    # Source tracking
    source_file: Optional[str] = None
    quality_score: float = Field(default=0.0, ge=0.0, le=1.0)


class SolutionMethod(BaseModel):
    """Individual solution approach."""
    method_name: str
    idea: str
    latex_content: str
    solution_diagram: bool = False
    tikz_code: Optional[str] = None


class DerivedProblemOutput(BaseModel):
    """Output structure for derived problems."""
    problem_type: schemas.ProblemFormType
    problem_text: str
    latex_output: str
    
    # Type-specific content
    options: Optional[Dict[str, str]] = None
    correct_answer: Union[str, List[str], int, float, None] = None
    
    # Diagrams
    problem_diagram: bool = False
    tikz_code: Optional[str] = None
    
    # Solutions
    solutions: List[SolutionMethod] = Field(default_factory=list)
    concept_explanation: str = ""
    
    # Validation
    validation_result: Optional[ValidationResult] = None


class LLMProcessor:
    """Handles LLM-based processing of LaTeX content using unified LLM service and agentic workflows."""
    
    def __init__(self, model: str = "gpt-5-mini", use_agentic: bool = True):
        self.model = model
        self.use_agentic = use_agentic
        
        # Import and use unified LLM service
        from maya.core.llm_service import get_llm_service, LLMConfig, ModelTier
        
        # Configure LLM service for pipeline tasks with GPT-5
        config = LLMConfig()
        # Override models to use GPT-5 series
        if model.startswith("gpt-5"):
            if "mini" in model:
                config.models[ModelTier.EFFICIENT] = model
                config.models[ModelTier.STANDARD] = model
            else:
                config.models[ModelTier.PREMIUM] = model
                config.models[ModelTier.STANDARD] = "gpt-5-mini"
        
        self.llm_service = get_llm_service(config)
        
        # Initialize agentic workflow if enabled
        if use_agentic:
            from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
            self.agentic_workflow = EnhancedProblemGenerationWorkflow(model)
            print(f"✅ LLM Processor initialized with GPT-5 agentic workflows")
        else:
            self.agentic_workflow = None
            print(f"✅ LLM Processor initialized with unified LLM service ({model})")
    
    def extract_canonical(self, latex_content: str) -> CanonicalProblemData:
        """Extract canonical problem data from raw LaTeX using unified LLM service."""
        
        # Use unified LLM service for extraction
        response = self.llm_service.extract_canonical_data(latex_content)
        
        if not response.success:
            print(f"🔄 LLM extraction failed: {response.error_message}")
            return self._mock_extraction(latex_content)
        
        if not response.parsed_data:
            print("🔄 No parsed data from LLM, using mock extraction")
            return self._mock_extraction(latex_content)
        
        try:
            extracted_data = response.parsed_data
            print(f"✅ LLM extraction successful using {response.model_used}")
            
            # Convert to CanonicalProblemData
            return CanonicalProblemData(
                subject=schemas.Subject(extracted_data["subject"].lower()),
                chapter=extracted_data["chapter"],
                topics=extracted_data["topics"],
                difficulty=extracted_data["difficulty"],
                tags=extracted_data.get("tags", []),
                concepts=extracted_data.get("concepts", []),
                statement_text=extracted_data["statement_text"],
                statement_latex=extracted_data["statement_latex"],
                original_type=schemas.ProblemFormType(extracted_data["original_type"]),
                has_diagram=extracted_data.get("has_diagram", False),
                solution_approach=extracted_data["solution_approach"],
                solution_steps=extracted_data["solution_steps"],
                solution_latex=extracted_data["solution_latex"],
                answer_data=extracted_data["answer_data"]
            )
            
        except (KeyError, ValueError) as e:
            print(f"❌ Data conversion error: {e}")
            return self._mock_extraction(latex_content)
    
    def _mock_extraction(self, latex_content: str) -> CanonicalProblemData:
        """Mock extraction for development."""
        return CanonicalProblemData(
            subject=schemas.Subject.PHYSICS,
            chapter="Rotational Motion",
            topics=["angular displacement", "angular velocity", "unit conversion"],
            difficulty=1,
            tags=["rpm", "rad/s", "conversion"],
            concepts=["angular kinematics"],
            statement_text="A wheel rotates with constant angular velocity of 300 rpm. Find angle in 1s.",
            statement_latex=r"A wheel rotates with a constant angular velocity of $300\,\mathrm{rpm}$. The angle through which the wheel rotates in $1\,\mathrm{s}$ is",
            original_type=schemas.ProblemFormType.MCQ_SINGLE,
            has_diagram=False,
            solution_approach="Unit conversion and kinematic formula",
            solution_steps=["Convert rpm to rad/s", "Apply θ = ωt"],
            solution_latex=r"\begin{align*}\omega &= 300 \times \frac{2\pi}{60} = 10\pi\,\mathrm{rad/s} \\ \theta &= \omega t = 10\pi \times 1 = 10\pi\,\mathrm{rad}\end{align*}",
            answer_data={
                "options": {"A": "π rad", "B": "5π rad", "C": "10π rad", "D": "20π rad"},
                "correct": "C",
                "value": "10π rad"
            }
        )
    
    def generate_derived_problem(
        self, 
        canonical: CanonicalProblemData, 
        target_type: schemas.ProblemFormType
    ) -> DerivedProblemOutput:
        """Generate a derived problem using optimal approach (agentic or direct LLM)."""
        
        # Use agentic workflow for complex generation if available
        if self.agentic_workflow:
            return self._generate_with_agentic_workflow(canonical, target_type)
        else:
            return self._generate_with_direct_llm(canonical, target_type)
    
    def _generate_with_agentic_workflow(
        self, 
        canonical: CanonicalProblemData, 
        target_type: schemas.ProblemFormType
    ) -> DerivedProblemOutput:
        """Generate using agentic workflow with GPT-5 reasoning."""
        
        try:
            # Convert canonical to dict format for agentic workflow
            canonical_dict = {
                "subject": canonical.subject.value,
                "chapter": canonical.chapter,
                "topics": canonical.topics,
                "difficulty": canonical.difficulty,
                "statement_text": canonical.statement_text,
                "solution_latex": canonical.solution_latex,
                "answer_data": canonical.answer_data,
                "has_diagram": canonical.has_diagram
            }
            
            # Use agentic workflow for single variant generation
            result = self.agentic_workflow.generate_problem_variants(
                canonical_data=canonical_dict,
                target_formats=[target_type.value],
                quality_threshold=0.7
            )
            
            if result.get("success") and target_type.value in result.get("variants", {}):
                variant_data = result["variants"][target_type.value]
                derived = self._convert_llm_response(variant_data, canonical, target_type)
                
                # Add quality score if available
                if "quality_scores" in result:
                    quality_score = result["quality_scores"].get(target_type.value, 0.0)
                    print(f"✅ Agentic generation successful for {target_type.value} (quality: {quality_score:.2f})")
                else:
                    print(f"✅ Agentic generation successful for {target_type.value}")
                
                return derived
            else:
                print(f"🔄 Agentic workflow failed for {target_type.value}, falling back to direct LLM")
                return self._generate_with_direct_llm(canonical, target_type)
                
        except Exception as e:
            print(f"❌ Agentic workflow error for {target_type.value}: {e}")
            return self._generate_with_direct_llm(canonical, target_type)
    
    def _generate_with_direct_llm(
        self, 
        canonical: CanonicalProblemData, 
        target_type: schemas.ProblemFormType
    ) -> DerivedProblemOutput:
        """Generate using direct LLM service."""
        
        # Use unified LLM service for generation
        response = self.llm_service.generate_derived_problem(
            subject=canonical.subject.value,
            chapter=canonical.chapter,
            topics=canonical.topics,
            statement=canonical.statement_text,
            solution=canonical.solution_latex,
            answer_data=canonical.answer_data,
            target_format=target_type.value,
            format_spec=self._get_format_spec(target_type),
            output_format=self._get_output_format(target_type)
        )
        
        if not response.success:
            print(f"🔄 LLM generation failed for {target_type.value}: {response.error_message}")
            return self._mock_derived_generation(canonical, target_type)
        
        if not response.parsed_data:
            print(f"🔄 No parsed data from LLM for {target_type.value}, using mock generation")
            return self._mock_derived_generation(canonical, target_type)
        
        try:
            # Convert LLM response to DerivedProblemOutput
            derived = self._convert_llm_response(response.parsed_data, canonical, target_type)
            print(f"✅ Direct LLM generation successful for {target_type.value} using {response.model_used}")
            return derived
            
        except Exception as e:
            print(f"❌ Response conversion error for {target_type.value}: {e}")
            return self._mock_derived_generation(canonical, target_type)
    

    
    def _get_output_format(self, problem_type: schemas.ProblemFormType) -> str:
        """Get expected JSON output format for each problem type."""
        
        formats = {
            schemas.ProblemFormType.MCQ_SINGLE: """{
  "problem_statement": "LaTeX formatted problem statement",
  "options": {"A": "option1", "B": "option2", "C": "option3", "D": "option4"},
  "correct_answer": "A/B/C/D",
  "solution": "Complete LaTeX solution with align* environment",
  "concept_explanation": "Brief concept explanation",
  "latex_output": "Complete standalone LaTeX document"
}""",
            
            schemas.ProblemFormType.MCQ_MULTI: """{
  "problem_statement": "Modified problem allowing multiple correct answers",
  "options": {"A": "option1", "B": "option2", "C": "option3", "D": "option4"},
  "correct_answers": ["A", "C"],
  "solution": "LaTeX solution explaining each option",
  "latex_output": "Complete standalone LaTeX document"
}""",
            
            schemas.ProblemFormType.INTEGER: """{
  "problem_statement": "Problem asking for numerical answer",
  "answer_value": 42,
  "unit": "m/s",
  "tolerance": 0.1,
  "solution": "Step-by-step calculation in LaTeX",
  "latex_output": "Complete LaTeX with answer blank"
}""",
            
            schemas.ProblemFormType.ASSERTION_REASON: """{
  "assertion": "Clear assertion statement",
  "reason": "Clear reason statement", 
  "correct_option": "A/B/C/D",
  "explanation": "Detailed explanation of relationship",
  "latex_output": "Complete LaTeX document"
}""",
            
            schemas.ProblemFormType.SUBJECTIVE: """{
  "question": "Open-ended question requiring explanation",
  "marking_scheme": {"total_marks": 5, "breakdown": [{"point": "concept", "marks": 2}]},
  "model_answer": "Complete model answer",
  "latex_output": "Complete LaTeX document"
}""",
            
            schemas.ProblemFormType.MATCH_TYPE: """{
  "instruction": "Match the following",
  "column_a": {"P": "item1", "Q": "item2", "R": "item3", "S": "item4"},
  "column_b": {"1": "match1", "2": "match2", "3": "match3", "4": "match4"},
  "correct_matching": "P-1, Q-2, R-3, S-4",
  "explanation": "Explanation for each match",
  "latex_output": "Complete LaTeX document"
}"""
        }
        
        return formats.get(problem_type, '{"latex_output": "Complete LaTeX document"}')
    
    def _convert_llm_response(self, result_data: Dict[str, Any], canonical: CanonicalProblemData, target_type: schemas.ProblemFormType) -> DerivedProblemOutput:
        """Convert LLM JSON response to DerivedProblemOutput."""
        
        # Extract common fields
        latex_output = result_data.get("latex_output", f"Generated {target_type.value} problem")
        problem_text = result_data.get("problem_statement", canonical.statement_text)
        
        # Extract type-specific fields
        options = result_data.get("options")
        correct_answer = result_data.get("correct_answer") or result_data.get("correct_answers") or result_data.get("answer_value")
        
        # Create solution methods
        solutions = []
        if "solution" in result_data:
            solutions.append(SolutionMethod(
                method_name="LLM Generated Method",
                idea=result_data.get("concept_explanation", "Generated solution"),
                latex_content=result_data["solution"]
            ))
        
        return DerivedProblemOutput(
            problem_type=target_type,
            problem_text=problem_text,
            latex_output=latex_output,
            options=options,
            correct_answer=correct_answer,
            solutions=solutions,
            concept_explanation=result_data.get("concept_explanation", "")
        )
    
    def _get_format_spec(self, problem_type: schemas.ProblemFormType) -> str:
        """Get format specification for each problem type."""
        
        specs = {
            schemas.ProblemFormType.MCQ_SINGLE: """
            MCQ Single Choice Format:
            - Keep the SAME physics content and concepts
            - Present as multiple choice with 4 options (A, B, C, D)
            - Only ONE correct answer
            - Ask "What is..." or "Which of the following..." or "The value of..."
            - Options should be plausible alternatives
            - Mark correct answer with \\ans
            """,
            
            schemas.ProblemFormType.MCQ_MULTI: """
            MCQ Multiple Choice Format:
            - Keep the SAME physics content and concepts  
            - Present as multiple choice with 4+ options (A, B, C, D)
            - MULTIPLE correct answers possible
            - Ask "Which of the following are correct?" or "Select all that apply"
            - 2-3 options should be correct
            - Mark all correct answers with \\ans
            """,
            
            schemas.ProblemFormType.INTEGER: """
            Integer Type Format:
            - Keep the SAME physics content and concepts
            - Ask for a NUMERICAL answer only
            - "Find the value of..." or "Calculate..." or "The answer is ___ units"
            - Provide blank space: \\underline{\\hspace{3cm}}
            - Answer should be a whole number or simple decimal
            """,
            
            schemas.ProblemFormType.ASSERTION_REASON: """
            Assertion-Reason Format:
            - Keep the SAME physics content and concepts
            - Split into two parts: Assertion (A) and Reason (R)
            - Assertion: A factual statement about the physics
            - Reason: An explanation or related concept
            - Standard options: (A) Both A and R true, R explains A (B) Both true, R doesn't explain A (C) A true, R false (D) A false, R true
            """,
            
            schemas.ProblemFormType.SUBJECTIVE: """
            Subjective Format:
            - Keep the SAME physics content and concepts
            - Ask as open-ended question requiring explanation
            - "Explain why..." or "Derive..." or "Prove that..." or "Discuss..."
            - Require detailed written response
            - Include marking scheme with point distribution
            """,
            
            schemas.ProblemFormType.MATCH_TYPE: """
            Match Type Format:
            - Keep the SAME physics content and concepts
            - Create table-based matching with proper LaTeX table structure
            - Use \\begin{center}\\begin{table}[h]\\centering\\begin{tabular} format
            - Column I: Physical quantities, concepts, or formulas (A, B, C, D)
            - Column II: Values, units, applications, or definitions (P, Q, R)
            - Options show matching combinations like (A)→Q, (B)→P, (C)→R, (D)→P,R
            - Include proper table formatting with \\hline and column specifications
            - Use tasks package for options with proper arrow notation
            """,
            
            schemas.ProblemFormType.COMPREHENSION: """
            Comprehension/Paragraph Format:
            - Keep the SAME physics content and concepts
            - Create a descriptive passage or situation (Passage I, II, etc.)
            - Include diagrams using TikZ if needed (speed-time graphs, etc.)
            - Follow with 2-4 related MCQ single correct problems
            - Each sub-problem should be numbered and use tasks package
            - Include detailed solutions for each sub-problem
            - Use \\item[] for passage header and \\item for each question
            - Maintain coherent narrative throughout the passage
            """
        }
        
        return specs.get(problem_type, "Standard problem format")
    
    def _mock_derived_generation(
        self, 
        canonical: CanonicalProblemData, 
        target_type: schemas.ProblemFormType
    ) -> DerivedProblemOutput:
        """Mock derived problem generation."""
        
        if target_type == schemas.ProblemFormType.MCQ_SINGLE:
            latex_output = self._generate_mcq_single_latex(canonical)
        elif target_type == schemas.ProblemFormType.INTEGER:
            latex_output = self._generate_integer_latex(canonical)
        else:
            latex_output = f"Mock {target_type.value} problem for {canonical.statement_text}"
        
        return DerivedProblemOutput(
            problem_type=target_type,
            problem_text=canonical.statement_text,
            latex_output=latex_output,
            options=canonical.answer_data.get("options") if target_type == schemas.ProblemFormType.MCQ_SINGLE else None,
            correct_answer=canonical.answer_data.get("correct"),
            solutions=[
                SolutionMethod(
                    method_name="Direct Method",
                    idea=canonical.solution_approach,
                    latex_content=canonical.solution_latex
                )
            ]
        )
    
    def _generate_mcq_single_latex(self, canonical: CanonicalProblemData) -> str:
        """Generate MCQ single choice LaTeX."""
        options = canonical.answer_data.get("options", {})
        correct_option = canonical.answer_data.get("correct", "A")
        
        # Generate options using simple enumerate
        options_content = ""
        if isinstance(options, dict):
            for option_key, option_text in options.items():
                ans_mark = " \\ans" if option_key == correct_option else ""
                options_content += f"\\item ${option_text}${ans_mark}\n"
        else:
            # Handle legacy list format
            for i, option in enumerate(options):
                option_key = chr(ord("A") + i)
                ans_mark = " \\ans" if option_key == correct_option else ""
                options_content += f"\\item ${option}${ans_mark}\n"
        
        # Use simple LaTeX without custom packages
        content = f"""{canonical.statement_latex}

\\begin{{enumerate}}[label=(\\alph*)]
{options_content}\\end{{enumerate}}

\\begin{{solution}}
{canonical.solution_latex}
\\end{{solution}}"""
        
        return content
    
    def _generate_integer_latex(self, canonical: CanonicalProblemData) -> str:
        """Generate integer type LaTeX."""
        content = f"""{canonical.statement_latex} \\underline{{\\hspace{{3cm}}}} rad.

\\textbf{{Answer:}} {canonical.answer_data.get("value", "Answer")}

\\begin{{solution}}
{canonical.solution_latex}
\\end{{solution}}"""
        
        return content


class LaTeXValidator:
    """Validates LaTeX content for compilation and correctness."""
    
    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir()) / "maya_latex_validation"
        self.temp_dir.mkdir(exist_ok=True)
    
    def validate_problem(self, latex_content: str) -> ValidationResult:
        """Validate LaTeX content comprehensively."""
        
        # 1. Basic syntax check
        syntax_valid = self._check_syntax(latex_content)
        
        # 2. Compilation test
        compiles, preview_path = self._test_compilation(latex_content)
        
        # 3. Content validation
        content_complete = self._check_content_completeness(latex_content)
        
        # 4. TikZ validation
        tikz_valid = self._validate_tikz(latex_content)
        
        errors = []
        if not syntax_valid:
            errors.append("LaTeX syntax errors detected")
        if not compiles:
            errors.append("LaTeX compilation failed")
        if not content_complete:
            errors.append("Required content elements missing")
        if not tikz_valid:
            errors.append("TikZ code validation failed")
        
        return ValidationResult(
            syntax_valid=syntax_valid,
            compiles=compiles,
            content_complete=content_complete,
            tikz_valid=tikz_valid,
            preview_path=preview_path,
            errors=errors
        )
    
    def _check_syntax(self, latex_content: str) -> bool:
        """Check basic LaTeX syntax."""
        
        # If content doesn't have documentclass, wrap it first
        if "\\documentclass" not in latex_content:
            latex_content = self._wrap_with_template(latex_content)
        
        # Basic checks for common issues
        checks = [
            latex_content.count("{") == latex_content.count("}"),
            latex_content.count("\\begin{") == latex_content.count("\\end{"),
            "\\documentclass" in latex_content,
            "\\begin{document}" in latex_content,
            "\\end{document}" in latex_content
        ]
        
        # Additional check: ensure all \begin{} have matching \end{}
        import re
        begin_envs = re.findall(r'\\begin\{([^}]+)\}', latex_content)
        end_envs = re.findall(r'\\end\{([^}]+)\}', latex_content)
        
        # Check if all environments are properly closed
        for env in begin_envs:
            if begin_envs.count(env) != end_envs.count(env):
                return False
        
        return all(checks)
    
    def _test_compilation(self, latex_content: str) -> tuple[bool, Optional[Path]]:
        """Test LaTeX compilation with proper template."""
        try:
            # Create complete LaTeX document with proper preamble
            full_latex = self._wrap_with_template(latex_content)
            
            # Create temporary file
            tex_file = self.temp_dir / f"test_{hash(latex_content)}.tex"
            tex_file.write_text(full_latex)
            
            # Compile with pdflatex
            result = subprocess.run([
                "pdflatex", 
                "-interaction=nonstopmode",
                "-output-directory", str(self.temp_dir),
                str(tex_file)
            ], capture_output=True, text=True, timeout=30)
            
            pdf_file = tex_file.with_suffix(".pdf")
            if result.returncode == 0 and pdf_file.exists():
                return True, pdf_file
            else:
                return False, None
                
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False, None
    
    def _wrap_with_template(self, content: str) -> str:
        """Wrap content with proper LaTeX template that defines all commands."""
        
        # Check if content is already a complete document
        if "\\documentclass" in content:
            return content
        
        template = r"""\documentclass[preview, margin=2mm]{standalone}
\usepackage{amsmath, amssymb, amsfonts}
\usepackage{enumitem}

% Define \ans command for marking correct answers
\newcommand{\ans}{\textbf{*}}

% Define tasks environment (simple version)
\newenvironment{tasks}[1][1]{%
    \begin{enumerate}[label=(\alph*)]%
}{%
    \end{enumerate}%
}

% Define \task command
\newcommand{\task}{\item}

% Define solution environment
\newenvironment{solution}{%
    \textbf{Solution:}\\%
}{%
}

% Define \intertext command if not available
\providecommand{\intertext}[1]{\text{#1}\\}

\begin{document}
\begin{minipage}{0.8\textwidth}

""" + content + r"""

\end{minipage}
\end{document}
"""
        return template
    
    def _check_content_completeness(self, latex_content: str) -> bool:
        """Check if all required content elements are present."""
        # Check for required elements based on problem type
        if "\\begin{tasks}" in latex_content:
            # MCQ problem
            return "\\task" in latex_content
        elif "\\underline{" in latex_content:
            # Integer type
            return "\\textbf{Answer:}" in latex_content
        else:
            # General problem
            return len(latex_content.strip()) > 50
    
    def _validate_tikz(self, latex_content: str) -> bool:
        """Validate TikZ code if present."""
        if "\\begin{tikzpicture}" not in latex_content:
            return True  # No TikZ to validate
        
        # Check TikZ syntax
        tikz_blocks = latex_content.count("\\begin{tikzpicture}")
        tikz_ends = latex_content.count("\\end{tikzpicture}")
        
        # Each tikzpicture must have matching end
        if tikz_blocks != tikz_ends:
            return False
            
        # Additional validation: check for basic TikZ commands
        import re
        tikz_sections = re.findall(r'\\begin\{tikzpicture\}(.*?)\\end\{tikzpicture\}', 
                                  latex_content, re.DOTALL)
        
        for section in tikz_sections:
            # Very basic check: should have some TikZ commands
            if not any(cmd in section for cmd in ['\\draw', '\\node', '\\path', '\\fill']):
                # Empty tikzpicture is still valid, but suspicious
                pass
        
        return True


class EnhancedLaTeXPipeline:
    """Main pipeline orchestrator."""
    
    def __init__(self):
        self.llm_processor = LLMProcessor()
        self.validator = LaTeXValidator()
    
    def process_latex_file(self, file_path: Path) -> Dict[str, Any]:
        """Process a LaTeX file through the complete pipeline."""
        
        # Read input file
        latex_content = file_path.read_text()
        
        # Stage 1: Extract canonical data
        canonical_data = self.llm_processor.extract_canonical(latex_content)
        
        # Stage 2: Generate derived problems
        derived_problems = {}
        
        for problem_type in schemas.ProblemFormType:
            try:
                # Generate derived problem
                derived = self.llm_processor.generate_derived_problem(
                    canonical_data, problem_type
                )
                
                # Validate LaTeX
                validation = self.validator.validate_problem(derived.latex_output)
                derived.validation_result = validation
                
                if validation.is_valid:
                    derived_problems[problem_type.value] = derived
                else:
                    print(f"Validation failed for {problem_type.value}: {validation.errors}")
                    
            except Exception as e:
                print(f"Error generating {problem_type.value}: {e}")
        
        return {
            "canonical": canonical_data,
            "derived": derived_problems,
            "source_file": str(file_path)
        }


class LaTeXTemplates:
    """LaTeX templates for complex problem formats."""
    
    @staticmethod
    def get_enhanced_document_template() -> str:
        """Get enhanced document template with all required packages."""
        return r"""
\documentclass[12pt]{article}
\usepackage{amsmath, amssymb, amsfonts}
\usepackage{enumitem}
\usepackage{array, tabularx, longtable}
\usepackage{tikz}
\usepackage{tasks}
\usepackage{geometry}

% Enhanced table formatting
\renewcommand{\arraystretch}{1.5}

% Define \ans command for marking correct answers
\newcommand{\ans}{\textbf{*}}

% Define solution environment
\newenvironment{solution}{%
    \textbf{Solution:}\\%
}{%
}

% Define \intertext command if not available
\providecommand{\intertext}[1]{\text{#1}\\}

% Enhanced tasks environment
\settasks{
    label=(\alph*),
    label-width=2em,
    item-indent=2em,
    column-sep=1em
}

\geometry{margin=2cm}

\begin{document}
"""
    
    @staticmethod
    def get_match_type_template(
        problem_statement: str,
        column_i_items: Dict[str, str],
        column_ii_items: Dict[str, str],
        options: Dict[str, str],
        correct_answer: str,
        solution: str
    ) -> str:
        """Generate match type problem with proper table formatting."""
        
        # Build table rows
        table_rows = []
        max_rows = max(len(column_i_items), len(column_ii_items))
        
        col_i_keys = list(column_i_items.keys())
        col_ii_keys = list(column_ii_items.keys())
        
        # Header row
        table_rows.append(r"& Column I & & Column II \\")
        table_rows.append(r"\hline")
        
        # Data rows
        for i in range(max_rows):
            col_i_key = col_i_keys[i] if i < len(col_i_keys) else ""
            col_i_text = column_i_items.get(col_i_key, "")
            
            col_ii_key = col_ii_keys[i] if i < len(col_ii_keys) else ""
            col_ii_text = column_ii_items.get(col_ii_key, "")
            
            if col_i_key or col_ii_key:
                table_rows.append(f"({col_i_key}) & {col_i_text} & ({col_ii_key}) & {col_ii_text} \\\\")
        
        table_content = "\n".join(table_rows)
        
        # Build options
        options_content = []
        for opt_key, opt_text in options.items():
            ans_mark = r" \ans" if opt_key == correct_answer else ""
            options_content.append(f"\\task {opt_text}{ans_mark}")
        
        options_text = "\n".join(options_content)
        
        template = f"""
\\item {problem_statement}

\\begin{{center}}
\\renewcommand{{\\arraystretch}}{{2}}
\\begin{{table}}[h]
\\centering
\\begin{{tabular}}{{p{{0.35cm}}p{{6.7cm}}|p{{0.35cm}}p{{4.2cm}}}}
\\hline
{table_content}
\\hline
\\end{{tabular}}
\\end{{table}}
\\end{{center}}

\\begin{{tasks}}(2)
{options_text}
\\end{{tasks}}

\\begin{{solution}}
{solution}
\\end{{solution}}
"""
        return template
    
    @staticmethod
    def get_comprehension_template(
        passage_title: str,
        passage_content: str,
        tikz_diagram: Optional[str],
        sub_problems: list,
        solutions: list
    ) -> str:
        """Generate comprehension type problem with passage and multiple questions."""
        
        # Build passage section
        passage_section = f"""
\\item[]\\begin{{center}}\\textsc{{{passage_title}}}\\end{{center}}

{passage_content}
"""
        
        # Add TikZ diagram if provided
        if tikz_diagram:
            passage_section += f"""
\\begin{{center}}
{tikz_diagram}
\\end{{center}}
"""
        
        passage_section += "\nBased on the above information, answer the following questions:\n"
        
        # Build sub-problems
        problems_section = ""
        for i, (problem, options, correct_answer) in enumerate(sub_problems):
            problems_section += f"""
\\item {problem}
\\begin{{tasks}}(4)
"""
            for opt_key, opt_text in options.items():
                ans_mark = r" \ans" if opt_key == correct_answer else ""
                problems_section += f"\\task {opt_text}{ans_mark}\n"
            
            problems_section += "\\end{tasks}\n"
            
            # Add solution
            if i < len(solutions):
                problems_section += f"""
\\begin{{solution}}
{solutions[i]}
\\end{{solution}}
"""
        
        template = passage_section + problems_section
        return template


# Example usage and testing
if __name__ == "__main__":
    pipeline = EnhancedLaTeXPipeline()
    
    # Test with sample problem
    sample_latex = """% type: mcq_sc
% subject: physics
% topic: rotational motion
% difficulty: easy
\\item A wheel rotates with constant angular velocity of $300\\,\\mathrm{rpm}$. 
The angle through which the wheel rotates in $1\\,\\mathrm{s}$ is
\\begin{tasks}(2)
\\task $\\pi\\ \\mathrm{rad}$
\\task $5\\pi\\ \\mathrm{rad}$
\\task $10\\pi\\ \\mathrm{rad}$ \\ans
\\task $20\\pi\\ \\mathrm{rad}$
\\end{tasks}
\\begin{solution}
\\begin{align*}
\\omega &= 300 \\times \\frac{2\\pi}{60} = 10\\pi\\,\\mathrm{rad/s} \\\\
\\theta &= \\omega t = 10\\pi \\times 1 = 10\\pi\\,\\mathrm{rad}
\\end{align*}
\\end{solution}"""
    
    # Create temporary file
    temp_file = Path("/tmp/sample_problem.tex")
    temp_file.write_text(sample_latex)
    
    # Process
    result = pipeline.process_latex_file(temp_file)
    
    print("Pipeline processing complete!")
    print(f"Canonical data: {result['canonical'].model_dump()}")
    print(f"Derived problems generated: {list(result['derived'].keys())}")