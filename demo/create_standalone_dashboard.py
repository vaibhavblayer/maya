#!/usr/bin/env python3
"""
Create a standalone dashboard HTML file with embedded CSS and JavaScript.
This bypasses the Jinja2 template system to create a working demo.
"""

import json
from pathlib import Path

def create_standalone_dashboard():
    """Create a standalone dashboard with embedded styles and scripts."""
    
    output_path = Path(__file__).parent / "standalone_dashboard_test"
    output_path.mkdir(exist_ok=True)
    
    # Create API directory and test data
    api_dir = output_path / "api"
    api_dir.mkdir(exist_ok=True)
    
    # Comprehensive test data
    problems_data = [
        {
            "problem_id": "phy_mechanics_001",
            "type": "canonical",
            "subject": "Physics",
            "chapter": "Classical Mechanics",
            "topics": ["kinematics", "projectile motion", "vectors"],
            "difficulty": 2,
            "tags": ["calculation", "physics", "motion", "beginner"],
            "status": "approved",
            "created_at": "2024-01-15T10:00:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_mcq_single",
            "type": "derived",
            "subject": "Physics",
            "chapter": "Classical Mechanics",
            "topics": ["kinematics", "projectile motion"],
            "difficulty": 2,
            "tags": ["mcq", "multiple-choice", "quick"],
            "status": "approved",
            "created_at": "2024-01-15T11:00:00Z"
        }
    ]
    
    # Add more test data
    problems_data.extend([
        {
            "problem_id": "phy_mechanics_001_integer_single",
            "type": "derived",
            "subject": "Physics", 
            "chapter": "Classical Mechanics",
            "topics": ["kinematics"],
            "difficulty": 2,
            "tags": ["integer", "numerical", "calculation"],
            "status": "approved",
            "created_at": "2024-01-15T11:30:00Z"
        }
    ])
    
    return output_path, problems_data

if __name__ == "__main__":
    create_standalone_dashboard()