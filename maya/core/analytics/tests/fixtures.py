"""
Test fixtures for analytics module.

This module provides reusable test fixtures for Git analytics,
metrics collection, and performance monitoring testing.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import Mock
from datetime import datetime, timedelta


@pytest.fixture
def temp_analytics_dir():
    """Create a temporary directory for analytics testing."""
    temp_dir = tempfile.mkdtemp()
    analytics_path = Path(temp_dir)
    
    try:
        yield analytics_path
    finally:
        shutil.rmtree(temp_dir)


@pytest.fixture
def sample_analytics_data():
    """Provide sample analytics data for testing."""
    return {
        'overview_stats': {
            'total_problems': 150,
            'canonical_problems': 75,
            'derived_problems': 50,
            'variant_problems': 25,
            'total_subjects': 3,
            'total_authors': 5,
            'creation_date_range': {
                'earliest': '2024-01-01T00:00:00Z',
                'latest': '2024-01-15T23:59:59Z'
            }
        },
        
        'subject_stats': {
            'physics': 60,
            'mathematics': 50,
            'chemistry': 40
        },
        
        'difficulty_stats': {
            1: 30,  # Easy
            2: 60,  # Medium
            3: 45,  # Hard
            4: 15   # Expert
        },
        
        'chapter_stats': {
            'physics': {
                'Classical Mechanics': 25,
                'Thermodynamics': 20,
                'Electromagnetism': 15
            },
            'mathematics': {
                'Algebra': 20,
                'Calculus': 18,
                'Geometry': 12
            },
            'chemistry': {
                'Organic Chemistry': 15,
                'Inorganic Chemistry': 15,
                'Physical Chemistry': 10
            }
        },
        
        'tag_stats': {
            'conceptual': 45,
            'numerical': 35,
            'derivation': 25,
            'mcq': 30,
            'subjective': 20,
            'easy': 30,
            'medium': 60,
            'hard': 45,
            'expert': 15
        }
    }


@pytest.fixture
def sample_git_history():
    """Provide sample Git history data for testing."""
    base_date = datetime(2024, 1, 1)
    
    commits = []
    for i in range(50):
        commit_date = base_date + timedelta(days=i // 3, hours=i % 24)
        commit = {
            'hash': f'commit_{i:03d}_hash',
            'message': f'Add problem {i:03d}' if i % 3 == 0 else f'Update problem {i // 3:03d}',
            'author': f'author_{i % 5}',
            'timestamp': commit_date.isoformat() + 'Z',
            'files_changed': [
                f'canonical/problem_{i // 3:03d}/problem.tex',
                f'canonical/problem_{i // 3:03d}/metadata.yaml'
            ] if i % 3 == 0 else [f'canonical/problem_{i // 3:03d}/problem.tex'],
            'insertions': (i % 10) * 5 + 10,
            'deletions': (i % 5) * 2,
            'problem_ids': [f'problem_{i // 3:03d}']
        }
        commits.append(commit)
    
    return commits


@pytest.fixture
def sample_performance_metrics():
    """Provide sample performance metrics for testing."""
    return {
        'git_operations': {
            'clone_time': 2.5,
            'fetch_time': 0.8,
            'commit_time': 0.3,
            'push_time': 1.2,
            'pull_time': 0.9
        },
        
        'problem_operations': {
            'create_problem_time': 0.15,
            'get_problem_time': 0.05,
            'list_problems_time': 0.25,
            'search_problems_time': 0.45,
            'update_problem_time': 0.12
        },
        
        'analytics_operations': {
            'generate_overview_time': 1.2,
            'calculate_subject_stats_time': 0.8,
            'calculate_difficulty_stats_time': 0.6,
            'generate_report_time': 3.5
        },
        
        'memory_usage': {
            'base_memory_mb': 45,
            'peak_memory_mb': 120,
            'average_memory_mb': 75,
            'memory_per_problem_kb': 2.5
        },
        
        'repository_stats': {
            'total_size_mb': 250,
            'git_size_mb': 45,
            'problems_size_mb': 180,
            'assets_size_mb': 25,
            'file_count': 1500,
            'directory_count': 300
        }
    }


@pytest.fixture
def sample_collaboration_metrics():
    """Provide sample collaboration metrics for testing."""
    return {
        'author_stats': {
            'author_1': {
                'total_commits': 25,
                'problems_created': 15,
                'problems_modified': 10,
                'first_commit': '2024-01-01T10:00:00Z',
                'last_commit': '2024-01-15T16:30:00Z',
                'favorite_subjects': ['physics', 'mathematics'],
                'avg_commit_size': 45
            },
            'author_2': {
                'total_commits': 18,
                'problems_created': 12,
                'problems_modified': 8,
                'first_commit': '2024-01-02T09:15:00Z',
                'last_commit': '2024-01-14T14:20:00Z',
                'favorite_subjects': ['chemistry', 'physics'],
                'avg_commit_size': 38
            }
        },
        
        'collaboration_patterns': {
            'co_authored_problems': 5,
            'review_cycles': 12,
            'merge_conflicts': 3,
            'branch_usage': {
                'feature_branches': 15,
                'review_branches': 8,
                'hotfix_branches': 2
            }
        },
        
        'temporal_patterns': {
            'peak_hours': [9, 10, 14, 15, 16],
            'peak_days': ['Monday', 'Tuesday', 'Wednesday'],
            'commits_by_hour': {str(h): (h % 8) * 2 + 1 for h in range(24)},
            'commits_by_day': {
                'Monday': 12,
                'Tuesday': 15,
                'Wednesday': 18,
                'Thursday': 10,
                'Friday': 8,
                'Saturday': 3,
                'Sunday': 2
            }
        }
    }


@pytest.fixture
def mock_analytics_engine():
    """Provide mock analytics engine for testing."""
    mock_engine = Mock()
    
    # Configure context manager behavior
    mock_engine.__enter__ = Mock(return_value=mock_engine)
    mock_engine.__exit__ = Mock(return_value=None)
    
    # Configure method returns
    mock_engine.get_overview_stats.return_value = {
        'total_problems': 100,
        'canonical_problems': 60,
        'derived_problems': 40
    }
    
    mock_engine.get_subject_stats.return_value = {
        'physics': 45,
        'mathematics': 35,
        'chemistry': 20
    }
    
    mock_engine.get_difficulty_stats.return_value = {
        1: 20,
        2: 40,
        3: 30,
        4: 10
    }
    
    return mock_engine


@pytest.fixture
def mock_git_metrics_collector():
    """Provide mock Git metrics collector for testing."""
    mock_collector = Mock()
    
    mock_collector.collect_repository_metrics.return_value = {
        'size_mb': 150,
        'file_count': 500,
        'commit_count': 100
    }
    
    mock_collector.collect_performance_metrics.return_value = {
        'avg_operation_time': 0.25,
        'peak_memory_usage': 80
    }
    
    mock_collector.get_commit_history.return_value = [
        {'hash': 'abc123', 'message': 'Test commit', 'author': 'test_user'}
    ]
    
    return mock_collector


class AnalyticsTestUtils:
    """Utility class for analytics testing."""
    
    @staticmethod
    def create_test_analytics_data(num_problems: int = 50, 
                                 num_subjects: int = 3) -> Dict[str, Any]:
        """Create test analytics data with specified parameters."""
        subjects = ['physics', 'mathematics', 'chemistry'][:num_subjects]
        
        # Distribute problems across subjects
        problems_per_subject = num_problems // num_subjects
        remainder = num_problems % num_subjects
        
        subject_stats = {}
        for i, subject in enumerate(subjects):
            count = problems_per_subject + (1 if i < remainder else 0)
            subject_stats[subject] = count
        
        # Generate difficulty distribution
        difficulty_stats = {
            1: int(num_problems * 0.2),  # 20% easy
            2: int(num_problems * 0.4),  # 40% medium
            3: int(num_problems * 0.3),  # 30% hard
            4: int(num_problems * 0.1)   # 10% expert
        }
        
        # Adjust for rounding
        total_assigned = sum(difficulty_stats.values())
        if total_assigned != num_problems:
            difficulty_stats[2] += num_problems - total_assigned
        
        return {
            'overview_stats': {
                'total_problems': num_problems,
                'canonical_problems': int(num_problems * 0.6),
                'derived_problems': int(num_problems * 0.3),
                'variant_problems': int(num_problems * 0.1),
                'total_subjects': num_subjects
            },
            'subject_stats': subject_stats,
            'difficulty_stats': difficulty_stats
        }
    
    @staticmethod
    def create_test_git_commits(num_commits: int = 20, 
                              num_authors: int = 3) -> List[Dict[str, Any]]:
        """Create test Git commit history."""
        authors = [f'author_{i}' for i in range(num_authors)]
        base_date = datetime(2024, 1, 1)
        
        commits = []
        for i in range(num_commits):
            commit_date = base_date + timedelta(days=i // 2, hours=(i * 3) % 24)
            
            commit = {
                'hash': f'commit_{i:03d}_{hash(str(i)) % 10000:04d}',
                'message': f'Add problem {i:03d}' if i % 4 == 0 else f'Update problem {i // 4:03d}',
                'author': authors[i % num_authors],
                'timestamp': commit_date.isoformat() + 'Z',
                'files_changed': [f'canonical/problem_{i // 4:03d}/problem.tex'],
                'insertions': (i % 15) + 5,
                'deletions': (i % 8),
                'problem_ids': [f'problem_{i // 4:03d}']
            }
            commits.append(commit)
        
        return commits
    
    @staticmethod
    def calculate_analytics_metrics(data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate derived analytics metrics from raw data."""
        overview = data.get('overview_stats', {})
        subjects = data.get('subject_stats', {})
        difficulties = data.get('difficulty_stats', {})
        
        metrics = {
            'diversity_index': len(subjects) / max(1, overview.get('total_problems', 1)),
            'difficulty_balance': {
                'easy_ratio': difficulties.get(1, 0) / max(1, overview.get('total_problems', 1)),
                'medium_ratio': difficulties.get(2, 0) / max(1, overview.get('total_problems', 1)),
                'hard_ratio': difficulties.get(3, 0) / max(1, overview.get('total_problems', 1)),
                'expert_ratio': difficulties.get(4, 0) / max(1, overview.get('total_problems', 1))
            },
            'subject_balance': {
                subject: count / max(1, overview.get('total_problems', 1))
                for subject, count in subjects.items()
            },
            'derived_ratio': overview.get('derived_problems', 0) / max(1, overview.get('canonical_problems', 1)),
            'variant_ratio': overview.get('variant_problems', 0) / max(1, overview.get('canonical_problems', 1))
        }
        
        return metrics
    
    @staticmethod
    def validate_analytics_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate analytics data consistency."""
        issues = []
        
        overview = data.get('overview_stats', {})
        subjects = data.get('subject_stats', {})
        difficulties = data.get('difficulty_stats', {})
        
        # Check total problems consistency
        total_problems = overview.get('total_problems', 0)
        subject_total = sum(subjects.values()) if subjects else 0
        difficulty_total = sum(difficulties.values()) if difficulties else 0
        
        if subject_total != total_problems:
            issues.append(f"Subject totals ({subject_total}) don't match total problems ({total_problems})")
        
        if difficulty_total != total_problems:
            issues.append(f"Difficulty totals ({difficulty_total}) don't match total problems ({total_problems})")
        
        # Check problem type consistency
        canonical = overview.get('canonical_problems', 0)
        derived = overview.get('derived_problems', 0)
        variants = overview.get('variant_problems', 0)
        
        if canonical + derived + variants != total_problems:
            issues.append("Problem type totals don't match total problems")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'totals': {
                'problems': total_problems,
                'subjects': subject_total,
                'difficulties': difficulty_total,
                'types': canonical + derived + variants
            }
        }
    
    @staticmethod
    def generate_analytics_report(data: Dict[str, Any], 
                                include_recommendations: bool = True) -> Dict[str, Any]:
        """Generate a comprehensive analytics report."""
        metrics = AnalyticsTestUtils.calculate_analytics_metrics(data)
        validation = AnalyticsTestUtils.validate_analytics_data(data)
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'data_summary': data,
            'calculated_metrics': metrics,
            'validation': validation
        }
        
        if include_recommendations:
            report['recommendations'] = AnalyticsTestUtils._generate_recommendations(data, metrics)
        
        return report
    
    @staticmethod
    def _generate_recommendations(data: Dict[str, Any], metrics: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analytics data."""
        recommendations = []
        
        overview = data.get('overview_stats', {})
        total_problems = overview.get('total_problems', 0)
        
        # Problem count recommendations
        if total_problems < 50:
            recommendations.append("Consider adding more problems to build a substantial repository")
        
        # Subject diversity recommendations
        subjects = data.get('subject_stats', {})
        if len(subjects) < 3:
            recommendations.append("Consider adding problems from more subjects for better diversity")
        
        # Difficulty balance recommendations
        difficulties = data.get('difficulty_stats', {})
        easy_count = difficulties.get(1, 0)
        if easy_count < total_problems * 0.15:
            recommendations.append("Consider adding more beginner-level problems")
        
        expert_count = difficulties.get(4, 0)
        if expert_count > total_problems * 0.2:
            recommendations.append("Consider balancing expert-level problems with easier ones")
        
        # Derived problem recommendations
        derived_ratio = metrics.get('derived_ratio', 0)
        if derived_ratio < 0.3:
            recommendations.append("Consider creating more derived problems from canonical ones")
        
        return recommendations


