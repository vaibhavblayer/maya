"""
Consolidated test file: test_enhanced_features_consolidated.py

This file consolidates the following test files:
- test_enhanced_latex_pipeline.py
- test_enhanced_schemas.py
"""

from __future__ import annotations


# === Content from test_enhanced_latex_pipeline.py ===
Tests for the enhanced LaTeX pipeline.
    EnhancedLaTeXPipeline,
    LLMProcessor,
    LaTeXValidator,
    CanonicalProblemData,
    DerivedProblemOutput,
    ValidationResult
)
    EnhancedProblemMetadata,
    LaTeXContent,
    AnswerStructure,
    SolutionMethod
)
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

# === Content from test_enhanced_schemas.py ===
Tests for enhanced schemas and data structures.
    EnhancedProblemMetadata,
    LaTeXContent,
    AnswerStructure,
    SolutionMethod,
    EnhancedCanonicalProblem,
    DerivedProblemSpec,
    EnhancedDerivedProblem,
    PipelineResult,
    BatchProcessingResult,
    LaTeXTemplate,
    LaTeXQuality,
    DiagramType,
    SolutionComplexity,
    MCQ_TEMPLATE,
    SUBJECTIVE_TEMPLATE,
    INTEGER_TEMPLATE
)
class TestEnhancedProblemMetadata:
    """Test enhanced problem metadata structure."""
    def test_valid_metadata_creation(self):
        """Test creating valid metadata."""
        metadata = EnhancedProblemMetadata(
            subject="physics",
            chapter="Mechanics",
            topics=["kinematics", "motion"],
            difficulty=2,
            concepts=["velocity", "acceleration"],
            bloom_level="apply",
            has_calculation=True
        )
        assert metadata.subject == "physics"
        assert metadata.difficulty == 2
        assert len(metadata.topics) == 2
        assert metadata.bloom_level == "apply"
        assert metadata.has_calculation is True
    def test_invalid_difficulty_range(self):
        """Test validation of difficulty range."""
        with pytest.raises(ValidationError):
            EnhancedProblemMetadata(
                subject="physics",
                chapter="Test",
                difficulty=5  # Invalid: should be 1-3
            )
    def test_default_values(self):
        """Test default values are set correctly."""
        metadata = EnhancedProblemMetadata(
            subject="physics",
            chapter="Test",
            difficulty=1
        )
        assert metadata.topics == []
        assert metadata.bloom_level == "remember"
        assert metadata.cognitive_load == "low"
        assert metadata.has_formula is False
        assert metadata.diagram_type == DiagramType.NONE
        assert metadata.completeness_score == 0.0
    def test_enum_values(self):
        """Test enum field validation."""
        metadata = EnhancedProblemMetadata(
            subject="physics",
            chapter="Test",
            difficulty=1,
            diagram_type=DiagramType.TIKZ,
            latex_quality=LaTeXQuality.EXCELLENT,
            solution_complexity=SolutionComplexity.COMPLEX
        )
        assert metadata.diagram_type == DiagramType.TIKZ
        assert metadata.latex_quality == LaTeXQuality.EXCELLENT
        assert metadata.solution_complexity == SolutionComplexity.COMPLEX
class TestLaTeXContent:
    """Test LaTeX content structure."""
    def test_valid_latex_content(self):
        """Test creating valid LaTeX content."""
        content = LaTeXContent(
            raw_latex="\\item Test problem",
            problem_statement="Test problem",
            solution_latex="\\begin{align*} x = 1 \\end{align*}",
            compiles=True
        )
        assert content.raw_latex == "\\item Test problem"
        assert content.compiles is True
        assert content.required_packages == ["amsmath", "tikz", "tasks"]
    def test_latex_with_tikz(self):
        """Test LaTeX content with TikZ diagram."""
        tikz_code = """
        \\begin{tikzpicture}
        \\draw (0,0) -- (1,1);
        \\end{tikzpicture}
        """
        content = LaTeXContent(
            raw_latex="\\item Problem with diagram",
            problem_statement="Problem with diagram",
            solution_latex="Solution",
            tikz_code=tikz_code,
            diagram_description="Simple line diagram"
        )
        assert content.tikz_code is not None
        assert "tikzpicture" in content.tikz_code
        assert content.diagram_description == "Simple line diagram"
    def test_compilation_errors(self):
        """Test handling compilation errors."""
        content = LaTeXContent(
            raw_latex="\\invalid_command",
            problem_statement="Invalid",
            solution_latex="Invalid",
            compiles=False,
            compilation_errors=["Undefined control sequence"]
        )
        assert content.compiles is False
        assert len(content.compilation_errors) == 1
        assert "Undefined control sequence" in content.compilation_errors
