"""
REST API server for Maya Git-based repositories.

This module provides a Flask-based REST API that serves Maya problem data
directly from Git repositories, enabling dynamic web applications.
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from flask import Flask, jsonify, request, abort, send_from_directory

from flask_cors import CORS

from ..storage.git_integration import GitRepository
from ..storage.git_problem_repository import GitProblemRepository
from ..schemas import ProblemRecord


class MayaRestAPI:
    """REST API server for Maya repositories."""
    
    def __init__(self, repo_path: Path, host: str = "localhost", port: int = 5000):
        self.repo_path = Path(repo_path)
        self.host = host
        self.port = port
        
        # Initialize Git repository
        self.git_repo = GitRepository(repo_path)
        self.problem_repo = GitProblemRepository(self.git_repo)
        
        # Initialize Flask app
        self.app = Flask(__name__)
        CORS(self.app)  # Enable CORS for web applications
        
        # Setup routes
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup all API routes."""
        
        @self.app.route('/api/health')
        def health_check():
            """Health check endpoint."""
            return jsonify({
                "status": "healthy",
                "repository": str(self.repo_path),
                "timestamp": datetime.now().isoformat()
            })
        
        @self.app.route('/api/info')
        def repository_info():
            """Get repository information."""
            try:
                problems = self.problem_repo.list_problems()
                
                # Count by type
                canonical_count = len([p for p in problems if p.get("type") == "canonical"])
                derived_count = len([p for p in problems if p.get("type") == "derived"])
                variant_count = len([p for p in problems if p.get("type") == "variant"])
                
                # Get Git status
                git_status = self.git_repo.get_status()
                
                return jsonify({
                    "repository_path": str(self.repo_path),
                    "total_problems": len(problems),
                    "canonical_problems": canonical_count,
                    "derived_problems": derived_count,
                    "variant_problems": variant_count,
                    "git_status": {
                        "current_branch": git_status.current_branch,
                        "is_clean": git_status.is_clean,
                        "modified_files": len(git_status.modified),
                        "untracked_files": len(git_status.untracked)
                    },
                    "last_updated": datetime.now().isoformat()
                })
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/problems')
        def list_problems():
            """List all problems with optional filtering."""
            try:
                # Get query parameters
                problem_type = request.args.get('type')
                subject = request.args.get('subject')
                difficulty = request.args.get('difficulty')
                tag = request.args.get('tag')
                limit = request.args.get('limit', type=int)
                offset = request.args.get('offset', type=int, default=0)
                
                # Get all problems
                problems = self.problem_repo.list_problems()
                
                # Apply filters
                filtered_problems = []
                for problem in problems:
                    # Type filter
                    if problem_type and problem.get("type") != problem_type:
                        continue
                    
                    # Subject filter
                    if subject and problem.get('subject', '').lower() != subject.lower():
                        continue
                    
                    # Difficulty filter
                    if difficulty and problem.get('difficulty') != int(difficulty):
                        continue
                    
                    # Tag filter
                    if tag and tag.lower() not in [t.lower() for t in problem.get('tags', [])]:
                        continue
                    
                    filtered_problems.append(self._problem_to_dict(problem))
                
                # Apply pagination
                total = len(filtered_problems)
                if limit:
                    end = offset + limit
                    filtered_problems = filtered_problems[offset:end]
                
                return jsonify({
                    "problems": filtered_problems,
                    "total": total,
                    "offset": offset,
                    "limit": limit
                })
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/problems/<problem_id>')
        def get_problem(problem_id: str):
            """Get a specific problem by ID."""
            try:
                # Find the problem
                problems = self.problem_repo.list_problems()
                problem = next((p for p in problems if p.get("problem_id") == problem_id), None)
                
                if not problem:
                    abort(404)
                
                # Load full problem data
                problem_data = self._load_full_problem_data(problem)
                return jsonify(problem_data)
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/problems/<problem_id>/content')
        def get_problem_content(problem_id: str):
            """Get problem LaTeX content."""
            try:
                problems = self.problem_repo.list_problems()
                problem = next((p for p in problems if p.get("problem_id") == problem_id), None)
                
                if not problem:
                    abort(404)
                
                content = self._load_problem_content(problem)
                return jsonify(content)
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/problems/<problem_id>/relationships')
        def get_problem_relationships(problem_id: str):
            """Get problem relationships (parent/children)."""
            try:
                relationships = self.problem_repo.get_problem_relationships(problem_id)
                return jsonify({
                    "problem_id": problem_id,
                    "relationships": relationships
                })
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/search')
        def search_problems():
            """Search problems by query."""
            try:
                query = request.args.get('q', '').strip()
                if not query:
                    return jsonify({"problems": [], "total": 0})
                
                problems = self.problem_repo.list_problems()
                results = []
                
                for problem in problems:
                    content = self._load_problem_content(problem)
                    
                    # Search in various fields
                    searchable_text = ' '.join([
                        problem.get('problem_id', ''),
                        problem.get('subject', ''),
                        problem.get('chapter', ''),
                        ' '.join(problem.get('topics', [])),
                        ' '.join(problem.get('tags', [])),
                        content.get('latex', '')[:500]  # First 500 chars of LaTeX
                    ]).lower()
                    
                    if query.lower() in searchable_text:
                        problem_dict = self._problem_to_dict(problem)
                        # Add search relevance score (simple implementation)
                        problem_dict['relevance'] = searchable_text.count(query.lower())
                        results.append(problem_dict)
                
                # Sort by relevance
                results.sort(key=lambda x: x['relevance'], reverse=True)
                
                return jsonify({
                    "problems": results,
                    "total": len(results),
                    "query": query
                })
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/subjects')
        def list_subjects():
            """List all subjects in the repository."""
            try:
                problems = self.problem_repo.list_problems()
                subjects = set()
                
                for problem in problems:
                    if problem.get('subject'):
                        subjects.add(problem['subject'])
                
                return jsonify({
                    "subjects": sorted(list(subjects))
                })
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/tags')
        def list_tags():
            """List all tags in the repository."""
            try:
                problems = self.problem_repo.list_problems()
                tags = set()
                
                for problem in problems:
                    for tag in problem.get('tags', []):
                        tags.add(tag)
                
                return jsonify({
                    "tags": sorted(list(tags))
                })
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/stats')
        def get_statistics():
            """Get repository statistics."""
            try:
                problems = self.problem_repo.list_problems()
                
                stats = {
                    "total_problems": len(problems),
                    "by_type": {},
                    "by_subject": {},
                    "by_difficulty": {},
                    "by_status": {}
                }
                
                for problem in problems:
                    # Count by type
                    ptype = problem.get('type', 'Unknown')
                    stats["by_type"][ptype] = stats["by_type"].get(ptype, 0) + 1
                    
                    # Count by subject
                    subject = problem.get('subject', 'Unknown')
                    stats["by_subject"][subject] = stats["by_subject"].get(subject, 0) + 1
                    
                    # Count by difficulty
                    difficulty = problem.get('difficulty', 'Unknown')
                    stats["by_difficulty"][str(difficulty)] = stats["by_difficulty"].get(str(difficulty), 0) + 1
                    
                    # Count by status
                    status = problem.get('status', 'Unknown')
                    stats["by_status"][status] = stats["by_status"].get(status, 0) + 1
                
                return jsonify(stats)
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        # Static file serving for assets
        @self.app.route('/assets/<path:filename>')
        def serve_assets(filename):
            """Serve problem assets (images, etc.)."""
            assets_dir = self.repo_path / "assets"
            if assets_dir.exists():
                return send_from_directory(assets_dir, filename)
            abort(404)
    
    def _load_problem_metadata(self, problem: Dict) -> Dict:
        """Load problem metadata from YAML file."""
        problem_dir = self.repo_path / problem.get("type") / problem.get("problem_id")
        metadata_file = problem_dir / "metadata.yaml"
        
        if metadata_file.exists():
            with open(metadata_file, 'r') as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def _load_problem_content(self, problem: Dict) -> Dict:
        """Load problem LaTeX content."""
        problem_dir = self.repo_path / problem.get("type") / problem.get("problem_id")
        
        content = {}
        
        # Load LaTeX content
        latex_file = problem_dir / "problem.tex"
        if latex_file.exists():
            content["latex"] = latex_file.read_text()
        
        # Load solution if exists
        solution_file = problem_dir / "solution.tex"
        if solution_file.exists():
            content["solution"] = solution_file.read_text()
        
        return content
    
    def _load_full_problem_data(self, problem: Dict) -> Dict:
        """Load complete problem data including metadata and content."""
        content = self._load_problem_content(problem)
        
        return {
            "problem_id": problem.get("problem_id"),
            "type": problem.get("type"),
            "metadata": problem,  # The problem dict already contains metadata
            "content": content,
            "last_updated": datetime.now().isoformat()
        }
    
    def _problem_to_dict(self, problem: Dict, metadata: Optional[Dict] = None) -> Dict:
        """Convert problem dictionary to API format."""
        return {
            "problem_id": problem.get("problem_id"),
            "type": problem.get("type"),
            "subject": problem.get('subject'),
            "chapter": problem.get('chapter'),
            "topics": problem.get('topics', []),
            "difficulty": problem.get('difficulty'),
            "tags": problem.get('tags', []),
            "status": problem.get('status'),
            "created_at": problem.get('created_at'),
            "created_by": problem.get('created_by')
        }
    
    def run(self, debug: bool = False):
        """Run the Flask development server."""
        print(f"🚀 Starting Maya REST API server...")
        print(f"📁 Repository: {self.repo_path}")
        print(f"🌐 Server: http://{self.host}:{self.port}")
        print(f"📋 API Documentation: http://{self.host}:{self.port}/api/health")
        
        self.app.run(host=self.host, port=self.port, debug=debug)


def create_api_server(repo_path: Path, host: str = "localhost", port: int = 5000) -> MayaRestAPI:
    """Create and configure a Maya REST API server."""
    return MayaRestAPI(repo_path, host, port)


# CLI command for running the API server
def run_api_server(repo_path: Path, host: str = "localhost", port: int = 5000, debug: bool = False):
    """Run the Maya REST API server from CLI."""
    api = create_api_server(repo_path, host, port)
    api.run(debug=debug)