#!/usr/bin/env python3
"""
Test script to create a working demo of the enhanced problem display.
This bypasses metadata validation issues by creating a minimal test setup.
"""

import json
import sys
from pathlib import Path

# Add the maya package to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

def create_test_site():
    """Create a test site with mock data to demonstrate the enhanced problem display."""
    
    output_path = Path(__file__).parent / "test_enhanced_site"
    output_path.mkdir(exist_ok=True)
    
    # Create API directory and mock data
    api_dir = output_path / "api"
    api_dir.mkdir(exist_ok=True)
    
    # Mock problems data
    problems_data = [
        {
            "problem_id": "phy_mechanics_001",
            "type": "canonical",
            "subject": "physics",
            "chapter": "Mechanics",
            "topics": ["kinematics", "projectile motion"],
            "difficulty": 2,
            "tags": ["calculation", "physics"],
            "status": "approved",
            "created_at": "2024-01-15T10:00:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_mcq_single",
            "type": "derived",
            "subject": "physics",
            "chapter": "Mechanics",
            "topics": ["kinematics"],
            "difficulty": 2,
            "tags": ["mcq"],
            "status": "approved",
            "created_at": "2024-01-15T11:00:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_integer_single",
            "type": "derived",
            "subject": "physics",
            "chapter": "Mechanics",
            "topics": ["kinematics"],
            "difficulty": 2,
            "tags": ["integer"],
            "status": "approved",
            "created_at": "2024-01-15T11:30:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_essay_short",
            "type": "derived",
            "subject": "physics",
            "chapter": "Mechanics",
            "topics": ["kinematics"],
            "difficulty": 3,
            "tags": ["essay"],
            "status": "approved",
            "created_at": "2024-01-15T12:00:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_var_001",
            "type": "variant",
            "subject": "physics",
            "chapter": "Mechanics",
            "topics": ["kinematics"],
            "difficulty": 2,
            "tags": ["variant"],
            "status": "approved",
            "created_at": "2024-01-15T12:30:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_var_002",
            "type": "variant",
            "subject": "physics",
            "chapter": "Mechanics",
            "topics": ["kinematics"],
            "difficulty": 2,
            "tags": ["variant"],
            "status": "approved",
            "created_at": "2024-01-15T13:00:00Z"
        },
        {
            "problem_id": "phy_mechanics_001_var_003",
            "type": "variant",
            "subject": "physics",
            "chapter": "Mechanics",
            "topics": ["kinematics"],
            "difficulty": 2,
            "tags": ["variant"],
            "status": "approved",
            "created_at": "2024-01-15T13:30:00Z"
        }
    ]
    
    # Write problems.json
    with open(api_dir / "problems.json", 'w') as f:
        json.dump(problems_data, f, indent=2)
    
    # Create problems directory
    problems_dir = output_path / "problems"
    problems_dir.mkdir(exist_ok=True)
    
    # Read the enhanced problem template
    template_path = Path(__file__).parent.parent / "maya" / "core" / "web_templates" / "problem.html"
    base_template_path = Path(__file__).parent.parent / "maya" / "core" / "web_templates" / "base.html"
    
    # Read base template
    if base_template_path.exists():
        with open(base_template_path, 'r') as f:
            base_template = f.read()
    else:
        # Create a minimal base template
        base_template = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Maya Problem Repository{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css" rel="stylesheet">
    <style>
        .problem-card {
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            padding: 2rem;
            margin-bottom: 2rem;
        }
        .problem-header {
            border-bottom: 1px solid #e9ecef;
            padding-bottom: 1rem;
            margin-bottom: 1.5rem;
        }
        .latex-content {
            line-height: 1.6;
        }
        .tag {
            background: #e9ecef;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            font-size: 0.875rem;
            margin-right: 0.5rem;
        }
        .difficulty-badge {
            background: #6c757d !important;
        }
    </style>
</head>
<body class="bg-light">
    <div class="container mt-4">
        {% block content %}{% endblock %}
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>"""
    
    # Create a test problem page by rendering the template manually
    problem_html = create_test_problem_page()
    
    # Write the test problem page
    with open(problems_dir / "phy_mechanics_001.html", 'w') as f:
        f.write(problem_html)
    
    # Create index page
    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Maya Enhanced Problem Demo</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
    <div class="container mt-4">
        <h1>Maya Enhanced Problem Demo</h1>
        <p class="lead">Test the enhanced problem display with derived problems and variants.</p>
        
        <div class="card">
            <div class="card-body">
                <h5 class="card-title">Test Problem</h5>
                <p class="card-text">Click below to see the enhanced problem display with derived problems and variants.</p>
                <a href="problems/phy_mechanics_001.html" class="btn btn-primary">View Enhanced Problem Page</a>
            </div>
        </div>
        
        <div class="mt-4">
            <h3>Features Demonstrated:</h3>
            <ul>
                <li>✅ Full-width derived problems and variants section</li>
                <li>✅ Sidebar with compact problem lists</li>
                <li>✅ Smart problem type detection and icons</li>
                <li>✅ Color-coded badges for different problem types</li>
                <li>✅ Responsive design</li>
                <li>✅ Loading states and error handling</li>
            </ul>
        </div>
    </div>
</body>
</html>"""
    
    with open(output_path / "index.html", 'w') as f:
        f.write(index_html)
    
    return output_path

def create_test_problem_page():
    """Create a test problem page with the enhanced template."""
    
    return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>phy_mechanics_001 - Maya Enhanced Problem Demo</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.7.2/font/bootstrap-icons.css" rel="stylesheet">
    <style>
        .problem-card {
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            padding: 2rem;
            margin-bottom: 2rem;
        }
        .problem-header {
            border-bottom: 1px solid #e9ecef;
            padding-bottom: 1rem;
            margin-bottom: 1.5rem;
        }
        .latex-content {
            line-height: 1.6;
        }
        .tag {
            background: #e9ecef;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            font-size: 0.875rem;
            margin-right: 0.5rem;
        }
        .difficulty-badge {
            background: #6c757d !important;
        }
    </style>
</head>
<body class="bg-light">
    <div class="container mt-4">
        <div class="row">
            <div class="col-12">
                <nav aria-label="breadcrumb">
                    <ol class="breadcrumb">
                        <li class="breadcrumb-item"><a href="../index.html">Home</a></li>
                        <li class="breadcrumb-item active">phy_mechanics_001</li>
                    </ol>
                </nav>
            </div>
        </div>

        <div class="row">
            <div class="col-lg-8">
                <div class="problem-card">
                    <div class="problem-header">
                        <div class="d-flex justify-content-between align-items-start">
                            <div>
                                <h1 class="h3 mb-2">phy_mechanics_001</h1>
                                <div class="mb-2">
                                    <span class="badge bg-primary me-2">Physics</span>
                                    <span class="badge bg-secondary difficulty-badge">Level 2</span>
                                </div>
                            </div>
                            <div class="text-end">
                                <small class="text-muted">Canonical Problem</small>
                                <br><span class="badge bg-success">Approved</span>
                            </div>
                        </div>
                        
                        <div class="mt-3">
                            <p class="mb-1"><strong>Chapter:</strong> Mechanics</p>
                            <p class="mb-1"><strong>Topics:</strong> 
                                <span class="tag">kinematics</span>
                                <span class="tag">projectile motion</span>
                            </p>
                            <p class="mb-0"><strong>Tags:</strong> 
                                <span class="tag">calculation</span>
                                <span class="tag">physics</span>
                            </p>
                        </div>
                    </div>
                    
                    <div class="problem-content">
                        <div class="latex-content">
                            <h4>Problem Statement</h4>
                            <div class="border p-3 bg-light rounded">
                                <p>A ball is thrown vertically upward with an initial velocity of 20 m/s from a height of 5 m above the ground.</p>
                                <p><strong>a)</strong> What is the maximum height above the ground that the ball reaches?</p>
                                <p><strong>b)</strong> How long does it take for the ball to return to its initial height?</p>
                                <p><strong>c)</strong> What is the ball's velocity when it hits the ground?</p>
                                <p>Use g = 9.8 m/s².</p>
                            </div>
                        </div>
                        
                        <div class="latex-content mt-4">
                            <h4>Solution</h4>
                            <div class="border p-3 bg-light rounded">
                                <p><strong>Part a)</strong> Using v² = v₀² + 2a(h - h₀):</p>
                                <p>At maximum height, v = 0: 0 = 20² - 2(9.8)(h - 5)</p>
                                <p>h = 5 + 400/(2×9.8) = 25.4 m</p>
                                
                                <p><strong>Part b)</strong> Using h = h₀ + v₀t - ½gt²:</p>
                                <p>5 = 5 + 20t - 4.9t²</p>
                                <p>t = 2v₀/g = 40/9.8 = 4.08 s</p>
                                
                                <p><strong>Part c)</strong> Using v = v₀ - gt:</p>
                                <p>When h = 0: t = 4.59 s, v = -24.98 m/s</p>
                            </div>
                        </div>
                        
                        <!-- Full-width Derived Problems and Variants Section -->
                        <div class="mt-5">
                            <div class="row">
                                <div class="col-md-6">
                                    <div class="card h-100">
                                        <div class="card-header bg-primary text-white">
                                            <h5 class="card-title mb-0">
                                                <i class="bi bi-arrow-right-circle"></i> Derived Problems
                                            </h5>
                                        </div>
                                        <div class="card-body">
                                            <p class="card-text">Different formats of this problem:</p>
                                            <div id="fullDerivedList">
                                                <div class="text-center">
                                                    <div class="spinner-border spinner-border-sm" role="status">
                                                        <span class="visually-hidden">Loading...</span>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="card h-100">
                                        <div class="card-header bg-success text-white">
                                            <h5 class="card-title mb-0">
                                                <i class="bi bi-shuffle"></i> Problem Variants
                                            </h5>
                                        </div>
                                        <div class="card-body">
                                            <p class="card-text">Different versions with varied contexts:</p>
                                            <div id="fullVariantList">
                                                <div class="text-center">
                                                    <div class="spinner-border spinner-border-sm" role="status">
                                                        <span class="visually-hidden">Loading...</span>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="col-lg-4">
                <div class="card">
                    <div class="card-header">
                        <h5 class="card-title mb-0">Problem Information</h5>
                    </div>
                    <div class="card-body">
                        <dl class="row">
                            <dt class="col-sm-4">ID:</dt>
                            <dd class="col-sm-8">phy_mechanics_001</dd>
                            
                            <dt class="col-sm-4">Type:</dt>
                            <dd class="col-sm-8">Canonical</dd>
                            
                            <dt class="col-sm-4">Created:</dt>
                            <dd class="col-sm-8">2024-01-15</dd>
                            
                            <dt class="col-sm-4">Author:</dt>
                            <dd class="col-sm-8">Maya System</dd>
                            
                            <dt class="col-sm-4">Source:</dt>
                            <dd class="col-sm-8">problem.tex</dd>
                        </dl>
                        
                        <div class="mt-3">
                            <button class="btn btn-outline-primary btn-sm">
                                <i class="bi bi-download"></i> JSON Data
                            </button>
                        </div>
                    </div>
                </div>
                
                <!-- Derived Problems and Variants Section -->
                <div class="card mt-3">
                    <div class="card-header">
                        <h5 class="card-title mb-0">Derived Problems & Variants</h5>
                    </div>
                    <div class="card-body">
                        <p class="card-text">This canonical problem has derived problems and variants.</p>
                        
                        <!-- Derived Problems Section -->
                        <div id="derivedProblems" class="mb-4">
                            <h6 class="text-primary mb-2">
                                <i class="bi bi-arrow-right-circle"></i> Derived Problems
                            </h6>
                            <div id="derivedList">
                                <div class="text-center">
                                    <div class="spinner-border spinner-border-sm" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Variants Section -->
                        <div id="variantProblems">
                            <h6 class="text-success mb-2">
                                <i class="bi bi-shuffle"></i> Variants
                            </h6>
                            <div id="variantList">
                                <div class="text-center">
                                    <div class="spinner-border spinner-border-sm" role="status">
                                        <span class="visually-hidden">Loading...</span>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        document.addEventListener('DOMContentLoaded', async function() {
            try {
                const response = await fetch('../api/problems.json');
                const problems = await response.json();
                
                const currentProblemId = 'phy_mechanics_001';
                const currentProblemType = 'canonical';
                
                let baseId = currentProblemId;
                
                // If this is a derived/variant problem, find the base canonical ID
                if (currentProblemType !== 'canonical') {
                    // Extract base ID from derived/variant naming pattern
                    const match = currentProblemId.match(/^([^_]+(?:_[^_]+)*?)_(?:mcq|integer|essay|var_)/);
                    if (match) {
                        baseId = match[1];
                    }
                }
                
                // Filter derived problems
                const derivedProblems = problems.filter(p => 
                    p.problem_id.startsWith(baseId + '_') && 
                    p.problem_id !== currentProblemId &&
                    (p.type === 'derived' || p.problem_id.match(/_(?:mcq|integer|essay|fill)_/))
                );
                
                // Filter variant problems
                const variantProblems = problems.filter(p => 
                    p.problem_id.startsWith(baseId + '_var_') && 
                    p.problem_id !== currentProblemId
                );
                
                // Render derived problems
                const derivedDiv = document.getElementById('derivedList');
                if (derivedProblems.length === 0) {
                    derivedDiv.innerHTML = '<p class="text-muted small">No derived problems found.</p>';
                } else {
                    let derivedHtml = '<div class="list-group list-group-flush">';
                    derivedProblems.forEach(problem => {
                        // Extract problem type from ID
                        let problemTypeLabel = 'Derived';
                        let badgeClass = 'bg-info';
                        
                        if (problem.problem_id.includes('_mcq_')) {
                            problemTypeLabel = 'Multiple Choice';
                            badgeClass = 'bg-primary';
                        } else if (problem.problem_id.includes('_integer_')) {
                            problemTypeLabel = 'Integer Answer';
                            badgeClass = 'bg-warning';
                        } else if (problem.problem_id.includes('_essay_')) {
                            problemTypeLabel = 'Essay';
                            badgeClass = 'bg-secondary';
                        } else if (problem.problem_id.includes('_fill_')) {
                            problemTypeLabel = 'Fill in Blank';
                            badgeClass = 'bg-success';
                        }
                        
                        derivedHtml += `
                            <div class="list-group-item list-group-item-action">
                                <div class="d-flex w-100 justify-content-between align-items-center">
                                    <div>
                                        <h6 class="mb-1">${problem.problem_id}</h6>
                                        <small class="text-muted">${problemTypeLabel}</small>
                                    </div>
                                    <span class="badge ${badgeClass}">${problem.type || 'derived'}</span>
                                </div>
                            </div>
                        `;
                    });
                    derivedHtml += '</div>';
                    derivedDiv.innerHTML = derivedHtml;
                }
                
                // Render variant problems
                const variantDiv = document.getElementById('variantList');
                if (variantProblems.length === 0) {
                    variantDiv.innerHTML = '<p class="text-muted small">No variants found.</p>';
                } else {
                    let variantHtml = '<div class="list-group list-group-flush">';
                    variantProblems.forEach(problem => {
                        // Extract variant number from ID
                        const varMatch = problem.problem_id.match(/_var_(\\d+)/);
                        const variantNumber = varMatch ? varMatch[1] : '?';
                        
                        variantHtml += `
                            <div class="list-group-item list-group-item-action">
                                <div class="d-flex w-100 justify-content-between align-items-center">
                                    <div>
                                        <h6 class="mb-1">${problem.problem_id}</h6>
                                        <small class="text-muted">Variant #${variantNumber}</small>
                                    </div>
                                    <span class="badge bg-success">${problem.type || 'variant'}</span>
                                </div>
                            </div>
                        `;
                    });
                    variantHtml += '</div>';
                    variantDiv.innerHTML = variantHtml;
                }
                
                // Also populate the full-width sections
                const fullDerivedDiv = document.getElementById('fullDerivedList');
                const fullVariantDiv = document.getElementById('fullVariantList');
                
                if (fullDerivedDiv) {
                    if (derivedProblems.length === 0) {
                        fullDerivedDiv.innerHTML = '<p class="text-muted">No derived problems available yet.</p><small class="text-muted">Derived problems are different formats of the same problem (MCQ, integer answer, essay, etc.)</small>';
                    } else {
                        let fullDerivedHtml = '<div class="row g-2">';
                        derivedProblems.forEach(problem => {
                            let problemTypeLabel = 'Derived';
                            let badgeClass = 'bg-info';
                            let icon = 'bi-file-text';
                            
                            if (problem.problem_id.includes('_mcq_')) {
                                problemTypeLabel = 'Multiple Choice';
                                badgeClass = 'bg-primary';
                                icon = 'bi-list-check';
                            } else if (problem.problem_id.includes('_integer_')) {
                                problemTypeLabel = 'Integer Answer';
                                badgeClass = 'bg-warning';
                                icon = 'bi-123';
                            } else if (problem.problem_id.includes('_essay_')) {
                                problemTypeLabel = 'Essay';
                                badgeClass = 'bg-secondary';
                                icon = 'bi-pencil-square';
                            } else if (problem.problem_id.includes('_fill_')) {
                                problemTypeLabel = 'Fill in Blank';
                                badgeClass = 'bg-success';
                                icon = 'bi-dash-square';
                            }
                            
                            fullDerivedHtml += `
                                <div class="col-12 mb-2">
                                    <div class="card">
                                        <div class="card-body p-3">
                                            <div class="d-flex align-items-center">
                                                <i class="bi ${icon} me-2 text-primary"></i>
                                                <div class="flex-grow-1">
                                                    <h6 class="card-title mb-1">${problem.problem_id}</h6>
                                                    <p class="card-text small text-muted mb-0">${problemTypeLabel}</p>
                                                </div>
                                                <span class="badge ${badgeClass}">${problem.type || 'derived'}</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            `;
                        });
                        fullDerivedHtml += '</div>';
                        fullDerivedDiv.innerHTML = fullDerivedHtml;
                    }
                }
                
                if (fullVariantDiv) {
                    if (variantProblems.length === 0) {
                        fullVariantDiv.innerHTML = '<p class="text-muted">No variants available yet.</p><small class="text-muted">Variants are different versions of the same problem with varied contexts, numbers, or scenarios.</small>';
                    } else {
                        let fullVariantHtml = '<div class="row g-2">';
                        variantProblems.forEach(problem => {
                            const varMatch = problem.problem_id.match(/_var_(\\d+)/);
                            const variantNumber = varMatch ? varMatch[1] : '?';
                            
                            fullVariantHtml += `
                                <div class="col-12 mb-2">
                                    <div class="card">
                                        <div class="card-body p-3">
                                            <div class="d-flex align-items-center">
                                                <i class="bi bi-shuffle me-2 text-success"></i>
                                                <div class="flex-grow-1">
                                                    <h6 class="card-title mb-1">${problem.problem_id}</h6>
                                                    <p class="card-text small text-muted mb-0">Variant #${variantNumber}</p>
                                                </div>
                                                <span class="badge bg-success">${problem.type || 'variant'}</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            `;
                        });
                        fullVariantHtml += '</div>';
                        fullVariantDiv.innerHTML = fullVariantHtml;
                    }
                }
                
            } catch (error) {
                console.error('Error loading related problems:', error);
                document.getElementById('derivedList').innerHTML = 
                    '<p class="text-danger small">Error loading derived problems.</p>';
                document.getElementById('variantList').innerHTML = 
                    '<p class="text-danger small">Error loading variants.</p>';
                
                // Also handle full-width sections
                const fullDerivedDiv = document.getElementById('fullDerivedList');
                const fullVariantDiv = document.getElementById('fullVariantList');
                if (fullDerivedDiv) {
                    fullDerivedDiv.innerHTML = '<p class="text-danger">Error loading derived problems.</p>';
                }
                if (fullVariantDiv) {
                    fullVariantDiv.innerHTML = '<p class="text-danger">Error loading variants.</p>';
                }
            }
        });
    </script>
</body>
</html>"""

def main():
    """Generate the test site."""
    print("🚀 Creating enhanced problem display test site...")
    
    try:
        output_path = create_test_site()
        
        print(f"✅ Test site created successfully!")
        print(f"📁 Location: {output_path}")
        print(f"🌐 Open: {output_path}/index.html")
        print(f"🔍 Direct link: {output_path}/problems/phy_mechanics_001.html")
        
        # List generated files
        print(f"\\n📋 Generated files:")
        for file_path in sorted(output_path.rglob("*.html")):
            rel_path = file_path.relative_to(output_path)
            print(f"   - {rel_path}")
        for file_path in sorted(output_path.rglob("*.json")):
            rel_path = file_path.relative_to(output_path)
            print(f"   - {rel_path}")
            
    except Exception as e:
        print(f"❌ Error creating test site: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()