class TestAnswerStructure:
    """Test flexible answer structure."""
    def test_mcq_single_answer(self):
        """Test MCQ single choice answer."""
        answer = AnswerStructure(
            value="B",
            answer_type="single_choice",
            options={"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"},
            explanation="Option B is correct because..."
        )
        assert answer.value == "B"
        assert answer.answer_type == "single_choice"
        assert len(answer.options) == 4
        assert answer.explanation is not None
    def test_mcq_multiple_answer(self):
        """Test MCQ multiple choice answer."""
        answer = AnswerStructure(
            value=["B", "C"],
            answer_type="multiple_choice",
            options={"A": "Option A", "B": "Option B", "C": "Option C", "D": "Option D"},
            correct_options=["B", "C"]
        )
        assert isinstance(answer.value, list)
        assert len(answer.value) == 2
        assert answer.correct_options == ["B", "C"]
    def test_numerical_answer(self):
        """Test numerical answer with units and tolerance."""
        answer = AnswerStructure(
            value=9.8,
            answer_type="numerical",
            unit="m/s²",
            tolerance=0.1,
            significant_figures=2,
            range_min=9.7,
            range_max=9.9
        )
        assert answer.value == 9.8
        assert answer.unit == "m/s²"
        assert answer.tolerance == 0.1
        assert answer.significant_figures == 2
    def test_text_answer(self):
        """Test text-based answer."""
        answer = AnswerStructure(
            value="Conservation of energy",
            answer_type="text",
            explanation="The principle states that...",
            common_mistakes=["Confusing with momentum", "Ignoring friction"]
        )
        assert answer.value == "Conservation of energy"
        assert answer.answer_type == "text"
        assert len(answer.common_mistakes) == 2
class TestSolutionMethod:
    """Test solution method structure."""
    def test_basic_solution_method(self):
        """Test creating basic solution method."""
        solution = SolutionMethod(
            method_name="Direct Method",
            idea="Apply the formula directly",
            approach="Substitute values into equation",
            latex_content="\\begin{align*} F = ma \\end{align*}",
            difficulty=2,
            time_estimate=5
        )
        assert solution.method_name == "Direct Method"
        assert solution.difficulty == 2
        assert solution.time_estimate == 5
        assert solution.method_type == "standard"  # Default value
    def test_solution_with_diagram(self):
        """Test solution method requiring diagram."""
        solution = SolutionMethod(
            method_name="Graphical Method",
            idea="Solve using free body diagram",
            approach="Draw forces and apply equilibrium",
            latex_content="\\begin{tikzpicture}...\\end{tikzpicture}",
            requires_diagram=True
        )
        assert solution.requires_diagram is True
        assert "tikzpicture" in solution.latex_content
    def test_invalid_difficulty(self):
        """Test validation of solution difficulty."""
        with pytest.raises(ValidationError):
            SolutionMethod(
                method_name="Test",
                idea="Test",
                approach="Test",
                latex_content="Test",
                difficulty=5  # Invalid: should be 1-3
            )
