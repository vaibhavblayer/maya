"""
Tests for the enhanced LaTeX pipeline.
"""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.latex_pipeline import (
    EnhancedLaTeXPipeline,
    LLMProcessor,
    LaTeXValidator,
    CanonicalProblemData,
    DerivedProblemOutput,
    ValidationResult
)
from maya.core.enhanced_schemas import (
    EnhancedProblemMetadata,
    LaTeXContent,
    AnswerStructure,
    SolutionMethod
)
from maya.core import schemas


class TestLaTeXValidator:
    """Test LaTeX validation functionality."""
    
    def setup_method(self):
        self.validator = LaTeXValidator()
    
    def test_valid_latex_syntax(self):
        """Test syntax validation for valid LaTeX."""
        valid_latex = r"""
        \documentclass{article}
        \begin{document}
        \begin{align*}
        x &= 1 \\
        y &= 2
        \end{align*}
        \end{document}
        """
        
        result = self.validator._check_syntax(valid_latex)
        assert result is True
    
    def test_invalid_latex_syntax(self):
        """Test syntax validation for invalid LaTeX."""
        invalid_latex = r"""
        \documentclass{article}
        \begin{document}
        \begin{align*}
        x &= 1 \\
        y &= 2
        """
        
        result = self.validator._check_syntax(invalid_latex)
        assert result is False
    
    def test_unbalanced_braces(self):
        """Test detection of unbalanced braces."""
        unbalanced = r"""
        \documentclass{article}
        \begin{document}
        \frac{1}{2
        \end{document}
        """
        
        result = self.validator._check_syntax(unbalanced)
        assert result is False
    
    def test_tikz_validation_valid(self):
        """Test TikZ validation for valid code."""
        valid_tikz = r"""
        \begin{tikzpicture}
        \draw (0,0) -- (1,1);
        \end{tikzpicture}
        """
        
        result = self.validator._validate_tikz(valid_tikz)
        assert result is True
    
    def test_tikz_validation_invalid(self):
        """Test TikZ validation for invalid code."""
        invalid_tikz = r"""
        \begin{tikzpicture}
        \draw (0,0) -- (1,1);
        """
        
        result = self.validator._validate_tikz(invalid_tikz)
        assert result is False
    
    def test_no_tikz_validation(self):
        """Test validation when no TikZ is present."""
        no_tikz = r"""
        \documentclass{article}
        \begin{document}
        Simple text
        \end{document}
        """
        
        result = self.validator._validate_tikz(no_tikz)
        assert result is True
    
    def test_mcq_content_completeness(self):
        """Test content completeness for MCQ problems."""
        mcq_content = r"""
        \begin{tasks}(2)
        \task Option A
        \task Option B
        \end{tasks}
        """
        
        result = self.validator._check_content_completeness(mcq_content)
        assert result is True
    
    def test_integer_content_completeness(self):
        """Test content completeness for integer problems."""
        integer_content = r"""
        Calculate the value: \underline{\hspace{3cm}}
        \textbf{Answer:} 42
        """
        
        result = self.validator._check_content_completeness(integer_content)
        assert result is True
    
    @patch('subprocess.run')
    def test_compilation_success(self, mock_run):
        """Test successful LaTeX compilation."""
        # Mock successful pdflatex run
        mock_run.return_value.returncode = 0
        
        # Mock PDF file existence
        with patch('pathlib.Path.exists', return_value=True):
            latex_content = r"""
            \documentclass{article}
            \begin{document}
            Test
            \end{document}
            """
            
            compiles, pdf_path = self.validator._test_compilation(latex_content)
            assert compiles is True
            assert pdf_path is not None
    
    @patch('subprocess.run')
    def test_compilation_failure(self, mock_run):
        """Test failed LaTeX compilation."""
        # Mock failed pdflatex run
        mock_run.return_value.returncode = 1
        
        latex_content = r"""
        \documentclass{article}
        \begin{document}
        \invalid_command
        \end{document}
        """
        
        compiles, pdf_path = self.validator._test_compilation(latex_content)
        assert compiles is False
        assert pdf_path is None


