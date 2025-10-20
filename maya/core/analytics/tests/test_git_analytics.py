"""
Tests for the GitAnalytics class.

This module tests Git-based analytics capabilities,
repository analysis, and reporting functionality.
"""

import pytest
import tempfile
import json
import yaml
import csv
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
from datetime import datetime

from maya.core.analytics.git_analytics import GitAnalytics, GitAnalyticsError


class TestGitAnalytics:
    """Test cases for GitAnalytics."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield Path(temp_dir)
    
    @pytest.fixture
    def git_analytics(self, temp_repo_path):
        """Create GitAnalytics instance for testing."""
        return GitAnalytics(temp_repo_path)
    
    @pytest.fixture
    def mock_analytics_engine(self):
        """Create mock analytics engine."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        return mock_engine
    
    def test_initialization(self, temp_repo_path):
        """Test GitAnalytics initialization."""
        analytics = GitAnalytics(temp_repo_path)
        assert analytics.repository_path == temp_repo_path
        assert analytics.analytics_engine is not None
    
    @patch('maya.core.analytics.git_analytics.AnalyticsEngine')
    def test_get_problem_statistics_success(self, mock_engine_class, git_analytics):
        """Test successful problem statistics retrieval."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        mock_engine.get_overview_stats.return_value = {
            'total_problems': 100,
            'canonical_problems': 60,
            'derived_problems': 30,
            'variant_problems': 10
        }
        mock_engine_class.return_value = mock_engine
        
        analytics = GitAnalytics(git_analytics.repository_path)
        stats = analytics.get_problem_statistics()
        
        assert stats['total_problems'] == 100
        assert stats['canonical_problems'] == 60
        assert stats['derived_problems'] == 30
        assert stats['variant_problems'] == 10
        mock_engine.get_overview_stats.assert_called_once()
    
    @patch('maya.core.analytics.git_analytics.AnalyticsEngine')
    def test_get_problem_statistics_error(self, mock_engine_class, git_analytics):
        """Test problem statistics retrieval with error."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        mock_engine.get_overview_stats.side_effect = Exception("Database error")
        mock_engine_class.return_value = mock_engine
        
        analytics = GitAnalytics(git_analytics.repository_path)
        
        with pytest.raises(GitAnalyticsError, match="Failed to get problem statistics"):
            analytics.get_problem_statistics()
    
    @patch('maya.core.analytics.git_analytics.AnalyticsEngine')
    def test_get_subject_distribution_success(self, mock_engine_class, git_analytics):
        """Test successful subject distribution retrieval."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        mock_engine.get_subject_stats.return_value = {
            'physics': 45,
            'mathematics': 35,
            'chemistry': 20
        }
        mock_engine_class.return_value = mock_engine
        
        analytics = GitAnalytics(git_analytics.repository_path)
        distribution = analytics.get_subject_distribution()
        
        assert distribution['physics'] == 45
        assert distribution['mathematics'] == 35
        assert distribution['chemistry'] == 20
        mock_engine.get_subject_stats.assert_called_once()
    
    @patch('maya.core.analytics.git_analytics.AnalyticsEngine')
    def test_get_difficulty_distribution_success(self, mock_engine_class, git_analytics):
        """Test successful difficulty distribution retrieval."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        mock_engine.get_difficulty_stats.return_value = {
            1: 25,
            2: 40,
            3: 30,
            4: 5
        }
        mock_engine_class.return_value = mock_engine
        
        analytics = GitAnalytics(git_analytics.repository_path)
        distribution = analytics.get_difficulty_distribution()
        
        assert distribution[1] == 25
        assert distribution[2] == 40
        assert distribution[3] == 30
        assert distribution[4] == 5
        mock_engine.get_difficulty_stats.assert_called_once()
    
    def test_get_author_statistics_placeholder(self, git_analytics):
        """Test author statistics (placeholder implementation)."""
        stats = git_analytics.get_author_statistics()
        assert isinstance(stats, dict)
        # Placeholder returns empty dict
        assert stats == {}
    
    def test_get_temporal_analysis_placeholder(self, git_analytics):
        """Test temporal analysis (placeholder implementation)."""
        analysis = git_analytics.get_temporal_analysis(30)
        assert isinstance(analysis, dict)
        # Placeholder returns empty dict
        assert analysis == {}
    
    def test_get_collaboration_metrics_placeholder(self, git_analytics):
        """Test collaboration metrics (placeholder implementation)."""
        metrics = git_analytics.get_collaboration_metrics()
        assert isinstance(metrics, dict)
        # Placeholder returns empty dict
        assert metrics == {}
    
    def test_get_problem_evolution_placeholder(self, git_analytics):
        """Test problem evolution (placeholder implementation)."""
        evolution = git_analytics.get_problem_evolution("test_001")
        assert isinstance(evolution, dict)
        # Placeholder returns empty dict
        assert evolution == {}
    
    def test_get_repository_health_placeholder(self, git_analytics):
        """Test repository health (placeholder implementation)."""
        health = git_analytics.get_repository_health()
        assert isinstance(health, dict)
        # Placeholder returns empty dict
        assert health == {}
    
    @patch('maya.core.analytics.git_analytics.AnalyticsEngine')
    def test_generate_analytics_report_basic(self, mock_engine_class, git_analytics):
        """Test basic analytics report generation."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        mock_engine.get_overview_stats.return_value = {'total_problems': 50}
        mock_engine.get_subject_stats.return_value = {'physics': 30, 'math': 20}
        mock_engine.get_difficulty_stats.return_value = {1: 10, 2: 25, 3: 15}
        mock_engine_class.return_value = mock_engine
        
        analytics = GitAnalytics(git_analytics.repository_path)
        report = analytics.generate_analytics_report(include_detailed=False)
        
        assert 'generated_at' in report
        assert 'repository_path' in report
        assert 'problem_statistics' in report
        assert 'subject_distribution' in report
        assert 'difficulty_distribution' in report
        assert 'author_statistics' in report
        assert 'temporal_analysis' in report
        assert 'collaboration_metrics' in report
        assert 'repository_health' in report
        
        # Should not include detailed analysis
        assert 'detailed_analysis' not in report
        
        assert report['problem_statistics']['total_problems'] == 50
        assert report['subject_distribution']['physics'] == 30
    
    @patch('maya.core.analytics.git_analytics.AnalyticsEngine')
    def test_generate_analytics_report_detailed(self, mock_engine_class, git_analytics):
        """Test detailed analytics report generation."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        mock_engine.get_overview_stats.return_value = {'total_problems': 50}
        mock_engine.get_subject_stats.return_value = {'physics': 30}
        mock_engine.get_difficulty_stats.return_value = {1: 10, 2: 25}
        mock_engine_class.return_value = mock_engine
        
        analytics = GitAnalytics(git_analytics.repository_path)
        
        # Mock the detailed analysis methods
        analytics._generate_detailed_analysis = Mock(return_value={
            'trends': {'problem_creation_trend': 'increasing'},
            'patterns': {'common_types': ['mcq']},
            'recommendations': ['Add more problems']
        })
        
        report = analytics.generate_analytics_report(include_detailed=True)
        
        assert 'detailed_analysis' in report
        assert 'trends' in report['detailed_analysis']
        assert 'patterns' in report['detailed_analysis']
        assert 'recommendations' in report['detailed_analysis']
    
    @patch('maya.core.analytics.git_analytics.AnalyticsEngine')
    def test_generate_analytics_report_error(self, mock_engine_class, git_analytics):
        """Test analytics report generation with error."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        mock_engine.get_overview_stats.side_effect = Exception("Analytics error")
        mock_engine_class.return_value = mock_engine
        
        analytics = GitAnalytics(git_analytics.repository_path)
        
        with pytest.raises(GitAnalyticsError, match="Failed to generate analytics report"):
            analytics.generate_analytics_report()
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('json.dump')
    def test_export_analytics_data_json(self, mock_json_dump, mock_file, git_analytics):
        """Test exporting analytics data to JSON."""
        git_analytics.generate_analytics_report = Mock(return_value={
            'test_data': 'value',
            'numbers': [1, 2, 3]
        })
        
        output_path = Path("/tmp/analytics.json")
        git_analytics.export_analytics_data(output_path, format='json')
        
        mock_file.assert_called_once_with(output_path, 'w')
        mock_json_dump.assert_called_once()
        
        # Verify the data passed to json.dump
        call_args = mock_json_dump.call_args
        assert call_args[0][0]['test_data'] == 'value'
        assert call_args[1]['indent'] == 2
    
    @patch('builtins.open', new_callable=mock_open)
    @patch('yaml.dump')
    def test_export_analytics_data_yaml(self, mock_yaml_dump, mock_file, git_analytics):
        """Test exporting analytics data to YAML."""
        git_analytics.generate_analytics_report = Mock(return_value={
            'test_data': 'value',
            'numbers': [1, 2, 3]
        })
        
        output_path = Path("/tmp/analytics.yaml")
        git_analytics.export_analytics_data(output_path, format='yaml')
        
        mock_file.assert_called_once_with(output_path, 'w')
        mock_yaml_dump.assert_called_once()
        
        # Verify the data passed to yaml.dump
        call_args = mock_yaml_dump.call_args
        assert call_args[0][0]['test_data'] == 'value'
        assert call_args[1]['default_flow_style'] is False
    
    @patch('builtins.open', new_callable=mock_open)
    def test_export_analytics_data_csv(self, mock_file, git_analytics):
        """Test exporting analytics data to CSV."""
        git_analytics.generate_analytics_report = Mock(return_value={
            'problem_statistics': {
                'total_problems': 100,
                'canonical_problems': 60
            },
            'subject_distribution': {
                'physics': 45,
                'mathematics': 35
            }
        })
        
        output_path = Path("/tmp/analytics.csv")
        
        with patch('csv.DictWriter') as mock_writer_class:
            mock_writer = Mock()
            mock_writer_class.return_value = mock_writer
            
            git_analytics.export_analytics_data(output_path, format='csv')
            
            mock_file.assert_called_once_with(output_path, 'w', newline='')
            mock_writer.writeheader.assert_called_once()
            mock_writer.writerows.assert_called_once()
            
            # Verify the data structure passed to writerows
            call_args = mock_writer.writerows.call_args[0][0]
            assert len(call_args) >= 4  # At least 4 rows of data
            assert any(row['category'] == 'problem_statistics' for row in call_args)
            assert any(row['category'] == 'subject_distribution' for row in call_args)
    
    def test_export_analytics_data_unsupported_format(self, git_analytics):
        """Test exporting with unsupported format."""
        git_analytics.generate_analytics_report = Mock(return_value={})
        
        output_path = Path("/tmp/analytics.xml")
        
        with pytest.raises(GitAnalyticsError, match="Unsupported export format"):
            git_analytics.export_analytics_data(output_path, format='xml')
    
    def test_export_analytics_data_error(self, git_analytics):
        """Test export with error during file operations."""
        git_analytics.generate_analytics_report = Mock(side_effect=Exception("Report error"))
        
        output_path = Path("/tmp/analytics.json")
        
        with pytest.raises(GitAnalyticsError, match="Failed to export analytics data"):
            git_analytics.export_analytics_data(output_path, format='json')
    
    def test_generate_detailed_analysis(self, git_analytics):
        """Test detailed analysis generation."""
        # Mock the helper methods
        git_analytics._analyze_trends = Mock(return_value={'trend': 'stable'})
        git_analytics._analyze_patterns = Mock(return_value={'pattern': 'regular'})
        git_analytics._generate_recommendations = Mock(return_value=['recommendation1'])
        
        detailed = git_analytics._generate_detailed_analysis()
        
        assert 'trends' in detailed
        assert 'patterns' in detailed
        assert 'recommendations' in detailed
        assert detailed['trends']['trend'] == 'stable'
        assert detailed['patterns']['pattern'] == 'regular'
        assert 'recommendation1' in detailed['recommendations']
    
    def test_generate_detailed_analysis_error(self, git_analytics):
        """Test detailed analysis generation with error."""
        git_analytics._analyze_trends = Mock(side_effect=Exception("Trend error"))
        
        detailed = git_analytics._generate_detailed_analysis()
        
        # Should return empty dict on error
        assert detailed == {}
    
    def test_analyze_trends(self, git_analytics):
        """Test trend analysis."""
        git_analytics.get_temporal_analysis = Mock(return_value={
            'daily_counts': [1, 2, 3, 4, 5]
        })
        
        trends = git_analytics._analyze_trends()
        
        assert 'problem_creation_trend' in trends
        assert 'subject_popularity_trend' in trends
        assert 'difficulty_trend' in trends
        assert trends['problem_creation_trend'] == 'stable'
        assert trends['difficulty_trend'] == 'increasing'
    
    def test_analyze_patterns(self, git_analytics):
        """Test pattern analysis."""
        patterns = git_analytics._analyze_patterns()
        
        assert 'common_problem_types' in patterns
        assert 'frequent_collaborations' in patterns
        assert 'peak_activity_times' in patterns
        assert isinstance(patterns['common_problem_types'], list)
        assert isinstance(patterns['frequent_collaborations'], list)
        assert isinstance(patterns['peak_activity_times'], list)
    
    @patch('maya.core.analytics.git_analytics.AnalyticsEngine')
    def test_generate_recommendations(self, mock_engine_class, git_analytics):
        """Test recommendation generation."""
        mock_engine = Mock()
        mock_engine.__enter__ = Mock(return_value=mock_engine)
        mock_engine.__exit__ = Mock(return_value=None)
        mock_engine.get_overview_stats.return_value = {'total_problems': 5}
        mock_engine_class.return_value = mock_engine
        
        analytics = GitAnalytics(git_analytics.repository_path)
        analytics.get_subject_distribution = Mock(return_value={'physics': 5})
        analytics.get_difficulty_distribution = Mock(return_value={2: 3, 3: 2})
        
        recommendations = analytics._generate_recommendations()
        
        assert isinstance(recommendations, list)
        assert any("more problems" in rec.lower() for rec in recommendations)
        assert any("diversifying subjects" in rec.lower() for rec in recommendations)
        assert any("beginner-level problems" in rec.lower() for rec in recommendations)
    
    def test_generate_recommendations_error(self, git_analytics):
        """Test recommendation generation with error."""
        git_analytics.get_problem_statistics = Mock(side_effect=Exception("Stats error"))
        
        recommendations = git_analytics._generate_recommendations()
        
        # Should return empty list on error
        assert recommendations == []
    
    def test_export_csv_data_structure(self, git_analytics):
        """Test CSV export data structure."""
        report = {
            'problem_statistics': {
                'total_problems': 100,
                'canonical_problems': 60,
                'derived_problems': 40
            },
            'subject_distribution': {
                'physics': 45,
                'mathematics': 35,
                'chemistry': 20
            }
        }
        
        with patch('builtins.open', mock_open()) as mock_file:
            with patch('csv.DictWriter') as mock_writer_class:
                mock_writer = Mock()
                mock_writer_class.return_value = mock_writer
                
                git_analytics._export_csv(report, Path("/tmp/test.csv"))
                
                # Verify writer was called with correct fieldnames
                mock_writer_class.assert_called_once()
                call_args = mock_writer_class.call_args
                assert call_args[1]['fieldnames'] == ['category', 'metric', 'value']
                
                # Verify writerows was called
                mock_writer.writerows.assert_called_once()
                
                # Check the data structure
                rows = mock_writer.writerows.call_args[0][0]
                assert len(rows) >= 6  # 3 problem stats + 3 subjects
                
                # Check specific rows
                problem_stat_rows = [r for r in rows if r['category'] == 'problem_statistics']
                assert len(problem_stat_rows) == 3
                
                subject_rows = [r for r in rows if r['category'] == 'subject_distribution']
                assert len(subject_rows) == 3
    
    def test_git_analytics_error_inheritance(self):
        """Test GitAnalyticsError inheritance."""
        error = GitAnalyticsError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"