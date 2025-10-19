"""Tests for the enhanced DPP generator."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from maya.core import schemas
from maya.dpp import DPPGenerator


@pytest.fixture
def sample_problems():
    """Create sample problems for testing."""
    problems = []
    
    for i in range(3):
        problem = schemas.ProblemRecord(
            problem_id=f"phy_test_{i+1}",
            original_form=schemas.OriginalProblemForm(
                type=schemas.ProblemFormType.MCQ_SINGLE,
                exam_tags=["jee_main"],
                problem_text=f"\\item Test problem {i+1} about kinematics.\n\\begin{{tasks}}(2)\n\\task Option A\n\\task Option B \\ans\n\\task Option C\n\\task Option D\n\\end{{tasks}}",
                solution_text=f"Solution for problem {i+1}: This involves basic kinematic equations.",
                answer_raw="B",
            ),
            metadata=schemas.ProblemMetadata(
                subject=schemas.Subject.PHYSICS,
                chapter="Kinematics",
                topics=["Speed", "Velocity"],
                difficulty=i + 1,  # 1, 2, 3
                tags=["basic"],
            ),
        )
        problems.append(problem)
    
    return problems


class TestDPPGenerator:
    """Test the DPP generator functionality."""
    
    def test_generator_initialization(self, tmp_path):
        """Test DPP generator initialization."""
        generator = DPPGenerator(tmp_path)
        assert generator.base_dir == tmp_path
        
        # Test default initialization
        generator_default = DPPGenerator()
        assert generator_default.base_dir == Path.cwd()
        
    def test_structured_dpp_generation(self, tmp_path, sample_problems):
        """Test structured DPP generation."""
        generator = DPPGenerator(tmp_path)
        
        result = generator.generate_structured_dpp(
            problems=sample_problems,
            title="Test DPP",
            subject="Physics",
            topics=["Kinematics"],
            include_solutions=True,
            include_answer_key=True,
        )
        
        assert result["status"] == "success"
        assert "dpp_directory" in result
        assert result["total_problems"] == 3
        
        # Check directory structure
        dpp_dir = Path(result["dpp_directory"])
        assert dpp_dir.exists()
        assert (dpp_dir / "src").exists()
        assert (dpp_dir / "solutions").exists()
        assert (dpp_dir / "metadata").exists()
        
        # Check main files
        assert (dpp_dir / "main.tex").exists()
        assert (dpp_dir / "answer_key.tex").exists()
        assert (dpp_dir / "README.md").exists()
        
        # Check individual problem files
        for i in range(1, 4):
            assert (dpp_dir / "src" / f"problem_{i:02d}.tex").exists()
            assert (dpp_dir / "solutions" / f"solution_{i:02d}.tex").exists()
            
        # Check metadata files
        assert (dpp_dir / "metadata" / "dpp_info.json").exists()
        assert (dpp_dir / "compile.sh").exists()
        
    def test_empty_problems_list(self, tmp_path):
        """Test handling of empty problems list."""
        generator = DPPGenerator(tmp_path)
        
        result = generator.generate_structured_dpp(
            problems=[],
            title="Empty DPP",
        )
        
        assert result["status"] == "empty"
        assert "message" in result
        
    def test_metadata_generation(self, tmp_path, sample_problems):
        """Test metadata generation."""
        generator = DPPGenerator(tmp_path)
        
        metadata = generator._generate_metadata(
            problems=sample_problems,
            title="Test DPP",
            subject="Physics",
            topics=["Kinematics"],
            difficulty_range="Easy to Hard",
            custom_metadata={"test_key": "test_value"},
        )
        
        assert metadata["title"] == "Test DPP"
        assert metadata["subject"] == "Physics"
        assert metadata["total_problems"] == 3
        assert "Kinematics" in metadata["chapters"]
        assert metadata["test_key"] == "test_value"
        assert "statistics" in metadata
        
    def test_difficulty_analysis(self, tmp_path):
        """Test difficulty analysis functions."""
        generator = DPPGenerator(tmp_path)
        
        # Test difficulty range analysis
        difficulties = [1, 2, 3]
        range_result = generator._analyze_difficulty_range(difficulties)
        assert range_result == "Easy to Hard"
        
        # Test single difficulty
        single_diff = [2, 2, 2]
        single_result = generator._analyze_difficulty_range(single_diff)
        assert single_result == "Medium"
        
        # Test empty difficulties
        empty_result = generator._analyze_difficulty_range([])
        assert empty_result == "Mixed"
        
    def test_latex_generation(self, tmp_path, sample_problems):
        """Test LaTeX file generation."""
        generator = DPPGenerator(tmp_path)
        
        result = generator.generate_structured_dpp(
            problems=sample_problems,
            include_solutions=True,
        )
        
        dpp_dir = Path(result["dpp_directory"])
        main_file = dpp_dir / "main.tex"
        
        # Check main file content
        content = main_file.read_text()
        assert "\\documentclass" in content
        assert "\\begin{document}" in content
        assert "\\input{src/problem_01.tex}" in content
        assert "\\section{Solutions}" in content
        
        # Check individual problem file
        problem_file = dpp_dir / "src" / "problem_01.tex"
        problem_content = problem_file.read_text()
        assert "\\item" in problem_content
        assert "Test problem 1" in problem_content
        
    def test_answer_key_generation(self, tmp_path, sample_problems):
        """Test answer key generation."""
        generator = DPPGenerator(tmp_path)
        
        result = generator.generate_structured_dpp(
            problems=sample_problems,
            include_answer_key=True,
        )
        
        dpp_dir = Path(result["dpp_directory"])
        answer_key_file = dpp_dir / "answer_key.tex"
        
        assert answer_key_file.exists()
        content = answer_key_file.read_text()
        assert "Answer Key" in content
        assert "\\begin{tabular}" in content
        
    def test_compilation_script(self, tmp_path, sample_problems):
        """Test compilation script generation."""
        generator = DPPGenerator(tmp_path)
        
        result = generator.generate_structured_dpp(
            problems=sample_problems,
        )
        
        dpp_dir = Path(result["dpp_directory"])
        script_file = dpp_dir / "compile.sh"
        
        assert script_file.exists()
        content = script_file.read_text()
        assert "pdflatex main.tex" in content
        assert "pdflatex answer_key.tex" in content
        
        # Check if script is executable
        import stat
        assert script_file.stat().st_mode & stat.S_IEXEC
        
    def test_readme_generation(self, tmp_path, sample_problems):
        """Test README generation."""
        generator = DPPGenerator(tmp_path)
        
        result = generator.generate_structured_dpp(
            problems=sample_problems,
            title="Test DPP",
            subject="Physics",
        )
        
        dpp_dir = Path(result["dpp_directory"])
        readme_file = dpp_dir / "README.md"
        
        assert readme_file.exists()
        content = readme_file.read_text()
        assert "# Test DPP" in content
        assert "Physics" in content
        assert "File Structure" in content
        assert "Usage" in content
        
    def test_json_metadata_files(self, tmp_path, sample_problems):
        """Test JSON metadata file generation."""
        generator = DPPGenerator(tmp_path)
        
        result = generator.generate_structured_dpp(
            problems=sample_problems,
        )
        
        dpp_dir = Path(result["dpp_directory"])
        
        # Check main metadata file
        metadata_file = dpp_dir / "metadata" / "dpp_info.json"
        assert metadata_file.exists()
        
        metadata = json.loads(metadata_file.read_text())
        assert metadata["total_problems"] == 3
        assert "statistics" in metadata
        
        # Check topic breakdown
        topic_file = dpp_dir / "metadata" / "topic_breakdown.json"
        assert topic_file.exists()
        
        topic_data = json.loads(topic_file.read_text())
        assert "topic_counts" in topic_data
        
    def test_custom_options(self, tmp_path, sample_problems):
        """Test custom options and metadata."""
        generator = DPPGenerator(tmp_path)
        
        custom_metadata = {
            "exam": "JEE Main",
            "year": 2024,
            "instructor": "Test Teacher",
        }
        
        result = generator.generate_structured_dpp(
            problems=sample_problems,
            title="Custom DPP",
            subject="Advanced Physics",
            topics=["Custom Topic"],
            difficulty_range="Advanced",
            include_solutions=False,
            include_answer_key=False,
            custom_metadata=custom_metadata,
        )
        
        assert result["status"] == "success"
        
        dpp_dir = Path(result["dpp_directory"])
        metadata_file = dpp_dir / "metadata" / "dpp_info.json"
        metadata = json.loads(metadata_file.read_text())
        
        assert metadata["title"] == "Custom DPP"
        assert metadata["subject"] == "Advanced Physics"
        assert metadata["exam"] == "JEE Main"
        assert metadata["year"] == 2024
        
        # Check that answer key wasn't created
        assert not (dpp_dir / "answer_key.tex").exists()
        
    def test_problem_text_cleaning(self, tmp_path):
        """Test problem text cleaning and formatting."""
        generator = DPPGenerator(tmp_path)
        
        # Create problem with embedded solution
        problem = schemas.ProblemRecord(
            problem_id="phy_test_clean",
            original_form=schemas.OriginalProblemForm(
                type=schemas.ProblemFormType.SUBJECTIVE,
                problem_text="\\item Test problem with solution\\begin{solution}This is the solution\\end{solution}",
                solution_text="\\begin{solution}This is the solution\\end{solution}",
            ),
            metadata=schemas.ProblemMetadata(
                subject=schemas.Subject.PHYSICS,
                chapter="Test",
                topics=["Test"],
            ),
        )
        
        # Test problem formatting without solutions
        formatted = generator._format_individual_problem(problem, 1, include_solutions=False)
        assert "\\begin{solution}" not in formatted
        assert "Test problem with solution" in formatted
        
        # Test solution formatting
        solution_formatted = generator._format_individual_solution(problem, 1)
        assert "This is the solution" in solution_formatted
        assert "\\begin{solution}" not in solution_formatted


class TestDPPIntegration:
    """Integration tests for DPP generation with tool utils."""
    
    def test_tool_create_dpp_structured(self, tmp_path, monkeypatch):
        """Test the enhanced tool_create_dpp function."""
        # Mock the database session and repository
        mock_problems = [
            Mock(
                problem_id="phy_test_1",
                original_form=Mock(
                    type=schemas.ProblemFormType.MCQ_SINGLE,
                    problem_text="\\item Test problem 1",
                    solution_text="Solution 1",
                ),
                metadata=Mock(
                    chapter="Kinematics",
                    topics=["Speed"],
                    difficulty=1,
                ),
            )
        ]
        
        def mock_session_scope():
            class MockSession:
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    pass
                    
            return MockSession()
            
        def mock_repo_list_problems(**kwargs):
            return mock_problems
            
        monkeypatch.setattr("maya.cli.tool_utils.session_scope", mock_session_scope)
        
        # Mock the repository
        mock_repo = Mock()
        mock_repo.list_problems = mock_repo_list_problems
        
        def mock_problem_repository(session):
            return mock_repo
            
        monkeypatch.setattr("maya.cli.tool_utils.repository.ProblemRepository", mock_problem_repository)
        
        # Change to temp directory
        monkeypatch.chdir(tmp_path)
        
        from maya.cli.tool_utils import tool_create_dpp
        
        # Test structured format
        result = tool_create_dpp({
            "format": "structured",
            "count": 1,
            "title": "Test DPP",
            "include_solutions": True,
            "include_answer_key": True,
        })
        
        assert result["status"] == "success"
        assert "output_path" in result
        assert "main_file" in result
        assert "total_problems" in result
        
        # Check that directory was created
        output_dir = Path(result["output_path"])
        assert output_dir.exists()
        assert (output_dir / "main.tex").exists()
        
    def test_tool_create_dpp_legacy_formats(self, tmp_path, monkeypatch):
        """Test legacy format support."""
        # Mock similar to above
        mock_problems = [
            Mock(
                original_form=Mock(
                    problem_text="\\item Test problem",
                    type=Mock(value="mcq_single"),
                ),
                metadata=Mock(
                    chapter="Test",
                    topics=["Test"],
                    difficulty=1,
                ),
                problem_id="test_1",
            )
        ]
        
        def mock_session_scope():
            class MockSession:
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    pass
            return MockSession()
            
        monkeypatch.setattr("maya.cli.tool_utils.session_scope", mock_session_scope)
        
        mock_repo = Mock()
        mock_repo.list_problems = lambda **kwargs: mock_problems
        monkeypatch.setattr("maya.cli.tool_utils.repository.ProblemRepository", lambda session: mock_repo)
        monkeypatch.chdir(tmp_path)
        
        from maya.cli.tool_utils import tool_create_dpp
        
        # Test simple format
        result = tool_create_dpp({
            "format": "simple",
            "count": 1,
        })
        
        assert result["status"] == "ok"
        assert result["output_path"].endswith(".tex")
        
        # Test JSON format
        result_json = tool_create_dpp({
            "format": "json",
            "count": 1,
        })
        
        assert result_json["status"] == "ok"
        assert result_json["output_path"].endswith(".json")