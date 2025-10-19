"""
Simple integration tests for Git-based workflow.

This module provides integration tests that verify the core workflow
components work together correctly.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, Mock
from datetime import datetime

from maya.core.git_integration import GitRepository
from maya.core.git_problem_repository import GitProblemRepository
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
from maya.core.git_schemas import VariantStrategy


class TestSimpleIntegration:
    """Simple integration tests for Git workflow."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repo(self, temp_repo_path):
        """Create a GitRepository instance with mocked dependencies."""
        with patch('maya.core.git_integration.GitLFS') as mock_lfs, \
             patch('maya.core.git_integration.GitSparse') as mock_sparse, \
             patch('maya.core.git_integration.GitSearchIndex') as mock_search, \
             patch('maya.core.git_integration.GitPerformanceOptimizer') as mock_perf:
            
            mock_lfs.return_value.is_lfs_available.return_value = False
            mock_lfs.return_value.auto_setup_for_maya = Mock()
            mock_sparse.return_value.get_sparse_status.return_value = {}
            mock_search.return_value.get_index_stats.return_value = {}
            mock_perf.return_value._apply_git_config_optimizations = Mock()
            
            repo = GitRepository(temp_repo_path)
            return repo
    
    @pytest.fixture
    def problem_repo(self, git_repo):
        """Create a GitProblemRepository instance."""
        return GitProblemRepository(git_repo)
    
    def test_repository_initialization_workflow(self, git_repo, temp_repo_path):
        """Test that repository initialization creates the expected structure."""
        # The GitProblemRepository should create the Maya structure
        problem_repo = GitProblemRepository(git_repo)
        
        # Verify the basic structure exists
        assert (temp_repo_path / "canonical").exists()
        assert (temp_repo_path / "derived").exists()
        assert (temp_repo_path / "variants").exists()
        assert (temp_repo_path / ".maya").exists()
        assert (temp_repo_path / ".maya" / "config.yaml").exists()
    
    def test_canonical_problem_workflow(self, problem_repo, temp_repo_path):
        """Test the complete canonical problem workflow."""
        # Create a canonical problem
        problem = ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="A particle moves in a circle. Find its acceleration.",
                solution_text="The acceleration is centripetal: a = v²/r",
                created_by="test_user",
                created_at=datetime.now()
            ),
            metadata=ProblemMetadata(
                subject=Subject.PHYSICS,
                chapter="Circular Motion",
                topics=["Centripetal Force"],
                difficulty=2,
                tags=["mechanics"]
            ),
            concepts_used=["Newton's Laws"],
            version=1
        )
        
        # Create the problem
        problem_path = problem_repo.create_canonical_problem(problem)
        
        # Verify the problem was created
        assert problem_path.exists()
        assert (problem_path / "metadata.yaml").exists()
        assert (problem_path / "problem.tex").exists()
        assert (problem_path / "solution.tex").exists()
        assert (problem_path / "assets").exists()
        
        # Verify we can retrieve the problem
        retrieved_problem = problem_repo.get_canonical_problem("phy_001")
        assert retrieved_problem.problem_id == "phy_001"
        assert retrieved_problem.metadata.subject == Subject.PHYSICS
        
        # Verify listing works
        problems = problem_repo.list_canonical_problems()
        assert len(problems) == 1
        assert problems[0].problem_id == "phy_001"
    
    def test_derived_problem_workflow(self, problem_repo, temp_repo_path):
        """Test the complete derived problem workflow."""
        # First create a canonical problem
        canonical_problem = ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="Test canonical problem",
                created_by="test_user",
                created_at=datetime.now()
            ),
            metadata=ProblemMetadata(
                subject=Subject.PHYSICS,
                difficulty=2
            ),
            version=1
        )
        
        problem_repo.create_canonical_problem(canonical_problem)
        
        # Create a derived problem
        payload = DerivedProblemPayload(
            stem="Which of the following is correct?",
            solution="Option A is correct",
            options={
                "A": "Correct answer",
                "B": "Wrong answer",
                "C": "Another wrong answer",
                "D": "Also wrong"
            },
            metadata={"correct_answer": "A"}
        )
        
        derived_record = DerivedProblemRecord(
            derived_type=ProblemFormType.MCQ_SINGLE,
            status=DerivedProblemStatus.ACCEPTED,
            version=1,
            prompt_version="v2.1",
            payload=payload
        )
        
        # Create the derived problem
        derived_path = problem_repo.create_derived_problem("phy_001", derived_record)
        
        # Verify the derived problem was created
        assert derived_path.exists()
        assert (derived_path / "parent.yaml").exists()
        assert (derived_path / "metadata.yaml").exists()
        assert (derived_path / "problem.tex").exists()
        assert (derived_path / "solution.tex").exists()
        
        # Verify we can retrieve the derived problem
        retrieved_derived = problem_repo.get_derived_problem("phy_001", ProblemFormType.MCQ_SINGLE)
        assert retrieved_derived.derived_type == ProblemFormType.MCQ_SINGLE
        assert retrieved_derived.status == DerivedProblemStatus.ACCEPTED
        
        # Verify listing works
        derived_problems = problem_repo.list_derived_problems("phy_001")
        assert len(derived_problems) == 1
        assert derived_problems[0].derived_type == ProblemFormType.MCQ_SINGLE
    
    def test_variant_problem_workflow(self, problem_repo, temp_repo_path):
        """Test the complete variant problem workflow."""
        # First create a canonical problem
        canonical_problem = ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="Test canonical problem",
                created_by="test_user",
                created_at=datetime.now()
            ),
            metadata=ProblemMetadata(
                subject=Subject.PHYSICS,
                difficulty=2
            ),
            version=1
        )
        
        problem_repo.create_canonical_problem(canonical_problem)
        
        # Create a variant problem
        variant_data = {
            "problem_text": "Modified version of the problem with different values",
            "solution": "Modified solution with different approach",
            "generation_model": "gpt-4",
            "prompt_version": "v2.1"
        }
        
        # Create the variant problem
        variant_path = problem_repo.create_variant_problem(
            "phy_001", VariantStrategy.NUMERICAL, variant_data
        )
        
        # Verify the variant problem was created
        assert variant_path.exists()
        assert (variant_path / "parent.yaml").exists()
        assert (variant_path / "metadata.yaml").exists()
        assert (variant_path / "problem.tex").exists()
        assert (variant_path / "solution.tex").exists()
        
        # Verify we can retrieve the variant problem
        retrieved_variant = problem_repo.get_variant_problem("phy_001", 1)
        assert retrieved_variant["variant_id"] == "phy_001_var_001"
        assert retrieved_variant["strategy"] == VariantStrategy.NUMERICAL
        
        # Verify listing works
        variant_problems = problem_repo.list_variant_problems("phy_001")
        assert len(variant_problems) == 1
        assert variant_problems[0]["strategy"] == VariantStrategy.NUMERICAL
    
    def test_complete_problem_lifecycle(self, problem_repo, temp_repo_path):
        """Test the complete problem lifecycle from canonical to variants."""
        # Step 1: Create canonical problem
        canonical_problem = ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="A particle moves with constant velocity. Find the net force.",
                solution_text="Net force is zero by Newton's first law.",
                created_by="physics_teacher",
                created_at=datetime.now()
            ),
            metadata=ProblemMetadata(
                subject=Subject.PHYSICS,
                chapter="Newton's Laws",
                topics=["Force", "Motion"],
                difficulty=2,
                tags=["mechanics", "newton"]
            ),
            concepts_used=["Newton's First Law"],
            version=1
        )
        
        canonical_path = problem_repo.create_canonical_problem(canonical_problem)
        assert canonical_path.exists()
        
        # Step 2: Create derived MCQ problem
        mcq_payload = DerivedProblemPayload(
            stem="What is the net force on a particle moving with constant velocity?",
            solution="Zero, according to Newton's first law",
            options={
                "A": "Zero",
                "B": "Constant non-zero value",
                "C": "Increasing with time",
                "D": "Decreasing with time"
            },
            metadata={"correct_answer": "A"}
        )
        
        mcq_record = DerivedProblemRecord(
            derived_type=ProblemFormType.MCQ_SINGLE,
            status=DerivedProblemStatus.ACCEPTED,
            version=1,
            prompt_version="v2.1",
            payload=mcq_payload
        )
        
        mcq_path = problem_repo.create_derived_problem("phy_001", mcq_record)
        assert mcq_path.exists()
        
        # Step 3: Create variant with different context
        variant_data = {
            "problem_text": "A car moves with constant velocity on a highway. Find the net force.",
            "solution": "Net force is zero by Newton's first law.",
            "generation_model": "gpt-4",
            "prompt_version": "v2.1"
        }
        
        variant_path = problem_repo.create_variant_problem(
            "phy_001", VariantStrategy.CONTEXT, variant_data
        )
        assert variant_path.exists()
        
        # Step 4: Verify the complete problem family
        # Check canonical
        canonical_problems = problem_repo.list_canonical_problems()
        assert len(canonical_problems) == 1
        
        # Check derived
        derived_problems = problem_repo.list_derived_problems("phy_001")
        assert len(derived_problems) == 1
        assert derived_problems[0].derived_type == ProblemFormType.MCQ_SINGLE
        
        # Check variants
        variant_problems = problem_repo.list_variant_problems("phy_001")
        assert len(variant_problems) == 1
        assert variant_problems[0]["strategy"] == VariantStrategy.CONTEXT
        
        # Verify directory structure
        assert (temp_repo_path / "canonical" / "phy_001").exists()
        assert (temp_repo_path / "derived" / "phy_001_mcq_single").exists()
        assert (temp_repo_path / "variants" / "phy_001_var_001").exists()
    
    def test_multiple_problems_workflow(self, problem_repo, temp_repo_path):
        """Test workflow with multiple problems of different subjects."""
        # Create problems for different subjects
        subjects_and_ids = [
            (Subject.PHYSICS, "phy_001"),
            (Subject.MATH, "mat_001"),
            (Subject.BIOLOGY, "bio_001")
        ]
        
        created_problems = []
        
        for subject, problem_id in subjects_and_ids:
            problem = ProblemRecord(
                problem_id=problem_id,
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text=f"Test problem for {subject.value}",
                    created_by="test_user",
                    created_at=datetime.now()
                ),
                metadata=ProblemMetadata(
                    subject=subject,
                    difficulty=2
                ),
                version=1
            )
            
            problem_path = problem_repo.create_canonical_problem(problem)
            created_problems.append((problem_id, subject, problem_path))
        
        # Verify all problems were created
        for problem_id, subject, problem_path in created_problems:
            assert problem_path.exists()
            
            # Verify retrieval
            retrieved = problem_repo.get_canonical_problem(problem_id)
            assert retrieved.problem_id == problem_id
            assert retrieved.metadata.subject == subject
        
        # Test filtering by subject
        physics_problems = problem_repo.list_canonical_problems(subject=Subject.PHYSICS)
        assert len(physics_problems) == 1
        assert physics_problems[0].problem_id == "phy_001"
        
        math_problems = problem_repo.list_canonical_problems(subject=Subject.MATH)
        assert len(math_problems) == 1
        assert math_problems[0].problem_id == "mat_001"
        
        biology_problems = problem_repo.list_canonical_problems(subject=Subject.BIOLOGY)
        assert len(biology_problems) == 1
        assert biology_problems[0].problem_id == "bio_001"
        
        # Test listing all problems
        all_problems = problem_repo.list_canonical_problems()
        assert len(all_problems) == 3
        
        # Test limiting results
        limited_problems = problem_repo.list_canonical_problems(limit=2)
        assert len(limited_problems) == 2


