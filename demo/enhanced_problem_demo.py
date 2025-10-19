#!/usr/bin/env python3
"""
Demo script to test the enhanced problem template with derived problems and variants.
"""

import sys
from pathlib import Path

# Add the maya package to the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from maya.core.web_deployment import StaticSiteGenerator

def main():
    """Generate a demo site with enhanced problem display."""
    
    # Use the sample repository
    repo_path = Path(__file__).parent.parent / "examples" / "sample-repository"
    output_path = Path(__file__).parent / "enhanced_problem_site"
    
    print(f"Generating enhanced problem demo site...")
    print(f"Repository: {repo_path}")
    print(f"Output: {output_path}")
    
    # Create site generator
    generator = StaticSiteGenerator(repo_path, output_path)
    
    # Custom configuration for the demo
    config = {
        "site_title": "Maya Enhanced Problem Demo",
        "description": "Demo showcasing derived problems and variants",
        "base_url": ".",
        "theme": "enhanced",
        "enable_api": True,
        "enable_search": True,
        "show_solutions": True
    }
    
    try:
        # Generate the site
        generator.generate_site(config)
        
        print(f"\n✅ Demo site generated successfully!")
        print(f"📁 Location: {output_path}")
        print(f"🌐 Open: {output_path}/index.html")
        print(f"🔍 Try: {output_path}/problems/phy_mechanics_001.html")
        
        # List generated files
        print(f"\n📋 Generated files:")
        for file_path in sorted(output_path.rglob("*.html")):
            rel_path = file_path.relative_to(output_path)
            print(f"   - {rel_path}")
            
    except Exception as e:
        print(f"❌ Error generating demo site: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()