class TestLLMProcessor:
    """Test LLM processing functionality."""
    
    def setup_method(self):
        self.processor = LLMProcessor()
    
    def test_extract_canonical_mock(self):
        """Test canonical extraction with mock data."""
        sample_latex = """
        % type: mcq_sc
        % subject: physics
        % topic: rotational motion
        % difficulty: easy
        \\item A wheel rotates...
        """
        
        result = self.processor.extract_canonical(sample_latex)
        
        assert isinstance(result, CanonicalProblemData)
        assert result.subject == schemas.Subject.PHYSICS
        assert result.difficulty == 1
        assert "angular displacement" in result.topics
    
    def test_generate_mcq_single_derived(self):
        """Test MCQ single choice generation."""
        canonical = CanonicalProblemData(
            subject=schemas.Subject.PHYSICS,
            chapter="Test Chapter",
            topics=["test topic"],
            difficulty=1,
            statement_text="Test problem",
            statement_latex="Test problem LaTeX",
            original_type=schemas.ProblemFormType.MCQ_SINGLE,
            solution_approach="Test approach",
            solution_latex="Test solution",
            answer_data={"options": {"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"}, "correct": "B"}
        )
        
        result = self.processor.generate_derived_problem(
            canonical, schemas.ProblemFormType.MCQ_SINGLE
        )
        
        assert isinstance(result, DerivedProblemOutput)
        assert result.problem_type == schemas.ProblemFormType.MCQ_SINGLE
        assert "\\documentclass" in result.latex_output
        assert "\\begin{tasks}" in result.latex_output
    
    def test_generate_integer_derived(self):
        """Test integer type generation."""
        canonical = CanonicalProblemData(
            subject=schemas.Subject.PHYSICS,
            chapter="Test Chapter", 
            topics=["test topic"],
            difficulty=1,
            statement_text="Calculate the value",
            statement_latex="Calculate the value",
            original_type=schemas.ProblemFormType.INTEGER,
            solution_approach="Direct calculation",
            solution_latex="x = 42",
            answer_data={"value": "42", "unit": "m/s"}
        )
        
        result = self.processor.generate_derived_problem(
            canonical, schemas.ProblemFormType.INTEGER
        )
        
        assert isinstance(result, DerivedProblemOutput)
        assert result.problem_type == schemas.ProblemFormType.INTEGER
        assert "\\underline{\\hspace{3cm}}" in result.latex_output
        assert "\\textbf{Answer:}" in result.latex_output


class TestEnhancedLaTeXPipeline:
    """Test the complete pipeline."""
    
    def setup_method(self):
        self.pipeline = EnhancedLaTeXPipeline()
    
    def test_pipeline_initialization(self):
        """Test pipeline components are initialized."""
        assert isinstance(self.pipeline.llm_processor, LLMProcessor)
        assert isinstance(self.pipeline.validator, LaTeXValidator)
    
    def test_process_latex_file_mock(self):
        """Test processing a LaTeX file with mocked components."""
        # Create temporary LaTeX file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.tex', delete=False) as f:
            f.write("""
            % type: mcq_sc
            % subject: physics
            % topic: test topic
            % difficulty: easy
            \\item Test problem
            \\begin{tasks}(2)
            \\task A
            \\task B \\ans
            \\end{tasks}
            """)
            temp_path = Path(f.name)
        
        try:
            # Mock validator to always return success
            with patch.object(self.pipeline.validator, 'validate_problem') as mock_validate:
                mock_validate.return_value = ValidationResult(
                    syntax_valid=True,
                    compiles=True,
                    content_complete=True,
                    tikz_valid=True
                )
                
                result = self.pipeline.process_latex_file(temp_path)
                
                assert "canonical" in result
                assert "derived" in result
                assert "source_file" in result
                assert isinstance(result["canonical"], CanonicalProblemData)
        
        finally:
            temp_path.unlink()  # Clean up
    
    def test_process_invalid_file(self):
        """Test processing non-existent file."""
        non_existent = Path("/tmp/non_existent_file.tex")
        
        with pytest.raises(FileNotFoundError):
            self.pipeline.process_latex_file(non_existent)


class TestCanonicalProblemData:
    """Test canonical problem data structure."""
    
    def test_valid_canonical_creation(self):
        """Test creating valid canonical problem."""
        canonical = CanonicalProblemData(
            subject=schemas.Subject.PHYSICS,
            chapter="Mechanics",
            topics=["kinematics", "motion"],
            difficulty=2,
            statement_text="A ball is thrown...",
            statement_latex="A ball is thrown...",
            original_type=schemas.ProblemFormType.MCQ_SINGLE,
            solution_approach="Kinematic equations",
            solution_latex="v = u + at",
            answer_data={"correct": "B", "options": ["A", "B", "C", "D"]}
        )
        
        assert canonical.subject == schemas.Subject.PHYSICS
        assert canonical.difficulty == 2
        assert len(canonical.topics) == 2
        assert canonical.quality_score == 0.0  # Default value
    
    def test_invalid_difficulty(self):
        """Test validation of difficulty range."""
        with pytest.raises(ValueError):
            CanonicalProblemData(
                subject=schemas.Subject.PHYSICS,
                chapter="Test",
                difficulty=5,  # Invalid: should be 1-3
                statement_text="Test",
                statement_latex="Test",
                original_type=schemas.ProblemFormType.MCQ_SINGLE,
                solution_approach="Test",
                solution_latex="Test"
            )


