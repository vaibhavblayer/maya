"""
Benchmarking tools for Git operations in Maya.

This module provides comprehensive benchmarking capabilities for Git-based
problem management operations, including synthetic data generation and
performance analysis.
"""

import time
import random
import string
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass, asdict
import statistics
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
import yaml

from ..storage.git_integration import GitRepository
from .git_metrics import PerformanceMonitor, OperationMetric
# Removed models import - using Git-native storage with schemas


@dataclass
class BenchmarkResult:
    """Results from a benchmark test."""
    test_name: str
    operation_count: int
    total_duration: float
    avg_duration: float
    min_duration: float
    max_duration: float
    median_duration: float
    p95_duration: float
    throughput_ops_per_sec: float
    success_rate: float
    memory_usage_mb: float
    errors: List[str]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)


@dataclass
class BenchmarkSuite:
    """Configuration for a benchmark suite."""
    name: str
    description: str
    tests: List[Dict[str, Any]]
    setup_config: Dict[str, Any]
    
    @classmethod
    def from_yaml(cls, yaml_path: Path) -> 'BenchmarkSuite':
        """Load benchmark suite from YAML file."""
        with open(yaml_path, 'r') as f:
            data = yaml.safe_load(f)
        return cls(**data)


class GitBenchmark:
    """Comprehensive benchmarking system for Git operations."""
    
    def __init__(self, monitor: Optional[PerformanceMonitor] = None):
        self.monitor = monitor or PerformanceMonitor()
        self.temp_repos: List[Path] = []
        
    def cleanup(self):
        """Clean up temporary repositories."""
        for repo_path in self.temp_repos:
            if repo_path.exists():
                shutil.rmtree(repo_path, ignore_errors=True)
        self.temp_repos.clear()
    
    def create_test_repository(self, 
                             problem_count: int = 100,
                             derived_ratio: float = 0.3,
                             variant_ratio: float = 0.2) -> Path:
        """Create a test repository with synthetic data."""
        temp_dir = Path(tempfile.mkdtemp(prefix="maya_benchmark_"))
        self.temp_repos.append(temp_dir)
        
        # Initialize Git repository
        git_repo = GitRepository(temp_dir)
        git_repo.init_repository()
        
        # Create directory structure
        (temp_dir / 'canonical').mkdir(exist_ok=True)
        (temp_dir / 'derived').mkdir(exist_ok=True)
        (temp_dir / 'variants').mkdir(exist_ok=True)
        (temp_dir / '.maya').mkdir(exist_ok=True)
        
        # Generate canonical problems
        canonical_ids = []
        for i in range(problem_count):
            problem_id = f"test_{i:04d}"
            canonical_ids.append(problem_id)
            self._create_synthetic_problem(temp_dir / 'canonical' / problem_id, problem_id)
        
        # Generate derived problems
        derived_count = int(problem_count * derived_ratio)
        for i in range(derived_count):
            parent_id = random.choice(canonical_ids)
            derived_id = f"{parent_id}_mcq_{i}"
            self._create_synthetic_derived_problem(
                temp_dir / 'derived' / derived_id, 
                derived_id, 
                parent_id
            )
        
        # Generate variant problems
        variant_count = int(problem_count * variant_ratio)
        for i in range(variant_count):
            parent_id = random.choice(canonical_ids)
            variant_id = f"{parent_id}_var_{i:03d}"
            self._create_synthetic_variant_problem(
                temp_dir / 'variants' / variant_id,
                variant_id,
                parent_id
            )
        
        # Initial commit
        git_repo.add_files(['.'])
        git_repo.commit("Initial benchmark data")
        
        return temp_dir
    
    def _create_synthetic_problem(self, problem_dir: Path, problem_id: str):
        """Create synthetic problem files."""
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Create metadata.yaml with proper subject values and problem ID format
        subject = random.choice(['physics', 'math', 'biology'])
        # Create a proper problem ID with subject prefix
        proper_problem_id = f"{subject[:3]}_{problem_id.split('_')[1]}"
        
        metadata = {
            'problem_id': proper_problem_id,
            'subject': subject,
            'chapter': f"Chapter {random.randint(1, 20)}",
            'topics': [f"Topic {i}" for i in range(random.randint(1, 4))],
            'difficulty': random.randint(1, 5),
            'tags': [f"tag_{i}" for i in range(random.randint(1, 5))],
            'created_at': '2024-01-01T00:00:00Z',
            'status': random.choice(['draft', 'review', 'approved'])
        }
        
        with open(problem_dir / 'metadata.yaml', 'w') as f:
            yaml.dump(metadata, f)
        
        # Create problem.tex
        latex_content = self._generate_synthetic_latex(problem_id)
        with open(problem_dir / 'problem.tex', 'w') as f:
            f.write(latex_content)
        
        # Create solution.tex (optional)
        if random.random() < 0.7:
            solution_content = self._generate_synthetic_latex(f"{problem_id}_solution")
            with open(problem_dir / 'solution.tex', 'w') as f:
                f.write(solution_content)
    
    def _create_synthetic_derived_problem(self, problem_dir: Path, derived_id: str, parent_id: str):
        """Create synthetic derived problem files."""
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Create metadata.yaml with canonical schema structure and proper subject values
        subject = random.choice(['physics', 'math', 'biology'])
        # Create a proper problem ID with subject prefix
        proper_derived_id = f"{subject[:3]}_{derived_id.split('_')[1]}_mcq_{derived_id.split('_')[-1]}"
        
        metadata = {
            'problem_id': proper_derived_id,
            'subject': subject,
            'chapter': f"Chapter {random.randint(1, 20)}",
            'topics': [f"Topic {i}" for i in range(random.randint(1, 4))],
            'difficulty': random.randint(1, 5),
            'tags': [f"tag_{i}" for i in range(random.randint(1, 5))],
            'created_at': '2024-01-01T00:00:00Z',
            'status': 'approved'
        }
        
        with open(problem_dir / 'metadata.yaml', 'w') as f:
            yaml.dump(metadata, f)
        
        # Create parent.yaml
        parent_info = {
            'parent_id': parent_id,
            'relationship_type': 'derived',
            'derived_type': 'mcq_single'
        }
        
        with open(problem_dir / 'parent.yaml', 'w') as f:
            yaml.dump(parent_info, f)
        
        # Create problem.tex
        latex_content = self._generate_synthetic_mcq_latex(derived_id)
        with open(problem_dir / 'problem.tex', 'w') as f:
            f.write(latex_content)
    
    def _create_synthetic_variant_problem(self, problem_dir: Path, variant_id: str, parent_id: str):
        """Create synthetic variant problem files."""
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Create metadata.yaml with canonical schema structure and proper subject values
        subject = random.choice(['physics', 'math', 'biology'])
        # Create a proper problem ID with subject prefix
        proper_variant_id = f"{subject[:3]}_{variant_id.split('_')[1]}_var_{variant_id.split('_')[-1]}"
        
        metadata = {
            'problem_id': proper_variant_id,
            'subject': subject,
            'chapter': f"Chapter {random.randint(1, 20)}",
            'topics': [f"Topic {i}" for i in range(random.randint(1, 4))],
            'difficulty': random.randint(1, 5),
            'tags': [f"tag_{i}" for i in range(random.randint(1, 5))],
            'created_at': '2024-01-01T00:00:00Z',
            'status': 'approved'
        }
        
        with open(problem_dir / 'metadata.yaml', 'w') as f:
            yaml.dump(metadata, f)
        
        # Create parent.yaml
        parent_info = {
            'parent_id': parent_id,
            'relationship_type': 'variant',
            'variant_strategy': 'numerical'
        }
        
        with open(problem_dir / 'parent.yaml', 'w') as f:
            yaml.dump(parent_info, f)
        
        # Create problem.tex
        latex_content = self._generate_synthetic_latex(variant_id)
        with open(problem_dir / 'problem.tex', 'w') as f:
            f.write(latex_content)
    
    def _generate_synthetic_latex(self, problem_id: str) -> str:
        """Generate synthetic LaTeX content."""
        equations = [
            r"E = mc^2",
            r"F = ma",
            r"\int_0^1 x^2 dx = \frac{1}{3}",
            r"\sum_{n=1}^{\infty} \frac{1}{n^2} = \frac{\pi^2}{6}",
            r"\nabla \cdot \mathbf{E} = \frac{\rho}{\epsilon_0}"
        ]
        
        content = f"""\\documentclass{{article}}
\\usepackage{{amsmath}}
\\usepackage{{amsfonts}}

\\begin{{document}}

\\section{{Problem {problem_id}}}

This is a synthetic problem for benchmarking purposes.

\\begin{{equation}}
{random.choice(equations)}
\\end{{equation}}

{''.join(random.choices(string.ascii_letters + ' ', k=random.randint(100, 500)))}

\\end{{document}}"""
        
        return content
    
    def _generate_synthetic_mcq_latex(self, problem_id: str) -> str:
        """Generate synthetic MCQ LaTeX content."""
        content = f"""\\documentclass{{article}}
\\usepackage{{amsmath}}

\\begin{{document}}

\\section{{MCQ Problem {problem_id}}}

Choose the correct answer:

\\begin{{enumerate}}
\\item Option A
\\item Option B  
\\item Option C
\\item Option D
\\end{{enumerate}}

\\textbf{{Answer:}} B

\\end{{document}}"""
        
        return content
    
    def benchmark_git_operations(self, 
                                repo_path: Path,
                                operations: List[str],
                                iterations: int = 100) -> Dict[str, BenchmarkResult]:
        """Benchmark basic Git operations."""
        git_repo = GitRepository(repo_path)
        results = {}
        
        for operation in operations:
            print(f"Benchmarking {operation}...")
            
            durations = []
            errors = []
            memory_usage = []
            
            for i in range(iterations):
                operation_id = self.monitor.start_operation(f"benchmark_{operation}")
                
                try:
                    start_time = time.time()
                    
                    if operation == 'status':
                        git_repo.get_status()
                    elif operation == 'log':
                        git_repo.get_history()
                    elif operation == 'add_commit':
                        # Create a small test file
                        test_file = repo_path / f'test_{i}.txt'
                        test_file.write_text(f"Test content {i}")
                        git_repo.add_files([str(test_file)])
                        git_repo.commit(f"Test commit {i}")
                        test_file.unlink()  # Clean up
                    
                    duration = time.time() - start_time
                    durations.append(duration)
                    
                    metric = self.monitor.end_operation(operation_id, success=True)
                    memory_usage.append(metric.memory_after)
                    
                except Exception as e:
                    errors.append(str(e))
                    self.monitor.end_operation(operation_id, success=False, error_message=str(e))
            
            # Calculate statistics
            if durations:
                results[operation] = BenchmarkResult(
                    test_name=f"git_{operation}",
                    operation_count=len(durations),
                    total_duration=sum(durations),
                    avg_duration=statistics.mean(durations),
                    min_duration=min(durations),
                    max_duration=max(durations),
                    median_duration=statistics.median(durations),
                    p95_duration=statistics.quantiles(durations, n=20)[18] if len(durations) > 1 else durations[0],
                    throughput_ops_per_sec=len(durations) / sum(durations) if sum(durations) > 0 else 0,
                    success_rate=(len(durations) / iterations) * 100,
                    memory_usage_mb=statistics.mean(memory_usage) if memory_usage else 0,
                    errors=errors,
                    metadata={'iterations': iterations, 'operation': operation}
                )
        
        return results
    
    def benchmark_problem_operations(self,
                                   repo_path: Path,
                                   operations: List[str],
                                   iterations: int = 50) -> Dict[str, BenchmarkResult]:
        """Benchmark problem-specific operations."""
        results = {}
        
        # Get list of existing problems
        canonical_dir = repo_path / 'canonical'
        problem_ids = [p.name for p in canonical_dir.iterdir() if p.is_dir()]
        
        if not problem_ids:
            print("No problems found for benchmarking")
            return results
        
        for operation in operations:
            print(f"Benchmarking problem {operation}...")
            
            durations = []
            errors = []
            memory_usage = []
            
            for i in range(iterations):
                operation_id = self.monitor.start_operation(f"benchmark_problem_{operation}")
                
                try:
                    start_time = time.time()
                    problem_id = random.choice(problem_ids)
                    
                    if operation == 'read_metadata':
                        metadata_path = canonical_dir / problem_id / 'metadata.yaml'
                        with open(metadata_path, 'r') as f:
                            yaml.safe_load(f)
                    
                    elif operation == 'read_latex':
                        latex_path = canonical_dir / problem_id / 'problem.tex'
                        if latex_path.exists():
                            latex_path.read_text()
                    
                    elif operation == 'list_problems':
                        list(canonical_dir.iterdir())
                    
                    duration = time.time() - start_time
                    durations.append(duration)
                    
                    metric = self.monitor.end_operation(operation_id, success=True)
                    memory_usage.append(metric.memory_after)
                    
                except Exception as e:
                    errors.append(str(e))
                    self.monitor.end_operation(operation_id, success=False, error_message=str(e))
            
            # Calculate statistics
            if durations:
                results[operation] = BenchmarkResult(
                    test_name=f"problem_{operation}",
                    operation_count=len(durations),
                    total_duration=sum(durations),
                    avg_duration=statistics.mean(durations),
                    min_duration=min(durations),
                    max_duration=max(durations),
                    median_duration=statistics.median(durations),
                    p95_duration=statistics.quantiles(durations, n=20)[18] if len(durations) > 1 else durations[0],
                    throughput_ops_per_sec=len(durations) / sum(durations) if sum(durations) > 0 else 0,
                    success_rate=(len(durations) / iterations) * 100,
                    memory_usage_mb=statistics.mean(memory_usage) if memory_usage else 0,
                    errors=errors,
                    metadata={'iterations': iterations, 'operation': operation, 'problem_count': len(problem_ids)}
                )
        
        return results
    
    def benchmark_concurrent_operations(self,
                                      repo_path: Path,
                                      operation_func: Callable,
                                      thread_counts: List[int],
                                      operations_per_thread: int = 10) -> Dict[int, BenchmarkResult]:
        """Benchmark concurrent operations with different thread counts."""
        results = {}
        
        for thread_count in thread_counts:
            print(f"Benchmarking with {thread_count} threads...")
            
            start_time = time.time()
            errors = []
            completed_operations = 0
            
            with ThreadPoolExecutor(max_workers=thread_count) as executor:
                futures = []
                
                for i in range(thread_count * operations_per_thread):
                    future = executor.submit(operation_func, repo_path, i)
                    futures.append(future)
                
                for future in as_completed(futures):
                    try:
                        future.result()
                        completed_operations += 1
                    except Exception as e:
                        errors.append(str(e))
            
            total_duration = time.time() - start_time
            total_operations = thread_count * operations_per_thread
            
            results[thread_count] = BenchmarkResult(
                test_name=f"concurrent_{thread_count}_threads",
                operation_count=completed_operations,
                total_duration=total_duration,
                avg_duration=total_duration / completed_operations if completed_operations > 0 else 0,
                min_duration=0,  # Not applicable for concurrent tests
                max_duration=0,  # Not applicable for concurrent tests
                median_duration=0,  # Not applicable for concurrent tests
                p95_duration=0,  # Not applicable for concurrent tests
                throughput_ops_per_sec=completed_operations / total_duration if total_duration > 0 else 0,
                success_rate=(completed_operations / total_operations) * 100,
                memory_usage_mb=0,  # Would need more complex tracking
                errors=errors,
                metadata={
                    'thread_count': thread_count,
                    'operations_per_thread': operations_per_thread,
                    'total_operations': total_operations
                }
            )
        
        return results
    
    def run_benchmark_suite(self, suite: BenchmarkSuite) -> Dict[str, Any]:
        """Run a complete benchmark suite."""
        print(f"Running benchmark suite: {suite.name}")
        
        # Create test repository
        repo_path = self.create_test_repository(**suite.setup_config)
        
        all_results = {}
        
        for test_config in suite.tests:
            test_name = test_config['name']
            test_type = test_config['type']
            
            print(f"Running test: {test_name}")
            
            if test_type == 'git_operations':
                results = self.benchmark_git_operations(
                    repo_path,
                    test_config['operations'],
                    test_config.get('iterations', 100)
                )
            elif test_type == 'problem_operations':
                results = self.benchmark_problem_operations(
                    repo_path,
                    test_config['operations'],
                    test_config.get('iterations', 50)
                )
            elif test_type == 'concurrent_operations':
                # This would need a specific operation function
                results = {}
            
            all_results[test_name] = results
        
        return {
            'suite_name': suite.name,
            'suite_description': suite.description,
            'results': all_results,
            'summary': self._generate_benchmark_summary(all_results)
        }
    
    def _generate_benchmark_summary(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary statistics from benchmark results."""
        all_durations = []
        all_throughputs = []
        total_operations = 0
        total_errors = 0
        
        for test_results in results.values():
            if isinstance(test_results, dict):
                for result in test_results.values():
                    if isinstance(result, BenchmarkResult):
                        all_durations.append(result.avg_duration)
                        all_throughputs.append(result.throughput_ops_per_sec)
                        total_operations += result.operation_count
                        total_errors += len(result.errors)
        
        return {
            'total_operations': total_operations,
            'total_errors': total_errors,
            'avg_duration': statistics.mean(all_durations) if all_durations else 0,
            'avg_throughput': statistics.mean(all_throughputs) if all_throughputs else 0,
            'overall_success_rate': ((total_operations - total_errors) / total_operations * 100) if total_operations > 0 else 0
        }
    
    def export_benchmark_results(self, results: Dict[str, Any], output_path: Path):
        """Export benchmark results to JSON file."""
        # Convert BenchmarkResult objects to dictionaries
        serializable_results = {}
        
        def convert_result(obj):
            if isinstance(obj, BenchmarkResult):
                return obj.to_dict()
            elif isinstance(obj, dict):
                return {k: convert_result(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_result(item) for item in obj]
            else:
                return obj
        
        serializable_results = convert_result(results)
        
        with open(output_path, 'w') as f:
            json.dump(serializable_results, f, indent=2, default=str)


def create_default_benchmark_suite() -> BenchmarkSuite:
    """Create a default benchmark suite for Git operations."""
    return BenchmarkSuite(
        name="Maya Git Operations Benchmark",
        description="Comprehensive benchmark suite for Maya Git-based operations",
        setup_config={
            'problem_count': 100,
            'derived_ratio': 0.3,
            'variant_ratio': 0.2
        },
        tests=[
            {
                'name': 'basic_git_operations',
                'type': 'git_operations',
                'operations': ['status', 'log'],
                'iterations': 100
            },
            {
                'name': 'problem_file_operations',
                'type': 'problem_operations',
                'operations': ['read_metadata', 'read_latex', 'list_problems'],
                'iterations': 50
            }
        ]
    )