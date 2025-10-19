"""
Multi-user collaboration testing scenarios for Git-based local workflow.

This module provides comprehensive tests for collaboration scenarios including
multiple contributors, conflict resolution, branch management, and team workflows.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import patch, Mock
import subprocess

from maya.core.git_integration import (
    GitRepository,
    GitError,
    GitConflictError,
    GitNetworkError
)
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


class TestMultiUserCollaboration:
    """Test multi-user collaboration scenarios."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repo(self, temp_repo_path):
        """Create a GitRepository instance."""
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
    
    def create_user_problem(self, problem_id: str, user_email: str, subject: Subject = Subject.PHYSICS) -> ProblemRecord:
        """Create a problem record for a specific user."""
        return ProblemRecord(
            problem_id=problem_id,
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                exam_tags=["JEE", "NEET"],
                problem_text=f"Problem created by {user_email}: {problem_id}",
                solution_text=f"Solution by {user_email} for {problem_id}",
                created_by=user_email,
                created_at=datetime.now()
            ),
            metadata=ProblemMetadata(
                subject=subject,
                chapter=f"Chapter by {user_email.split('@')[0]}",
                topics=[f"Topic {problem_id}", "Collaboration"],
                difficulty=3,
                tags=["collaboration", "multi-user", subject.value]
            ),
            concepts_used=["Teamwork", "Version Control"],
            version=1
        )
    
    def test_sequential_collaboration_workflow(self, git_repo, problem_repo, temp_repo_path):
        """Test sequential collaboration where users work one after another."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # User 1 creates initial problems
        user1_email = "alice@example.com"
        user1_problems = []
        
        for i in range(3):
            problem_id = f"phy_{i:03d}"
            problem = self.create_user_problem(problem_id, user1_email)
            problem_repo.create_canonical_problem(problem)
            user1_problems.append(problem_id)
        
        # User 1 commits their work
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="commit1", returncode=0)  # rev-parse
            ]
            
            # Create .git directory to make it a valid git repo
            git_repo.git_dir.mkdir()
            git_repo.add_files(["canonical/"])
            commit1 = git_repo.commit("Add initial physics problems", author=f"Alice <{user1_email}>")
            assert commit1 == "commit1"
        
        # User 2 pulls and adds more problems
        user2_email = "bob@example.com"
        user2_problems = []
        
        # Simulate pull (in real scenario, this would bring in remote changes)
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.pull()
        
        for i in range(3, 6):
            problem_id = f"mat_{i:03d}"
            problem = self.create_user_problem(problem_id, user2_email, Subject.MATH)
            problem_repo.create_canonical_problem(problem)
            user2_problems.append(problem_id)
        
        # User 2 commits their work
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="commit2", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/mat_*"])
            commit2 = git_repo.commit("Add math problems", author=f"Bob <{user2_email}>")
            assert commit2 == "commit2"
        
        # User 3 adds derived problems
        user3_email = "charlie@example.com"
        
        # Create derived problems from User 1's work
        for problem_id in user1_problems[:2]:  # Derive from first 2 problems
            payload = DerivedProblemPayload(
                stem=f"MCQ derived from {problem_id} by {user3_email}",
                solution=f"Solution by {user3_email}",
                options={
                    "A": "Option A",
                    "B": "Option B",
                    "C": "Option C", 
                    "D": "Option D"
                },
                metadata={"derived_by": user3_email}
            )
            
            derived_record = DerivedProblemRecord(
                derived_type=ProblemFormType.MCQ_SINGLE,
                status=DerivedProblemStatus.ACCEPTED,
                version=1,
                prompt_version="v2.1",
                payload=payload
            )
            
            problem_repo.create_derived_problem(problem_id, derived_record)
        
        # User 3 commits derived problems
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="commit3", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["derived/"])
            commit3 = git_repo.commit("Add derived MCQ problems", author=f"Charlie <{user3_email}>")
            assert commit3 == "commit3"
        
        # Verify all work is present
        all_canonical = problem_repo.list_canonical_problems()
        assert len(all_canonical) == 6  # 3 physics + 3 math
        
        physics_problems = problem_repo.list_canonical_problems(subject=Subject.PHYSICS)
        math_problems = problem_repo.list_canonical_problems(subject=Subject.MATH)
        assert len(physics_problems) == 3
        assert len(math_problems) == 3
        
        # Check derived problems
        for problem_id in user1_problems[:2]:
            derived_problems = problem_repo.list_derived_problems(problem_id)
            assert len(derived_problems) == 1
            assert derived_problems[0].derived_type == ProblemFormType.MCQ_SINGLE
        
        # Verify commit history
        with patch('subprocess.run') as mock_run:
            log_output = ("commit3|Charlie|charlie@example.com|1640995300|Add derived MCQ problems\n"
                         "derived/phy_000_mcq_single/metadata.yaml\n\n"
                         "commit2|Bob|bob@example.com|1640995200|Add math problems\n"
                         "canonical/mat_003/metadata.yaml\n\n"
                         "commit1|Alice|alice@example.com|1640995100|Add initial physics problems\n"
                         "canonical/phy_000/metadata.yaml")
            mock_run.return_value = Mock(stdout=log_output, returncode=0)
            
            history = git_repo.get_history(limit=3)
            assert len(history) == 3
            assert history[0].author == "Charlie"
            assert history[1].author == "Bob"
            assert history[2].author == "Alice"
    
    def test_parallel_collaboration_with_branches(self, git_repo, problem_repo, temp_repo_path):
        """Test parallel collaboration using feature branches."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create initial commit on main
        initial_problem = self.create_user_problem("phy_000", "admin@example.com")
        problem_repo.create_canonical_problem(initial_problem)
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="initial_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_000/"])
            git_repo.commit("Initial commit", author="Admin <admin@example.com>")
        
        # User 1 creates feature branch for physics problems
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.create_branch("feature/physics-problems", checkout=True)
        
        # User 1 adds physics problems
        user1_email = "alice@example.com"
        for i in range(1, 4):
            problem_id = f"phy_{i:03d}"
            problem = self.create_user_problem(problem_id, user1_email)
            problem_repo.create_canonical_problem(problem)
        
        # User 1 commits on feature branch
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="physics_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_*"])
            git_repo.commit("Add physics problems", author=f"Alice <{user1_email}>")
        
        # Switch back to main for User 2
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("main")
        
        # User 2 creates feature branch for chemistry problems
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.create_branch("feature/chemistry-problems", checkout=True)
        
        # User 2 adds chemistry problems
        user2_email = "bob@example.com"
        for i in range(1, 4):
            problem_id = f"mat_{i:03d}"
            problem = self.create_user_problem(problem_id, user2_email, Subject.MATH)
            problem_repo.create_canonical_problem(problem)
        
        # User 2 commits on feature branch
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="chemistry_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/chem_*"])
            git_repo.commit("Add chemistry problems", author=f"Bob <{user2_email}>")
        
        # Merge both feature branches to main
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            
            # Switch to main
            git_repo.checkout_branch("main")
            
            # Merge physics branch
            git_repo.merge_branch("feature/physics-problems")
            
            # Merge chemistry branch
            git_repo.merge_branch("feature/chemistry-problems")
        
        # Verify all problems are present after merges
        all_problems = problem_repo.list_canonical_problems()
        assert len(all_problems) == 7  # 1 initial + 3 physics + 3 chemistry
        
        physics_problems = problem_repo.list_canonical_problems(subject=Subject.PHYSICS)
        math_problems = problem_repo.list_canonical_problems(subject=Subject.MATH)
        assert len(physics_problems) == 4  # Including initial
        assert len(math_problems) == 3
        
        # Clean up feature branches
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.delete_branch("feature/physics-problems")
            git_repo.delete_branch("feature/chemistry-problems")
    
    def test_conflict_resolution_scenarios(self, git_repo, problem_repo, temp_repo_path):
        """Test conflict resolution in collaboration scenarios."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create initial problem
        initial_problem = self.create_user_problem("phy_001", "admin@example.com")
        problem_repo.create_canonical_problem(initial_problem)
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="initial", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_001/"])
            git_repo.commit("Initial problem", author="Admin <admin@example.com>")
        
        # User 1 creates feature branch and modifies problem
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.create_branch("feature/user1-updates", checkout=True)
        
        # User 1 modifies the problem
        problem_dir = temp_repo_path / "canonical" / "phy_001"
        problem_tex = problem_dir / "problem.tex"
        problem_tex.write_text("Modified by User 1: Updated problem content with new approach")
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="user1_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_001/problem.tex"])
            git_repo.commit("Update problem approach", author="User1 <user1@example.com>")
        
        # Switch to main for User 2
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("main")
        
        # User 2 creates feature branch and modifies same problem differently
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.create_branch("feature/user2-updates", checkout=True)
        
        # User 2 modifies the same file differently
        problem_tex.write_text("Modified by User 2: Enhanced problem with additional context")
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="user2_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_001/problem.tex"])
            git_repo.commit("Enhance problem context", author="User2 <user2@example.com>")
        
        # Switch to main and merge User 1's changes first
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("main")
            git_repo.merge_branch("feature/user1-updates")
        
        # Try to merge User 2's changes - this should cause a conflict
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "merge"], 
                stderr="CONFLICT (content): Merge conflict in canonical/phy_001/problem.tex"
            )
            
            with pytest.raises(GitConflictError) as exc_info:
                git_repo.merge_branch("feature/user2-updates")
            
            assert "merge conflict" in str(exc_info.value).lower()
        
        # Simulate conflict resolution by manually resolving the file
        resolved_content = "Resolved: Combined approach with enhanced context from both users"
        problem_tex.write_text(resolved_content)
        
        # Complete the merge after resolution
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add resolved file
                Mock(returncode=0),  # commit merge
                Mock(stdout="merge_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_001/problem.tex"])
            git_repo.commit("Resolve merge conflict in phy_001", author="Resolver <resolver@example.com>")
        
        # Verify the resolved content
        assert problem_tex.read_text() == resolved_content
        
        # Verify problem can still be retrieved
        resolved_problem = problem_repo.get_canonical_problem("phy_001")
        assert resolved_problem.problem_id == "phy_001"
    
    def test_remote_collaboration_workflow(self, git_repo, problem_repo, temp_repo_path):
        """Test collaboration with remote repository operations."""
        # Initialize repository with remote
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
            git_repo.add_remote("origin", "https://github.com/team/maya-problems.git")
        
        # Create initial problems
        for i in range(2):
            problem_id = f"phy_{i:03d}"
            problem = self.create_user_problem(problem_id, "local@example.com")
            problem_repo.create_canonical_problem(problem)
        
        # Commit local changes
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="local_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/"])
            git_repo.commit("Add local problems", author="Local User <local@example.com>")
        
        # Simulate pulling remote changes (other user's work)
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.pull("origin", "main")
        
        # Simulate that remote had additional problems (create them locally to simulate)
        remote_problem = self.create_user_problem("mat_001", "remote@example.com", Subject.MATH)
        problem_repo.create_canonical_problem(remote_problem)
        
        # Push local changes to remote
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.push("origin", "main")
        
        # Test network error handling
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "push"], stderr="fatal: unable to access 'https://github.com/team/maya-problems.git/': Could not resolve host"
            )
            
            with pytest.raises(GitNetworkError) as exc_info:
                git_repo.push("origin", "main")
            
            assert "network error" in str(exc_info.value).lower()
        
        # Test successful sync operation
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # pull
                Mock(returncode=0)   # push
            ]
            
            git_repo.pull("origin", "main")
            git_repo.push("origin", "main")
        
        # Verify all problems are present
        all_problems = problem_repo.list_canonical_problems()
        assert len(all_problems) == 3  # 2 local + 1 remote
    
    def test_team_workflow_with_reviews(self, git_repo, problem_repo, temp_repo_path):
        """Test team workflow with review process using branches."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Content creator creates problems on feature branch
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.create_branch("feature/new-physics-set", checkout=True)
        
        creator_email = "creator@example.com"
        created_problems = []
        
        for i in range(3):
            problem_id = f"phy_review_{i:03d}"
            problem = self.create_user_problem(problem_id, creator_email)
            problem_repo.create_canonical_problem(problem)
            created_problems.append(problem_id)
        
        # Creator commits their work
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="creator_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_review_*"])
            git_repo.commit("Add new physics problem set for review", author=f"Creator <{creator_email}>")
        
        # Reviewer checks out the feature branch
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("feature/new-physics-set")
        
        # Reviewer can access and review the problems
        for problem_id in created_problems:
            problem = problem_repo.get_canonical_problem(problem_id)
            assert problem.problem_id == problem_id
            assert problem.original_form.created_by == creator_email
        
        # Reviewer makes suggestions by modifying problems
        reviewer_email = "reviewer@example.com"
        
        # Modify one problem based on review
        problem_dir = temp_repo_path / "canonical" / "phy_review_001"
        problem_tex = problem_dir / "problem.tex"
        original_content = problem_tex.read_text()
        reviewed_content = original_content + "\n% Reviewer note: Added clarity to problem statement"
        problem_tex.write_text(reviewed_content)
        
        # Reviewer commits suggestions
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="reviewer_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/phy_review_001/problem.tex"])
            git_repo.commit("Review: Add clarity to problem statement", author=f"Reviewer <{reviewer_email}>")
        
        # After review approval, merge to main
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("main")
            git_repo.merge_branch("feature/new-physics-set")
        
        # Verify problems are now in main branch
        all_problems = problem_repo.list_canonical_problems()
        assert len(all_problems) == 3
        
        # Verify reviewer's changes are included
        reviewed_problem_tex = temp_repo_path / "canonical" / "phy_review_001" / "problem.tex"
        assert "Reviewer note" in reviewed_problem_tex.read_text()
        
        # Clean up feature branch
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.delete_branch("feature/new-physics-set")
    
    def test_concurrent_derived_problem_creation(self, git_repo, problem_repo, temp_repo_path):
        """Test concurrent creation of derived problems by multiple users."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create canonical problems
        canonical_problems = []
        for i in range(2):
            problem_id = f"phy_{i:03d}"
            problem = self.create_user_problem(problem_id, "admin@example.com")
            problem_repo.create_canonical_problem(problem)
            canonical_problems.append(problem_id)
        
        # Commit canonical problems
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="canonical_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["canonical/"])
            git_repo.commit("Add canonical problems", author="Admin <admin@example.com>")
        
        # User 1 creates MCQ derived problems
        user1_email = "mcq_creator@example.com"
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.create_branch("feature/mcq-problems", checkout=True)
        
        for problem_id in canonical_problems:
            payload = DerivedProblemPayload(
                stem=f"MCQ version of {problem_id} by {user1_email}",
                solution=f"MCQ solution by {user1_email}",
                options={
                    "A": "Option A",
                    "B": "Option B",
                    "C": "Option C",
                    "D": "Option D"
                },
                metadata={"created_by": user1_email}
            )
            
            derived_record = DerivedProblemRecord(
                derived_type=ProblemFormType.MCQ_SINGLE,
                status=DerivedProblemStatus.DRAFT,
                version=1,
                prompt_version="v2.1",
                payload=payload
            )
            
            problem_repo.create_derived_problem(problem_id, derived_record)
        
        # User 1 commits MCQ problems
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="mcq_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["derived/*mcq_single*"])
            git_repo.commit("Add MCQ derived problems", author=f"MCQ Creator <{user1_email}>")
        
        # User 2 creates integer derived problems (from main branch)
        user2_email = "integer_creator@example.com"
        
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("main")
            git_repo.create_branch("feature/integer-problems", checkout=True)
        
        for problem_id in canonical_problems:
            payload = DerivedProblemPayload(
                stem=f"Integer version of {problem_id} by {user2_email}",
                solution=f"Integer solution by {user2_email}",
                metadata={"created_by": user2_email, "answer_type": "integer"}
            )
            
            derived_record = DerivedProblemRecord(
                derived_type=ProblemFormType.INTEGER,
                status=DerivedProblemStatus.DRAFT,
                version=1,
                prompt_version="v2.1",
                payload=payload
            )
            
            problem_repo.create_derived_problem(problem_id, derived_record)
        
        # User 2 commits integer problems
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="integer_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["derived/*integer*"])
            git_repo.commit("Add integer derived problems", author=f"Integer Creator <{user2_email}>")
        
        # Merge both feature branches
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            
            git_repo.checkout_branch("main")
            git_repo.merge_branch("feature/mcq-problems")
            git_repo.merge_branch("feature/integer-problems")
        
        # Verify all derived problems are present
        for problem_id in canonical_problems:
            derived_problems = problem_repo.list_derived_problems(problem_id)
            assert len(derived_problems) == 2  # MCQ + Integer
            
            derived_types = [p.derived_type for p in derived_problems]
            assert ProblemFormType.MCQ_SINGLE in derived_types
            assert ProblemFormType.INTEGER in derived_types
        
        # Clean up branches
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.delete_branch("feature/mcq-problems")
            git_repo.delete_branch("feature/integer-problems")
    
    def test_large_team_collaboration(self, git_repo, problem_repo, temp_repo_path):
        """Test collaboration with a larger team (5+ contributors)."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Define team members with their specializations
        team_members = [
            ("alice@example.com", Subject.PHYSICS, "physics"),
            ("bob@example.com", Subject.MATH, "math"),
            ("charlie@example.com", Subject.BIOLOGY, "biology"),
            ("diana@example.com", Subject.BIOLOGY, "biology"),
            ("eve@example.com", Subject.PHYSICS, "advanced-physics")
        ]
        
        created_problems = {}
        
        # Each team member works on their specialty
        for email, subject, branch_name in team_members:
            # Create feature branch
            with patch('subprocess.run') as mock_run:
                mock_run.return_value = Mock(returncode=0)
                git_repo.create_branch(f"feature/{branch_name}", checkout=True)
            
            # Create problems for this subject
            member_problems = []
            for i in range(2):  # 2 problems per member
                problem_id = f"{subject.value[:3]}_{email.split('@')[0]}_{i:03d}"
                problem = self.create_user_problem(problem_id, email, subject)
                problem_repo.create_canonical_problem(problem)
                member_problems.append(problem_id)
            
            created_problems[email] = member_problems
            
            # Commit member's work
            with patch('subprocess.run') as mock_run:
                mock_run.side_effect = [
                    Mock(returncode=0),  # add
                    Mock(returncode=0),  # commit
                    Mock(stdout=f"{branch_name}_commit", returncode=0)  # rev-parse
                ]
                
                git_repo.add_files([f"canonical/{subject.value[:3]}_{email.split('@')[0]}_*"])
                git_repo.commit(f"Add {subject.value} problems", author=f"{email.split('@')[0].title()} <{email}>")
        
        # Merge all feature branches to main
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("main")
            
            for _, _, branch_name in team_members:
                git_repo.merge_branch(f"feature/{branch_name}")
        
        # Verify all problems are present
        all_problems = problem_repo.list_canonical_problems()
        total_expected = len(team_members) * 2  # 2 problems per member
        assert len(all_problems) == total_expected
        
        # Verify problems by subject
        for email, subject, _ in team_members:
            subject_problems = problem_repo.list_canonical_problems(subject=subject)
            # Count problems for this subject (some subjects may have multiple contributors)
            expected_count = sum(1 for e, s, _ in team_members if s == subject) * 2
            assert len(subject_problems) == expected_count
        
        # Test team-wide operations
        # Create a summary commit with all team contributions
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="team_summary", returncode=0)  # rev-parse
            ]
            
            # Create a team summary file
            summary_file = temp_repo_path / "TEAM_CONTRIBUTIONS.md"
            summary_content = "# Team Contributions\n\n"
            for email, subject, _ in team_members:
                summary_content += f"- {email}: {len(created_problems[email])} {subject.value} problems\n"
            summary_file.write_text(summary_content)
            
            git_repo.add_files(["TEAM_CONTRIBUTIONS.md"])
            git_repo.commit("Add team contributions summary", author="Team Lead <lead@example.com>")
        
        # Clean up all feature branches
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            for _, _, branch_name in team_members:
                git_repo.delete_branch(f"feature/{branch_name}")
        
        # Verify final state
        final_problems = problem_repo.list_canonical_problems()
        assert len(final_problems) == total_expected
        assert summary_file.exists()
        
        # Test history shows all contributors
        with patch('subprocess.run') as mock_run:
            # Mock history with all team members
            log_entries = []
            for i, (email, subject, branch_name) in enumerate(reversed(team_members)):
                name = email.split('@')[0].title()
                log_entries.append(f"commit{i}|{name}|{email}|164099{5100+i*10}|Add {subject.value} problems")
                log_entries.append(f"canonical/{subject.value[:3]}_{email.split('@')[0]}_000/metadata.yaml")
                if i < len(team_members) - 1:
                    log_entries.append("")
            
            log_output = "\n".join(log_entries)
            mock_run.return_value = Mock(stdout=log_output, returncode=0)
            
            history = git_repo.get_history(limit=len(team_members))
            assert len(history) == len(team_members)
            
            # Verify all team members appear in history
            contributors = [commit.email for commit in history]
            expected_emails = [email for email, _, _ in team_members]
            for email in expected_emails:
                assert email in contributors


