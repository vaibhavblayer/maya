"""
Tests for the ReviewTools class.

This module tests review functionality for Maya collaboration features.
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
from datetime import datetime

from maya.core.collaboration.review_tools import ReviewTools, ReviewToolsError


class TestReviewTools:
    """Test cases for ReviewTools."""
    
    @pytest.fixture
    def temp_repo_path(self, tmp_path):
        """Create temporary repository path."""
        return tmp_path / "test_repo"
    
    @pytest.fixture
    def review_tools(self, temp_repo_path):
        """Create ReviewTools instance for testing."""
        temp_repo_path.mkdir(parents=True, exist_ok=True)
        return ReviewTools(temp_repo_path)
    
    @pytest.fixture
    def sample_review_data(self):
        """Sample review data for testing."""
        return {
            'review_id': 'phy_001_alice_20240115_103000',
            'problem_id': 'phy_001',
            'reviewer': 'alice',
            'review_type': 'general',
            'created_at': '2024-01-15T10:30:00',
            'status': 'pending',
            'comments': [],
            'overall_rating': None,
            'recommendations': []
        }
    
    def test_initialization(self, temp_repo_path):
        """Test ReviewTools initialization."""
        review_tools = ReviewTools(temp_repo_path)
        
        assert review_tools.repository_path == temp_repo_path
        assert review_tools.reviews_dir == temp_repo_path / ".maya" / "reviews"
        assert review_tools.reviews_dir.exists()
    
    def test_create_review_success(self, review_tools):
        """Test successful review creation."""
        with patch('maya.core.collaboration.review_tools.datetime') as mock_datetime:
            mock_datetime.now.return_value.strftime.return_value = '20240115_103000'
            mock_datetime.now.return_value.isoformat.return_value = '2024-01-15T10:30:00'
            
            with patch.object(review_tools, '_save_review_data') as mock_save:
                review_id = review_tools.create_review('phy_001', 'alice', 'general')
                
                assert review_id == 'phy_001_alice_20240115_103000'
                mock_save.assert_called_once()
                
                # Check the review data structure
                call_args = mock_save.call_args[0]
                review_data = call_args[1]
                
                assert review_data['review_id'] == review_id
                assert review_data['problem_id'] == 'phy_001'
                assert review_data['reviewer'] == 'alice'
                assert review_data['review_type'] == 'general'
                assert review_data['status'] == 'pending'
                assert review_data['comments'] == []
                assert review_data['overall_rating'] is None
                assert review_data['recommendations'] == []
    
    def test_create_review_error(self, review_tools):
        """Test review creation with error."""
        with patch.object(review_tools, '_save_review_data', side_effect=Exception("Save failed")):
            with pytest.raises(ReviewToolsError, match="Failed to create review"):
                review_tools.create_review('phy_001', 'alice')
    
    def test_add_comment_success(self, review_tools, sample_review_data):
        """Test successful comment addition."""
        with patch.object(review_tools, '_load_review_data', return_value=sample_review_data):
            with patch.object(review_tools, '_save_review_data') as mock_save:
                with patch('maya.core.collaboration.review_tools.datetime') as mock_datetime:
                    mock_datetime.now.return_value.isoformat.return_value = '2024-01-15T11:00:00'
                    
                    review_tools.add_comment('test_review', 'Great problem!', line_number=5, severity='info')
                    
                    mock_save.assert_called_once()
                    
                    # Check the updated review data
                    call_args = mock_save.call_args[0]
                    updated_data = call_args[1]
                    
                    assert len(updated_data['comments']) == 1
                    comment = updated_data['comments'][0]
                    assert comment['comment'] == 'Great problem!'
                    assert comment['line_number'] == 5
                    assert comment['severity'] == 'info'
                    assert comment['timestamp'] == '2024-01-15T11:00:00'
    
    def test_add_comment_error(self, review_tools):
        """Test comment addition with error."""
        with patch.object(review_tools, '_load_review_data', side_effect=Exception("Load failed")):
            with pytest.raises(ReviewToolsError, match="Failed to add comment to review"):
                review_tools.add_comment('test_review', 'Comment')
    
    def test_set_overall_rating_success(self, review_tools, sample_review_data):
        """Test successful rating setting."""
        with patch.object(review_tools, '_load_review_data', return_value=sample_review_data):
            with patch.object(review_tools, '_save_review_data') as mock_save:
                with patch('maya.core.collaboration.review_tools.datetime') as mock_datetime:
                    mock_datetime.now.return_value.isoformat.return_value = '2024-01-15T11:30:00'
                    
                    review_tools.set_overall_rating('test_review', 4, 'Excellent problem')
                    
                    mock_save.assert_called_once()
                    
                    # Check the updated review data
                    call_args = mock_save.call_args[0]
                    updated_data = call_args[1]
                    
                    rating = updated_data['overall_rating']
                    assert rating['rating'] == 4
                    assert rating['justification'] == 'Excellent problem'
                    assert rating['timestamp'] == '2024-01-15T11:30:00'
    
    def test_set_overall_rating_invalid_rating(self, review_tools, sample_review_data):
        """Test rating setting with invalid rating."""
        with patch.object(review_tools, '_load_review_data', return_value=sample_review_data):
            with pytest.raises(ReviewToolsError, match="Rating must be between 1 and 5"):
                review_tools.set_overall_rating('test_review', 6)
            
            with pytest.raises(ReviewToolsError, match="Rating must be between 1 and 5"):
                review_tools.set_overall_rating('test_review', 0)
    
    def test_set_overall_rating_error(self, review_tools):
        """Test rating setting with error."""
        with patch.object(review_tools, '_load_review_data', side_effect=Exception("Load failed")):
            with pytest.raises(ReviewToolsError, match="Failed to set rating for review"):
                review_tools.set_overall_rating('test_review', 4)
    
    def test_add_recommendation_success(self, review_tools, sample_review_data):
        """Test successful recommendation addition."""
        with patch.object(review_tools, '_load_review_data', return_value=sample_review_data):
            with patch.object(review_tools, '_save_review_data') as mock_save:
                with patch('maya.core.collaboration.review_tools.datetime') as mock_datetime:
                    mock_datetime.now.return_value.isoformat.return_value = '2024-01-15T12:00:00'
                    
                    review_tools.add_recommendation('test_review', 'Add more examples', 'high')
                    
                    mock_save.assert_called_once()
                    
                    # Check the updated review data
                    call_args = mock_save.call_args[0]
                    updated_data = call_args[1]
                    
                    assert len(updated_data['recommendations']) == 1
                    recommendation = updated_data['recommendations'][0]
                    assert recommendation['recommendation'] == 'Add more examples'
                    assert recommendation['priority'] == 'high'
                    assert recommendation['timestamp'] == '2024-01-15T12:00:00'
    
    def test_add_recommendation_error(self, review_tools):
        """Test recommendation addition with error."""
        with patch.object(review_tools, '_load_review_data', side_effect=Exception("Load failed")):
            with pytest.raises(ReviewToolsError, match="Failed to add recommendation to review"):
                review_tools.add_recommendation('test_review', 'Recommendation')
    
    def test_complete_review_success(self, review_tools, sample_review_data):
        """Test successful review completion."""
        with patch.object(review_tools, '_load_review_data', return_value=sample_review_data):
            with patch.object(review_tools, '_save_review_data') as mock_save:
                with patch('maya.core.collaboration.review_tools.datetime') as mock_datetime:
                    mock_datetime.now.return_value.isoformat.return_value = '2024-01-15T15:00:00'
                    
                    review_tools.complete_review('test_review', 'approve')
                    
                    mock_save.assert_called_once()
                    
                    # Check the updated review data
                    call_args = mock_save.call_args[0]
                    updated_data = call_args[1]
                    
                    assert updated_data['status'] == 'completed'
                    assert updated_data['final_decision'] == 'approve'
                    assert updated_data['completed_at'] == '2024-01-15T15:00:00'
    
    def test_complete_review_invalid_decision(self, review_tools, sample_review_data):
        """Test review completion with invalid decision."""
        with patch.object(review_tools, '_load_review_data', return_value=sample_review_data):
            with pytest.raises(ReviewToolsError, match="Invalid decision"):
                review_tools.complete_review('test_review', 'invalid_decision')
    
    def test_complete_review_error(self, review_tools):
        """Test review completion with error."""
        with patch.object(review_tools, '_load_review_data', side_effect=Exception("Load failed")):
            with pytest.raises(ReviewToolsError, match="Failed to complete review"):
                review_tools.complete_review('test_review', 'approve')
    
    def test_get_review_success(self, review_tools, sample_review_data):
        """Test successful review retrieval."""
        with patch.object(review_tools, '_load_review_data', return_value=sample_review_data):
            review = review_tools.get_review('test_review')
            
            assert review == sample_review_data
    
    def test_get_review_error(self, review_tools):
        """Test review retrieval with error."""
        with patch.object(review_tools, '_load_review_data', side_effect=Exception("Load failed")):
            with pytest.raises(ReviewToolsError, match="Failed to get review"):
                review_tools.get_review('test_review')
    
    def test_list_reviews_success(self, review_tools):
        """Test successful review listing."""
        # Mock multiple review files
        mock_files = [
            Path('review1.json'),
            Path('review2.json'),
            Path('review3.json')
        ]
        
        mock_review_data = [
            {
                'review_id': 'review1',
                'problem_id': 'phy_001',
                'reviewer': 'alice',
                'review_type': 'general',
                'status': 'pending',
                'created_at': '2024-01-15T10:00:00',
                'comments': [{'comment': 'Good'}],
                'overall_rating': {'rating': 4},
                'final_decision': None
            },
            {
                'review_id': 'review2',
                'problem_id': 'phy_002',
                'reviewer': 'bob',
                'review_type': 'technical',
                'status': 'completed',
                'created_at': '2024-01-15T11:00:00',
                'comments': [],
                'overall_rating': {'rating': 3},
                'final_decision': 'approve'
            },
            {
                'review_id': 'review3',
                'problem_id': 'phy_001',
                'reviewer': 'carol',
                'review_type': 'content',
                'status': 'pending',
                'created_at': '2024-01-15T12:00:00',
                'comments': [{'comment': 'Fix this'}, {'comment': 'And this'}],
                'overall_rating': None,
                'final_decision': None
            }
        ]
        
        with patch.object(review_tools.reviews_dir, 'glob', return_value=mock_files):
            with patch.object(review_tools, '_load_review_data', side_effect=mock_review_data):
                
                # Test listing all reviews
                all_reviews = review_tools.list_reviews()
                assert len(all_reviews) == 3
                
                # Test filtering by problem_id
                phy_001_reviews = review_tools.list_reviews(problem_id='phy_001')
                assert len(phy_001_reviews) == 2
                assert all(r['problem_id'] == 'phy_001' for r in phy_001_reviews)
                
                # Test filtering by reviewer
                alice_reviews = review_tools.list_reviews(reviewer='alice')
                assert len(alice_reviews) == 1
                assert alice_reviews[0]['reviewer'] == 'alice'
                
                # Test filtering by status
                pending_reviews = review_tools.list_reviews(status='pending')
                assert len(pending_reviews) == 2
                assert all(r['status'] == 'pending' for r in pending_reviews)
                
                # Check review summary structure
                review = all_reviews[0]
                expected_fields = [
                    'review_id', 'problem_id', 'reviewer', 'review_type',
                    'status', 'created_at', 'comment_count', 'overall_rating', 'final_decision'
                ]
                for field in expected_fields:
                    assert field in review
    
    def test_list_reviews_with_load_error(self, review_tools):
        """Test review listing with some load errors."""
        mock_files = [Path('review1.json'), Path('review2.json')]
        
        def mock_load_side_effect(review_id):
            if review_id == 'review1':
                return {
                    'review_id': 'review1',
                    'problem_id': 'phy_001',
                    'reviewer': 'alice',
                    'review_type': 'general',
                    'status': 'pending',
                    'created_at': '2024-01-15T10:00:00',
                    'comments': [],
                    'overall_rating': None,
                    'final_decision': None
                }
            else:
                raise Exception("Load failed")
        
        with patch.object(review_tools.reviews_dir, 'glob', return_value=mock_files):
            with patch.object(review_tools, '_load_review_data', side_effect=mock_load_side_effect):
                
                reviews = review_tools.list_reviews()
                # Should return only the successfully loaded review
                assert len(reviews) == 1
                assert reviews[0]['review_id'] == 'review1'
    
    def test_list_reviews_error(self, review_tools):
        """Test review listing with error."""
        with patch.object(review_tools.reviews_dir, 'glob', side_effect=Exception("Glob failed")):
            with pytest.raises(ReviewToolsError, match="Failed to list reviews"):
                review_tools.list_reviews()
    
    def test_generate_review_report_success(self, review_tools):
        """Test successful review report generation."""
        mock_reviews = [
            {
                'review_id': 'review1',
                'problem_id': 'phy_001',
                'reviewer': 'alice',
                'status': 'completed',
                'overall_rating': 4,
                'final_decision': 'approve',
                'comment_count': 2
            },
            {
                'review_id': 'review2',
                'problem_id': 'phy_001',
                'reviewer': 'bob',
                'status': 'completed',
                'overall_rating': 3,
                'final_decision': 'needs_changes',
                'comment_count': 1
            },
            {
                'review_id': 'review3',
                'problem_id': 'phy_001',
                'reviewer': 'carol',
                'status': 'pending',
                'overall_rating': None,
                'final_decision': None,
                'comment_count': 0
            }
        ]
        
        mock_detailed_reviews = [
            {'recommendations': [{'priority': 'high'}, {'priority': 'medium'}]},
            {'recommendations': [{'priority': 'low'}]},
            {'recommendations': []}
        ]
        
        with patch.object(review_tools, 'list_reviews', return_value=mock_reviews):
            with patch.object(review_tools, 'get_review', side_effect=mock_detailed_reviews):
                
                report = review_tools.generate_review_report('phy_001')
                
                assert report['problem_id'] == 'phy_001'
                assert report['total_reviews'] == 3
                assert report['completed_reviews'] == 2
                assert report['pending_reviews'] == 1
                assert report['average_rating'] == 3.5  # (4 + 3) / 2
                assert report['decisions']['approve'] == 1
                assert report['decisions']['needs_changes'] == 1
                assert report['decisions']['reject'] == 0
                
                # Check review summary
                assert len(report['review_summary']) == 3
                summary = report['review_summary'][0]
                assert 'reviewer' in summary
                assert 'rating' in summary
                assert 'decision' in summary
                assert 'comment_count' in summary
                assert 'high_priority_recommendations' in summary
    
    def test_generate_review_report_error(self, review_tools):
        """Test review report generation with error."""
        with patch.object(review_tools, 'list_reviews', side_effect=Exception("List failed")):
            with pytest.raises(ReviewToolsError, match="Failed to generate review report"):
                review_tools.generate_review_report('phy_001')
    
    def test_load_review_data_success(self, review_tools, sample_review_data):
        """Test successful review data loading."""
        mock_file_content = json.dumps(sample_review_data)
        
        with patch('builtins.open', mock_open(read_data=mock_file_content)):
            with patch.object(Path, 'exists', return_value=True):
                
                data = review_tools._load_review_data('test_review')
                assert data == sample_review_data
    
    def test_load_review_data_file_not_found(self, review_tools):
        """Test review data loading with file not found."""
        with patch.object(Path, 'exists', return_value=False):
            with pytest.raises(ReviewToolsError, match="Review not found"):
                review_tools._load_review_data('nonexistent_review')
    
    def test_load_review_data_json_error(self, review_tools):
        """Test review data loading with JSON error."""
        with patch('builtins.open', mock_open(read_data='invalid json')):
            with patch.object(Path, 'exists', return_value=True):
                with pytest.raises(json.JSONDecodeError):
                    review_tools._load_review_data('test_review')
    
    def test_save_review_data_success(self, review_tools, sample_review_data):
        """Test successful review data saving."""
        mock_file = mock_open()
        
        with patch('builtins.open', mock_file):
            review_file = Path('test_review.json')
            review_tools._save_review_data(review_file, sample_review_data)
            
            # Check that file was opened for writing
            mock_file.assert_called_once_with(review_file, 'w')
            
            # Check that JSON was written
            handle = mock_file()
            written_content = ''.join(call.args[0] for call in handle.write.call_args_list)
            written_data = json.loads(written_content)
            assert written_data == sample_review_data
    
    def test_save_review_data_error(self, review_tools, sample_review_data):
        """Test review data saving with error."""
        with patch('builtins.open', side_effect=Exception("Write failed")):
            review_file = Path('test_review.json')
            with pytest.raises(Exception, match="Write failed"):
                review_tools._save_review_data(review_file, sample_review_data)
    
    def test_review_workflow_integration(self, review_tools):
        """Test complete review workflow integration."""
        with patch.object(review_tools, '_save_review_data') as mock_save:
            with patch.object(review_tools, '_load_review_data') as mock_load:
                with patch('maya.core.collaboration.review_tools.datetime') as mock_datetime:
                    
                    # Mock datetime for consistent timestamps
                    mock_datetime.now.return_value.strftime.return_value = '20240115_103000'
                    mock_datetime.now.return_value.isoformat.return_value = '2024-01-15T10:30:00'
                    
                    # Create review
                    review_id = review_tools.create_review('phy_001', 'alice', 'content')
                    assert review_id == 'phy_001_alice_20240115_103000'
                    
                    # Mock the created review data for subsequent operations
                    created_review = {
                        'review_id': review_id,
                        'problem_id': 'phy_001',
                        'reviewer': 'alice',
                        'review_type': 'content',
                        'created_at': '2024-01-15T10:30:00',
                        'status': 'pending',
                        'comments': [],
                        'overall_rating': None,
                        'recommendations': []
                    }
                    mock_load.return_value = created_review.copy()
                    
                    # Add comments
                    review_tools.add_comment(review_id, 'Good problem structure', severity='info')
                    review_tools.add_comment(review_id, 'Fix equation on line 15', line_number=15, severity='warning')
                    
                    # Add recommendations
                    review_tools.add_recommendation(review_id, 'Add more examples', 'medium')
                    review_tools.add_recommendation(review_id, 'Improve diagram quality', 'high')
                    
                    # Set rating
                    review_tools.set_overall_rating(review_id, 4, 'Good problem with minor issues')
                    
                    # Complete review
                    review_tools.complete_review(review_id, 'needs_changes')
                    
                    # Verify all operations were called
                    assert mock_save.call_count == 6  # create + 2 comments + 2 recommendations + rating + complete
                    assert mock_load.call_count == 5  # All operations except create