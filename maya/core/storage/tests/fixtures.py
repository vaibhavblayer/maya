"""
Test fixtures for storage module.

This module provides reusable test fixtures for Git repositories,
problem data, and storage testing utilities.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import Mock

from maya.core.storage.git_repository import GitRepository
from maya.core.storage.repository_interface import RepositoryInterface


@pytest.fixture
def temp_git_repo():
    """Create a temporary Git repository for testing."""
    temp_dir = tempfile.mkdtemp()
    repo_path = Path(temp_dir)
    
    try:
        # Initialize Git repository
        git_repo = GitRepository(repo_path)
        git_repo.initialize(repo_path, enable_lfs=False)
        yield git_repo
    finally:
        shutil.rmtree(temp_dir)


@pytest.fixture
def sample_problem_data():
    """Provide sample problem data for testing."""
    return {
        'problem_id': 'phy_mechanics_001',
        'subject': 'physics',
        'chapter': 'Classical Mechanics',
        'topics': ['Kinematics', 'Newton\'s Laws'],
        'difficulty': 2,
        'tags': ['conceptual', 'derivation'],
        'source_file': 'mechanics_problem.png',
        'latex_content': r'''
\begin{problem}
A particle moves in a straight line with constant acceleration $a = 2 \, \text{m/s}^2$.
If the initial velocity is $v_0 = 5 \, \text{m/s}$, find the velocity after $t = 3 \, \text{s}$.
\end{problem}
        '''.strip(),
        'solution_latex': r'''
\begin{solution}
Using the kinematic equation: $v = v_0 + at$
$v = 5 + 2 \times 3 = 11 \, \text{m/s}$
\end{solution}
        '''.strip(),
        'metadata': {
            'created_by': 'test_user',
            'created_at': '2024-01-15T10:30:00Z',
            'last_modified': '2024-01-15T10:30:00Z',
            'version': '1.0'
        }
    }


@pytest.fixture
def sample_derived_problem_data():
    """Provide sample derived problem data for testing."""
    return {
        'problem_id': 'phy_mechanics_001_mcq_single',
        'parent_id': 'phy_mechanics_001',
        'form_type': 'mcq_single',
        'subject': 'physics',
        'chapter': 'Classical Mechanics',
        'topics': ['Kinematics'],
        'difficulty': 2,
        'tags': ['mcq', 'conceptual'],
        'latex_content': r'''
\begin{problem}
A particle moves with constant acceleration $a = 2 \, \text{m/s}^2$ and initial velocity $v_0 = 5 \, \text{m/s}$.
What is the velocity after $t = 3 \, \text{s}$?

\begin{choices}
\choice $9 \, \text{m/s}$
\choice $11 \, \text{m/s}$
\choice $13 \, \text{m/s}$
\choice $15 \, \text{m/s}$
\end{choices}
\end{problem}
        '''.strip(),
        'solution_latex': r'''
\begin{solution}
Using $v = v_0 + at = 5 + 2(3) = 11 \, \text{m/s}$
The correct answer is (B) $11 \, \text{m/s}$.
\end{solution}
        '''.strip(),
        'metadata': {
            'derived_from': 'phy_mechanics_001',
            'generation_method': 'llm_assisted',
            'created_at': '2024-01-15T11:00:00Z'
        }
    }


@pytest.fixture
def sample_variant_problem_data():
    """Provide sample variant problem data for testing."""
    return {
        'problem_id': 'phy_mechanics_001_var_001',
        'parent_id': 'phy_mechanics_001',
        'strategy': 'numerical',
        'subject': 'physics',
        'chapter': 'Classical Mechanics',
        'topics': ['Kinematics'],
        'difficulty': 2,
        'tags': ['variant', 'numerical'],
        'latex_content': r'''
\begin{problem}
A particle moves in a straight line with constant acceleration $a = 3 \, \text{m/s}^2$.
If the initial velocity is $v_0 = 4 \, \text{m/s}$, find the velocity after $t = 2 \, \text{s}$.
\end{problem}
        '''.strip(),
        'solution_latex': r'''
\begin{solution}
Using the kinematic equation: $v = v_0 + at$
$v = 4 + 3 \times 2 = 10 \, \text{m/s}$
\end{solution}
        '''.strip(),
        'metadata': {
            'variant_of': 'phy_mechanics_001',
            'variant_strategy': 'numerical',
            'parameters_changed': ['acceleration', 'initial_velocity', 'time'],
            'created_at': '2024-01-15T11:30:00Z'
        }
    }


@pytest.fixture
def multiple_problems_data():
    """Provide multiple problems for testing collections."""
    return [
        {
            'problem_id': 'phy_001',
            'subject': 'physics',
            'chapter': 'Mechanics',
            'difficulty': 1,
            'tags': ['easy'],
            'latex_content': 'Physics problem 1'
        },
        {
            'problem_id': 'phy_002',
            'subject': 'physics',
            'chapter': 'Thermodynamics',
            'difficulty': 3,
            'tags': ['hard'],
            'latex_content': 'Physics problem 2'
        },
        {
            'problem_id': 'math_001',
            'subject': 'mathematics',
            'chapter': 'Algebra',
            'difficulty': 2,
            'tags': ['medium'],
            'latex_content': 'Math problem 1'
        },
        {
            'problem_id': 'chem_001',
            'subject': 'chemistry',
            'chapter': 'Organic Chemistry',
            'difficulty': 2,
            'tags': ['medium', 'organic'],
            'latex_content': 'Chemistry problem 1'
        }
    ]


@pytest.fixture
def mock_git_status():
    """Provide mock Git status for testing."""
    mock_status = Mock()
    mock_status.current_branch = "main"
    mock_status.is_clean = True
    mock_status.modified = []
    mock_status.added = []
    mock_status.deleted = []
    mock_status.untracked = []
    return mock_status


@pytest.fixture
def mock_git_commit():
    """Provide mock Git commit for testing."""
    mock_commit = Mock()
    mock_commit.hash = "abc123def456"
    mock_commit.message = "Add new physics problem"
    mock_commit.author = "test_user"
    mock_commit.timestamp = "2024-01-15T10:30:00Z"
    mock_commit.files_changed = ["canonical/phy_001/problem.tex", "canonical/phy_001/metadata.yaml"]
    return mock_commit


class MockRepository(RepositoryInterface):
    """Mock repository implementation for testing."""
    
    def __init__(self):
        self.problems = {}
        self.initialized = False
        self.relationships = {}
    
    def initialize(self, path: Path, **kwargs) -> None:
        self.initialized = True
    
    def create_problem(self, problem_data: Dict[str, Any]) -> str:
        problem_id = problem_data.get('problem_id', f'test_{len(self.problems)}')
        self.problems[problem_id] = problem_data.copy()
        return problem_id
    
    def get_problem(self, problem_id: str) -> Dict[str, Any]:
        return self.problems.get(problem_id)
    
    def list_problems(self, filters: Dict = None) -> List[Dict[str, Any]]:
        problems = list(self.problems.values())
        if filters:
            if 'subject' in filters:
                problems = [p for p in problems if p.get('subject') == filters['subject']]
            if 'difficulty' in filters:
                problems = [p for p in problems if p.get('difficulty') == filters['difficulty']]
        return problems
    
    def update_problem(self, problem_id: str, updates: Dict[str, Any]) -> bool:
        if problem_id in self.problems:
            self.problems[problem_id].update(updates)
            return True
        return False
    
    def delete_problem(self, problem_id: str) -> bool:
        if problem_id in self.problems:
            del self.problems[problem_id]
            return True
        return False
    
    def create_derived_problem(self, parent_id: str, derived_data: Dict[str, Any]) -> str:
        if parent_id not in self.problems:
            raise ValueError(f"Parent problem {parent_id} not found")
        
        derived_id = f"{parent_id}_{derived_data.get('form_type', 'derived')}"
        derived_data['parent_id'] = parent_id
        self.problems[derived_id] = derived_data
        
        # Track relationship
        if parent_id not in self.relationships:
            self.relationships[parent_id] = {'derived': [], 'variants': []}
        self.relationships[parent_id]['derived'].append(derived_id)
        
        return derived_id
    
    def create_variant_problem(self, parent_id: str, variant_data: Dict[str, Any]) -> str:
        if parent_id not in self.problems:
            raise ValueError(f"Parent problem {parent_id} not found")
        
        variant_count = len([p for p in self.problems if p.startswith(f"{parent_id}_var_")])
        variant_id = f"{parent_id}_var_{variant_count + 1:03d}"
        variant_data['parent_id'] = parent_id
        self.problems[variant_id] = variant_data
        
        # Track relationship
        if parent_id not in self.relationships:
            self.relationships[parent_id] = {'derived': [], 'variants': []}
        self.relationships[parent_id]['variants'].append(variant_id)
        
        return variant_id
    
    def get_problem_relationships(self, problem_id: str) -> Dict[str, List[str]]:
        return self.relationships.get(problem_id, {'derived': [], 'variants': []})
    
    def search_problems(self, query: str, filters: Dict = None) -> List[Dict[str, Any]]:
        results = []
        for problem in self.problems.values():
            if query.lower() in str(problem).lower():
                results.append(problem)
        return results
    
    def get_repository_status(self) -> Dict[str, Any]:
        return {
            'initialized': self.initialized,
            'problem_count': len(self.problems),
            'problems': list(self.problems.keys())
        }


@pytest.fixture
def mock_repository():
    """Provide mock repository for testing."""
    return MockRepository()


@pytest.fixture
def populated_mock_repository(mock_repository, multiple_problems_data):
    """Provide mock repository populated with test data."""
    for problem_data in multiple_problems_data:
        mock_repository.create_problem(problem_data)
    return mock_repository


class StorageTestUtils:
    """Utility class for storage testing."""
    
    @staticmethod
    def create_test_problem(problem_id: str = None, **kwargs) -> Dict[str, Any]:
        """Create a test problem with default values."""
        default_problem = {
            'problem_id': problem_id or 'test_problem',
            'subject': 'physics',
            'chapter': 'Test Chapter',
            'topics': ['Test Topic'],
            'difficulty': 2,
            'tags': ['test'],
            'latex_content': 'Test problem content',
            'metadata': {'test': True}
        }
        default_problem.update(kwargs)
        return default_problem
    
    @staticmethod
    def create_test_derived_problem(parent_id: str, form_type: str = 'mcq_single', **kwargs) -> Dict[str, Any]:
        """Create a test derived problem."""
        default_derived = {
            'problem_id': f'{parent_id}_{form_type}',
            'parent_id': parent_id,
            'form_type': form_type,
            'subject': 'physics',
            'chapter': 'Test Chapter',
            'topics': ['Test Topic'],
            'difficulty': 2,
            'tags': ['test', 'derived'],
            'latex_content': f'Derived {form_type} problem content',
            'metadata': {'derived': True}
        }
        default_derived.update(kwargs)
        return default_derived
    
    @staticmethod
    def create_test_variant_problem(parent_id: str, strategy: str = 'numerical', **kwargs) -> Dict[str, Any]:
        """Create a test variant problem."""
        default_variant = {
            'problem_id': f'{parent_id}_var_001',
            'parent_id': parent_id,
            'strategy': strategy,
            'subject': 'physics',
            'chapter': 'Test Chapter',
            'topics': ['Test Topic'],
            'difficulty': 2,
            'tags': ['test', 'variant'],
            'latex_content': f'Variant {strategy} problem content',
            'metadata': {'variant': True}
        }
        default_variant.update(kwargs)
        return default_variant
    
    @staticmethod
    def assert_problem_equality(problem1: Dict[str, Any], problem2: Dict[str, Any], ignore_fields: List[str] = None):
        """Assert that two problems are equal, ignoring specified fields."""
        ignore_fields = ignore_fields or []
        
        for key, value in problem1.items():
            if key not in ignore_fields:
                assert key in problem2, f"Key '{key}' missing in second problem"
                assert problem2[key] == value, f"Value mismatch for key '{key}': {problem2[key]} != {value}"
    
    @staticmethod
    def validate_problem_structure(problem: Dict[str, Any]) -> bool:
        """Validate that a problem has the required structure."""
        required_fields = ['problem_id', 'subject', 'latex_content']
        
        for field in required_fields:
            if field not in problem:
                return False
        
        return True
    
    @staticmethod
    def create_problem_hierarchy(repository: RepositoryInterface, base_problem_data: Dict[str, Any]) -> Dict[str, str]:
        """Create a complete problem hierarchy for testing."""
        # Create canonical problem
        canonical_id = repository.create_problem(base_problem_data)
        
        # Create derived problems
        mcq_data = StorageTestUtils.create_test_derived_problem(canonical_id, 'mcq_single')
        mcq_id = repository.create_derived_problem(canonical_id, mcq_data)
        
        integer_data = StorageTestUtils.create_test_derived_problem(canonical_id, 'integer')
        integer_id = repository.create_derived_problem(canonical_id, integer_data)
        
        # Create variant problems
        variant1_data = StorageTestUtils.create_test_variant_problem(canonical_id, 'numerical')
        variant1_id = repository.create_variant_problem(canonical_id, variant1_data)
        
        variant2_data = StorageTestUtils.create_test_variant_problem(canonical_id, 'conceptual')
        variant2_id = repository.create_variant_problem(canonical_id, variant2_data)
        
        return {
            'canonical': canonical_id,
            'mcq': mcq_id,
            'integer': integer_id,
            'variant1': variant1_id,
            'variant2': variant2_id
        }


@pytest.fixture
def storage_test_utils():
    """Provide storage test utilities."""
    return StorageTestUtils


class PerformanceTestUtils:
    """Utility class for performance testing."""
    
    @staticmethod
    def time_operation(operation, *args, **kwargs):
        """Time an operation and return the result and duration."""
        import time
        start_time = time.time()
        result = operation(*args, **kwargs)
        end_time = time.time()
        duration = end_time - start_time
        return result, duration
    
    @staticmethod
    def create_large_dataset(repository: RepositoryInterface, num_problems: int = 100) -> List[str]:
        """Create a large dataset for performance testing."""
        problem_ids = []
        
        for i in range(num_problems):
            problem_data = StorageTestUtils.create_test_problem(
                problem_id=f'perf_test_{i:04d}',
                subject='physics' if i % 2 == 0 else 'mathematics',
                difficulty=(i % 4) + 1,
                chapter=f'Chapter {i // 10 + 1}'
            )
            problem_id = repository.create_problem(problem_data)
            problem_ids.append(problem_id)
        
        return problem_ids
    
    @staticmethod
    def benchmark_operation(operation, iterations: int = 10, *args, **kwargs):
        """Benchmark an operation over multiple iterations."""
        import time
        times = []
        
        for _ in range(iterations):
            start_time = time.time()
            operation(*args, **kwargs)
            end_time = time.time()
            times.append(end_time - start_time)
        
        return {
            'min_time': min(times),
            'max_time': max(times),
            'avg_time': sum(times) / len(times),
            'total_time': sum(times),
            'iterations': iterations
        }


@pytest.fixture
def performance_test_utils():
    """Provide performance test utilities."""
    return PerformanceTestUtils