class TestCollaborationErrorHandling:
    """Test error handling in collaboration scenarios."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create a temporary directory for testing."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def git_repo(self, temp_repo_path):
        """Create a GitRepository instance."""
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
    
    def test_permission_errors_in_collaboration(self, git_repo, temp_repo_path):
        """Test handling of permission errors during collaboration."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Test permission error during push
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "push"], stderr="Permission denied (publickey)"
            )
            
            with pytest.raises(GitError) as exc_info:
                git_repo.push("origin", "main")
            
            assert "permission" in str(exc_info.value).lower() or "git command failed" in str(exc_info.value).lower()
        
        # Test permission error during pull
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "pull"], stderr="access denied"
            )
            
            with pytest.raises(GitError) as exc_info:
                git_repo.pull("origin", "main")
            
            assert "permission" in str(exc_info.value).lower() or "access denied" in str(exc_info.value).lower()
    
    def test_network_errors_in_collaboration(self, git_repo):
        """Test handling of network errors during collaboration."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Test network timeout during push
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "push"], stderr="fatal: unable to connect to github.com: Network is unreachable"
            )
            
            with pytest.raises(GitNetworkError) as exc_info:
                git_repo.push("origin", "main")
            
            assert "network error" in str(exc_info.value).lower()
        
        # Test DNS resolution error during pull
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "pull"], stderr="Could not resolve host: github.com"
            )
            
            with pytest.raises(GitNetworkError) as exc_info:
                git_repo.pull("origin", "main")
            
            assert "network error" in str(exc_info.value).lower()
    
    def test_merge_conflict_recovery(self, git_repo, temp_repo_path):
        """Test recovery from merge conflicts in collaboration."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create initial file
        test_file = temp_repo_path / "test_file.txt"
        test_file.write_text("Original content")
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="initial", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["test_file.txt"])
            git_repo.commit("Initial commit", author="Admin <admin@example.com>")
        
        # Create conflicting branches
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.create_branch("branch1", checkout=True)
        
        test_file.write_text("Modified by branch1")
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="branch1_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["test_file.txt"])
            git_repo.commit("Modify in branch1", author="User1 <user1@example.com>")
        
        # Switch to main and create conflicting change
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            git_repo.checkout_branch("main")
        
        test_file.write_text("Modified by main")
        
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add
                Mock(returncode=0),  # commit
                Mock(stdout="main_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["test_file.txt"])
            git_repo.commit("Modify in main", author="User2 <user2@example.com>")
        
        # Attempt merge - should fail with conflict
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "merge"], stderr="CONFLICT (content): Merge conflict in test_file.txt"
            )
            
            with pytest.raises(GitConflictError):
                git_repo.merge_branch("branch1")
        
        # Resolve conflict
        test_file.write_text("Resolved: Combined changes from both branches")
        
        # Complete merge resolution
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # add resolved file
                Mock(returncode=0),  # commit merge
                Mock(stdout="merge_commit", returncode=0)  # rev-parse
            ]
            
            git_repo.add_files(["test_file.txt"])
            git_repo.commit("Resolve merge conflict", author="Resolver <resolver@example.com>")
        
        # Verify resolution
        assert "Resolved: Combined changes" in test_file.read_text()
    
    def test_concurrent_access_errors(self, git_repo, temp_repo_path):
        """Test handling of concurrent access errors."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Test file lock error
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "commit"], stderr="fatal: Unable to create '.git/index.lock': File exists"
            )
            
            with pytest.raises(GitError) as exc_info:
                git_repo.commit("Test commit")
            
            assert "git command failed" in str(exc_info.value).lower()
        
        # Test repository busy error
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = subprocess.CalledProcessError(
                1, ["git", "merge"], stderr="fatal: Another git process seems to be running in this repository"
            )
            
            with pytest.raises(GitError) as exc_info:
                git_repo.merge_branch("test-branch")
            
            assert "git command failed" in str(exc_info.value).lower()