"""
Unit tests for GitProblemRepository class.

This module provides comprehensive unit tests for the GitProblemRepository
class and its problem management functionality.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from maya.core.git_problem_repository import (
    GitProblemRepository,
    GitProblemNotFoundError
)
from maya.core.git_integration import GitRepository
from maya.core.schemas import (
    ProblemRecord,
    DerivedProblemRecord,
    ProblemFormType,
    Subject,
    ProblemMetadata,
    OriginalProblemForm,
    DerivedProblemPayload,
    DerivedProblemStatus
)
from maya.core.git_schemas import (
    CanonicalProblemMetadata,
    ParentRelationshipMetadata,
    ProblemStatus,
    RelationshipType,
    VariantStrategy
)


class TestGitProblemRepository:
    """Test cases for GitProblemRepository class."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_git_repo(self, temp_repo_path):
        """Create a mock GitRepository instance."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'):
            git_repo = GitRepository(temp_repo_path)
            return git_repo
    
    @pytest.fixture
    def mock_problem_repo(self, mock_git_repo, temp_repo_path):
        """Create a GitProblemRepository instance with mocked dependencies."""
        with patch('maya.core.git_problem_repository.GitDirectoryManager') as mock_dir_manager:
            mock_dir_manager.return_value.create_repository_structure = Mock()
            
            # Create .maya/config.yaml to make it look like a Maya repository
            maya_dir = temp_repo_path / ".maya"
            maya_dir.mkdir(exist_ok=True)
            config_file = maya_dir / "config.yaml"
            config_file.write_text("repository:\n  name: test")
            
            repo = GitProblemRepository(mock_git_repo)
            return repo
    
    @pytest.fixture
    def sample_problem_record(self):
        """Create a sample ProblemRecord for testing."""
        return ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                exam_tags=["JEE", "NEET"],
                problem_text="A particle moves in a circle. Find its acceleration.",
                solution_text="The acceleration is centripetal: a = v²/r",
                created_by="test_user",
                created_at=datetime(2024, 1, 1, 12, 0, 0)
            ),
            metadata=ProblemMetadata(
                subject=Subject.PHYSICS,
                chapter="Circular Motion",
                topics=["Centripetal Force", "Acceleration"],
                difficulty=3,
                tags=["mechanics", "circular"]
            ),
            concepts_used=["Newton's Laws", "Kinematics"],
            version=1
        )
    
    @pytest.fixture
    def sample_derived_record(self):
        """Create a sample DerivedProblemRecord for testing."""
        payload = DerivedProblemPayload(
            stem="Which of the following represents centripetal acceleration?",
            solution="Option A is correct because a = v²/r",
            options={
                "A": "a = v²/r",
                "B": "a = vr",
                "C": "a = v/r",
                "D": "a = r/v"
            },
            metadata={"correct_answer": "A"}
        )
        
        return DerivedProblemRecord(
            derived_type=ProblemFormType.MCQ_SINGLE,
            status=DerivedProblemStatus.ACCEPTED,
            version=1,
            prompt_version="v2.1",
            payload=payload,
            review_notes="Good quality MCQ"
        )
    
    def test_init_creates_repository_structure(self, mock_git_repo, temp_repo_path):
        """Test that GitProblemRepository creates repository structure when needed."""
        with patch('maya.core.git_problem_repository.GitDirectoryManager') as mock_dir_manager:
            mock_dir_manager.return_value.create_repository_structure = Mock()
            
            # No .maya directory exists
            repo = GitProblemRepository(mock_git_repo)
            
            # Should create repository structure
            mock_dir_manager.return_value.create_repository_structure.assert_called_once()
    
    def test_init_skips_structure_creation_for_existing_repo(self, mock_git_repo, temp_repo_path):
        """Test that GitProblemRepository skips structure creation for existing Maya repo."""
        with patch('maya.core.git_problem_repository.GitDirectoryManager') as mock_dir_manager:
            mock_dir_manager.return_value.create_repository_structure = Mock()
            
            # Create .maya/config.yaml to simulate existing repo
            maya_dir = temp_repo_path / ".maya"
            maya_dir.mkdir()
            config_file = maya_dir / "config.yaml"
            config_file.write_text("test config")
            
            repo = GitProblemRepository(mock_git_repo)
            
            # Should not create repository structure
            mock_dir_manager.return_value.create_repository_structure.assert_not_called()
    
    def test_create_canonical_problem_success(self, mock_problem_repo, sample_problem_record, temp_repo_path):
        """Test successful canonical problem creation."""
        # Mock directory manager
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        mock_problem_repo.directory_manager.create_canonical_problem_directory = Mock(return_value=problem_dir)
        
        # Create the directory structure
        problem_dir.mkdir(parents=True)
        
        result_path = mock_problem_repo.create_canonical_problem(sample_problem_record)
        
        assert result_path == problem_dir
        
        # Verify files were created
        assert (problem_dir / "metadata.yaml").exists()
        assert (problem_dir / "problem.tex").exists()
        assert (problem_dir / "solution.tex").exists()
        assert (problem_dir / "assets").exists()
        assert (problem_dir / "assets").is_dir()
        
        # Verify directory manager was called
        mock_problem_repo.directory_manager.create_canonical_problem_directory.assert_called_once_with("phy_001")
    
    def test_create_canonical_problem_without_solution(self, mock_problem_repo, sample_problem_record, temp_repo_path):
        """Test canonical problem creation without solution."""
        # Remove solution from problem record
        sample_problem_record.original_form.solution_text = None
        
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        mock_problem_repo.directory_manager.create_canonical_problem_directory = Mock(return_value=problem_dir)
        problem_dir.mkdir(parents=True)
        
        mock_problem_repo.create_canonical_problem(sample_problem_record)
        
        # Verify solution.tex was not created
        assert not (problem_dir / "solution.tex").exists()
        assert (problem_dir / "problem.tex").exists()
        assert (problem_dir / "metadata.yaml").exists()
    
    def test_get_canonical_problem_success(self, mock_problem_repo, temp_repo_path):
        """Test successful canonical problem retrieval."""
        # Create problem directory and files
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        problem_dir.mkdir(parents=True)
        
        # Create metadata.yaml
        metadata_content = """problem_id: phy_001