class TestEnhancedCanonicalProblem:
    """Test enhanced canonical problem structure."""
    def test_valid_canonical_problem(self):
        """Test creating valid canonical problem."""
        metadata = EnhancedProblemMetadata(
            subject="physics",
            chapter="Mechanics",
            difficulty=2
        )
        latex_content = LaTeXContent(
            raw_latex="\\item Test problem",
            problem_statement="Test problem",
            solution_latex="Test solution"
        )
        answer = AnswerStructure(
            value="B",
            answer_type="single_choice"
        )
        solution = SolutionMethod(
            method_name="Standard Method",
            idea="Apply physics principles",
            approach="Step by step",
            latex_content="Solution steps"
        )
        problem = EnhancedCanonicalProblem(
            problem_id="phy_test_001",
            metadata=metadata,
            latex_content=latex_content,
            answer=answer,
            primary_solution=solution
        )
        assert problem.problem_id == "phy_test_001"
        assert problem.version == 1
        assert problem.metadata.subject == "physics"
        assert problem.quality_score == 0.0
        assert problem.review_status == "pending"
    def test_invalid_problem_id(self):
        """Test validation of problem ID format."""
        metadata = EnhancedProblemMetadata(
            subject="physics",
            chapter="Test",
            difficulty=1
        )
        latex_content = LaTeXContent(
            raw_latex="Test",
            problem_statement="Test",
            solution_latex="Test"
        )
        answer = AnswerStructure(value="A", answer_type="single_choice")
        solution = SolutionMethod(
            method_name="Test",
            idea="Test",
            approach="Test",
            latex_content="Test"
        )
        with pytest.raises(ValidationError):
            EnhancedCanonicalProblem(
                problem_id="invalid_id",  # Missing underscore and proper prefix
                metadata=metadata,
                latex_content=latex_content,
                answer=answer,
                primary_solution=solution
            )
    def test_multiple_solutions(self):
        """Test canonical problem with multiple solutions."""
        metadata = EnhancedProblemMetadata(
            subject="physics",
            chapter="Test",
            difficulty=1
        )
        latex_content = LaTeXContent(
            raw_latex="Test",
            problem_statement="Test",
            solution_latex="Test"
        )
        answer = AnswerStructure(value="A", answer_type="single_choice")
        primary_solution = SolutionMethod(
            method_name="Method 1",
            idea="First approach",
            approach="Direct",
            latex_content="Solution 1"
        )
        alternative_solution = SolutionMethod(
            method_name="Method 2",
            idea="Alternative approach",
            approach="Indirect",
            latex_content="Solution 2"
        )
        problem = EnhancedCanonicalProblem(
            problem_id="phy_test_001",
            metadata=metadata,
            latex_content=latex_content,
            answer=answer,
            primary_solution=primary_solution,
            alternative_solutions=[alternative_solution]
        )
        assert len(problem.alternative_solutions) == 1
        assert problem.alternative_solutions[0].method_name == "Method 2"
class TestDerivedProblemSpec:
    """Test derived problem specification."""
    def test_default_spec(self):
        """Test default specification values."""
        spec = DerivedProblemSpec(target_type="mcq_single")
        assert spec.target_type == "mcq_single"
        assert spec.maintain_difficulty is True
        assert spec.use_tikz is True
        assert spec.must_compile is True
    def test_custom_spec(self):
        """Test custom specification."""
        spec = DerivedProblemSpec(
            target_type="integer_type",
            maintain_difficulty=False,
            use_tikz=False,
            include_multiple_solutions=False
        )
        assert spec.target_type == "integer_type"
        assert spec.maintain_difficulty is False
        assert spec.use_tikz is False
        assert spec.include_multiple_solutions is False
