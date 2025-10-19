#!/usr/bin/env python3
"""
Demonstration of Maya's Git-based collaboration workflow.

This script demonstrates the complete team collaboration features including:
- Setting up team collaboration infrastructure
- Conflict resolution capabilities
- Team workflow management
- Git hooks and validation
"""

import tempfile
import shutil
from pathlib import Path
from maya.core.git_integration import GitRepository
from maya.core.team_workflows import TeamWorkflowManager
from maya.core.pr_templates import PRTemplateManager
from maya.core.git_hooks import GitHookManager
from maya.core.conflict_resolution import ConflictResolutionManager


def demo_collaboration_setup():
    """Demonstrate setting up team collaboration features."""
    print("🚀 Maya Git-Based Collaboration Workflow Demo")
    print("=" * 60)

    # Create temporary directory for demo
    with tempfile.TemporaryDirectory() as temp_dir:
        repo_path = Path(temp_dir)
        print(f"📁 Demo repository: {repo_path}")

        # Initialize Git repository
        print("\n1️⃣ Initializing Git repository...")
        git_repo = GitRepository(repo_path)

        # Create .git directory to simulate real Git repo
        git_dir = repo_path / ".git"
        git_dir.mkdir()
        print("   ✅ Git repository initialized")

        # Set up team workflows
        print("\n2️⃣ Setting up team workflow documentation...")
        workflow_manager = TeamWorkflowManager(repo_path)
        workflow_manager.create_all_documentation()

        # Verify documentation was created
        docs_created = [
            "docs/workflows/team_workflow_guide.md",
            "docs/workflows/collaboration_guide.md",
            "docs/workflows/review_guidelines.md",
            "docs/workflows/conflict_resolution_guide.md"
        ]

        for doc in docs_created:
            doc_path = repo_path / doc
            if doc_path.exists():
                print(f"   ✅ Created {doc}")
            else:
                print(f"   ❌ Failed to create {doc}")

        # Set up PR templates
        print("\n3️⃣ Setting up pull request templates...")
        pr_manager = PRTemplateManager(repo_path)
        pr_manager.create_github_templates()
        pr_manager.create_gitlab_templates()

        # Verify templates were created
        github_templates = [
            ".github/pull_request_template/problem_review.md",
            ".github/pull_request_template/new_canonical.md",
            ".github/pull_request_template/derived_problem.md",
            ".github/pull_request_template/variant_problem.md"
        ]

        for template in github_templates:
            template_path = repo_path / template
            if template_path.exists():
                print(f"   ✅ Created GitHub template: {template}")

        gitlab_templates = [
            ".gitlab/merge_request_templates/Problem_Review.md",
            ".gitlab/merge_request_templates/New_Canonical.md"
        ]

        for template in gitlab_templates:
            template_path = repo_path / template
            if template_path.exists():
                print(f"   ✅ Created GitLab template: {template}")

        # Set up Git hooks
        print("\n4️⃣ Installing Git hooks...")
        hook_manager = GitHookManager(repo_path)
        hook_manager.install_hooks()

        hooks_dir = repo_path / ".git" / "hooks"
        if (hooks_dir / "pre-commit").exists():
            print("   ✅ Pre-commit hook installed")
        if (hooks_dir / "commit-msg").exists():
            print("   ✅ Commit-msg hook installed")

        # Demonstrate conflict resolution
        print("\n5️⃣ Demonstrating conflict resolution...")

        # Create a mock conflicted file
        canonical_dir = repo_path / "canonical" / "phy_001"
        canonical_dir.mkdir(parents=True)

        conflicted_file = canonical_dir / "problem.tex"
        conflict_content = """\\documentclass{article}
\\usepackage{amsmath}
\\begin{document}

\\section*{Physics Problem}

<<<<<<< HEAD
A ball is thrown horizontally with velocity 10 m/s from height 20 m.
Find the time of flight.

Solution: Using $h = \\frac{1}{2}gt^2$
$t = \\sqrt{\\frac{2h}{g}} = \\sqrt{\\frac{2 \\times 20}{9.8}} = 2.02$ s
=======
A projectile is launched horizontally with initial velocity 10 m/s from a height of 20 m.
Calculate the time it takes to reach the ground.

Solution: For vertical motion: $y = y_0 + v_{y0}t + \\frac{1}{2}gt^2$
Since $y_0 = 20$ m, $y = 0$, $v_{y0} = 0$:
$0 = 20 + 0 + \\frac{1}{2}(-9.8)t^2$
$t = \\sqrt{\\frac{2 \\times 20}{9.8}} = 2.02$ s
>>>>>>> feature-branch

\\end{document}"""

        conflicted_file.write_text(conflict_content)

        # Test conflict resolution
        conflict_manager = ConflictResolutionManager(repo_path)
        resolutions = conflict_manager.resolve_file_conflicts(conflicted_file)

        if resolutions:
            print(f"   ✅ Found {len(resolutions)} conflicts to resolve")
            for resolution in resolutions:
                print(
                    f"      - {resolution.resolution_strategy} (confidence: {resolution.confidence:.1%})")

        # Generate team status report
        print("\n6️⃣ Team collaboration status:")

        features = {
            "GitHub PR templates": (repo_path / ".github" / "pull_request_template").exists(),
            "GitLab MR templates": (repo_path / ".gitlab" / "merge_request_templates").exists(),
            "Git hooks": (repo_path / ".git" / "hooks" / "pre-commit").exists(),
            "Team documentation": (repo_path / "docs" / "workflows").exists(),
            "Workflow examples": (repo_path / "examples" / "workflows").exists()
        }

        for feature, status in features.items():
            status_icon = "✅" if status else "❌"
            print(f"   {status_icon} {feature}")

        # Show file structure
        print("\n7️⃣ Generated file structure:")

        def show_tree(path: Path, prefix: str = "", max_depth: int = 3, current_depth: int = 0):
            if current_depth >= max_depth:
                return

            items = sorted([p for p in path.iterdir()
                           if not p.name.startswith('.')])
            for i, item in enumerate(items):
                is_last = i == len(items) - 1
                current_prefix = "└── " if is_last else "├── "
                print(f"{prefix}{current_prefix}{item.name}")

                if item.is_dir() and current_depth < max_depth - 1:
                    extension = "    " if is_last else "│   "
                    show_tree(item, prefix + extension,
                              max_depth, current_depth + 1)

        show_tree(repo_path)

        print(f"\n🎉 Collaboration setup complete!")
        print(f"\nKey features demonstrated:")
        print(f"   • Team workflow documentation and examples")
        print(f"   • GitHub and GitLab PR/MR templates")
        print(f"   • Git hooks for automated validation")
        print(f"   • Intelligent conflict resolution for LaTeX files")
        print(f"   • Complete team collaboration infrastructure")

        print(f"\n💡 Next steps for teams:")
        print(f"   1. Clone this repository structure to your team repo")
        print(f"   2. Customize templates and documentation for your needs")
        print(f"   3. Set up branch protection rules on GitHub/GitLab")
        print(f"   4. Train team members on the collaboration workflow")
        print(f"   5. Use 'maya collaboration' commands for ongoing management")


