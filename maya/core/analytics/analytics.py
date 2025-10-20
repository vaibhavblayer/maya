"""
Enhanced analytics system for Maya database with better organization and insights.
"""

from __future__ import annotations

import os
import yaml
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from enum import Enum

# Removed SQLite dependency - using Git-based storage
from maya.core import repository, schemas


class AnalyticsTimeframe(str, Enum):
    """Time frame options for analytics."""
    ALL_TIME = "all_time"
    LAST_7_DAYS = "last_7_days"
    LAST_30_DAYS = "last_30_days"
    LAST_90_DAYS = "last_90_days"
    THIS_YEAR = "this_year"


class AnalyticsMetric(str, Enum):
    """Available analytics metrics."""
    OVERVIEW = "overview"
    SUBJECTS = "subjects"
    TOPICS = "topics"
    DIFFICULTY = "difficulty"
    VARIANTS = "variants"
    DERIVED_TYPES = "derived_types"
    CHAPTERS = "chapters"
    ACTIVITY = "activity"
    QUALITY = "quality"
    TRENDS = "trends"


@dataclass
class DifficultyStats:
    """Difficulty distribution statistics."""
    easy: int = 0
    medium: int = 0
    hard: int = 0
    unassigned: int = 0
    
    @property
    def total_with_difficulty(self) -> int:
        return self.easy + self.medium + self.hard
    
    @property
    def total(self) -> int:
        return self.total_with_difficulty + self.unassigned
    
    @property
    def distribution_percent(self) -> Dict[str, float]:
        total = self.total_with_difficulty
        if total == 0:
            return {"easy": 0.0, "medium": 0.0, "hard": 0.0}
        return {
            "easy": (self.easy / total) * 100,
            "medium": (self.medium / total) * 100,
            "hard": (self.hard / total) * 100
        }


@dataclass
class DerivedTypeStats:
    """Statistics for derived problem types."""
    mcq_single: int = 0
    mcq_multi: int = 0
    integer_type: int = 0
    assertion_reason: int = 0
    match_type: int = 0
    subjective_type: int = 0
    
    @property
    def total(self) -> int:
        return (self.mcq_single + self.mcq_multi + self.integer_type + 
                self.assertion_reason + self.match_type + self.subjective_type)
    
    @property
    def most_common(self) -> str:
        types = {
            "mcq_single": self.mcq_single,
            "mcq_multi": self.mcq_multi,
            "integer_type": self.integer_type,
            "assertion_reason": self.assertion_reason,
            "match_type": self.match_type,
            "subjective_type": self.subjective_type
        }
        return max(types.items(), key=lambda x: x[1])[0] if self.total > 0 else "none"


@dataclass
class SubjectStats:
    """Comprehensive statistics for a subject."""
    name: str
    total_problems: int = 0
    difficulty: DifficultyStats = field(default_factory=DifficultyStats)
    derived_types: DerivedTypeStats = field(default_factory=DerivedTypeStats)
    chapters: Dict[str, int] = field(default_factory=dict)
    topics: Dict[str, int] = field(default_factory=dict)
    variants: int = 0
    recent_activity: int = 0  # Problems added in last 30 days
    
    @property
    def chapter_count(self) -> int:
        return len(self.chapters)
    
    @property
    def topic_count(self) -> int:
        return len(self.topics)
    
    @property
    def most_common_chapter(self) -> Optional[str]:
        return max(self.chapters.items(), key=lambda x: x[1])[0] if self.chapters else None
    
    @property
    def most_common_topic(self) -> Optional[str]:
        return max(self.topics.items(), key=lambda x: x[1])[0] if self.topics else None


@dataclass
class VariantStats:
    """Statistics about problem variants."""
    total_variants: int = 0
    problems_with_variants: int = 0
    relation_types: Dict[str, int] = field(default_factory=dict)
    avg_variants_per_problem: float = 0.0
    
    @property
    def most_common_relation(self) -> Optional[str]:
        return max(self.relation_types.items(), key=lambda x: x[1])[0] if self.relation_types else None


@dataclass
class ActivityStats:
    """Activity and trend statistics."""
    problems_last_7_days: int = 0
    problems_last_30_days: int = 0
    derived_last_7_days: int = 0
    derived_last_30_days: int = 0
    most_active_day: Optional[str] = None
    creation_trend: str = "stable"  # "increasing", "decreasing", "stable"