class TestDerivedProblemOutput:
    """Test derived problem output structure."""
    
    def test_derived_problem_creation(self):
        """Test creating derived problem output."""
        derived = DerivedProblemOutput(
            problem_type=schemas.ProblemFormType.MCQ_SINGLE,
            problem_text="Test problem",
            latex_output="\\documentclass{article}...",
            options={"A": "Option A", "B": "Option B"},
            correct_answer="B"
        )
        
        assert derived.problem_type == schemas.ProblemFormType.MCQ_SINGLE
        assert derived.correct_answer == "B"
        assert len(derived.solutions) == 0  # Default empty list
    
    def test_add_solution_method(self):
        """Test adding solution methods."""
        derived = DerivedProblemOutput(
            problem_type=schemas.ProblemFormType.MCQ_SINGLE,
            problem_text="Test",
            latex_output="Test"
        )
        
        solution = SolutionMethod(
            method_name="Direct Method",
            idea="Apply formula directly",
            approach="Substitute values",
            latex_content="x = y + z"
        )
        
        derived.solutions.append(solution)
        
        assert len(derived.solutions) == 1
        assert derived.solutions[0].method_name == "Direct Method"


class TestIntegration:
    """Integration tests for the complete pipeline."""
    
    def test_end_to_end_processing(self):
        """Test complete end-to-end processing."""
        # Create a realistic LaTeX problem
        latex_content = """
        % type: mcq_sc
        % subject: physics
        % topic: rotational motion - angular displacement
        % difficulty: easy
        % contains_diagram: False
        \\item A wheel rotates with a constant angular velocity of $300\\,\\mathrm{rpm}$. 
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
        \\end{solution}
        """
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.tex', delete=False) as f:
            f.write(latex_content)
            temp_path = Path(f.name)
        
        try:
            pipeline = EnhancedLaTeXPipeline()
            
            # Mock validation to avoid actual LaTeX compilation
            with patch.object(pipeline.validator, 'validate_problem') as mock_validate:
                mock_validate.return_value = ValidationResult(
                    syntax_valid=True,
                    compiles=True,
                    content_complete=True,
                    tikz_valid=True,
                    preview_path=Path("/tmp/test.pdf")
                )
                
                result = pipeline.process_latex_file(temp_path)
                
                # Verify canonical extraction
                canonical = result["canonical"]
                assert canonical.subject == schemas.Subject.PHYSICS
                assert "angular displacement" in canonical.topics
                assert canonical.difficulty == 1
                
                # Verify derived problems generated
                derived = result["derived"]
                assert len(derived) > 0
                
                # Check specific derived types
                if schemas.ProblemFormType.MCQ_SINGLE.value in derived:
                    mcq = derived[schemas.ProblemFormType.MCQ_SINGLE.value]
                    assert "\\begin{tasks}" in mcq.latex_output
                    assert "\\documentclass" in mcq.latex_output
                
                if schemas.ProblemFormType.INTEGER.value in derived:
                    integer = derived[schemas.ProblemFormType.INTEGER.value]
                    assert "\\underline{\\hspace{3cm}}" in integer.latex_output
        
        finally:
            temp_path.unlink()  # Clean up
    
    def test_validation_failure_handling(self):
        """Test handling of validation failures."""
        pipeline = EnhancedLaTeXPipeline()
        
        # Create file with invalid LaTeX
        invalid_latex = """
        % type: mcq_sc
        % subject: physics
        \\item Invalid LaTeX \\invalid_command
        """
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.tex', delete=False) as f:
            f.write(invalid_latex)
            temp_path = Path(f.name)
        
        try:
            # Mock validation to return failure
            with patch.object(pipeline.validator, 'validate_problem') as mock_validate:
                mock_validate.return_value = ValidationResult(
                    syntax_valid=False,
                    compiles=False,
                    content_complete=False,
                    tikz_valid=True,
                    errors=["Invalid LaTeX command"]
                )
                
                result = pipeline.process_latex_file(temp_path)
                
                # Should still have canonical data
                assert "canonical" in result
                
                # Derived problems might be empty or have validation failures
                derived = result["derived"]
                for problem_type, derived_problem in derived.items():
                    if hasattr(derived_problem, 'validation_result'):
                        assert not derived_problem.validation_result.is_valid
        
        finally:
            temp_path.unlink()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])