class TestPipelineResult:
    """Test pipeline processing result."""
    def test_successful_pipeline_result(self):
        """Test successful pipeline result."""
        # Create minimal canonical problem
        metadata = EnhancedProblemMetadata(
            subject="physics",
            chapter="Test",
            difficulty=1
        )
        latex_content = LaTeXContent(
            raw_latex="Test",
            problem_statement="Test",
            solution_latex="Test"
        )
        answer = AnswerStructure(value="A", answer_type="single_choice")
        solution = SolutionMethod(
            method_name="Test",
            idea="Test",
            approach="Test",
            latex_content="Test"
        )
        canonical = EnhancedCanonicalProblem(
            problem_id="phy_test_001",
            metadata=metadata,
            latex_content=latex_content,
            answer=answer,
            primary_solution=solution
        )
        result = PipelineResult(
            source_file="test.tex",
            canonical_problem=canonical,
            derived_success_count=3,
            derived_total_count=5,
            processing_time=2.5,
            quality_score=0.85
        )
        assert result.source_file == "test.tex"
        assert result.canonical_success is True
        assert result.success_rate == 0.6  # 3/5
        assert result.processing_time == 2.5
        assert result.quality_score == 0.85
class TestLaTeXTemplate:
    """Test LaTeX template configuration."""
    def test_default_template(self):
        """Test default template configuration."""
        template = LaTeXTemplate(template_name="test")
        assert template.template_name == "test"
        assert template.document_class == "standalone"
        assert "preview" in template.document_options
        assert "amsmath" in template.required_packages
    def test_preamble_generation(self):
        """Test LaTeX preamble generation."""
        template = LaTeXTemplate(
            template_name="test",
            document_class="article",
            document_options=["a4paper", "12pt"],
            required_packages=["amsmath", "tikz"],
            tikz_libraries=["arrows.meta"],
            custom_commands=["\\newcommand{\\test}{Test}"]
        )
        preamble = template.generate_preamble()
        assert "\\documentclass[a4paper,12pt]{article}" in preamble
        assert "\\usepackage{amsmath}" in preamble
        assert "\\usepackage{tikz}" in preamble
        assert "\\usetikzlibrary{arrows.meta}" in preamble
        assert "\\newcommand{\\test}{Test}" in preamble
    def test_predefined_templates(self):
        """Test predefined template configurations."""
        assert MCQ_TEMPLATE.template_name == "mcq_standard"
        assert "tasks" in MCQ_TEMPLATE.required_packages
        assert SUBJECTIVE_TEMPLATE.template_name == "subjective_standard"
        assert "enumitem" in SUBJECTIVE_TEMPLATE.required_packages
        assert INTEGER_TEMPLATE.template_name == "integer_standard"
        assert "amsmath" in INTEGER_TEMPLATE.required_packages
class TestBatchProcessingResult:
    """Test batch processing results."""
    def test_empty_batch_result(self):
        """Test empty batch result."""
        result = BatchProcessingResult(batch_id="test_batch")
        assert result.batch_id == "test_batch"
        assert result.total_files == 0
        assert result.success_rate == 0.0
        assert result.average_quality_score == 0.0
    def test_batch_with_results(self):
        """Test batch result with file results."""
        # Create mock pipeline results
        metadata = EnhancedProblemMetadata(
            subject="physics",
            chapter="Test",
            difficulty=1
        )
        latex_content = LaTeXContent(
            raw_latex="Test",
            problem_statement="Test",
            solution_latex="Test"
        )
        answer = AnswerStructure(value="A", answer_type="single_choice")
        solution = SolutionMethod(
            method_name="Test",
            idea="Test",
            approach="Test",
            latex_content="Test"
        )
        canonical = EnhancedCanonicalProblem(
            problem_id="phy_test_001",
            metadata=metadata,
            latex_content=latex_content,
            answer=answer,
            primary_solution=solution
        )
        file_result = PipelineResult(
            source_file="test.tex",
            canonical_problem=canonical,
            overall_success=True,
            quality_score=0.8
        )
        batch_result = BatchProcessingResult(
            batch_id="test_batch",
            file_results=[file_result],
            total_files=1,
            successful_files=1,
            average_quality_score=0.8
        )
        assert batch_result.success_rate == 1.0
        assert batch_result.average_quality_score == 0.8
        assert len(batch_result.file_results) == 1
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
