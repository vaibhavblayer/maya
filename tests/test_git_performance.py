"""
Performance tests for Git-based local workflow with large repositories.

This module provides performance tests that verify Git operations remain
efficient with large numbers of problems and files.
"""

import pytest
import tempfile
import shutil
import time
import threading
from pathlib import Path
from datetime import datetime
from unittest.mock import patch, Mock
from concurrent.futures import ThreadPoolExecutor, as_completed

from maya.core.git_integration import GitRepository
from maya.core.git_problem_repository import GitProblemRepository
from maya.core.git_directory import GitDirectoryManager, GitDirectoryValidator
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


class TestGitPerformanceLarge:
    """Performance tests for large Git repositories."""
    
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
    
    def create_test_problem(self, problem_id: str, subject: Subject = Subject.PHYSICS) -> ProblemRecord:
        """Create a test problem record."""
        return ProblemRecord(
            problem_id=problem_id,
            original_form=OriginalProblemForm(
                type=ProblemFormType.SUBJECTIVE,
                exam_tags=["JEE", "NEET"],
                problem_text=f"Test problem {problem_id} with detailed mathematical content and equations. "
                            f"This problem involves complex calculations and multiple steps. "
                            f"Students need to apply various physics concepts to solve this problem.",
                solution_text=f"Detailed solution for problem {problem_id}. "
                            f"Step 1: Analyze the given data. "
                            f"Step 2: Apply relevant formulas. "
                            f"Step 3: Perform calculations. "
                            f"Step 4: Verify the result.",
                created_by=f"user_{problem_id.split('_')[1]}@example.com",
                created_at=datetime.now()
            ),
            metadata=ProblemMetadata(
                subject=subject,
                chapter=f"Chapter {int(problem_id.split('_')[1]) % 10 + 1}",
                topics=[f"Topic {int(problem_id.split('_')[1]) % 5 + 1}", "Advanced Concepts"],
                difficulty=int(problem_id.split('_')[1]) % 3 + 1,
                tags=[f"tag_{int(problem_id.split('_')[1]) % 3}", "performance_test", subject.value]
            ),
            concepts_used=[f"Concept {int(problem_id.split('_')[1]) % 4 + 1}", "Mathematical Analysis"],
            version=1
        )
    
    @pytest.mark.performance
    def test_large_repository_creation_performance(self, git_repo, problem_repo, temp_repo_path):
        """Test performance of creating a large repository with many problems."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Test parameters
        num_problems = 100  # Reduced for CI/testing, can be increased for real performance testing
        subjects = [Subject.PHYSICS, Subject.MATH, Subject.BIOLOGY]
        
        # Measure creation time
        start_time = time.time()
        
        created_problems = []
        for i in range(num_problems):
            subject = subjects[i % len(subjects)]
            problem_id = f"{subject.value[:3]}_{i:03d}"
            problem = self.create_test_problem(problem_id, subject)
            
            problem_repo.create_canonical_problem(problem)
            created_problems.append(problem_id)
        
        creation_time = time.time() - start_time
        
        # Verify all problems were created
        canonical_dir = temp_repo_path / "canonical"
        created_dirs = list(canonical_dir.iterdir())
        assert len(created_dirs) == num_problems
        
        # Performance assertions
        avg_time_per_problem = creation_time / num_problems
        assert avg_time_per_problem < 0.1  # Should create each problem in less than 100ms
        assert creation_time < 10.0  # Total time should be reasonable
        
        print(f"Created {num_problems} problems in {creation_time:.2f}s "
              f"(avg: {avg_time_per_problem:.3f}s per problem)")
    
    @pytest.mark.performance
    def test_large_repository_listing_performance(self, git_repo, problem_repo, temp_repo_path):
        """Test performance of listing problems in a large repository."""
        # Initialize repository and create problems
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        num_problems = 50  # Reduced for testing
        subjects = [Subject.PHYSICS, Subject.MATH, Subject.BIOLOGY]
        
        # Create problems
        for i in range(num_problems):
            subject = subjects[i % len(subjects)]
            problem_id = f"{subject.value[:3]}_{i:03d}"
            problem = self.create_test_problem(problem_id, subject)
            problem_repo.create_canonical_problem(problem)
        
        # Test listing all problems
        start_time = time.time()
        all_problems = problem_repo.list_canonical_problems()
        listing_time = time.time() - start_time
        
        assert len(all_problems) == num_problems
        assert listing_time < 2.0  # Should list all problems quickly
        
        # Test filtered listing
        start_time = time.time()
        physics_problems = problem_repo.list_canonical_problems(subject=Subject.PHYSICS)
        filtered_listing_time = time.time() - start_time
        
        expected_physics_count = sum(1 for i in range(num_problems) if subjects[i % len(subjects)] == Subject.PHYSICS)
        assert len(physics_problems) == expected_physics_count
        assert filtered_listing_time < 2.0  # Should filter quickly
        
        # Test listing with limit
        start_time = time.time()
        limited_problems = problem_repo.list_canonical_problems(limit=10)
        limited_listing_time = time.time() - start_time
        
        assert len(limited_problems) == 10
        assert limited_listing_time < 1.0  # Should be even faster with limit
        
        print(f"Listed {num_problems} problems in {listing_time:.3f}s, "
              f"filtered in {filtered_listing_time:.3f}s, "
              f"limited in {limited_listing_time:.3f}s")
    
    @pytest.mark.performance
    def test_large_repository_retrieval_performance(self, git_repo, problem_repo, temp_repo_path):
        """Test performance of retrieving individual problems from large repository."""
        # Initialize repository and create problems
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        num_problems = 30  # Reduced for testing
        problem_ids = []
        
        # Create problems
        for i in range(num_problems):
            problem_id = f"phy_{i:03d}"
            problem = self.create_test_problem(problem_id)
            problem_repo.create_canonical_problem(problem)
            problem_ids.append(problem_id)
        
        # Test random access performance
        import random
        test_ids = random.sample(problem_ids, min(10, len(problem_ids)))
        
        start_time = time.time()
        retrieved_problems = []
        
        for problem_id in test_ids:
            problem = problem_repo.get_canonical_problem(problem_id)
            retrieved_problems.append(problem)
        
        retrieval_time = time.time() - start_time
        
        assert len(retrieved_problems) == len(test_ids)
        avg_retrieval_time = retrieval_time / len(test_ids)
        assert avg_retrieval_time < 0.05  # Should retrieve each problem in less than 50ms
        
        print(f"Retrieved {len(test_ids)} problems in {retrieval_time:.3f}s "
              f"(avg: {avg_retrieval_time:.3f}s per problem)")
    
    @pytest.mark.performance
    def test_derived_problems_performance(self, git_repo, problem_repo, temp_repo_path):
        """Test performance of creating and managing derived problems."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create canonical problems
        num_canonical = 20
        canonical_ids = []
        
        for i in range(num_canonical):
            problem_id = f"phy_{i:03d}"
            problem = self.create_test_problem(problem_id)
            problem_repo.create_canonical_problem(problem)
            canonical_ids.append(problem_id)
        
        # Create derived problems
        derived_types = [ProblemFormType.MCQ_SINGLE, ProblemFormType.INTEGER, ProblemFormType.SUBJECTIVE]
        
        start_time = time.time()
        created_derived = 0
        
        for canonical_id in canonical_ids:
            for derived_type in derived_types:
                payload = DerivedProblemPayload(
                    stem=f"Derived {derived_type.value} question from {canonical_id}",
                    solution=f"Solution for derived {derived_type.value}",
                    metadata={"parent": canonical_id}
                )
                
                if derived_type == ProblemFormType.MCQ_SINGLE:
                    payload.options = {
                        "A": "Option A",
                        "B": "Option B", 
                        "C": "Option C",
                        "D": "Option D"
                    }
                
                derived_record = DerivedProblemRecord(
                    derived_type=derived_type,
                    status=DerivedProblemStatus.ACCEPTED,
                    version=1,
                    prompt_version="v2.1",
                    payload=payload
                )
                
                problem_repo.create_derived_problem(canonical_id, derived_record)
                created_derived += 1
        
        derived_creation_time = time.time() - start_time
        
        # Test listing derived problems
        start_time = time.time()
        
        total_derived = 0
        for canonical_id in canonical_ids:
            derived_problems = problem_repo.list_derived_problems(canonical_id)
            total_derived += len(derived_problems)
        
        derived_listing_time = time.time() - start_time
        
        assert total_derived == created_derived
        assert derived_creation_time < 10.0  # Should create derived problems reasonably quickly
        assert derived_listing_time < 2.0  # Should list derived problems quickly
        
        print(f"Created {created_derived} derived problems in {derived_creation_time:.2f}s, "
              f"listed in {derived_listing_time:.3f}s")
    
    @pytest.mark.performance
    def test_variant_problems_performance(self, git_repo, problem_repo, temp_repo_path):
        """Test performance of creating and managing variant problems."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create canonical problems
        num_canonical = 10
        canonical_ids = []
        
        for i in range(num_canonical):
            problem_id = f"phy_{i:03d}"
            problem = self.create_test_problem(problem_id)
            problem_repo.create_canonical_problem(problem)
            canonical_ids.append(problem_id)
        
        # Create variant problems
        strategies = [VariantStrategy.NUMERICAL, VariantStrategy.CONCEPTUAL, VariantStrategy.CONTEXT]
        variants_per_problem = 3
        
        start_time = time.time()
        created_variants = 0
        
        for canonical_id in canonical_ids:
            for i in range(variants_per_problem):
                strategy = strategies[i % len(strategies)]
                variant_data = {
                    "problem_text": f"Variant {i+1} of {canonical_id} using {strategy.value} strategy",
                    "solution": f"Solution for variant {i+1}",
                    "generation_model": "gpt-4",
                    "prompt_version": "v2.1"
                }
                
                problem_repo.create_variant_problem(canonical_id, strategy, variant_data)
                created_variants += 1
        
        variant_creation_time = time.time() - start_time
        
        # Test listing variant problems
        start_time = time.time()
        
        total_variants = 0
        for canonical_id in canonical_ids:
            variant_problems = problem_repo.list_variant_problems(canonical_id)
            total_variants += len(variant_problems)
        
        variant_listing_time = time.time() - start_time
        
        assert total_variants == created_variants
        assert variant_creation_time < 5.0  # Should create variants reasonably quickly
        assert variant_listing_time < 1.0  # Should list variants quickly
        
        print(f"Created {created_variants} variant problems in {variant_creation_time:.2f}s, "
              f"listed in {variant_listing_time:.3f}s")
    
    @pytest.mark.performance
    def test_git_operations_performance(self, git_repo, temp_repo_path):
        """Test performance of Git operations with many files."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create many files to simulate large repository
        num_files = 100
        file_paths = []
        
        for i in range(num_files):
            file_path = temp_repo_path / f"test_file_{i:03d}.txt"
            file_path.write_text(f"Content of file {i}")
            file_paths.append(f"test_file_{i:03d}.txt")
        
        # Test Git status performance
        with patch('subprocess.run') as mock_run:
            # Mock status output for many untracked files
            status_output = "\n".join(f"?? {path}" for path in file_paths)
            mock_run.side_effect = [
                Mock(stdout=status_output, returncode=0),  # status
                Mock(stdout="main", returncode=0),  # branch
                Mock(stdout="0\t0", returncode=0)  # ahead/behind
            ]
            
            start_time = time.time()
            status = git_repo.get_status()
            status_time = time.time() - start_time
            
            assert len(status.untracked) == num_files
            assert status_time < 1.0  # Should get status quickly even with many files
        
        # Test adding files performance
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0)
            
            start_time = time.time()
            git_repo.add_files(file_paths[:10])  # Add subset of files
            add_time = time.time() - start_time
            
            assert add_time < 1.0  # Should add files quickly
        
        # Test commit performance
        with patch('subprocess.run') as mock_run:
            mock_run.side_effect = [
                Mock(returncode=0),  # commit
                Mock(stdout="abc123def456", returncode=0)  # rev-parse
            ]
            
            start_time = time.time()
            commit_hash = git_repo.commit("Add test files")
            commit_time = time.time() - start_time
            
            assert commit_hash == "abc123def456"
            assert commit_time < 1.0  # Should commit quickly
        
        print(f"Git operations: status {status_time:.3f}s, add {add_time:.3f}s, commit {commit_time:.3f}s")
    
    @pytest.mark.performance
    def test_repository_validation_performance(self, git_repo, problem_repo, temp_repo_path):
        """Test performance of repository validation with many problems."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        # Create many problems
        num_problems = 50
        for i in range(num_problems):
            problem_id = f"phy_{i:03d}"
            problem = self.create_test_problem(problem_id)
            problem_repo.create_canonical_problem(problem)
        
        # Test repository structure validation
        validator = GitDirectoryValidator(temp_repo_path)
        
        start_time = time.time()
        is_valid, errors = validator.validate_repository_structure()
        structure_validation_time = time.time() - start_time
        
        assert is_valid
        assert len(errors) == 0
        assert structure_validation_time < 1.0  # Should validate structure quickly
        
        # Test problem directory validation
        with patch('maya.core.git_schemas.GitProblemValidator.validate_problem_directory') as mock_validate:
            mock_validate.return_value = (True, [])
            
            start_time = time.time()
            validation_results = validator.validate_problem_directories()
            problem_validation_time = time.time() - start_time
            
            assert len(validation_results) == 0  # No validation errors
            assert problem_validation_time < 2.0  # Should validate problems reasonably quickly
        
        # Test finding orphaned problems
        start_time = time.time()
        orphaned = validator.find_orphaned_problems()
        orphan_check_time = time.time() - start_time
        
        assert len(orphaned) == 0  # No orphaned problems
        assert orphan_check_time < 1.0  # Should check for orphans quickly
        
        print(f"Validation times: structure {structure_validation_time:.3f}s, "
              f"problems {problem_validation_time:.3f}s, orphans {orphan_check_time:.3f}s")


class TestGitPerformanceConcurrency:
    """Performance tests for concurrent operations."""
    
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
    
    @pytest.mark.performance
    def test_concurrent_problem_creation(self, git_repo, temp_repo_path):
        """Test performance of concurrent problem creation."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        problem_repo = GitProblemRepository(git_repo)
        
        def create_problem_batch(start_idx, count):
            """Create a batch of problems."""
            created = []
            for i in range(start_idx, start_idx + count):
                problem_id = f"phy_{i:03d}"
                problem = ProblemRecord(
                    problem_id=problem_id,
                    original_form=OriginalProblemForm(
                        type=ProblemFormType.SUBJECTIVE,
                        problem_text=f"Concurrent test problem {i}",
                        created_by=f"thread_{threading.current_thread().ident}"
                    ),
                    metadata=ProblemMetadata(
                        subject=Subject.PHYSICS,
                        difficulty=2
                    ),
                    version=1
                )
                
                problem_repo.create_canonical_problem(problem)
                created.append(problem_id)
            
            return created
        
        # Test concurrent creation with multiple threads
        num_threads = 4
        problems_per_thread = 5
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = []
            for i in range(num_threads):
                start_idx = i * problems_per_thread
                future = executor.submit(create_problem_batch, start_idx, problems_per_thread)
                futures.append(future)
            
            all_created = []
            for future in as_completed(futures):
                created = future.result()
                all_created.extend(created)
        
        concurrent_creation_time = time.time() - start_time
        
        # Verify all problems were created
        canonical_dir = temp_repo_path / "canonical"
        created_dirs = list(canonical_dir.iterdir())
        
        assert len(created_dirs) == num_threads * problems_per_thread
        assert len(all_created) == num_threads * problems_per_thread
        assert concurrent_creation_time < 5.0  # Should complete reasonably quickly
        
        print(f"Created {len(all_created)} problems concurrently in {concurrent_creation_time:.2f}s "
              f"using {num_threads} threads")
    
    @pytest.mark.performance
    def test_concurrent_problem_retrieval(self, git_repo, temp_repo_path):
        """Test performance of concurrent problem retrieval."""
        # Initialize repository and create problems
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        problem_repo = GitProblemRepository(git_repo)
        
        # Create problems sequentially first
        num_problems = 20
        problem_ids = []
        
        for i in range(num_problems):
            problem_id = f"phy_{i:03d}"
            problem = ProblemRecord(
                problem_id=problem_id,
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text=f"Test problem {i}",
                    created_by="test_user"
                ),
                metadata=ProblemMetadata(
                    subject=Subject.PHYSICS,
                    difficulty=2
                ),
                version=1
            )
            
            problem_repo.create_canonical_problem(problem)
            problem_ids.append(problem_id)
        
        def retrieve_problem_batch(problem_ids_batch):
            """Retrieve a batch of problems."""
            retrieved = []
            for problem_id in problem_ids_batch:
                problem = problem_repo.get_canonical_problem(problem_id)
                retrieved.append(problem)
            return retrieved
        
        # Test concurrent retrieval
        num_threads = 4
        batch_size = len(problem_ids) // num_threads
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = []
            for i in range(num_threads):
                start_idx = i * batch_size
                end_idx = start_idx + batch_size if i < num_threads - 1 else len(problem_ids)
                batch = problem_ids[start_idx:end_idx]
                
                future = executor.submit(retrieve_problem_batch, batch)
                futures.append(future)
            
            all_retrieved = []
            for future in as_completed(futures):
                retrieved = future.result()
                all_retrieved.extend(retrieved)
        
        concurrent_retrieval_time = time.time() - start_time
        
        assert len(all_retrieved) == num_problems
        assert concurrent_retrieval_time < 2.0  # Should retrieve quickly
        
        print(f"Retrieved {len(all_retrieved)} problems concurrently in {concurrent_retrieval_time:.3f}s "
              f"using {num_threads} threads")
    
    @pytest.mark.performance
    def test_mixed_concurrent_operations(self, git_repo, temp_repo_path):
        """Test performance of mixed concurrent operations (read/write)."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        problem_repo = GitProblemRepository(git_repo)
        
        # Create initial problems
        initial_problems = 10
        for i in range(initial_problems):
            problem_id = f"phy_{i:03d}"
            problem = ProblemRecord(
                problem_id=problem_id,
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text=f"Initial problem {i}",
                    created_by="test_user"
                ),
                metadata=ProblemMetadata(
                    subject=Subject.PHYSICS,
                    difficulty=2
                ),
                version=1
            )
            problem_repo.create_canonical_problem(problem)
        
        def create_new_problems(start_idx, count):
            """Create new problems."""
            for i in range(start_idx, start_idx + count):
                problem_id = f"new_{i:03d}"
                problem = ProblemRecord(
                    problem_id=problem_id,
                    original_form=OriginalProblemForm(
                        type=ProblemFormType.SUBJECTIVE,
                        problem_text=f"New problem {i}",
                        created_by="concurrent_user"
                    ),
                    metadata=ProblemMetadata(
                        subject=Subject.MATH,
                        difficulty=3
                    ),
                    version=1
                )
                problem_repo.create_canonical_problem(problem)
        
        def read_existing_problems():
            """Read existing problems."""
            problems = problem_repo.list_canonical_problems(subject=Subject.PHYSICS)
            return len(problems)
        
        # Run mixed operations concurrently
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            # Submit creation tasks
            create_future1 = executor.submit(create_new_problems, 100, 5)
            create_future2 = executor.submit(create_new_problems, 200, 5)
            
            # Submit read tasks
            read_future1 = executor.submit(read_existing_problems)
            read_future2 = executor.submit(read_existing_problems)
            
            # Wait for all tasks to complete
            create_future1.result()
            create_future2.result()
            read_count1 = read_future1.result()
            read_count2 = read_future2.result()
        
        mixed_operations_time = time.time() - start_time
        
        # Verify results
        assert read_count1 == initial_problems  # Should read initial physics problems
        assert read_count2 == initial_problems
        
        # Verify new problems were created
        all_problems = problem_repo.list_canonical_problems()
        assert len(all_problems) == initial_problems + 10  # 10 new problems created
        
        assert mixed_operations_time < 3.0  # Should complete mixed operations quickly
        
        print(f"Completed mixed concurrent operations in {mixed_operations_time:.3f}s")


class TestGitPerformanceMemory:
    """Memory usage performance tests."""
    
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
    
    @pytest.mark.performance
    def test_memory_usage_large_listing(self, git_repo, temp_repo_path):
        """Test memory usage when listing many problems."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        problem_repo = GitProblemRepository(git_repo)
        
        # Create problems with substantial content
        num_problems = 30  # Reduced for testing
        
        for i in range(num_problems):
            problem_id = f"phy_{i:03d}"
            # Create problems with larger content to test memory usage
            large_content = f"Large problem content {i} " * 100  # Repeat to make it larger
            large_solution = f"Large solution content {i} " * 100
            
            problem = ProblemRecord(
                problem_id=problem_id,
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,
                    problem_text=large_content,
                    solution_text=large_solution,
                    created_by="test_user"
                ),
                metadata=ProblemMetadata(
                    subject=Subject.PHYSICS,
                    chapter=f"Chapter {i}",
                    topics=[f"Topic {j}" for j in range(5)],  # Multiple topics
                    difficulty=i % 5 + 1,
                    tags=[f"tag_{j}" for j in range(10)]  # Multiple tags
                ),
                concepts_used=[f"Concept {j}" for j in range(5)],
                version=1
            )
            
            problem_repo.create_canonical_problem(problem)
        
        # Test memory usage during listing
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        memory_before = process.memory_info().rss / 1024 / 1024  # MB
        
        # List all problems multiple times to test memory accumulation
        for _ in range(5):
            problems = problem_repo.list_canonical_problems()
            assert len(problems) == num_problems
            
            # Clear the list to help with garbage collection
            del problems
        
        memory_after = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = memory_after - memory_before
        
        # Memory increase should be reasonable (less than 50MB for this test)
        assert memory_increase < 50, f"Memory increased by {memory_increase:.1f}MB, which is too much"
        
        print(f"Memory usage: {memory_before:.1f}MB -> {memory_after:.1f}MB "
              f"(increase: {memory_increase:.1f}MB)")
    
    @pytest.mark.performance
    def test_memory_cleanup_after_operations(self, git_repo, temp_repo_path):
        """Test that memory is properly cleaned up after operations."""
        # Initialize repository
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="")
            git_repo.init_repository()
        
        problem_repo = GitProblemRepository(git_repo)
        
        import psutil
        import os
        import gc
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform many operations that should be cleaned up
        for batch in range(3):
            # Create problems
            batch_problems = []
            for i in range(10):
                problem_id = f"batch_{batch}_{i:03d}"
                problem = ProblemRecord(
                    problem_id=problem_id,
                    original_form=OriginalProblemForm(
                        type=ProblemFormType.SUBJECTIVE,
                        problem_text=f"Batch {batch} problem {i} content",
                        created_by="test_user"
                    ),
                    metadata=ProblemMetadata(
                        subject=Subject.PHYSICS,
                        difficulty=2
                    ),
                    version=1
                )
                
                problem_repo.create_canonical_problem(problem)
                batch_problems.append(problem_id)
            
            # Read problems back
            for problem_id in batch_problems:
                retrieved = problem_repo.get_canonical_problem(problem_id)
                # Use the retrieved problem briefly
                assert retrieved.problem_id == problem_id
            
            # List problems
            all_problems = problem_repo.list_canonical_problems()
            assert len(all_problems) >= len(batch_problems)
            
            # Clear references and force garbage collection
            del batch_problems
            del all_problems
            del retrieved
            gc.collect()
        
        # Check final memory usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable even after many operations
        assert memory_increase < 30, f"Memory increased by {memory_increase:.1f}MB after cleanup"
        
        print(f"Memory after operations and cleanup: {initial_memory:.1f}MB -> {final_memory:.1f}MB "
              f"(increase: {memory_increase:.1f}MB)")