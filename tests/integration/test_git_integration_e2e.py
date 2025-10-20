"""
End-to-end integration tests for Git-based local workflow.

This module provides comprehensive integration tests that verify complete
workflows from problem ingestion to web deployment using Git storage.
"""

import pytest
import tempfile
import shutil
import subprocess
from pathlib import Path
from datetime import datetime
from unittest.mock import patch, Mock

from maya.core.git_integration import GitRepository
from maya.core.git_problem_repository import GitProblemRepository
from maya.core.git_directory import GitDirectoryManager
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


class TestGitWorkflowIntegration:
    """Integration tests for complete Git-based workflows."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repo(self, temp_repo_path):
        """Create a real GitRepository instance for integration testing."""
        with patch('maya.core.git_integration.GitLFS') as mock_lfs, \
             patch('maya.core.git_integration.GitSparse') as mock_sparse, \
             patch('maya.core.git_integration.GitSearchIndex') as mock_search, \
             patch('maya.core.git_integration.GitPerformanceOptimizer') as mock_perf:
            
            # Configure mocks to behave like real components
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
    
    @pytest.fixture
    def sample_problem_record(self):
        """Create a sample ProblemRecord for testing."""
        return ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                exam_tags=["JEE", "NEET"],
                problem_text="A particle moves in a circular path of radius 2m with constant speed 4 m/s. Find the centripetal acceleration.",
                solution_text="Centripetal acceleration = v²/r = (4)²/2 = 8 m/s²",
                created_by="test_user",
                created_at=datetime(2024, 1, 1, 12, 0, 0)
            ),
            metadata=ProblemMetadata(
                subject=Subject.PHYSICS,
                chapter="Circular Motion",
                topics=["Centripetal Force", "Acceleration"],
                difficulty=3,
                tags=["mechanics", "circular", "kinematics"]
            ),
            concepts_used=["Newton's Laws", "Kinematics", "Circular Motion"],
            version=1
        )
    
    def test_complete_problem_lifecycle_workflow(self, git_repo, problem_repo, sample_problem_record, temp_repo_path):
        """Test complete problem lifecycle from creation to variants."""
        # Step 1: Initialize Git repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Verify repository structure was created
        assert (temp_repo_path / ".git").exists()
        assert (temp_repo_path / "canonical").exists()
        assert (temp_repo_path / "derived").exists()
        assert (temp_repo_path / "variants").exists()
        assert (temp_repo_path / ".maya").exists()
        
        # Step 2: Create canonical problem
        canonical_path = problem_repo.create_canonical_problem(sample_problem_record)
        
        # Verify canonical problem was created
        assert canonical_path.exists()
        assert (canonical_path / "metadata.yaml").exists()
        assert (canonical_path / "problem.tex").exists()
        assert (canonical_path / "solution.tex").exists()
        assert (canonical_path / "assets").exists()
        
        # Verify content
        metadata_content = (canonical_path / "metadata.yaml").read_text()
        assert "phy_001" in metadata_content
        assert "physics" in metadata_content
        
        problem_content = (canonical_path / "problem.tex").read_text()
        assert "circular path" in problem_content
        assert "centripetal acceleration" in problem_content
        
        # Step 3: Retrieve canonical problem
        retrieved_problem = problem_repo.get_canonical_problem("phy_001")
        assert retrieved_problem.problem_id == "phy_001"
        assert retrieved_problem.metadata.subject == Subject.PHYSICS
        
        # Step 4: Create derived problem (MCQ)
        mcq_payload = DerivedProblemPayload(
            stem="What is the centripetal acceleration of a particle moving in a circular path of radius 2m with speed 4 m/s?",
            solution="Using a = v²/r = (4)²/2 = 8 m/s²",
            options={
                "A": "4 m/s²",
                "B": "8 m/s²", 
                "C": "16 m/s²",
                "D": "2 m/s²"
            },
            metadata={"correct_answer": "B"}
        )
        
        derived_record = DerivedProblemRecord(
            derived_type=ProblemFormType.MCQ_SINGLE,
            status=DerivedProblemStatus.ACCEPTED,
            version=1,
            prompt_version="v2.1",
            payload=mcq_payload
        )
        
        derived_path = problem_repo.create_derived_problem("phy_001", derived_record)
        
        # Verify derived problem was created
        assert derived_path.exists()
        assert (derived_path / "parent.yaml").exists()
        assert (derived_path / "metadata.yaml").exists()
        assert (derived_path / "problem.tex").exists()
        assert (derived_path / "solution.tex").exists()
        
        # Verify parent relationship
        parent_content = (derived_path / "parent.yaml").read_text()
        assert "parent_id: phy_001" in parent_content
        assert "derived" in parent_content
        
        # Step 5: Create variant problem
        variant_data = {
            "problem_text": "A particle moves in a circular path of radius 3m with constant speed 6 m/s. Find the centripetal acceleration.",
            "solution": "Centripetal acceleration = v²/r = (6)²/3 = 12 m/s²",
            "generation_model": "gpt-4",
            "prompt_version": "v2.1"
        }
        
        variant_path = problem_repo.create_variant_problem(
            "phy_001", VariantStrategy.NUMERICAL, variant_data
        )
        
        # Verify variant problem was created
        assert variant_path.exists()
        assert (variant_path / "parent.yaml").exists()
        assert (variant_path / "metadata.yaml").exists()
        assert (variant_path / "problem.tex").exists()
        assert (variant_path / "solution.tex").exists()
        
        # Verify variant content
        variant_problem_content = (variant_path / "problem.tex").read_text()
        assert "radius 3m" in variant_problem_content
        assert "speed 6 m/s" in variant_problem_content
        
        # Step 6: List all problems
        canonical_problems = problem_repo.list_canonical_problems()
        assert len(canonical_problems) == 1
        assert canonical_problems[0].problem_id == "phy_001"
        
        derived_problems = problem_repo.list_derived_problems("phy_001")
        assert len(derived_problems) == 1
        assert derived_problems[0].derived_type == ProblemFormType.MCQ_SINGLE
        
        variant_problems = problem_repo.list_variant_problems("phy_001")
        assert len(variant_problems) == 1
        assert variant_problems[0]["strategy"] == VariantStrategy.NUMERICAL
    
    def test_git_operations_workflow(self, git_repo, problem_repo, sample_problem_record, temp_repo_path):
        """Test Git operations workflow with problem management."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create a problem
        problem_repo.create_canonical_problem(sample_problem_record)
        
        # Test Git status
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(stdout=" M canonical/phy_001/metadata.yaml\n?? canonical/phy_001/problem.tex", returncode=0),
                Mock(stdout="main", returncode=0),
                Mock(stdout="0\t0", returncode=0)
            ]
            
            status = git_repo.get_status()
            assert not status.is_clean
            assert len(status.modified) == 1
            assert len(status.untracked) == 1
        
        # Test adding files
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.add_files(["canonical/phy_001/"])
        
        # Test committing
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # commit
                Mock(stdout="abc123def456", returncode=0)  # rev-parse
            ]
            
            commit_hash = git_repo.commit("Add canonical problem phy_001")
            assert commit_hash == "abc123def456"
        
        # Test creating branch for derived problems
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.create_branch("feature/derived-problems", checkout=True)
        
        # Create derived problem on feature branch
        mcq_payload = DerivedProblemPayload(
            stem="Test MCQ question",
            options={"A": "Option A", "B": "Option B"},
            metadata={"correct_answer": "A"}
        )
        
        derived_record = DerivedProblemRecord(
            derived_type=ProblemFormType.MCQ_SINGLE,
            status=DerivedProblemStatus.DRAFT,
            version=1,
            prompt_version="v2.1",
            payload=mcq_payload
        )
        
        problem_repo.create_derived_problem("phy_001", derived_record)
        
        # Test merging branch
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("main")
            git_repo.merge_branch("feature/derived-problems")
    
    def test_collaboration_workflow(self, git_repo, problem_repo, temp_repo_path):
        """Test collaboration workflow with multiple contributors."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Simulate first contributor creating a problem
        problem1 = ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="First contributor's problem",
                created_by="contributor1@example.com"
            ),
            metadata=ProblemMetadata(subject=Subject.PHYSICS, difficulty=2),
            version=1
        )
        
        problem_repo.create_canonical_problem(problem1)
        
        # Commit first contributor's work
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="commit1", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_001/"])
            git_repo.commit("Add problem by contributor1", author="Contributor 1 <contributor1@example.com>")
        
        # Simulate second contributor creating another problem
        problem2 = ProblemRecord(
            problem_id="chem_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="Second contributor's problem",
                created_by="contributor2@example.com"
            ),
            metadata=ProblemMetadata(subject=Subject.MATH, difficulty=3),
            version=1
        )
        
        problem_repo.create_canonical_problem(problem2)
        
        # Commit second contributor's work
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="commit2", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/chem_001/"])
            git_repo.commit("Add problem by contributor2", author="Contributor 2 <contributor2@example.com>")
        
        # Test history shows both contributors
        with patch('subprocess.run') as mock_run:
            log_output = ("commit2|Contributor 2|contributor2@example.com|1640995200|Add problem by contributor2\n"
                         "canonical/chem_001/metadata.yaml\n"
                         "canonical/chem_001/problem.tex\n\n"
                         "commit1|Contributor 1|contributor1@example.com|1640995100|Add problem by contributor1\n"
                         "canonical/phy_001/metadata.yaml\n"
                         "canonical/phy_001/problem.tex")
            mock_run.return_value = Mock(stdout=log_output, returncode=0)
            
            history = git_repo.get_history()
            assert len(history) == 2
            assert history[0].author == "Contributor 2"
            assert history[1].author == "Contributor 1"
        
        # Verify both problems exist
        problems = problem_repo.list_canonical_problems()
        assert len(problems) == 2
        problem_ids = [p.problem_id for p in problems]
        assert "phy_001" in problem_ids
        assert "chem_001" in problem_ids
    
    def test_remote_synchronization_workflow(self, git_repo, problem_repo, sample_problem_record):
        """Test remote synchronization workflow."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Add remote
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.add_remote("origin", "https://github.com/user/maya-problems.git")
        
        # Create and commit a problem
        problem_repo.create_canonical_problem(sample_problem_record)
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="abc123", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_001/"])
            git_repo.commit("Add canonical problem phy_001")
        
        # Test push to remote
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.push("origin", "main")
        
        # Test pull from remote
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.pull("origin", "main")
        
        # Test getting remotes
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(
                stdout="origin\thttps://github.com/user/maya-problems.git (fetch)\n"
                       "origin\thttps://github.com/user/maya-problems.git (push)",
                returncode=0
            )
            
            remotes = git_repo.get_remotes()
            assert "origin" in remotes
            assert remotes["origin"] == "https://github.com/user/maya-problems.git"
    
    def test_error_handling_workflow(self, git_repo, problem_repo, sample_problem_record):
        """Test error handling in workflows."""
        # Test creating problem in non-initialized repository
        with pytest.raises(Exception):  # Should fail without proper Git setup
            problem_repo.create_canonical_problem(sample_problem_record)
        
        # Initialize repository properly
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Test creating derived problem without parent
        mcq_payload = DerivedProblemPayload(
            stem="Test question",
            options={"A": "Option A"},
            metadata={}
        )
        
        derived_record = DerivedProblemRecord(
            derived_type=ProblemFormType.MCQ_SINGLE,
            status=DerivedProblemStatus.DRAFT,
            version=1,
            prompt_version="v2.1",
            payload=mcq_payload
        )
        
        with pytest.raises(Exception):  # Should fail - parent doesn't exist
            problem_repo.create_derived_problem("nonexistent", derived_record)
        
        # Test Git operation failures
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(1, ["git", "commit"], stderr="nothing to commit")
            
            with pytest.raises(Exception):
                git_repo.commit("Empty commit")
    
    def test_repository_validation_workflow(self, git_repo, problem_repo, temp_repo_path):
        """Test repository validation workflow."""
        from maya.core.git_directory import GitDirectoryValidator
        
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create validator
        validator = GitDirectoryValidator(temp_repo_path)
        
        # Test initial validation (should pass)
        is_valid, errors = validator.validate_repository_structure()
        assert is_valid
        assert len(errors) == 0
        
        # Create some problems
        problem1 = ProblemRecord(
            problem_id="phy_001",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="Test problem 1"
            ),
            metadata=ProblemMetadata(subject=Subject.PHYSICS, difficulty=2),
            version=1
        )
        
        problem2 = ProblemRecord(
            problem_id="phy_002",
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                problem_text="Test problem 2"
            ),
            metadata=ProblemMetadata(subject=Subject.PHYSICS, difficulty=3),
            version=1
        )
        
        problem_repo.create_canonical_problem(problem1)
        problem_repo.create_canonical_problem(problem2)
        
        # Test problem directory validation
        with patch('maya.core.git_schemas.GitProblemValidator.validate_problem_directory') as mock_validate:
            mock_validate.return_value = (True, [])
            
            validation_results = validator.validate_problem_directories()
            assert len(validation_results) == 0  # No validation errors
        
        # Test finding orphaned problems (should be none)
        orphaned = validator.find_orphaned_problems()
        assert len(orphaned) == 0
        
        # Create an orphaned derived problem manually
        orphaned_dir = temp_repo_path / "derived" / "nonexistent_001_mcq_single"
        orphaned_dir.mkdir(parents=True)
        
        orphaned = validator.find_orphaned_problems()
        assert len(orphaned) == 1
        assert str(orphaned_dir) in orphaned
        
        # Test cleanup
        removed = validator.cleanup_empty_directories()
        # Should not remove the orphaned directory since it's not empty (it's a directory)
        
        # Remove the orphaned directory and test cleanup again
        shutil.rmtree(orphaned_dir)
        
        # Create an empty directory
        empty_dir = temp_repo_path / "canonical" / "empty"
        empty_dir.mkdir()
        
        removed = validator.cleanup_empty_directories()
        assert str(empty_dir) in removed
        assert not empty_dir.exists()