class TestGitOperationsIntegration:
    """Test Git operations integration without subprocess calls."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    def test_git_repository_mock_operations(self, temp_repo_path):
        """Test Git repository operations with mocked subprocess calls."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'), \
             patch('subprocess.run') as mock_run:
            
            mock_run.return_value = Mock(returncode=0, stdout="")
            
            repo = GitRepository(temp_repo_path)
            
            # Test repository initialization
            repo.init_repository()
            
            # Verify git init was called
            init_calls = [call for call in mock_run.call_args_list 
                         if call[0][0][:2] == ["git", "init"]]
            assert len(init_calls) >= 1
    
    def test_git_status_mock_operations(self, temp_repo_path):
        """Test Git status operations with mocked responses."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'), \
             patch('subprocess.run') as mock_run:
            
            # Create .git directory to simulate initialized repo
            git_dir = temp_repo_path / ".git"
            git_dir.mkdir()
            
            # Mock Git status responses
            mock_run.side_effect = [
                Mock(stdout="", returncode=0),  # status --porcelain (clean)
                Mock(stdout="main", returncode=0),  # branch --show-current
                Mock(stdout="0\t0", returncode=0)  # rev-list (ahead/behind)
            ]
            
            repo = GitRepository(temp_repo_path)
            status = repo.get_status()
            
            assert status.is_clean is True
            assert status.current_branch == "main"
            assert status.ahead == 0
            assert status.behind == 0
    
    def test_git_commit_mock_operations(self, temp_repo_path):
        """Test Git commit operations with mocked responses."""
        with patch('maya.core.git_integration.GitLFS'), \
             patch('maya.core.git_integration.GitSparse'), \
             patch('maya.core.git_integration.GitSearchIndex'), \
             patch('maya.core.git_integration.GitPerformanceOptimizer'), \
             patch('subprocess.run') as mock_run:
            
            # Create .git directory to simulate initialized repo
            git_dir = temp_repo_path / ".git"
            git_dir.mkdir()
            
            # Mock Git commit responses
            mock_run.side_effect = [
                Mock(returncode=0),  # commit command
                Mock(stdout="abc123def456", returncode=0)  # rev-parse for hash
            ]
            
            repo = GitRepository(temp_repo_path)
            commit_hash = repo.commit("Test commit message")
            
            assert commit_hash == "abc123def456"
            
            # Verify commit command was called
            commit_calls = [call for call in mock_run.call_args_list 
                           if len(call[0][0]) > 1 and call[0][0][1] == "commit"]
            assert len(commit_calls) >= 1