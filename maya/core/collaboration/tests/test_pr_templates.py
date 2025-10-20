"""
Tests for the PR template classes.

This module tests pull request template functionality for Maya collaboration features.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from maya.core.collaboration.pr_templates import (
    ProblemChange, PRTemplateManager
)


class TestProblemChange:
    """Test ProblemChange dataclass."""
    
    def test_problem_change_creation(self):
        """Test ProblemChange creation."""
        change = ProblemChange(
            problem_id="phy_001",
            change_type="added",
            problem_type="canonical",
            file_paths=["canonical/phy_001/metadata.yaml", "canonical/phy_001/problem.tex"],
            description="New physics problem"
        )
        
        assert change.problem_id == "phy_001"
        assert change.change_type == "added"
        assert change.problem_type == "canonical"
        assert len(change.file_paths) == 2
        assert change.description == "New physics problem"


class TestPRTemplateManager:
    """Test PRTemplateManager class."""
    
    @pytest.fixture
    def temp_repo_path(self, tmp_path):
        """Create temporary repository path."""
        return tmp_path / "test_repo"
    
    @pytest.fixture
    def template_manager(self, temp_repo_path):
        """Create PRTemplateManager instance."""
        temp_repo_path.mkdir(parents=True, exist_ok=True)
        return PRTemplateManager(temp_repo_path)
    
    def test_initialization(self, temp_repo_path):
        """Test PRTemplateManager initialization."""
        manager = PRTemplateManager(temp_repo_path)
        
        assert manager.repo_path == temp_repo_path
        assert manager.github_templates_dir == temp_repo_path / ".github" / "pull_request_template"
        assert manager.gitlab_templates_dir == temp_repo_path / ".gitlab" / "merge_request_templates"
        assert manager.maya_config_path == temp_repo_path / ".maya" / "config.yaml"
    
    def test_create_github_templates(self, template_manager):
        """Test creating GitHub PR templates."""
        template_manager.create_github_templates()
        
        # Check that template directory is created
        assert template_manager.github_templates_dir.exists()
        
        # Check that all expected templates are created
        expected_templates = [
            "problem_review.md",
            "new_canonical.md",
            "derived_problem.md",
            "variant_problem.md",
            "bulk_changes.md"
        ]
        
        for template_name in expected_templates:
            template_path = template_manager.github_templates_dir / template_name
            assert template_path.exists()
            
            content = template_path.read_text()
            assert len(content) > 100  # Templates should be substantial
    
    def test_create_gitlab_templates(self, template_manager):
        """Test creating GitLab MR templates."""
        template_manager.create_gitlab_templates()
        
        # Check that template directory is created
        assert template_manager.gitlab_templates_dir.exists()
        
        # Check that all expected templates are created
        expected_templates = [
            "Problem_Review.md",
            "New_Canonical.md",
            "Derived_Problem.md",
            "Variant_Problem.md",
            "Bulk_Changes.md"
        ]
        
        for template_name in expected_templates:
            template_path = template_manager.gitlab_templates_dir / template_name
            assert template_path.exists()
            
            content = template_path.read_text()
            assert len(content) > 100  # Templates should be substantial
    
    def test_create_all_templates(self, template_manager):
        """Test creating both GitHub and GitLab templates."""
        template_manager.create_all_templates()
        
        # Check that both directories exist
        assert template_manager.github_templates_dir.exists()
        assert template_manager.gitlab_templates_dir.exists()
        
        # Check that templates exist in both directories
        github_templates = list(template_manager.github_templates_dir.glob("*.md"))
        gitlab_templates = list(template_manager.gitlab_templates_dir.glob("*.md"))
        
        assert len(github_templates) == 5
        assert len(gitlab_templates) == 5
    
    def test_github_problem_review_template_content(self, template_manager):
        """Test GitHub problem review template content."""
        template_manager._create_github_problem_template()
        
        template_path = template_manager.github_templates_dir / "problem_review.md"
        content = template_path.read_text()
        
        # Check for expected sections
        expected_sections = [
            "# Maya Problem Review",
            "## 📋 Problem Summary",
            "## 🔄 Change Type",
            "## 📝 Description",
            "## 🎯 Learning Objectives",
            "## 🔍 Review Checklist",
            "### Content Quality",
            "### Technical Quality",
            "### Collaboration",
            "## 🧪 Testing",
            "### Manual Testing",
            "### Automated Testing",
            "## 📚 Related Issues",
            "## 👥 Reviewers",
            "## 📋 Deployment Notes"
        ]
        
        for section in expected_sections:
            assert section in content
        
        # Check for checkboxes
        assert "- [ ]" in content
        
        # Check for Maya-specific elements
        maya_elements = [
            "Problem ID(s):",
            "canonical, derived, variant",
            "LaTeX compiles without errors",
            "Metadata follows Maya schema",
            "Git hooks pass validation",
            "Maya CLI"
        ]
        
        for element in maya_elements:
            assert element in content
    
    def test_github_canonical_template_content(self, template_manager):
        """Test GitHub canonical problem template content."""
        template_manager._create_github_canonical_template()
        
        template_path = template_manager.github_templates_dir / "new_canonical.md"
        content = template_path.read_text()
        
        # Check for canonical-specific sections
        canonical_sections = [
            "# New Canonical Problem",
            "## 📋 Problem Details",
            "## 📚 Source Information",
            "## 🎯 Learning Objectives",
            "## 📝 Problem Content",
            "## 🔍 Quality Checklist",
            "### Future Derivations"
        ]
        
        for section in canonical_sections:
            assert section in content
        
        # Check for canonical-specific elements
        canonical_elements = [
            "Problem ID:",
            "Subject:",
            "Chapter:",
            "Difficulty:",
            "Problem is suitable for MCQ derivation",
            "Problem can generate integer-type questions",
            "canonical/{problem_id}/metadata.yaml",
            "canonical/{problem_id}/problem.tex"
        ]
        
        for element in canonical_elements:
            assert element in content
    
    def test_github_derived_template_content(self, template_manager):
        """Test GitHub derived problem template content."""
        template_manager._create_github_derived_template()
        
        template_path = template_manager.github_templates_dir / "derived_problem.md"
        content = template_path.read_text()
        
        # Check for derived-specific sections
        derived_sections = [
            "# Derived Problem",
            "## 📋 Problem Details",
            "## 🔄 Derivation Information",
            "## 📝 Derivation Quality",
            "## 🎯 Problem-Specific Checks",
            "### For MCQ Problems",
            "### For Integer Problems",
            "### For Subjective Problems"
        ]
        
        for section in derived_sections:
            assert section in content
        
        # Check for derived-specific elements
        derived_elements = [
            "Parent Problem ID:",
            "Derived Problem ID:",
            "Derivation Type:",
            "mcq_single, mcq_multi, integer, subjective",
            "Generation Method:",
            "AI Model Used:",
            "derived/{parent_id}_{type}/",
            "parent.yaml"
        ]
        
        for element in derived_elements:
            assert element in content
    
    def test_github_variant_template_content(self, template_manager):
        """Test GitHub variant problem template content."""
        template_manager._create_github_variant_template()
        
        template_path = template_manager.github_templates_dir / "variant_problem.md"
        content = template_path.read_text()
        
        # Check for variant-specific sections
        variant_sections = [
            "# Problem Variant",
            "## 📋 Variant Details",
            "## 🔄 Variant Information",
            "## 📝 Variant Strategy Details",
            "### Numerical Variants",
            "### Conceptual Variants",
            "### Context Variants",
            "## 🎯 Quality Checks",
            "## 📊 Variant Comparison"
        ]
        
        for section in variant_sections:
            assert section in content
        
        # Check for variant-specific elements
        variant_elements = [
            "Variant ID:",
            "Variant Strategy:",
            "numerical, conceptual, context",
            "Numbers changed while maintaining problem structure",
            "Core concept is the same",
            "variants/{parent_id}_var_{number}/",
            "| Aspect | Parent Problem | This Variant |"
        ]
        
        for element in variant_elements:
            assert element in content
    
    def test_github_bulk_template_content(self, template_manager):
        """Test GitHub bulk changes template content."""
        template_manager._create_github_bulk_template()
        
        template_path = template_manager.github_templates_dir / "bulk_changes.md"
        content = template_path.read_text()
        
        # Check for bulk-specific sections
        bulk_sections = [
            "# Bulk Problem Changes",
            "## 📋 Change Summary",
            "## 🔄 Change Details",
            "## 📋 Change Checklist",
            "## 🧪 Testing Strategy",
            "## 📊 Impact Analysis",
            "## 🔄 Rollback Plan",
            "## 👥 Review Requirements"
        ]
        
        for section in bulk_sections:
            assert section in content
        
        # Check for bulk-specific elements
        bulk_elements = [
            "Number of Problems Affected:",
            "Change Type:",
            "metadata update, template fix, migration",
            "Change scope is well-defined",
            "Impact analysis completed",
            "Risk Level:",
            "Required Reviewers:"
        ]
        
        for element in bulk_elements:
            assert element in content
    
    def test_gitlab_templates_have_gitlab_features(self, template_manager):
        """Test that GitLab templates include GitLab-specific features."""
        template_manager.create_gitlab_templates()
        
        # Check problem review template for GitLab features
        template_path = template_manager.gitlab_templates_dir / "Problem_Review.md"
        content = template_path.read_text()
        
        gitlab_features = [
            "/label ~",
            "/assign @",
            "!{parent_mr_number}",  # MR reference format
            "~\"maya-problem\"",
            "~\"needs-review\""
        ]
        
        for feature in gitlab_features:
            assert feature in content
    
    def test_get_problem_changes_canonical(self, template_manager):
        """Test getting problem changes for canonical problems."""
        file_paths = [
            "canonical/phy_001/metadata.yaml",
            "canonical/phy_001/problem.tex",
            "canonical/phy_001/solution.tex"
        ]
        
        changes = template_manager.get_problem_changes(file_paths)
        
        assert len(changes) == 1
        change = changes[0]
        assert change.problem_id == "phy_001"
        assert change.problem_type == "canonical"
        assert change.change_type == "modified"
        assert len(change.file_paths) == 3
    
    def test_get_problem_changes_derived(self, template_manager):
        """Test getting problem changes for derived problems."""
        file_paths = [
            "derived/phy_001_mcq_single/metadata.yaml",
            "derived/phy_001_mcq_single/problem.tex",
            "derived/phy_001_mcq_single/parent.yaml"
        ]
        
        changes = template_manager.get_problem_changes(file_paths)
        
        assert len(changes) == 1
        change = changes[0]
        assert change.problem_id == "phy_001_mcq_single"
        assert change.problem_type == "derived"
        assert change.change_type == "modified"
    
    def test_get_problem_changes_variant(self, template_manager):
        """Test getting problem changes for variant problems."""
        file_paths = [
            "variants/phy_001_var_001/metadata.yaml",
            "variants/phy_001_var_001/problem.tex"
        ]
        
        changes = template_manager.get_problem_changes(file_paths)
        
        assert len(changes) == 1
        change = changes[0]
        assert change.problem_id == "phy_001_var_001"
        assert change.problem_type == "variant"
    
    def test_get_problem_changes_multiple_problems(self, template_manager):
        """Test getting problem changes for multiple problems."""
        file_paths = [
            "canonical/phy_001/metadata.yaml",
            "canonical/phy_002/problem.tex",
            "derived/phy_001_mcq_single/metadata.yaml"
        ]
        
        changes = template_manager.get_problem_changes(file_paths)
        
        assert len(changes) == 3
        problem_ids = [change.problem_id for change in changes]
        assert "phy_001" in problem_ids
        assert "phy_002" in problem_ids
        assert "phy_001_mcq_single" in problem_ids
    
    def test_get_problem_changes_skip_non_maya_files(self, template_manager):
        """Test that non-Maya files are skipped."""
        file_paths = [
            "README.md",
            "src/main.py",
            "canonical/phy_001/metadata.yaml",
            "docs/guide.md"
        ]
        
        changes = template_manager.get_problem_changes(file_paths)
        
        assert len(changes) == 1
        assert changes[0].problem_id == "phy_001"
    
    def test_suggest_template_single_canonical(self, template_manager):
        """Test template suggestion for single canonical problem."""
        changes = [
            ProblemChange(
                problem_id="phy_001",
                change_type="added",
                problem_type="canonical",
                file_paths=["canonical/phy_001/metadata.yaml"]
            )
        ]
        
        suggestion = template_manager.suggest_template(changes)
        assert suggestion == "new_canonical"
    
    def test_suggest_template_single_derived(self, template_manager):
        """Test template suggestion for single derived problem."""
        changes = [
            ProblemChange(
                problem_id="phy_001_mcq",
                change_type="added",
                problem_type="derived",
                file_paths=["derived/phy_001_mcq/metadata.yaml"]
            )
        ]
        
        suggestion = template_manager.suggest_template(changes)
        assert suggestion == "derived_problem"
    
    def test_suggest_template_single_variant(self, template_manager):
        """Test template suggestion for single variant problem."""
        changes = [
            ProblemChange(
                problem_id="phy_001_var_001",
                change_type="added",
                problem_type="variant",
                file_paths=["variants/phy_001_var_001/metadata.yaml"]
            )
        ]
        
        suggestion = template_manager.suggest_template(changes)
        assert suggestion == "variant_problem"
    
    def test_suggest_template_bulk_changes(self, template_manager):
        """Test template suggestion for bulk changes."""
        changes = []
        for i in range(6):  # More than 5 changes
            changes.append(
                ProblemChange(
                    problem_id=f"phy_{i:03d}",
                    change_type="modified",
                    problem_type="canonical",
                    file_paths=[f"canonical/phy_{i:03d}/metadata.yaml"]
                )
            )
        
        suggestion = template_manager.suggest_template(changes)
        assert suggestion == "bulk_changes"
    
    def test_suggest_template_mixed_changes(self, template_manager):
        """Test template suggestion for mixed changes."""
        changes = [
            ProblemChange(
                problem_id="phy_001",
                change_type="added",
                problem_type="canonical",
                file_paths=["canonical/phy_001/metadata.yaml"]
            ),
            ProblemChange(
                problem_id="phy_002",
                change_type="modified",
                problem_type="derived",
                file_paths=["derived/phy_002_mcq/metadata.yaml"]
            )
        ]
        
        suggestion = template_manager.suggest_template(changes)
        assert suggestion == "problem_review"  # Default for mixed changes
    
    def test_suggest_template_no_changes(self, template_manager):
        """Test template suggestion with no changes."""
        changes = []
        
        suggestion = template_manager.suggest_template(changes)
        assert suggestion == "problem_review"
    
    def test_template_content_consistency(self, template_manager):
        """Test that all templates have consistent structure and content."""
        template_manager.create_all_templates()
        
        # Check GitHub templates
        github_templates = list(template_manager.github_templates_dir.glob("*.md"))
        
        for template_path in github_templates:
            content = template_path.read_text()
            
            # Check that all templates have proper markdown structure
            assert content.startswith("# ")  # Title
            assert "## " in content  # Sections
            
            # Check that all templates have checkboxes
            assert "- [ ]" in content
            
            # Check that all templates mention Maya
            assert "Maya" in content or "maya" in content
            
            # Check that templates are substantial
            assert len(content) > 500
    
    def test_template_maya_integration(self, template_manager):
        """Test that templates properly integrate with Maya ecosystem."""
        template_manager.create_github_templates()
        
        # Check problem review template for Maya integration
        template_path = template_manager.github_templates_dir / "problem_review.md"
        content = template_path.read_text()
        
        maya_integrations = [
            "LaTeX compiles without errors",
            "Metadata follows Maya schema",
            "Maya CLI",
            "Git hooks pass",
            "canonical/",
            "derived/",
            "variants/",
            "metadata.yaml",
            "problem.tex",
            "parent.yaml"
        ]
        
        for integration in maya_integrations:
            assert integration in content
    
    def test_template_accessibility_and_usability(self, template_manager):
        """Test that templates are accessible and user-friendly."""
        template_manager.create_github_templates()
        
        # Check that templates use clear language and structure
        template_path = template_manager.github_templates_dir / "problem_review.md"
        content = template_path.read_text()
        
        usability_features = [
            "📋",  # Emojis for visual clarity
            "📝",
            "🔍",
            "🧪",
            "<!-- ",  # Comments for guidance
            "**Problem ID(s):**",  # Bold labels
            "- [ ]",  # Checkboxes for tasks
            "### ",  # Clear section hierarchy
        ]
        
        for feature in usability_features:
            assert feature in content
        
        # Check that templates provide clear instructions
        instruction_indicators = [
            "e.g.,",
            "<!-- ",
            "Provide a clear",
            "List each problem",
            "Highlight the most important"
        ]
        
        for indicator in instruction_indicators:
            assert indicator in content