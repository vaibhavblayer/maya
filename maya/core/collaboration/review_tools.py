"""
Review tools for Maya collaboration module.

This module provides tools for code review, problem review,
and collaborative feedback processes.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class ReviewToolsError(Exception):
    """Exception for review tools operations."""
    pass


class ReviewTools:
    """
    Review tools for Maya collaboration operations.
    
    Provides tools for reviewing problems, LaTeX content,
    and managing collaborative feedback.
    """
    
    def __init__(self, repository_path: Path):
        """
        Initialize review tools.
        
        Args:
            repository_path: Path to the Git repository
        """
        self.repository_path = Path(repository_path)
        self.reviews_dir = self.repository_path / ".maya" / "reviews"
        self.reviews_dir.mkdir(parents=True, exist_ok=True)
    
    def create_review(self, problem_id: str, reviewer: str, review_type: str = "general") -> str:
        """
        Create a new review for a problem.
        
        Args:
            problem_id: Problem identifier
            reviewer: Reviewer identifier
            review_type: Type of review (general, technical, content)
            
        Returns:
            str: Review ID
        """
        try:
            review_id = f"{problem_id}_{reviewer}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            review_data = {
                'review_id': review_id,
                'problem_id': problem_id,
                'reviewer': reviewer,
                'review_type': review_type,
                'created_at': datetime.now().isoformat(),
                'status': 'pending',
                'comments': [],
                'overall_rating': None,
                'recommendations': []
            }
            
            review_file = self.reviews_dir / f"{review_id}.json"
            self._save_review_data(review_file, review_data)
            
            logger.info(f"Created review: {review_id}")
            return review_id
            
        except Exception as e:
            raise ReviewToolsError(f"Failed to create review: {e}")
    
    def add_comment(self, review_id: str, comment: str, line_number: Optional[int] = None,
                   severity: str = "info") -> None:
        """
        Add a comment to a review.
        
        Args:
            review_id: Review identifier
            comment: Comment text
            line_number: Optional line number for LaTeX content
            severity: Comment severity (info, warning, error)
        """
        try:
            review_data = self._load_review_data(review_id)
            
            comment_data = {
                'comment': comment,
                'line_number': line_number,
                'severity': severity,
                'timestamp': datetime.now().isoformat()
            }
            
            review_data['comments'].append(comment_data)
            
            review_file = self.reviews_dir / f"{review_id}.json"
            self._save_review_data(review_file, review_data)
            
            logger.info(f"Added comment to review {review_id}")
            
        except Exception as e:
            raise ReviewToolsError(f"Failed to add comment to review {review_id}: {e}")
    
    def set_overall_rating(self, review_id: str, rating: int, justification: str = "") -> None:
        """
        Set overall rating for a review.
        
        Args:
            review_id: Review identifier
            rating: Rating (1-5 scale)
            justification: Optional justification for the rating
        """
        try:
            if not 1 <= rating <= 5:
                raise ReviewToolsError("Rating must be between 1 and 5")
            
            review_data = self._load_review_data(review_id)
            
            review_data['overall_rating'] = {
                'rating': rating,
                'justification': justification,
                'timestamp': datetime.now().isoformat()
            }
            
            review_file = self.reviews_dir / f"{review_id}.json"
            self._save_review_data(review_file, review_data)
            
            logger.info(f"Set rating {rating} for review {review_id}")
            
        except Exception as e:
            raise ReviewToolsError(f"Failed to set rating for review {review_id}: {e}")
    
    def add_recommendation(self, review_id: str, recommendation: str, priority: str = "medium") -> None:
        """
        Add a recommendation to a review.
        
        Args:
            review_id: Review identifier
            recommendation: Recommendation text
            priority: Priority level (low, medium, high)
        """
        try:
            review_data = self._load_review_data(review_id)
            
            recommendation_data = {
                'recommendation': recommendation,
                'priority': priority,
                'timestamp': datetime.now().isoformat()
            }
            
            review_data['recommendations'].append(recommendation_data)
            
            review_file = self.reviews_dir / f"{review_id}.json"
            self._save_review_data(review_file, review_data)
            
            logger.info(f"Added recommendation to review {review_id}")
            
        except Exception as e:
            raise ReviewToolsError(f"Failed to add recommendation to review {review_id}: {e}")
    
    def complete_review(self, review_id: str, final_decision: str) -> None:
        """
        Complete a review with a final decision.
        
        Args:
            review_id: Review identifier
            final_decision: Final decision (approve, reject, needs_changes)
        """
        try:
            valid_decisions = {'approve', 'reject', 'needs_changes'}
            if final_decision not in valid_decisions:
                raise ReviewToolsError(f"Invalid decision. Must be one of: {valid_decisions}")
            
            review_data = self._load_review_data(review_id)
            
            review_data['status'] = 'completed'
            review_data['final_decision'] = final_decision
            review_data['completed_at'] = datetime.now().isoformat()
            
            review_file = self.reviews_dir / f"{review_id}.json"
            self._save_review_data(review_file, review_data)
            
            logger.info(f"Completed review {review_id} with decision: {final_decision}")
            
        except Exception as e:
            raise ReviewToolsError(f"Failed to complete review {review_id}: {e}")
    
    def get_review(self, review_id: str) -> Dict[str, Any]:
        """
        Get review data.
        
        Args:
            review_id: Review identifier
            
        Returns:
            Dict: Review data
        """
        try:
            return self._load_review_data(review_id)
            
        except Exception as e:
            raise ReviewToolsError(f"Failed to get review {review_id}: {e}")
    
    def list_reviews(self, problem_id: Optional[str] = None, 
                    reviewer: Optional[str] = None,
                    status: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List reviews with optional filtering.
        
        Args:
            problem_id: Optional problem ID filter
            reviewer: Optional reviewer filter
            status: Optional status filter
            
        Returns:
            List[Dict]: List of review summaries
        """
        try:
            reviews = []
            
            for review_file in self.reviews_dir.glob("*.json"):
                try:
                    review_data = self._load_review_data(review_file.stem)
                    
                    # Apply filters
                    if problem_id and review_data.get('problem_id') != problem_id:
                        continue
                    
                    if reviewer and review_data.get('reviewer') != reviewer:
                        continue
                    
                    if status and review_data.get('status') != status:
                        continue
                    
                    # Create summary
                    review_summary = {
                        'review_id': review_data['review_id'],
                        'problem_id': review_data['problem_id'],
                        'reviewer': review_data['reviewer'],
                        'review_type': review_data['review_type'],
                        'status': review_data['status'],
                        'created_at': review_data['created_at'],
                        'comment_count': len(review_data.get('comments', [])),
                        'overall_rating': review_data.get('overall_rating', {}).get('rating'),
                        'final_decision': review_data.get('final_decision')
                    }
                    
                    reviews.append(review_summary)
                    
                except Exception as e:
                    logger.warning(f"Failed to load review {review_file}: {e}")
            
            # Sort by creation date (newest first)
            reviews.sort(key=lambda x: x['created_at'], reverse=True)
            
            return reviews
            
        except Exception as e:
            raise ReviewToolsError(f"Failed to list reviews: {e}")
    
    def generate_review_report(self, problem_id: str) -> Dict[str, Any]:
        """
        Generate a comprehensive review report for a problem.
        
        Args:
            problem_id: Problem identifier
            
        Returns:
            Dict: Review report
        """
        try:
            reviews = self.list_reviews(problem_id=problem_id)
            
            report = {
                'problem_id': problem_id,
                'total_reviews': len(reviews),
                'completed_reviews': len([r for r in reviews if r['status'] == 'completed']),
                'pending_reviews': len([r for r in reviews if r['status'] == 'pending']),
                'average_rating': 0,
                'decisions': {
                    'approve': 0,
                    'reject': 0,
                    'needs_changes': 0
                },
                'review_summary': []
            }
            
            # Calculate statistics
            ratings = [r['overall_rating'] for r in reviews if r['overall_rating'] is not None]
            if ratings:
                report['average_rating'] = sum(ratings) / len(ratings)
            
            for review in reviews:
                if review['final_decision']:
                    report['decisions'][review['final_decision']] += 1
                
                # Get detailed review data for summary
                detailed_review = self.get_review(review['review_id'])
                report['review_summary'].append({
                    'reviewer': review['reviewer'],
                    'rating': review['overall_rating'],
                    'decision': review['final_decision'],
                    'comment_count': review['comment_count'],
                    'high_priority_recommendations': len([
                        r for r in detailed_review.get('recommendations', [])
                        if r.get('priority') == 'high'
                    ])
                })
            
            return report
            
        except Exception as e:
            raise ReviewToolsError(f"Failed to generate review report for {problem_id}: {e}")
    
    def _load_review_data(self, review_id: str) -> Dict[str, Any]:
        """Load review data from file."""
        import json
        
        review_file = self.reviews_dir / f"{review_id}.json"
        
        if not review_file.exists():
            raise ReviewToolsError(f"Review not found: {review_id}")
        
        with open(review_file, 'r') as f:
            return json.load(f)
    
    def _save_review_data(self, review_file: Path, review_data: Dict[str, Any]) -> None:
        """Save review data to file."""
        import json
        
        with open(review_file, 'w') as f:
            json.dump(review_data, f, indent=2)