@pytest.fixture
def analytics_test_utils():
    """Provide analytics test utilities."""
    return AnalyticsTestUtils


class PerformanceAnalyticsUtils:
    """Utility class for analytics performance testing."""
    
    @staticmethod
    def benchmark_analytics_operation(operation, *args, iterations: int = 5, **kwargs):
        """Benchmark an analytics operation."""
        import time
        
        times = []
        results = []
        
        for _ in range(iterations):
            start_time = time.time()
            result = operation(*args, **kwargs)
            end_time = time.time()
            
            times.append(end_time - start_time)
            results.append(result)
        
        return {
            'min_time': min(times),
            'max_time': max(times),
            'avg_time': sum(times) / len(times),
            'total_time': sum(times),
            'iterations': iterations,
            'results': results
        }
    
    @staticmethod
    def create_large_analytics_dataset(num_problems: int = 1000) -> Dict[str, Any]:
        """Create a large analytics dataset for performance testing."""
        import random
        
        subjects = ['physics', 'mathematics', 'chemistry', 'biology', 'computer_science']
        difficulties = [1, 2, 3, 4]
        
        # Generate subject distribution
        subject_stats = {}
        remaining = num_problems
        for i, subject in enumerate(subjects[:-1]):
            count = random.randint(num_problems // 10, num_problems // 3)
            count = min(count, remaining - len(subjects) + i + 1)
            subject_stats[subject] = count
            remaining -= count
        subject_stats[subjects[-1]] = remaining
        
        # Generate difficulty distribution
        difficulty_stats = {}
        remaining = num_problems
        for i, difficulty in enumerate(difficulties[:-1]):
            count = random.randint(num_problems // 10, num_problems // 2)
            count = min(count, remaining - len(difficulties) + i + 1)
            difficulty_stats[difficulty] = count
            remaining -= count
        difficulty_stats[difficulties[-1]] = remaining
        
        return {
            'overview_stats': {
                'total_problems': num_problems,
                'canonical_problems': int(num_problems * 0.6),
                'derived_problems': int(num_problems * 0.3),
                'variant_problems': int(num_problems * 0.1),
                'total_subjects': len(subjects)
            },
            'subject_stats': subject_stats,
            'difficulty_stats': difficulty_stats
        }
    
    @staticmethod
    def measure_memory_usage(operation, *args, **kwargs):
        """Measure memory usage of an operation."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        
        # Get initial memory
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Run operation
        result = operation(*args, **kwargs)
        
        # Get final memory
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        return {
            'result': result,
            'initial_memory_mb': initial_memory,
            'final_memory_mb': final_memory,
            'memory_increase_mb': final_memory - initial_memory
        }


@pytest.fixture
def performance_analytics_utils():
    """Provide performance analytics utilities."""
    return PerformanceAnalyticsUtils