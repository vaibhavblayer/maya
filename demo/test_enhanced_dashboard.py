#!/usr/bin/env python3
"""
Test script for the enhanced dashboard with subject-based tabs and improved UI.
"""

import json
import sys
from pathlib import Path

# Add the maya package to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from maya.core.web_deployment import StaticSiteGenerator

def create_enhanced_dashboard_test():
    """Create a test site to demonstrate the enhanced dashboard."""
    
    # Use the sample repository
    repo_path = Path(__file__).parent.parent / "examples" / "sample-repository"
    output_path = Path(__file__).parent / "enhanced_dashboard_test"
    
    print(f"🚀 Creating enhanced dashboard test...")
    print(f"Repository: {repo_path}")
    print(f"Output: {output_path}")
    
    # Create site generator
    generator = StaticSiteGenerator(repo_path, output_path)
    
    # Enhanced configuration for testing
    config = {
        "site_title": "Maya Enhanced Dashboard Test",
        "description": "Testing the enhanced dashboard with subject tabs and improved UI",
        "base_url": ".",
        "theme": "enhanced",
        "enable_api": True,
        "enable_search": True,
        "show_solutions": True
    }
    
    try:
        # Generate the site with enhanced dashboard
        generator.generate_site(config)
        
        print(f"\n✅ Enhanced dashboard test site generated!")
        print(f"📁 Location: {output_path}")
        print(f"🌐 Open: {output_path}/dashboard.html")
        print(f"🔍 Also try: {output_path}/index.html")
        
        # List key files
        print(f"\n📋 Key files generated:")
        key_files = [
            "dashboard.html",
            "index.html", 
            "api/problems.json"
        ]
        
        for file_name in key_files:
            file_path = output_path / file_name
            if file_path.exists():
                print(f"   ✅ {file_name}")
            else:
                print(f"   ❌ {file_name} (missing)")
        
        # Check for problem pages
        problems_dir = output_path / "problems"
        if problems_dir.exists():
            problem_files = list(problems_dir.glob("*.html"))
            print(f"   ✅ problems/ ({len(problem_files)} problem pages)")
        else:
            print(f"   ❌ problems/ (missing)")
            
        print(f"\n🎯 Testing Instructions:")
        print(f"1. Open {output_path}/dashboard.html in your browser")
        print(f"2. Test the subject-based tabs (Physics, etc.)")
        print(f"3. Try the sidebar problem browser with enhanced cards")
        print(f"4. Click on problems to see the enhanced main content area")
        print(f"5. Test the tabbed problem details (Problem, Solution, Relationships, Details)")
        print(f"6. Try the search and filtering functionality")
        
    except Exception as e:
        print(f"❌ Error generating test site: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    return output_path

def create_mock_data_test():
    """Create a test with mock data if the sample repository has issues."""
    
    output_path = Path(__file__).parent / "enhanced_dashboard_mock"
    output_path.mkdir(exist_ok=True)
    
    print(f"🔧 Creating mock data test...")
    
    # Create API directory and mock data
    api_dir = output_path / "api"
    api_dir.mkdir(exist_ok=True)
    
    # Enhanced mock problems data with multiple subjects
    problems_data = [
        # Physics problems
        {
            "problem_id": "phy_mechanics_001",
            "type": "canonical",
            "subject": "Physics",
            "chapter": "Classical Mechanics",
            "topics": ["kinematics", "projectile motion"],
            "difficulty": 2,
            "tags": ["calculation", "physics", "motion"],
            "status": "approved",
            "created_at": "2024-01-15T10:00:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_mcq_single",
            "type": "derived",
            "subject": "Physics",
            "chapter": "Classical Mechanics",
            "topics": ["kinematics"],
            "difficulty": 2,
            "tags": ["mcq", "multiple-choice"],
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
            "tags": ["integer", "numerical"],
            "status": "approved",
            "created_at": "2024-01-15T11:30:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_var_001",
            "type": "variant",
            "subject": "Physics",
            "chapter": "Classical Mechanics",
            "topics": ["kinematics"],
            "difficulty": 2,
            "tags": ["variant", "alternative"],
            "status": "approved",
            "created_at": "2024-01-15T12:00:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_var_002",
            "type": "variant",
            "subject": "Physics",
            "chapter": "Classical Mechanics",
            "topics": ["kinematics"],
            "difficulty": 3,
            "tags": ["variant", "challenging"],
            "status": "approved",
            "created_at": "2024-01-15T12:30:00Z"
        },
        
        # Mathematics problems
        {
            "problem_id": "math_algebra_001",
            "type": "canonical",
            "subject": "Mathematics",
            "chapter": "Algebra",
            "topics": ["quadratic equations", "factoring"],
            "difficulty": 2,
            "tags": ["algebra", "equations"],
            "status": "approved",
            "created_at": "2024-01-16T10:00:00Z"
        },
        {
            "problem_id": "math_algebra_001_mcq_single",
            "type": "derived",
            "subject": "Mathematics",
            "chapter": "Algebra",
            "topics": ["quadratic equations"],
            "difficulty": 2,
            "tags": ["mcq", "algebra"],
            "status": "approved",
            "created_at": "2024-01-16T11:00:00Z"
        },
        {
            "problem_id": "math_calculus_001",
            "type": "canonical",
            "subject": "Mathematics",
            "chapter": "Calculus",
            "topics": ["derivatives", "limits"],
            "difficulty": 3,
            "tags": ["calculus", "advanced"],
            "status": "approved",
            "created_at": "2024-01-17T10:00:00Z"
        },
        
        # Chemistry problems
        {
            "problem_id": "chem_organic_001",
            "type": "canonical",
            "subject": "Chemistry",
            "chapter": "Organic Chemistry",
            "topics": ["hydrocarbons", "nomenclature"],
            "difficulty": 2,
            "tags": ["organic", "naming"],
            "status": "approved",
            "created_at": "2024-01-18T10:00:00Z"
        },
        {
            "problem_id": "chem_organic_001_essay_short",
            "type": "derived",
            "subject": "Chemistry",
            "chapter": "Organic Chemistry",
            "topics": ["hydrocarbons"],
            "difficulty": 3,
            "tags": ["essay", "explanation"],
            "status": "approved",
            "created_at": "2024-01-18T11:00:00Z"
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
    
    # Create a test dashboard page
    dashboard_html = create_test_dashboard_page(problems_data)
    
    with open(output_path / "dashboard.html", 'w') as f:
        f.write(dashboard_html)
    
    # Create index page
    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Enhanced Dashboard Test</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
    <div class="container mt-4">
        <h1>Maya Enhanced Dashboard Test</h1>
        <p class="lead">Test the enhanced dashboard features with mock data.</p>
        
        <div class="row">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-body">
                        <h5 class="card-title">Enhanced Dashboard</h5>
                        <p class="card-text">Test the new subject-based tabs, enhanced sidebar, and improved main content area.</p>
                        <a href="dashboard.html" class="btn btn-primary">Open Enhanced Dashboard</a>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card">
                    <div class="card-body">
                        <h5 class="card-title">Test Data</h5>
                        <p class="card-text">
                            • {len([p for p in problems_data if p['subject'] == 'Physics'])} Physics problems<br>
                            • {len([p for p in problems_data if p['subject'] == 'Mathematics'])} Mathematics problems<br>
                            • {len([p for p in problems_data if p['subject'] == 'Chemistry'])} Chemistry problems
                        </p>
                        <a href="api/problems.json" class="btn btn-outline-secondary" target="_blank">View API Data</a>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="mt-4">
            <h3>Features to Test:</h3>
            <ul class="list-group">
                <li class="list-group-item">✅ Subject-based tabbed navigation with badges</li>
                <li class="list-group-item">✅ Enhanced sidebar problem browser with virtual scrolling</li>
                <li class="list-group-item">✅ Main content area with tabbed problem details</li>
                <li class="list-group-item">✅ Problem relationships visualization</li>
                <li class="list-group-item">✅ Search and filtering functionality</li>
                <li class="list-group-item">✅ Responsive design for mobile devices</li>
            </ul>
        </div>
    </div>
</body>
</html>"""
    
    with open(output_path / "index.html", 'w') as f:
        f.write(index_html)
    
    print(f"✅ Mock data test created!")
    print(f"📁 Location: {output_path}")
    print(f"🌐 Open: {output_path}/index.html")
    
    return output_path

def create_test_dashboard_page(problems_data):
    """Create a test dashboard page with embedded data."""
    
    # Read the dashboard template
    template_path = Path(__file__).parent.parent / "maya" / "core" / "web_templates" / "dashboard.html"
    
    try:
        with open(template_path, 'r') as f:
            template_content = f.read()
    except:
        print("❌ Could not read dashboard template")
        return create_minimal_dashboard(problems_data)
    
    # Replace template variables with test data
    canonical_problems = [p for p in problems_data if p['type'] == 'canonical']
    derived_problems = [p for p in problems_data if p['type'] == 'derived']
    variant_problems = [p for p in problems_data if p['type'] == 'variant']
    
    config = {
        'site_title': 'Maya Enhanced Dashboard Test',
        'base_url': '.'
    }
    
    # Simple template replacement (not using Jinja2 for simplicity)
    html = template_content
    html = html.replace('{{ config.site_title }}', config['site_title'])
    html = html.replace('{{ config.base_url }}', config['base_url'])
    html = html.replace('{{ total_problems }}', str(len(problems_data)))
    html = html.replace('{{ canonical_problems|length }}', str(len(canonical_problems)))
    html = html.replace('{{ derived_problems|length }}', str(len(derived_problems)))
    html = html.replace('{{ variant_problems|length }}', str(len(variant_problems)))
    html = html.replace('{{ problems_json|safe }}', json.dumps(problems_data, indent=2))
    
    return html

def create_minimal_dashboard(problems_data):
    """Create a minimal dashboard if template reading fails."""
    
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Enhanced Dashboard Test</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</head>
<body>
    <div class="container-fluid">
        <h1 class="mt-4">Enhanced Dashboard Test</h1>
        <p class="lead">The enhanced dashboard template could not be loaded, but the API data is available.</p>
        
        <div class="row mt-4">
            <div class="col-md-4">
                <div class="card">
                    <div class="card-header">
                        <h5>Test Data Summary</h5>
                    </div>
                    <div class="card-body">
                        <p>Total Problems: {len(problems_data)}</p>
                        <ul>
                            <li>Physics: {len([p for p in problems_data if p['subject'] == 'Physics'])}</li>
                            <li>Mathematics: {len([p for p in problems_data if p['subject'] == 'Mathematics'])}</li>
                            <li>Chemistry: {len([p for p in problems_data if p['subject'] == 'Chemistry'])}</li>
                        </ul>
                        <a href="api/problems.json" class="btn btn-primary" target="_blank">View API Data</a>
                    </div>
                </div>
            </div>
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header">
                        <h5>Problems List</h5>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-striped">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Subject</th>
                                        <th>Type</th>
                                        <th>Difficulty</th>
                                        <th>Status</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {''.join([f'''
                                    <tr>
                                        <td>{p['problem_id']}</td>
                                        <td>{p['subject']}</td>
                                        <td><span class="badge bg-primary">{p['type']}</span></td>
                                        <td>Level {p['difficulty']}</td>
                                        <td><span class="badge bg-success">{p['status']}</span></td>
                                    </tr>
                                    ''' for p in problems_data])}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>"""

def main():
    """Run the dashboard test."""
    print("🧪 Maya Enhanced Dashboard Test")
    print("=" * 50)
    
    # Try the full site generation first
    print("1. Attempting full site generation...")
    result = create_enhanced_dashboard_test()
    
    if result is None:
        print("\n2. Falling back to mock data test...")
        result = create_mock_data_test()
    
    if result:
        print(f"\n🎉 Test completed successfully!")
        print(f"📂 Test site location: {result}")
        print(f"\n🔍 Next steps:")
        print(f"   1. Open the generated HTML files in your browser")
        print(f"   2. Test the enhanced dashboard features")
        print(f"   3. Check browser console for any JavaScript errors")
        print(f"   4. Test on different screen sizes (desktop/mobile)")
    else:
        print(f"\n❌ Test failed - could not create test site")

if __name__ == "__main__":
    main()