class TestGitWorkflowPerformance:
    """Performance-focused integration tests."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repo(self, temp_repo_path):
        """Create a GitRepository instance with performance optimizations."""
        with patch('maya.core.git_integration.GitLFS') as mock_lfs, \
             patch('maya.core.git_integration.GitSparse') as mock_sparse, \
             patch('maya.core.git_integration.GitSearchIndex') as mock_search, \
             patch('maya.core.git_integration.GitPerformanceOptimizer') as mock_perf:
            
            mock_lfs.return_value.is_lfs_available.return_value = False
            mock_sparse.return_value.get_sparse_status.return_value = {}
            mock_search.return_value.get_index_stats.return_value = {}
            mock_perf.return_value._apply_git_config_optimizations = Mock()
            
            repo = GitRepository(temp_repo_path)
            return repo
    
    def test_batch_problem_creation_performance(self, git_repo, temp_repo_path):
        """Test performance of creating multiple problems."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        problem_repo = GitProblemRepository(git_repo)
        
        # Create multiple problems
        num_problems = 10
        problems = []
        
        for i in range(num_problems):
            problem = ProblemRecord(
                problem_id=f"phy_{i:03d}",
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text=f"Test problem {i}",
                    created_by="test_user"
                ),
                metadata=ProblemMetadata(
                    subject=Subject.PHYSICS,
                    difficulty=2,
                    tags=[f"test_{i}"]
                ),
                version=1
            )
            problems.append(problem)
        
        # Measure creation time (in real scenario)
        import time
        start_time = time.time()
        
        for problem in problems:
            problem_repo.create_canonical_problem(problem)
        
        end_time = time.time()
        creation_time = end_time - start_time
        
        # Verify all problems were created
        canonical_dir = temp_repo_path / "canonical"
        created_problems = list(canonical_dir.iterdir())
        assert len(created_problems) == num_problems
        
        # Performance assertion (should be reasonable for 10 problems)
        assert creation_time < 5.0  # Should complete within 5 seconds
    
    def test_large_repository_operations(self, git_repo, temp_repo_path):
        """Test operations on repository with many problems."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        problem_repo = GitProblemRepository(git_repo)
        
        # Create a moderate number of problems for testing
        num_problems = 20
        
        for i in range(num_problems):
            problem = ProblemRecord(
                problem_id=f"phy_{i:03d}",
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text=f"Physics problem {i} about mechanics and motion",
                    solution_text=f"Solution for problem {i}"
                ),
                metadata=ProblemMetadata(
                    subject=Subject.PHYSICS,
                    chapter=f"Chapter {i % 5 + 1}",
                    topics=[f"Topic {i % 3 + 1}", "Mechanics"],
                    difficulty=i % 5 + 1,
                    tags=[f"tag_{i}", "physics", "mechanics"]
                ),
                version=1
            )
            problem_repo.create_canonical_problem(problem)
        
        # Test listing performance
        import time
        start_time = time.time()
        
        all_problems = problem_repo.list_canonical_problems()
        
        end_time = time.time()
        listing_time = end_time - start_time
        
        assert len(all_problems) == num_problems
        assert listing_time < 2.0  # Should list quickly
        
        # Test filtered listing performance
        start_time = time.time()
        
        physics_problems = problem_repo.list_canonical_problems(subject=Subject.PHYSICS)
        
        end_time = time.time()
        filtered_listing_time = end_time - start_time
        
        assert len(physics_problems) == num_problems
        assert filtered_listing_time < 2.0  # Should filter quickly
        
        # Test individual problem retrieval performance
        start_time = time.time()
        
        for i in range(0, num_problems, 5):  # Test every 5th problem
            problem = problem_repo.get_canonical_problem(f"phy_{i:03d}")
            assert problem.problem_id == f"phy_{i:03d}"
        
        end_time = time.time()
        retrieval_time = end_time - start_time
        
        assert retrieval_time < 1.0  # Should retrieve quickly