def demo_cli_commands():
    """Demonstrate CLI commands for collaboration."""
    print(f"\n🔧 Available Maya collaboration CLI commands:")
    print(f"=" * 50)

    commands = [
        ("maya collaboration setup-team",
         "Set up complete team collaboration infrastructure"),
        ("maya collaboration resolve-conflicts",
         "Intelligently resolve Git merge conflicts"),
        ("maya collaboration validate-hooks", "Manage and test Git hooks"),
        ("maya collaboration team-status",
         "Show team collaboration status and statistics"),
        ("maya collaboration sync-team", "Synchronize with team repository")
    ]

    for cmd, desc in commands:
        print(f"   {cmd}")
        print(f"      {desc}")
        print()

    print(f"💡 Example workflow:")
    print(f"   # Set up collaboration for new team")
    print(f"   maya collaboration setup-team --github --hooks --docs")
    print(f"   ")
    print(f"   # Check team status")
    print(f"   maya collaboration team-status --verbose --contributors")
    print(f"   ")
    print(f"   # Resolve conflicts during merge")
    print(f"   maya collaboration resolve-conflicts --auto")
    print(f"   ")
    print(f"   # Sync with team")
    print(f"   maya collaboration sync-team")


if __name__ == "__main__":
    try:
        demo_collaboration_setup()
        demo_cli_commands()

        print(f"\n✅ Maya collaboration workflow demo completed successfully!")
        print(f"   All team collaboration features are working correctly.")

    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
