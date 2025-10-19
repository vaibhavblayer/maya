#!/usr/bin/env python3
"""
Test script for the advanced filtering system in the enhanced dashboard.
"""

import json
import sys
from pathlib import Path

# Add the maya package to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

def create_advanced_filtering_test():
    """Create a test site to demonstrate the advanced filtering system."""
    
    output_path = Path(__file__).parent / "advanced_filtering_test"
    output_path.mkdir(exist_ok=True)
    
    print(f"🔧 Creating advanced filtering test...")
    
    # Create API directory and comprehensive test data
    api_dir = output_path / "api"
    api_dir.mkdir(exist_ok=True)
    
    # Comprehensive test data with diverse attributes for filtering
    problems_data = [
        # Physics problems - Classical Mechanics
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
        },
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
        },
        {
            "problem_id": "phy_mechanics_001_var_001",
            "type": "variant",
            "subject": "Physics",
            "chapter": "Classical Mechanics",
            "topics": ["kinematics", "projectile motion"],
            "difficulty": 2,
            "tags": ["variant", "alternative", "practice"],
            "status": "approved",
            "created_at": "2024-01-15T12:00:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_var_002",
            "type": "variant",
            "subject": "Physics",
            "chapter": "Classical Mechanics",
            "topics": ["kinematics", "projectile motion"],
            "difficulty": 3,
            "tags": ["variant", "challenging", "advanced"],
            "status": "approved",
            "created_at": "2024-01-15T12:30:00Z"
        },
        
        # Physics problems - Thermodynamics
        {
            "problem_id": "phy_thermo_001",
            "type": "canonical",
            "subject": "Physics",
            "chapter": "Thermodynamics",
            "topics": ["heat transfer", "entropy", "ideal gas"],
            "difficulty": 3,
            "tags": ["thermodynamics", "heat", "advanced"],
            "status": "approved",
            "created_at": "2024-01-20T10:00:00Z"
        },
        {
            "problem_id": "phy_thermo_001_essay_long",
            "type": "derived",
            "subject": "Physics",
            "chapter": "Thermodynamics",
            "topics": ["heat transfer", "entropy"],
            "difficulty": 4,
            "tags": ["essay", "explanation", "theory"],
            "status": "draft",
            "created_at": "2024-01-20T11:00:00Z"
        },
        
        # Mathematics problems - Algebra
        {
            "problem_id": "math_algebra_001",
            "type": "canonical",
            "subject": "Mathematics",
            "chapter": "Algebra",
            "topics": ["quadratic equations", "factoring", "polynomials"],
            "difficulty": 2,
            "tags": ["algebra", "equations", "intermediate"],
            "status": "approved",
            "created_at": "2024-01-16T10:00:00Z"
        },
        {
            "problem_id": "math_algebra_001_mcq_single",
            "type": "derived",
            "subject": "Mathematics",
            "chapter": "Algebra",
            "topics": ["quadratic equations", "factoring"],
            "difficulty": 2,
            "tags": ["mcq", "algebra", "quick"],
            "status": "approved",
            "created_at": "2024-01-16T11:00:00Z"
        },
        {
            "problem_id": "math_algebra_002",
            "type": "canonical",
            "subject": "Mathematics",
            "chapter": "Algebra",
            "topics": ["linear equations", "systems", "matrices"],
            "difficulty": 3,
            "tags": ["algebra", "systems", "matrices", "advanced"],
            "status": "review",
            "created_at": "2024-01-25T10:00:00Z"
        },
        
        # Mathematics problems - Calculus
        {
            "problem_id": "math_calculus_001",
            "type": "canonical",
            "subject": "Mathematics",
            "chapter": "Calculus",
            "topics": ["derivatives", "limits", "continuity"],
            "difficulty": 4,
            "tags": ["calculus", "derivatives", "advanced", "theory"],
            "status": "approved",
            "created_at": "2024-01-17T10:00:00Z"
        },
        {
            "problem_id": "math_calculus_001_var_001",
            "type": "variant",
            "subject": "Mathematics",
            "chapter": "Calculus",
            "topics": ["derivatives", "chain rule"],
            "difficulty": 4,
            "tags": ["variant", "calculus", "challenging"],
            "status": "approved",
            "created_at": "2024-01-17T12:00:00Z"
        },
        
        # Chemistry problems - Organic Chemistry
        {
            "problem_id": "chem_organic_001",
            "type": "canonical",
            "subject": "Chemistry",
            "chapter": "Organic Chemistry",
            "topics": ["hydrocarbons", "nomenclature", "isomers"],
            "difficulty": 2,
            "tags": ["organic", "naming", "structures"],
            "status": "approved",
            "created_at": "2024-01-18T10:00:00Z"
        },
        {
            "problem_id": "chem_organic_001_essay_short",
            "type": "derived",
            "subject": "Chemistry",
            "chapter": "Organic Chemistry",
            "topics": ["hydrocarbons", "nomenclature"],
            "difficulty": 3,
            "tags": ["essay", "explanation", "organic"],
            "status": "approved",
            "created_at": "2024-01-18T11:00:00Z"
        },
        
        # Chemistry problems - Inorganic Chemistry
        {
            "problem_id": "chem_inorganic_001",
            "type": "canonical",
            "subject": "Chemistry",
            "chapter": "Inorganic Chemistry",
            "topics": ["periodic table", "bonding", "crystal structures"],
            "difficulty": 3,
            "tags": ["inorganic", "bonding", "structures", "intermediate"],
            "status": "draft",
            "created_at": "2024-02-01T10:00:00Z"
        },
        
        # Biology problems
        {
            "problem_id": "bio_genetics_001",
            "type": "canonical",
            "subject": "Biology",
            "chapter": "Genetics",
            "topics": ["DNA", "inheritance", "mutations"],
            "difficulty": 3,
            "tags": ["genetics", "DNA", "heredity"],
            "status": "approved",
            "created_at": "2024-01-22T10:00:00Z"
        },
        {
            "problem_id": "bio_genetics_001_mcq_multiple",
            "type": "derived",
            "subject": "Biology",
            "chapter": "Genetics",
            "topics": ["DNA", "inheritance"],
            "difficulty": 2,
            "tags": ["mcq", "genetics", "multiple-choice"],
            "status": "review",
            "created_at": "2024-01-22T11:00:00Z"
        }
    ]
    
    # Write problems.json
    with open(api_dir / "problems.json", 'w') as f:
        json.dump(problems_data, f, indent=2)
    
    # Read the enhanced dashboard template
    template_path = Path(__file__).parent.parent / "maya" / "core" / "web_templates" / "dashboard.html"
    
    if not template_path.exists():
        print(f"❌ Dashboard template not found at: {template_path}")
        return None
    
    # Create a test dashboard page with the advanced filtering
    dashboard_html = create_filtering_test_page(problems_data)
    
    with open(output_path / "dashboard.html", 'w') as f:
        f.write(dashboard_html)
    
    # Create index page with filtering test instructions
    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Advanced Filtering Test</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body class="bg-light">
    <div class="container mt-4">
        <h1>Maya Advanced Filtering System Test</h1>
        <p class="lead">Test the comprehensive filtering capabilities with diverse problem data.</p>
        
        <div class="row">
            <div class="col-md-8">
                <div class="card">
                    <div class="card-body">
                        <h5 class="card-title">🔍 Advanced Filtering Features</h5>
                        <ul class="list-group list-group-flush">
                            <li class="list-group-item">✅ <strong>Smart Search</strong> with suggestions and special syntax</li>
                            <li class="list-group-item">✅ <strong>Quick Filters</strong> for difficulty, type, status, chapter</li>
                            <li class="list-group-item">✅ <strong>Advanced Filters</strong> for topics, tags, dates, relationships</li>
                            <li class="list-group-item">✅ <strong>Filter Combinations</strong> with real-time results</li>
                            <li class="list-group-item">✅ <strong>Active Filter Display</strong> with removable tags</li>
                            <li class="list-group-item">✅ <strong>Saved Filter Sets</strong> for quick access</li>
                            <li class="list-group-item">✅ <strong>Filter Counts</strong> showing matching results</li>
                        </ul>
                        <div class="mt-3">
                            <a href="dashboard.html" class="btn btn-primary btn-lg">
                                <i class="fas fa-filter me-2"></i>Test Advanced Filtering
                            </a>
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card">
                    <div class="card-header">
                        <h5>📊 Test Data Summary</h5>
                    </div>
                    <div class="card-body">
                        <p><strong>Total Problems:</strong> {len(problems_data)}</p>
                        <hr>
                        <p><strong>By Subject:</strong></p>
                        <ul>
                            <li>Physics: {len([p for p in problems_data if p['subject'] == 'Physics'])}</li>
                            <li>Mathematics: {len([p for p in problems_data if p['subject'] == 'Mathematics'])}</li>
                            <li>Chemistry: {len([p for p in problems_data if p['subject'] == 'Chemistry'])}</li>
                            <li>Biology: {len([p for p in problems_data if p['subject'] == 'Biology'])}</li>
                        </ul>
                        <hr>
                        <p><strong>By Type:</strong></p>
                        <ul>
                            <li>Canonical: {len([p for p in problems_data if p['type'] == 'canonical'])}</li>
                            <li>Derived: {len([p for p in problems_data if p['type'] == 'derived'])}</li>
                            <li>Variant: {len([p for p in problems_data if p['type'] == 'variant'])}</li>
                        </ul>
                        <hr>
                        <p><strong>By Status:</strong></p>
                        <ul>
                            <li>Approved: {len([p for p in problems_data if p['status'] == 'approved'])}</li>
                            <li>Draft: {len([p for p in problems_data if p['status'] == 'draft'])}</li>
                            <li>Review: {len([p for p in problems_data if p['status'] == 'review'])}</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="mt-4">
            <h3>🧪 Testing Scenarios</h3>
            <div class="row">
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header">
                            <h5>Basic Filtering Tests</h5>
                        </div>
                        <div class="card-body">
                            <ol>
                                <li>Try searching for "physics" or "calculus"</li>
                                <li>Filter by difficulty levels (1-4)</li>
                                <li>Filter by problem type (canonical, derived, variant)</li>
                                <li>Filter by status (approved, draft, review)</li>
                                <li>Filter by chapter (Classical Mechanics, Algebra, etc.)</li>
                            </ol>
                        </div>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="card">
                        <div class="card-header">
                            <h5>Advanced Filtering Tests</h5>
                        </div>
                        <div class="card-body">
                            <ol>
                                <li>Use special search syntax: "subject:Physics"</li>
                                <li>Filter by multiple topics (kinematics + projectile motion)</li>
                                <li>Filter by multiple tags (mcq + quick)</li>
                                <li>Set date ranges for problem creation</li>
                                <li>Filter by relationships (has variants, is parent)</li>
                                <li>Save and load filter combinations</li>
                            </ol>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>"""
    
    with open(output_path / "index.html", 'w') as f:
        f.write(index_html)
    
    print(f"✅ Advanced filtering test created!")
    print(f"📁 Location: {output_path}")
    print(f"🌐 Open: {output_path}/index.html")
    
    return output_path

def create_filtering_test_page(problems_data):
    """Create a test dashboard page with the advanced filtering system."""
    
    # Read the dashboard template
    template_path = Path(__file__).parent.parent / "maya" / "core" / "web_templates" / "dashboard.html"
    
    try:
        with open(template_path, 'r') as f:
            template_content = f.read()
    except:
        print("❌ Could not read dashboard template")
        return create_minimal_filtering_dashboard(problems_data)
    
    # Replace template variables with test data
    canonical_problems = [p for p in problems_data if p['type'] == 'canonical']
    derived_problems = [p for p in problems_data if p['type'] == 'derived']
    variant_problems = [p for p in problems_data if p['type'] == 'variant']
    
    config = {
        'site_title': 'Maya Advanced Filtering Test',
        'base_url': '.'
    }
    
    # Simple template replacement
    html = template_content
    html = html.replace('{{ config.site_title }}', config['site_title'])
    html = html.replace('{{ config.base_url }}', config['base_url'])
    html = html.replace('{{ total_problems }}', str(len(problems_data)))
    html = html.replace('{{ canonical_problems|length }}', str(len(canonical_problems)))
    html = html.replace('{{ derived_problems|length }}', str(len(derived_problems)))
    html = html.replace('{{ variant_problems|length }}', str(len(variant_problems)))
    html = html.replace('{{ problems_json|safe }}', json.dumps(problems_data, indent=2))
    
    return html

def create_minimal_filtering_dashboard(problems_data):
    """Create a minimal dashboard if template reading fails."""
    
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Advanced Filtering Test</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
    <div class="container-fluid">
        <h1 class="mt-4">Advanced Filtering Test</h1>
        <p class="lead">The advanced filtering template could not be loaded, but the test data is available.</p>
        
        <div class="alert alert-info">
            <h5>Test Data Available:</h5>
            <p>The API contains {len(problems_data)} problems with diverse attributes for testing advanced filtering.</p>
            <a href="api/problems.json" class="btn btn-primary" target="_blank">View Test Data</a>
        </div>
    </div>
</body>
</html>"""

def main():
    """Run the advanced filtering test."""
    print("🔍 Maya Advanced Filtering System Test")
    print("=" * 50)
    
    result = create_advanced_filtering_test()
    
    if result:
        print(f"\n🎉 Advanced filtering test completed successfully!")
        print(f"📂 Test site location: {result}")
        print(f"\n🔍 Features to test:")
        print(f"   ✅ Smart search with suggestions")
        print(f"   ✅ Quick filters (difficulty, type, status, chapter)")
        print(f"   ✅ Advanced filters (topics, tags, dates, relationships)")
        print(f"   ✅ Filter combinations and real-time results")
        print(f"   ✅ Active filter display with removable tags")
        print(f"   ✅ Saved filter sets")
        print(f"   ✅ Filter counts and statistics")
        print(f"\n🚀 Next steps:")
        print(f"   1. Open {result}/index.html in your browser")
        print(f"   2. Click 'Test Advanced Filtering' to access the dashboard")
        print(f"   3. Try the various filtering scenarios listed")
        print(f"   4. Test filter combinations and saved filter sets")
    else:
        print(f"\n❌ Test failed - could not create test site")

if __name__ == "__main__":
    main()