type: canonical
subject: physics
chapter: "Circular Motion"
topics:
  - "Centripetal Force"
difficulty: 3
tags:
  - "mechanics"
created_at: "2024-01-01T12:00:00"
created_by: "test_user"
version: 1
"""
        (problem_dir / "metadata.yaml").write_text(metadata_content)
        
        # Create problem.tex
        problem_tex = "\\documentclass{article}\\begin{document}Problem content\\end{document}"
        (problem_dir / "problem.tex").write_text(problem_tex)
        
        # Create solution.tex
        solution_tex = "\\documentclass{article}\\begin{document}Solution content\\end{document}"
        (problem_dir / "solution.tex").write_text(solution_tex)
        
        problem = mock_problem_repo.get_canonical_problem("phy_001")
        
        assert isinstance(problem, ProblemRecord)
        assert problem.problem_id == "phy_001"
        assert problem.metadata.subject == Subject.PHYSICS
        assert problem.metadata.chapter == "Circular Motion"
        assert problem.metadata.difficulty == 3
    
    def test_get_canonical_problem_not_found(self, mock_problem_repo):
        """Test canonical problem retrieval when problem doesn't exist."""
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.get_canonical_problem("nonexistent")
        
        assert "Canonical problem not found: nonexistent" in str(exc_info.value)
    
    def test_get_canonical_problem_missing_metadata(self, mock_problem_repo, temp_repo_path):
        """Test canonical problem retrieval when metadata is missing."""
        # Create problem directory without metadata
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        problem_dir.mkdir(parents=True)
        
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.get_canonical_problem("phy_001")
        
        assert "Metadata file missing for problem: phy_001" in str(exc_info.value)
    
    def test_list_canonical_problems_success(self, mock_problem_repo, temp_repo_path):
        """Test successful canonical problems listing."""
        # Create canonical directory
        canonical_dir = temp_repo_path / "canonical"
        canonical_dir.mkdir(parents=True)
        
        # Create two problems
        for problem_id in ["phy_001", "phy_002"]:
            problem_dir = canonical_dir / problem_id
            problem_dir.mkdir()
            
            metadata_content = f"""problem_id: {problem_id}
type: canonical
subject: physics
chapter: "Test Chapter"
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
"""
            (problem_dir / "metadata.yaml").write_text(metadata_content)
            (problem_dir / "problem.tex").write_text("Problem content")
        
        problems = mock_problem_repo.list_canonical_problems()
        
        assert len(problems) == 2
        problem_ids = [p.problem_id for p in problems]
        assert "phy_001" in problem_ids
        assert "phy_002" in problem_ids
    
    def test_list_canonical_problems_with_filters(self, mock_problem_repo, temp_repo_path):
        """Test canonical problems listing with filters."""
        canonical_dir = temp_repo_path / "canonical"
        canonical_dir.mkdir(parents=True)
        
        # Create problems with different subjects
        subjects = [("phy_001", "physics"), ("chem_001", "chemistry")]
        for problem_id, subject in subjects:
            problem_dir = canonical_dir / problem_id
            problem_dir.mkdir()
            
            metadata_content = f"""problem_id: {problem_id}
type: canonical
subject: {subject}
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
"""
            (problem_dir / "metadata.yaml").write_text(metadata_content)
            (problem_dir / "problem.tex").write_text("Problem content")
        
        # Filter by physics subject
        physics_problems = mock_problem_repo.list_canonical_problems(subject=Subject.PHYSICS)
        
        assert len(physics_problems) == 1
        assert physics_problems[0].problem_id == "phy_001"
    
    def test_list_canonical_problems_with_limit(self, mock_problem_repo, temp_repo_path):
        """Test canonical problems listing with limit."""
        canonical_dir = temp_repo_path / "canonical"
        canonical_dir.mkdir(parents=True)
        
        # Create three problems
        for i in range(1, 4):
            problem_id = f"phy_{i:03d}"
            problem_dir = canonical_dir / problem_id
            problem_dir.mkdir()
            
            metadata_content = f"""problem_id: {problem_id}
type: canonical
subject: physics
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
"""
            (problem_dir / "metadata.yaml").write_text(metadata_content)
            (problem_dir / "problem.tex").write_text("Problem content")
        
        # Limit to 2 problems
        problems = mock_problem_repo.list_canonical_problems(limit=2)
        
        assert len(problems) == 2
    
    def test_list_canonical_problems_empty_directory(self, mock_problem_repo, temp_repo_path):
        """Test canonical problems listing with empty directory."""
        problems = mock_problem_repo.list_canonical_problems()
        
        assert problems == []
    
    def test_create_derived_problem_success(self, mock_problem_repo, sample_derived_record, temp_repo_path):
        """Test successful derived problem creation."""
        # Create parent problem first
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        parent_metadata = """problem_id: phy_001
type: canonical
subject: physics
difficulty: 2
created_at: "2024-01-01T12:00:00"
version: 1
"""
        (parent_dir / "metadata.yaml").write_text(parent_metadata)
        
        # Mock directory manager
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        mock_problem_repo.directory_manager.create_derived_problem_directory = Mock(return_value=derived_dir)
        
        # Mock _problem_exists to return True
        mock_problem_repo._problem_exists = Mock(return_value=True)
        
        derived_dir.mkdir(parents=True)
        
        result_path = mock_problem_repo.create_derived_problem("phy_001", sample_derived_record)
        
        assert result_path == derived_dir
        
        # Verify files were created
        assert (derived_dir / "parent.yaml").exists()
        assert (derived_dir / "metadata.yaml").exists()
        assert (derived_dir / "problem.tex").exists()
        assert (derived_dir / "solution.tex").exists()
        assert (derived_dir / "assets").exists()
    
    def test_create_derived_problem_parent_not_found(self, mock_problem_repo, sample_derived_record):
        """Test derived problem creation when parent doesn't exist."""
        # Mock _problem_exists to return False
        mock_problem_repo._problem_exists = Mock(return_value=False)
        
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.create_derived_problem("nonexistent", sample_derived_record)
        
        assert "Parent problem not found: nonexistent" in str(exc_info.value)
    
    def test_get_derived_problem_success(self, mock_problem_repo, temp_repo_path):
        """Test successful derived problem retrieval."""
        # Create derived problem directory and files
        derived_dir = temp_repo_path / "derived" / "phy_001_mcq_single"
        derived_dir.mkdir(parents=True)
        
        # Create parent.yaml
        parent_content = """parent_id: phy_001
relationship_type: derived
derived_type: mcq_single
status: approved
generation_prompt_version: "v2.1"
"""
        (derived_dir / "parent.yaml").write_text(parent_content)
        
        # Create problem.tex
        (derived_dir / "problem.tex").write_text("MCQ problem content")
        
        # Create solution.tex
        (derived_dir / "solution.tex").write_text("MCQ solution content")
        
        derived_problem = mock_problem_repo.get_derived_problem("phy_001", ProblemFormType.MCQ_SINGLE)
        
        assert isinstance(derived_problem, DerivedProblemRecord)
        assert derived_problem.derived_type == ProblemFormType.MCQ_SINGLE
        assert derived_problem.status == DerivedProblemStatus.ACCEPTED
        assert derived_problem.prompt_version == "v2.1"
    
    def test_get_derived_problem_not_found(self, mock_problem_repo):
        """Test derived problem retrieval when problem doesn't exist."""
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.get_derived_problem("nonexistent", ProblemFormType.MCQ_SINGLE)
        
        assert "Derived problem not found: nonexistent_mcq_single" in str(exc_info.value)
    
    def test_list_derived_problems_success(self, mock_problem_repo, temp_repo_path):
        """Test successful derived problems listing."""
        # Create derived directory
        derived_dir = temp_repo_path / "derived"
        derived_dir.mkdir(parents=True)
        
        # Create derived problems for phy_001
        derived_types = ["mcq_single", "integer_type"]
        for derived_type in derived_types:
            problem_dir = derived_dir / f"phy_001_{derived_type}"
            problem_dir.mkdir()
            
            parent_content = f"""parent_id: phy_001
relationship_type: derived
derived_type: {derived_type}
status: draft
generation_prompt_version: "v2.1"
"""
            (problem_dir / "parent.yaml").write_text(parent_content)
            (problem_dir / "problem.tex").write_text("Problem content")
        
        derived_problems = mock_problem_repo.list_derived_problems("phy_001")
        
        assert len(derived_problems) == 2
        derived_types_found = [p.derived_type.value for p in derived_problems]
        assert "mcq_single" in derived_types_found
        assert "integer_type" in derived_types_found
    
    def test_list_derived_problems_empty(self, mock_problem_repo):
        """Test derived problems listing with no derived problems."""
        derived_problems = mock_problem_repo.list_derived_problems("phy_001")
        
        assert derived_problems == []
    
    def test_create_variant_problem_success(self, mock_problem_repo, temp_repo_path):
        """Test successful variant problem creation."""
        # Create parent problem
        parent_dir = temp_repo_path / "canonical" / "phy_001"
        parent_dir.mkdir(parents=True)
        
        # Mock directory manager methods
        mock_problem_repo.directory_manager.get_next_variant_number = Mock(return_value=1)
        variant_dir = temp_repo_path / "variants" / "phy_001_var_001"
        mock_problem_repo.directory_manager.create_variant_problem_directory = Mock(return_value=variant_dir)
        
        # Mock _problem_exists to return True
        mock_problem_repo._problem_exists = Mock(return_value=True)
        
        variant_dir.mkdir(parents=True)
        
        variant_data = {
            "problem_text": "Modified problem with different values",
            "solution": "Modified solution",
            "generation_model": "gpt-4",
            "prompt_version": "v2.1"
        }
        
        result_path = mock_problem_repo.create_variant_problem(
            "phy_001", VariantStrategy.NUMERICAL, variant_data
        )
        
        assert result_path == variant_dir
        
        # Verify files were created
        assert (variant_dir / "parent.yaml").exists()
        assert (variant_dir / "metadata.yaml").exists()
        assert (variant_dir / "problem.tex").exists()
        assert (variant_dir / "solution.tex").exists()
        assert (variant_dir / "assets").exists()
    
    def test_create_variant_problem_parent_not_found(self, mock_problem_repo):
        """Test variant problem creation when parent doesn't exist."""
        # Mock _problem_exists to return False
        mock_problem_repo._problem_exists = Mock(return_value=False)
        
        variant_data = {"problem_text": "Test variant"}
        
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.create_variant_problem(
                "nonexistent", VariantStrategy.NUMERICAL, variant_data
            )
        
        assert "Parent problem not found: nonexistent" in str(exc_info.value)
    
    def test_get_variant_problem_success(self, mock_problem_repo, temp_repo_path):
        """Test successful variant problem retrieval."""
        # Create variant problem directory and files
        variant_dir = temp_repo_path / "variants" / "phy_001_var_001"
        variant_dir.mkdir(parents=True)
        
        # Create parent.yaml
        parent_content = """parent_id: phy_001
relationship_type: variant
variant_strategy: numerical
variant_number: 1
status: draft
"""
        (variant_dir / "parent.yaml").write_text(parent_content)
        
        # Create metadata.yaml
        metadata_content = """problem_id: phy_001_var_001
type: variant
subject: physics
difficulty: 3
created_at: "2024-01-01T12:00:00"
version: 1
"""
        (variant_dir / "metadata.yaml").write_text(metadata_content)
        
        # Create problem.tex
        (variant_dir / "problem.tex").write_text("Variant problem content")
        
        # Create solution.tex
        (variant_dir / "solution.tex").write_text("Variant solution content")
        
        variant_problem = mock_problem_repo.get_variant_problem("phy_001", 1)
        
        assert variant_problem["variant_id"] == "phy_001_var_001"
        assert variant_problem["parent_id"] == "phy_001"
        assert variant_problem["variant_number"] == 1
        assert variant_problem["strategy"] == VariantStrategy.NUMERICAL
        assert variant_problem["status"] == ProblemStatus.DRAFT
    
    def test_get_variant_problem_not_found(self, mock_problem_repo):
        """Test variant problem retrieval when problem doesn't exist."""
        with pytest.raises(GitProblemNotFoundError) as exc_info:
            mock_problem_repo.get_variant_problem("nonexistent", 1)
        
        assert "Variant problem not found: nonexistent_var_001" in str(exc_info.value)
    
    def test_list_variant_problems_success(self, mock_problem_repo, temp_repo_path):
        """Test successful variant problems listing."""
        # Create variants directory
        variants_dir = temp_repo_path / "variants"
        variants_dir.mkdir(parents=True)
        
        # Create variant problems for phy_001
        for i in range(1, 3):
            variant_dir = variants_dir / f"phy_001_var_{i:03d}"
            variant_dir.mkdir()
            
            parent_content = f"""parent_id: phy_001
relationship_type: variant
variant_strategy: numerical
variant_number: {i}
status: draft
"""
            (variant_dir / "parent.yaml").write_text(parent_content)
            (variant_dir / "problem.tex").write_text("Variant content")
        
        variant_problems = mock_problem_repo.list_variant_problems("phy_001")
        
        assert len(variant_problems) == 2
        variant_numbers = [p["variant_number"] for p in variant_problems]
        assert 1 in variant_numbers
        assert 2 in variant_numbers
    
    def test_list_variant_problems_empty(self, mock_problem_repo):
        """Test variant problems listing with no variants."""
        variant_problems = mock_problem_repo.list_variant_problems("phy_001")
        
        assert variant_problems == []
    
    def test_create_canonical_metadata_from_record(self, mock_problem_repo, sample_problem_record):
        """Test conversion from ProblemRecord to CanonicalProblemMetadata."""
        metadata = mock_problem_repo._create_canonical_metadata_from_record(sample_problem_record)
        
        assert isinstance(metadata, CanonicalProblemMetadata)
        assert metadata.problem_id == "phy_001"
        assert metadata.subject == Subject.PHYSICS
        assert metadata.chapter == "Circular Motion"
        assert metadata.difficulty == 3
        assert "mechanics" in metadata.tags
        assert "circular" in metadata.tags
    
    def test_create_problem_record_from_metadata(self, mock_problem_repo):
        """Test conversion from CanonicalProblemMetadata to ProblemRecord."""
        metadata = CanonicalProblemMetadata(
            problem_id="phy_001",
            subject=Subject.PHYSICS,
            chapter="Test Chapter",
            difficulty=2,
            created_at=datetime(2024, 1, 1, 12, 0, 0),
            version=1
        )
        
        problem_text = "Test problem text"
        solution_text = "Test solution text"
        
        problem_record = mock_problem_repo._create_problem_record_from_metadata(
            metadata, problem_text, solution_text
        )
        
        assert isinstance(problem_record, ProblemRecord)
        assert problem_record.problem_id == "phy_001"
        assert problem_record.metadata.subject == Subject.PHYSICS
        assert problem_record.metadata.chapter == "Test Chapter"
        assert problem_record.original_form.problem_text == problem_text
        assert problem_record.original_form.solution_text == solution_text
    
    def test_generate_canonical_latex(self, mock_problem_repo, sample_problem_record):
        """Test LaTeX generation for canonical problems."""
        latex_content = mock_problem_repo._generate_canonical_latex(sample_problem_record)
        
        assert "\\documentclass" in latex_content
        assert "phy_001" in latex_content
        assert "physics" in latex_content
        assert "Circular Motion" in latex_content
        assert sample_problem_record.original_form.problem_text in latex_content
    
    def test_generate_solution_latex(self, mock_problem_repo, sample_problem_record):
        """Test LaTeX generation for solutions."""
        latex_content = mock_problem_repo._generate_solution_latex(sample_problem_record)
        
        assert "\\documentclass" in latex_content
        assert "phy_001" in latex_content
        assert sample_problem_record.original_form.solution_text in latex_content
    
    def test_generate_derived_latex(self, mock_problem_repo, sample_derived_record):
        """Test LaTeX generation for derived problems."""
        latex_content = mock_problem_repo._generate_derived_latex("phy_001", sample_derived_record)
        
        assert "\\documentclass" in latex_content
        assert "phy_001_mcq_single" in latex_content
        assert "mcq_single" in latex_content
        assert sample_derived_record.payload.stem in latex_content
        assert "\\begin{enumerate}" in latex_content  # MCQ options
    
    def test_generate_variant_latex(self, mock_problem_repo):
        """Test LaTeX generation for variant problems."""
        variant_data = {
            "problem_text": "Modified problem with different values",
            "solution": "Modified solution"
        }
        
        latex_content = mock_problem_repo._generate_variant_latex(
            "phy_001", "phy_001_var_001", VariantStrategy.NUMERICAL, variant_data
        )
        
        assert "\\documentclass" in latex_content
        assert "phy_001_var_001" in latex_content
        assert "numerical" in latex_content
        assert variant_data["problem_text"] in latex_content