@dataclass
class QualityStats:
    """Quality metrics for the database."""
    problems_with_solutions: int = 0
    problems_with_topics: int = 0
    problems_with_difficulty: int = 0
    problems_with_chapters: int = 0
    avg_topics_per_problem: float = 0.0
    completeness_score: float = 0.0  # 0-100 based on metadata completeness


@dataclass
class DatabaseOverview:
    """Complete database overview with organized statistics."""
    total_problems: int = 0
    total_derived: int = 0
    total_variants: int = 0
    subjects: Dict[str, SubjectStats] = field(default_factory=dict)
    difficulty: DifficultyStats = field(default_factory=DifficultyStats)
    derived_types: DerivedTypeStats = field(default_factory=DerivedTypeStats)
    variants: VariantStats = field(default_factory=VariantStats)
    activity: ActivityStats = field(default_factory=ActivityStats)
    quality: QualityStats = field(default_factory=QualityStats)
    generated_at: datetime = field(default_factory=datetime.utcnow)
    
    @property
    def subject_count(self) -> int:
        return len(self.subjects)
    
    @property
    def most_popular_subject(self) -> Optional[str]:
        return max(self.subjects.items(), key=lambda x: x[1].total_problems)[0] if self.subjects else None


class AnalyticsEngine:
    """Enhanced analytics engine with better organization and insights."""
    
    def __init__(self, cache_dir: Optional[Path] = None):
        self.session = None
        self.repo = None
        self.cache_dir = cache_dir or Path(".maya/analytics")
        self.cache_ttl = timedelta(hours=1)  # Cache for 1 hour
    
    def __enter__(self):
        self.repo = repository.ProblemRepository()
        # Get the underlying Git repository for direct access
        self.git_problem_repo = getattr(self.repo, 'git_problem_repo', None)
        # Ensure cache directory exists
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        # No cleanup needed for Git-based repository
        pass
    
    def _get_cache_path(self, cache_key: str) -> Path:
        """Get cache file path for a given key."""
        return self.cache_dir / f"{cache_key}.yaml"
    
    def _is_cache_valid(self, cache_path: Path) -> bool:
        """Check if cache file is valid and not expired."""
        if not cache_path.exists():
            return False
        
        try:
            with open(cache_path, 'r') as f:
                cache_data = yaml.safe_load(f)
            
            if not cache_data or 'timestamp' not in cache_data:
                return False
            
            cache_time = datetime.fromisoformat(cache_data['timestamp'])
            return datetime.utcnow() - cache_time < self.cache_ttl
        except Exception:
            return False
    
    def _load_from_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Load data from cache if valid."""
        cache_path = self._get_cache_path(cache_key)
        
        if not self._is_cache_valid(cache_path):
            return None
        
        try:
            with open(cache_path, 'r') as f:
                cache_data = yaml.safe_load(f)
            return cache_data.get('data')
        except Exception:
            return None
    
    def _save_to_cache(self, cache_key: str, data: Any) -> None:
        """Save data to cache with timestamp."""
        cache_path = self._get_cache_path(cache_key)
        
        try:
            cache_data = {
                'timestamp': datetime.utcnow().isoformat(),
                'data': data
            }
            
            with open(cache_path, 'w') as f:
                yaml.dump(cache_data, f, default_flow_style=False)
        except Exception:
            # Silently fail cache writes to not break analytics
            pass
    
    def _enhance_with_git_analysis(self, overview: DatabaseOverview, timeframe: AnalyticsTimeframe) -> DatabaseOverview:
        """Enhance overview with Git commit analysis."""
        try:
            # Get Git repository if available
            git_repo = getattr(self.repo, 'git_repo', None)
            if not git_repo:
                return overview
            
            # Analyze Git commits for problem creation patterns
            cutoff_date = self._get_cutoff_date(timeframe)
            
            # Get commit history for problem files
            commits = git_repo.get_history()
            recent_commits = [c for c in commits if c.timestamp >= cutoff_date] if timeframe != AnalyticsTimeframe.ALL_TIME else commits
            
            # Analyze commit patterns
            problem_commits = []
            for commit in recent_commits:
                # Check if commit involves problem files
                if any(path.startswith(('canonical/', 'derived/', 'variants/')) for path in commit.files):
                    problem_commits.append(commit)
            
            # Update activity stats with Git data
            if hasattr(overview, 'activity'):
                overview.activity.most_active_day = self._get_most_active_day(problem_commits)
                
                # Enhance trend analysis with commit frequency
                if len(problem_commits) > 0:
                    recent_commits_7d = [c for c in problem_commits if c.timestamp >= datetime.utcnow() - timedelta(days=7)]
                    recent_commits_30d = [c for c in problem_commits if c.timestamp >= datetime.utcnow() - timedelta(days=30)]
                    
                    if len(recent_commits_7d) > len(recent_commits_30d) / 4:
                        overview.activity.creation_trend = "increasing"
                    elif len(recent_commits_7d) < len(recent_commits_30d) / 6:
                        overview.activity.creation_trend = "decreasing"
                    else:
                        overview.activity.creation_trend = "stable"
            
        except Exception:
            # If Git analysis fails, continue with basic overview
            pass
        
        return overview
    
    def _get_most_active_day(self, commits: List[Any]) -> Optional[str]:
        """Get the most active day of the week from commits."""
        if not commits:
            return None
        
        day_counts = defaultdict(int)
        for commit in commits:
            day_name = commit.timestamp.strftime('%A')
            day_counts[day_name] += 1
        
        if not day_counts:
            return None
        
        return max(day_counts.items(), key=lambda x: x[1])[0]
    
    def get_overview(self, timeframe: AnalyticsTimeframe = AnalyticsTimeframe.ALL_TIME) -> DatabaseOverview:
        """Get comprehensive database overview."""
        cache_key = f"overview_{timeframe.value}"
        
        # Try to load from cache first
        cached_data = self._load_from_cache(cache_key)
        if cached_data:
            return DatabaseOverview(**cached_data)
        
        overview = DatabaseOverview()
        
        # Basic counts using Git-based statistics
        stats = self.repo.get_repository_statistics()
        overview.total_problems = stats["total_problems"]
        overview.total_derived = stats.get("derived_problems", 0)
        overview.total_variants = stats.get("variant_problems", 0)
        
        # Add Git commit analysis for problem statistics
        overview = self._enhance_with_git_analysis(overview, timeframe)
        
        # Subject statistics
        for subject in schemas.Subject:
            subject_stats = self._get_subject_stats(subject, timeframe)
            if subject_stats.total_problems > 0:
                overview.subjects[subject.value] = subject_stats
        
        # Overall difficulty distribution
        overview.difficulty = self._get_overall_difficulty_stats()
        
        # Overall derived types
        overview.derived_types = self._get_overall_derived_stats()
        
        # Variant statistics
        overview.variants = self._get_variant_stats()
        
        # Activity statistics
        overview.activity = self._get_activity_stats()
        
        # Quality statistics
        overview.quality = self._get_quality_stats()
        
        # Cache the result
        self._save_to_cache(cache_key, asdict(overview))
        
        return overview
    
    def _get_subject_stats(self, subject: schemas.Subject, timeframe: AnalyticsTimeframe) -> SubjectStats:
        """Get detailed statistics for a specific subject."""
        stats = SubjectStats(name=subject.value)
        
        # Get all problems for this subject
        problems = self.repo.list_problems(subject=subject, raw=True)
        stats.total_problems = len(problems)
        
        if not problems:
            return stats
        
        # Difficulty distribution
        for problem in problems:
            if problem.difficulty == 1:
                stats.difficulty.easy += 1
            elif problem.difficulty == 2:
                stats.difficulty.medium += 1
            elif problem.difficulty == 3:
                stats.difficulty.hard += 1
            else:
                stats.difficulty.unassigned += 1
        
        # Chapter distribution
        for problem in problems:
            if problem.chapter:
                stats.chapters[problem.chapter] = stats.chapters.get(problem.chapter, 0) + 1
        
        # Topic distribution
        for problem in problems:
            if problem.topics:
                for topic in problem.topics:
                    if isinstance(topic, str) and topic.strip():
                        clean_topic = topic.strip()
                        stats.topics[clean_topic] = stats.topics.get(clean_topic, 0) + 1
        
        # Derived problem types using Git-based data
        derived_problems = self.git_problem_repo.list_problems(problem_type="derived") if self.git_problem_repo else []
        subject_derived = [p for p in derived_problems if p.get("subject") == subject.value]
        
        for derived in subject_derived:
            # Extract derived type from problem_id (e.g., "phy_001_mcq_single" -> "mcq_single")
            problem_id = derived.get("problem_id", "")
            if "_" in problem_id:
                parts = problem_id.split("_")
                if len(parts) >= 3:
                    derived_type = "_".join(parts[2:])  # Get the derived type part
                    if hasattr(stats.derived_types, derived_type):
                        current_count = getattr(stats.derived_types, derived_type)
                        setattr(stats.derived_types, derived_type, current_count + 1)
        
        # Variants for this subject using Git-based data
        variant_problems = self.git_problem_repo.list_problems(problem_type="variant") if self.git_problem_repo else []
        subject_variants = [p for p in variant_problems if p.get("subject") == subject.value]
        stats.variants = len(subject_variants)
        
        # Recent activity (last 30 days)
        if timeframe != AnalyticsTimeframe.ALL_TIME:
            cutoff_date = self._get_cutoff_date(timeframe)
            recent_problems = [p for p in problems if p.created_at and p.created_at >= cutoff_date]
            stats.recent_activity = len(recent_problems)
        
        return stats
    
    def _get_overall_difficulty_stats(self) -> DifficultyStats:
        """Get overall difficulty distribution."""
        stats = DifficultyStats()
        
        # Get all canonical problems and count by difficulty
        if self.git_problem_repo:
            canonical_problems = self.git_problem_repo.list_problems(problem_type="canonical")
            
            for problem in canonical_problems:
                difficulty = problem.get('difficulty', 0)
                if difficulty == 1:
                    stats.easy += 1
                elif difficulty == 2:
                    stats.medium += 1
                elif difficulty == 3:
                    stats.hard += 1
                else:
                    stats.unassigned += 1
        
        return stats
    
    def _get_overall_derived_stats(self) -> DerivedTypeStats:
        """Get overall derived problem type distribution."""
        stats = DerivedTypeStats()
        
        # Get derived problems using Git-based data
        derived_problems = self.git_problem_repo.list_problems(problem_type="derived") if self.git_problem_repo else []
        derived_counts = defaultdict(int)
        
        for derived in derived_problems:
            # Extract derived type from problem_id (e.g., "phy_001_mcq_single" -> "mcq_single")
            problem_id = derived.get("problem_id", "")
            if "_" in problem_id:
                parts = problem_id.split("_")
                if len(parts) >= 3:
                    derived_type = "_".join(parts[2:])  # Get the derived type part
                    derived_counts[derived_type] += 1
        
        stats.mcq_single = derived_counts.get("mcq_single", 0)
        stats.mcq_multi = derived_counts.get("mcq_multi", 0)
        stats.integer_type = derived_counts.get("integer_type", 0)
        stats.assertion_reason = derived_counts.get("assertion_reason", 0)
        stats.match_type = derived_counts.get("match_type", 0)
        stats.subjective_type = derived_counts.get("subjective_type", 0)
        
        return stats
    
    def _get_variant_stats(self) -> VariantStats:
        """Get variant relationship statistics."""
        stats = VariantStats()
        
        # Get variant problems using Git-based data
        variant_problems = self.git_problem_repo.list_problems(problem_type="variant") if self.git_problem_repo else []
        stats.total_variants = len(variant_problems)
        
        parent_counts = defaultdict(int)
        relation_counts = defaultdict(int)
        
        for variant in variant_problems:
            # Extract parent ID from variant problem_id (e.g., "phy_001_var_001" -> "phy_001")
            problem_id = variant.get("problem_id", "")
            if "_var_" in problem_id:
                parent_id = problem_id.split("_var_")[0]
                parent_counts[parent_id] += 1
                relation_counts["variant"] += 1
        
        stats.problems_with_variants = len(parent_counts)
        stats.relation_types = dict(relation_counts)
        
        if stats.problems_with_variants > 0:
            stats.avg_variants_per_problem = stats.total_variants / stats.problems_with_variants
        
        return stats
    
    def _get_activity_stats(self) -> ActivityStats:
        """Get activity and trend statistics."""
        stats = ActivityStats()
        
        now = datetime.utcnow()
        seven_days_ago = now - timedelta(days=7)
        thirty_days_ago = now - timedelta(days=30)
        
        # Count recent problems using Git-based data
        all_problems = self.repo.list_problems(raw=True)
        
        for problem in all_problems:
            created_at = problem.get("created_at")
            if created_at and isinstance(created_at, datetime):
                if created_at >= seven_days_ago:
                    stats.problems_last_7_days += 1
                if created_at >= thirty_days_ago:
                    stats.problems_last_30_days += 1
        
        # Count recent derived problems using Git-based data
        all_derived = self.git_problem_repo.list_problems(problem_type="derived") if self.git_problem_repo else []
        
        for derived in all_derived:
            created_at = derived.get("created_at")
            if created_at and isinstance(created_at, datetime):
                if created_at >= seven_days_ago:
                    stats.derived_last_7_days += 1
                if created_at >= thirty_days_ago:
                    stats.derived_last_30_days += 1
        
        # Determine trend
        if stats.problems_last_7_days > stats.problems_last_30_days / 4:
            stats.creation_trend = "increasing"
        elif stats.problems_last_7_days < stats.problems_last_30_days / 6:
            stats.creation_trend = "decreasing"
        else:
            stats.creation_trend = "stable"
        
        return stats
    
    def _get_quality_stats(self) -> QualityStats:
        """Get quality metrics for the database."""
        stats = QualityStats()
        
        # Get all problems using Git-based data
        all_problems = self.repo.list_problems(raw=True)
        total_problems = len(all_problems)
        
        if total_problems == 0:
            return stats
        
        total_topics = 0
        
        for problem in all_problems:
            # Check for solutions
            if problem.get("solution_text"):
                stats.problems_with_solutions += 1
            
            # Check for topics
            topics = problem.get("topics", [])
            if topics:
                stats.problems_with_topics += 1
                total_topics += len(topics)
            
            # Check for difficulty
            if problem.get("difficulty") is not None:
                stats.problems_with_difficulty += 1
            
            # Check for chapters
            if problem.get("chapter"):
                stats.problems_with_chapters += 1
        
        # Calculate averages
        if stats.problems_with_topics > 0:
            stats.avg_topics_per_problem = total_topics / stats.problems_with_topics
        
        # Calculate completeness score (0-100)
        completeness_factors = [
            stats.problems_with_solutions / total_problems,
            stats.problems_with_topics / total_problems,
            stats.problems_with_difficulty / total_problems,
            stats.problems_with_chapters / total_problems
        ]
        stats.completeness_score = sum(completeness_factors) / len(completeness_factors) * 100
        
        return stats
    
    def _get_cutoff_date(self, timeframe: AnalyticsTimeframe) -> datetime:
        """Get cutoff date for timeframe filtering."""
        now = datetime.utcnow()
        
        if timeframe == AnalyticsTimeframe.LAST_7_DAYS:
            return now - timedelta(days=7)
        elif timeframe == AnalyticsTimeframe.LAST_30_DAYS:
            return now - timedelta(days=30)
        elif timeframe == AnalyticsTimeframe.LAST_90_DAYS:
            return now - timedelta(days=90)
        elif timeframe == AnalyticsTimeframe.THIS_YEAR:
            return datetime(now.year, 1, 1)
        else:
            return datetime.min
    
    def get_top_topics(self, subject: Optional[str] = None, limit: int = 20) -> Dict[str, Dict[str, Any]]:
        """Get top topics with enhanced information."""
        subject_enum = schemas.Subject(subject) if subject else None
        problems = self.repo.list_problems(subject=subject_enum, raw=True)
        
        topic_stats = defaultdict(lambda: {
            "count": 0,
            "subjects": set(),
            "difficulties": defaultdict(int),
            "chapters": set(),
            "recent_count": 0
        })
        
        cutoff_date = datetime.utcnow() - timedelta(days=30)
        
        for problem in problems:
            topics = problem.get("topics", [])
            if topics:
                for topic in topics:
                    if isinstance(topic, str) and topic.strip():
                        clean_topic = topic.strip()
                        stats = topic_stats[clean_topic]
                        stats["count"] += 1
                        stats["subjects"].add(problem.get("subject", "unknown"))
                        
                        difficulty = problem.get("difficulty")
                        if difficulty:
                            stats["difficulties"][difficulty] += 1
                        
                        chapter = problem.get("chapter")
                        if chapter:
                            stats["chapters"].add(chapter)
                        
                        created_at = problem.get("created_at")
                        if created_at and isinstance(created_at, datetime) and created_at >= cutoff_date:
                            stats["recent_count"] += 1
        
        # Convert sets to lists and sort
        result = {}
        sorted_topics = sorted(topic_stats.items(), key=lambda x: x[1]["count"], reverse=True)[:limit]
        
        for topic, stats in sorted_topics:
            result[topic] = {
                "count": stats["count"],
                "subjects": list(stats["subjects"]),
                "difficulties": dict(stats["difficulties"]),
                "chapters": list(stats["chapters"]),
                "recent_count": stats["recent_count"],
                "popularity_trend": "increasing" if stats["recent_count"] > stats["count"] / 6 else "stable"
            }
        
        return result


def get_analytics_summary(metric: AnalyticsMetric, **kwargs) -> Dict[str, Any]:
    """Get analytics summary for a specific metric with enhanced data structure."""
    
    with AnalyticsEngine() as engine:
        if metric == AnalyticsMetric.OVERVIEW:
            timeframe = kwargs.get("timeframe", AnalyticsTimeframe.ALL_TIME)
            overview = engine.get_overview(timeframe)
            
            return {
                "status": "ok",
                "type": "overview",
                "timeframe": timeframe.value,
                "data": {
                    "summary": {
                        "total_problems": overview.total_problems,
                        "total_derived": overview.total_derived,
                        "total_variants": overview.total_variants,
                        "subject_count": overview.subject_count,
                        "most_popular_subject": overview.most_popular_subject
                    },
                    "subjects": {
                        name: {
                            "total_problems": stats.total_problems,
                            "chapter_count": stats.chapter_count,
                            "topic_count": stats.topic_count,
                            "most_common_chapter": stats.most_common_chapter,
                            "most_common_topic": stats.most_common_topic
                        }
                        for name, stats in overview.subjects.items()
                    },
                    "difficulty": {
                        "distribution": {
                            "easy": overview.difficulty.easy,
                            "medium": overview.difficulty.medium,
                            "hard": overview.difficulty.hard,
                            "unassigned": overview.difficulty.unassigned
                        },
                        "percentages": overview.difficulty.distribution_percent
                    },
                    "derived_types": {
                        "distribution": {
                            "mcq_single": overview.derived_types.mcq_single,
                            "mcq_multi": overview.derived_types.mcq_multi,
                            "integer_type": overview.derived_types.integer_type,
                            "assertion_reason": overview.derived_types.assertion_reason,
                            "match_type": overview.derived_types.match_type,
                            "subjective_type": overview.derived_types.subjective_type
                        },
                        "total": overview.derived_types.total,
                        "most_common": overview.derived_types.most_common
                    },
                    "activity": {
                        "last_7_days": overview.activity.problems_last_7_days,
                        "last_30_days": overview.activity.problems_last_30_days,
                        "trend": overview.activity.creation_trend
                    },
                    "quality": {
                        "completeness_score": round(overview.quality.completeness_score, 1),
                        "problems_with_solutions": overview.quality.problems_with_solutions,
                        "problems_with_topics": overview.quality.problems_with_topics,
                        "problems_with_difficulty": overview.quality.problems_with_difficulty,
                        "avg_topics_per_problem": round(overview.quality.avg_topics_per_problem, 1)
                    },
                    "generated_at": overview.generated_at.isoformat()
                }
            }
        
        elif metric == AnalyticsMetric.TOPICS:
            subject = kwargs.get("subject")
            limit = kwargs.get("limit", 20)
            topics = engine.get_top_topics(subject, limit)
            
            return {
                "status": "ok",
                "type": "topics",
                "subject_filter": subject,
                "data": topics
            }
        
        # Add other metrics as needed...
        else:
            return {
                "status": "error",
                "message": f"Metric {metric.value} not yet implemented in enhanced analytics"
            }