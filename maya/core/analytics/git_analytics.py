"""
Git analytics for Maya analytics module.

This module provides Git-based analytics capabilities,
analyzing repository history and problem evolution.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import re

# Import existing analytics functionality
from .analytics import AnalyticsEngine

logger = logging.getLogger(__name__)


class GitAnalyticsError(Exception):
    """Exception for Git analytics operations."""
    pass


class GitAnalytics:
    """
    Git analytics for Maya analytics operations.
    
    Provides analytics based on Git repository history,
    problem evolution, and collaboration patterns.
    """
    
    def __init__(self, repository_path: Path):
        """
        Initialize Git analytics.
        
        Args:
            repository_path: Path to the Git repository
        """
        self.repository_path = Path(repository_path)
        self.analytics_engine = AnalyticsEngine()
    
    def get_problem_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive problem statistics from Git repository.
        
        Returns:
            Dict: Problem statistics
        """
        try:
            with self.analytics_engine as engine:
                overview = engine.get_overview()
                return {
                    'total_problems': overview.total_problems,
                    'canonical_problems': overview.total_problems - overview.total_derived - overview.total_variants,
                    'derived_problems': overview.total_derived,
                    'variant_problems': overview.total_variants
                }
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to get problem statistics: {e}")
    
    def get_subject_distribution(self) -> Dict[str, int]:
        """
        Get distribution of problems by subject.
        
        Returns:
            Dict: Subject distribution
        """
        try:
            with self.analytics_engine as engine:
                overview = engine.get_overview()
                return {subject: stats.total_problems for subject, stats in overview.subjects.items()}
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to get subject distribution: {e}")
    
    def get_difficulty_distribution(self) -> Dict[int, int]:
        """
        Get distribution of problems by difficulty level.
        
        Returns:
            Dict: Difficulty distribution
        """
        try:
            with self.analytics_engine as engine:
                overview = engine.get_overview()
                difficulty_stats = overview.difficulty
                
                # Handle both DifficultyStats object and dict cases
                if hasattr(difficulty_stats, 'easy'):
                    return {
                        1: difficulty_stats.easy,
                        2: difficulty_stats.medium,
                        3: difficulty_stats.hard,
                        0: difficulty_stats.unassigned
                    }
                elif isinstance(difficulty_stats, dict):
                    return {
                        1: difficulty_stats.get('easy', 0),
                        2: difficulty_stats.get('medium', 0),
                        3: difficulty_stats.get('hard', 0),
                        0: difficulty_stats.get('unassigned', 0)
                    }
                else:
                    # Fallback to empty distribution
                    return {1: 0, 2: 0, 3: 0, 0: 0}
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to get difficulty distribution: {e}")
    
    def get_author_statistics(self) -> Dict[str, Dict[str, Any]]:
        """
        Get statistics about problem authors from Git history.
        
        Returns:
            Dict: Author statistics
        """
        try:
            # Placeholder implementation - would analyze Git commit authors
            return {}
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to get author statistics: {e}")
    
    def get_temporal_analysis(self, days: int = 30) -> Dict[str, Any]:
        """
        Get temporal analysis of problem creation and modification.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dict: Temporal analysis data
        """
        try:
            # Placeholder implementation - would analyze Git commit history
            return {}
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to get temporal analysis: {e}")
    
    def get_collaboration_metrics(self) -> Dict[str, Any]:
        """
        Get collaboration metrics from Git history.
        
        Returns:
            Dict: Collaboration metrics
        """
        try:
            # Placeholder implementation - would analyze Git collaboration patterns
            return {}
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to get collaboration metrics: {e}")
    
    def get_problem_evolution(self, problem_id: str) -> Dict[str, Any]:
        """
        Get evolution history of a specific problem.
        
        Args:
            problem_id: Problem identifier
            
        Returns:
            Dict: Problem evolution data
        """
        try:
            # Placeholder implementation - would analyze Git history for specific problem
            return {}
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to get problem evolution for {problem_id}: {e}")
    
    def get_repository_health(self) -> Dict[str, Any]:
        """
        Get repository health metrics.
        
        Returns:
            Dict: Repository health data
        """
        try:
            # Placeholder implementation - would analyze repository health metrics
            return {}
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to get repository health: {e}")
    
    def generate_analytics_report(self, include_detailed: bool = False) -> Dict[str, Any]:
        """
        Generate comprehensive analytics report.
        
        Args:
            include_detailed: Whether to include detailed analysis
            
        Returns:
            Dict: Comprehensive analytics report
        """
        try:
            report = {
                'generated_at': datetime.now().isoformat(),
                'repository_path': str(self.repository_path),
                'problem_statistics': self.get_problem_statistics(),
                'subject_distribution': self.get_subject_distribution(),
                'difficulty_distribution': self.get_difficulty_distribution(),
                'author_statistics': self.get_author_statistics(),
                'temporal_analysis': self.get_temporal_analysis(),
                'collaboration_metrics': self.get_collaboration_metrics(),
                'repository_health': self.get_repository_health()
            }
            
            if include_detailed:
                # Add more detailed analysis
                report['detailed_analysis'] = self._generate_detailed_analysis()
            
            return report
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to generate analytics report: {e}")
    
    def export_analytics_data(self, output_path: Path, format: str = 'json') -> None:
        """
        Export analytics data to file.
        
        Args:
            output_path: Output file path
            format: Export format ('json', 'csv', 'yaml')
        """
        try:
            report = self.generate_analytics_report(include_detailed=True)
            
            if format == 'json':
                import json
                with open(output_path, 'w') as f:
                    json.dump(report, f, indent=2)
            
            elif format == 'yaml':
                import yaml
                with open(output_path, 'w') as f:
                    yaml.dump(report, f, default_flow_style=False)
            
            elif format == 'csv':
                import csv
                # Export flattened data for CSV
                self._export_csv(report, output_path)
            
            else:
                raise GitAnalyticsError(f"Unsupported export format: {format}")
            
            logger.info(f"Exported analytics data to {output_path}")
            
        except Exception as e:
            raise GitAnalyticsError(f"Failed to export analytics data: {e}")
    
    def _generate_detailed_analysis(self) -> Dict[str, Any]:
        """Generate detailed analysis for the report."""
        try:
            detailed = {
                'trends': self._analyze_trends(),
                'patterns': self._analyze_patterns(),
                'recommendations': self._generate_recommendations()
            }
            
            return detailed
            
        except Exception as e:
            logger.warning(f"Failed to generate detailed analysis: {e}")
            return {}
    
    def _analyze_trends(self) -> Dict[str, Any]:
        """Analyze trends in the repository."""
        try:
            # Analyze problem creation trends over time
            temporal_data = self.get_temporal_analysis(90)  # 90 days
            
            trends = {
                'problem_creation_trend': 'stable',  # Would calculate actual trend
                'subject_popularity_trend': {},
                'difficulty_trend': 'increasing'  # Would calculate actual trend
            }
            
            return trends
            
        except Exception as e:
            logger.warning(f"Failed to analyze trends: {e}")
            return {}
    
    def _analyze_patterns(self) -> Dict[str, Any]:
        """Analyze patterns in the repository."""
        try:
            patterns = {
                'common_problem_types': [],
                'frequent_collaborations': [],
                'peak_activity_times': []
            }
            
            return patterns
            
        except Exception as e:
            logger.warning(f"Failed to analyze patterns: {e}")
            return {}
    
    def _generate_recommendations(self) -> List[str]:
        """Generate recommendations based on analytics."""
        try:
            recommendations = []
            
            # Analyze current state and suggest improvements
            stats = self.get_problem_statistics()
            
            if stats.get('total_problems', 0) < 10:
                recommendations.append("Consider adding more problems to build a substantial repository")
            
            subject_dist = self.get_subject_distribution()
            if len(subject_dist) == 1:
                recommendations.append("Consider diversifying subjects to cover more topics")
            
            difficulty_dist = self.get_difficulty_distribution()
            if not difficulty_dist.get(1, 0):
                recommendations.append("Consider adding beginner-level problems (difficulty 1)")
            
            return recommendations
            
        except Exception as e:
            logger.warning(f"Failed to generate recommendations: {e}")
            return []
    
    def _export_csv(self, report: Dict[str, Any], output_path: Path) -> None:
        """Export report data to CSV format."""
        import csv
        
        # Flatten the report data for CSV export
        flattened_data = []
        
        # Export problem statistics
        if 'problem_statistics' in report:
            stats = report['problem_statistics']
            flattened_data.append({
                'category': 'problem_statistics',
                'metric': 'total_problems',
                'value': stats.get('total_problems', 0)
            })
            flattened_data.append({
                'category': 'problem_statistics',
                'metric': 'canonical_problems',
                'value': stats.get('canonical_problems', 0)
            })
            flattened_data.append({
                'category': 'problem_statistics',
                'metric': 'derived_problems',
                'value': stats.get('derived_problems', 0)
            })
        
        # Export subject distribution
        if 'subject_distribution' in report:
            for subject, count in report['subject_distribution'].items():
                flattened_data.append({
                    'category': 'subject_distribution',
                    'metric': subject,
                    'value': count
                })
        
        # Write to CSV
        if flattened_data:
            with open(output_path, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['category', 'metric', 'value'])
                writer.writeheader()
                writer.writerows(flattened_data)