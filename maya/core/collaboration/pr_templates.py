"""
Pull request templates for Maya problem collaboration.

This module provides templates and utilities for creating pull request
templates that facilitate effective problem review workflows.
"""

from pathlib import Path
from typing import Dict, List, Optional
import yaml
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class ProblemChange:
    """Represents a change to a problem in a pull request."""
    problem_id: str
    change_type: str  # 'added', 'modified', 'deleted'
    problem_type: str  # 'canonical', 'derived', 'variant'
    file_paths: List[str]
    description: Optional[str] = None


class PRTemplateManager:
    """Manages pull request templates for Maya repositories."""
    
    def __init__(self, repo_path: Path):
        """
        Initialize PR template manager.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path)
        self.github_templates_dir = self.repo_path / ".github" / "pull_request_template"
        self.gitlab_templates_dir = self.repo_path / ".gitlab" / "merge_request_templates"
        self.maya_config_path = self.repo_path / ".maya" / "config.yaml"
    
    def create_github_templates(self) -> None:
        """Create GitHub pull request templates."""
        self.github_templates_dir.mkdir(parents=True, exist_ok=True)
        
        # Main problem review template
        self._create_github_problem_template()
        
        # Template for new canonical problems
        self._create_github_canonical_template()
        
        # Template for derived problems
        self._create_github_derived_template()
        
        # Template for problem variants
        self._create_github_variant_template()
        
        # Template for bulk changes
        self._create_github_bulk_template()
        
        logger.info("GitHub PR templates created successfully")
    
    def create_gitlab_templates(self) -> None:
        """Create GitLab merge request templates."""
        self.gitlab_templates_dir.mkdir(parents=True, exist_ok=True)
        
        # Main problem review template
        self._create_gitlab_problem_template()
        
        # Template for new canonical problems
        self._create_gitlab_canonical_template()
        
        # Template for derived problems
        self._create_gitlab_derived_template()
        
        # Template for problem variants
        self._create_gitlab_variant_template()
        
        # Template for bulk changes
        self._create_gitlab_bulk_template()
        
        logger.info("GitLab MR templates created successfully")
    
    def _create_github_problem_template(self) -> None:
        """Create main GitHub problem review template."""
        template_path = self.github_templates_dir / "problem_review.md"
        
        template_content = """# Maya Problem Review

## 📋 Problem Summary

**Problem ID(s):** <!-- e.g., phy_001, math_042 -->
**Problem Type(s):** <!-- canonical, derived, variant -->
**Subject/Chapter:** <!-- e.g., Physics - Rotational Motion -->

## 🔄 Change Type

- [ ] New canonical problem
- [ ] New derived problem (MCQ, Integer, Subjective, etc.)
- [ ] New problem variant
- [ ] Problem content update
- [ ] Metadata update
- [ ] LaTeX template fix
- [ ] Asset update (images, diagrams)
- [ ] Other: ___________

## 📝 Description

<!-- Provide a clear description of what this PR changes -->

### Problems Added/Modified:
<!-- List each problem with a brief description -->
- **Problem ID**: Description of changes

### Key Changes:
<!-- Highlight the most important changes -->
- 
- 
- 

## 🎯 Learning Objectives

<!-- For new problems, describe what students should learn -->
- 
- 
- 

## 🔍 Review Checklist

### Content Quality
- [ ] Problem statement is clear and unambiguous
- [ ] Mathematical notation is correct and consistent
- [ ] Difficulty level is appropriate for target audience
- [ ] Solution (if provided) is accurate and complete
- [ ] Images/diagrams are clear and properly referenced

### Technical Quality
- [ ] LaTeX compiles without errors
- [ ] Metadata follows Maya schema requirements
- [ ] File structure follows Maya conventions
- [ ] All required files are present (metadata.yaml, problem.tex, etc.)
- [ ] Parent relationships are correctly defined (for derived/variants)

### Collaboration
- [ ] Changes don't conflict with existing problems
- [ ] Commit messages follow Maya conventions
- [ ] Branch name is descriptive
- [ ] No sensitive information in commit history

## 🧪 Testing

### Manual Testing
- [ ] LaTeX renders correctly
- [ ] Problem displays properly in Maya CLI
- [ ] Metadata validates successfully
- [ ] Relationships work as expected

### Automated Testing
- [ ] Git hooks pass validation
- [ ] CI/CD pipeline passes (if configured)
- [ ] No linting errors

## 📚 Related Issues

<!-- Link to related issues, discussions, or requirements -->
Closes #
Related to #

## 🎨 Screenshots/Examples

<!-- If applicable, add screenshots of rendered problems or examples -->

## 👥 Reviewers

<!-- Tag specific reviewers if needed -->
@reviewer1 @reviewer2

## 📋 Deployment Notes

<!-- Any special considerations for deployment -->
- [ ] No breaking changes
- [ ] Backward compatible
- [ ] Documentation updated (if needed)

---

### Review Guidelines for Reviewers

**Content Review:**
1. Check problem accuracy and clarity
2. Verify learning objectives alignment
3. Ensure appropriate difficulty level
4. Review mathematical correctness

**Technical Review:**
1. Validate file structure and naming
2. Check LaTeX syntax and compilation
3. Verify metadata completeness
4. Test problem relationships

**Collaboration Review:**
1. Ensure commit quality
2. Check for conflicts
3. Verify branch hygiene
4. Review documentation updates
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_github_canonical_template(self) -> None:
        """Create GitHub template for new canonical problems."""
        template_path = self.github_templates_dir / "new_canonical.md"
        
        template_content = """# New Canonical Problem

## 📋 Problem Details

**Problem ID:** <!-- e.g., phy_001 -->
**Subject:** <!-- e.g., Physics -->
**Chapter:** <!-- e.g., Rotational Motion -->
**Topics:** <!-- e.g., Angular Momentum, Kepler's Laws -->
**Difficulty:** <!-- 1-5 scale -->

## 📚 Source Information

**Original Source:** <!-- textbook, exam, custom creation -->
**Source File:** <!-- if ingested from image/document -->
**Author/Creator:** <!-- if known -->
**License/Permissions:** <!-- if applicable -->

## 🎯 Learning Objectives

What should students learn from this problem?
- 
- 
- 

## 📝 Problem Content

### Problem Statement
<!-- Brief description of the problem -->

### Key Concepts Tested
- 
- 
- 

### Expected Solution Approach
<!-- High-level approach without giving away the solution -->

## 🔍 Quality Checklist

### Content
- [ ] Problem statement is mathematically sound
- [ ] Difficulty level is appropriate
- [ ] Learning objectives are clear
- [ ] Problem is unique (not duplicate)

### Technical
- [ ] LaTeX compiles without errors
- [ ] All mathematical symbols render correctly
- [ ] Images/diagrams are high quality
- [ ] Metadata is complete and valid

### Future Derivations
- [ ] Problem is suitable for MCQ derivation
- [ ] Problem can generate integer-type questions
- [ ] Problem allows for subjective variations
- [ ] Problem supports numerical variants

## 📋 Files Changed

- [ ] `canonical/{problem_id}/metadata.yaml`
- [ ] `canonical/{problem_id}/problem.tex`
- [ ] `canonical/{problem_id}/solution.tex` (if applicable)
- [ ] `canonical/{problem_id}/assets/` (if applicable)

## 🧪 Testing Done

- [ ] LaTeX compilation tested
- [ ] Problem displays correctly in Maya CLI
- [ ] Metadata validation passes
- [ ] Git hooks pass

## 📚 Related Work

<!-- Link to related problems, issues, or discussions -->

---

**Note for Reviewers:** This is a new canonical problem that will serve as the foundation for derived problems and variants. Please pay special attention to content accuracy and technical quality.
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_github_derived_template(self) -> None:
        """Create GitHub template for derived problems."""
        template_path = self.github_templates_dir / "derived_problem.md"
        
        template_content = """# Derived Problem

## 📋 Problem Details

**Parent Problem ID:** <!-- e.g., phy_001 -->
**Derived Problem ID:** <!-- e.g., phy_001_mcq_single -->
**Derivation Type:** <!-- mcq_single, mcq_multi, integer, subjective, match, assertion_reason -->

## 🔄 Derivation Information

**Generation Method:** <!-- manual, AI-assisted, automated -->
**AI Model Used:** <!-- if applicable, e.g., gpt-4 -->
**Generation Date:** <!-- YYYY-MM-DD -->
**Reviewer:** <!-- person who reviewed the derivation -->

## 📝 Derivation Quality

### Content Accuracy
- [ ] Derived problem tests same concepts as parent
- [ ] Options/answers are mathematically correct
- [ ] Distractors are plausible but incorrect
- [ ] Difficulty level is maintained

### Format Compliance
- [ ] Follows Maya derivation templates
- [ ] LaTeX structure is correct
- [ ] Metadata includes all required fields
- [ ] Parent relationship is properly defined

## 🎯 Problem-Specific Checks

### For MCQ Problems
- [ ] Question stem is clear and complete
- [ ] All options are grammatically parallel
- [ ] Correct answer is unambiguous
- [ ] Distractors represent common misconceptions
- [ ] Options are in logical order (if applicable)

### For Integer Problems
- [ ] Answer is a whole number
- [ ] Problem has unique integer solution
- [ ] Range of possible answers is reasonable
- [ ] Units are clearly specified (if applicable)

### For Subjective Problems
- [ ] Question allows for detailed explanation
- [ ] Rubric/marking scheme is clear
- [ ] Expected answer length is appropriate
- [ ] Key points are well-defined

### For Match Problems
- [ ] Items to match are clearly distinct
- [ ] One-to-one correspondence exists
- [ ] Instructions are unambiguous
- [ ] Answer key is provided

### For Assertion-Reason Problems
- [ ] Assertion is a clear statement
- [ ] Reason is a clear statement
- [ ] Relationship between A and R is logical
- [ ] All four options are covered

## 📋 Files Changed

- [ ] `derived/{parent_id}_{type}/metadata.yaml`
- [ ] `derived/{parent_id}_{type}/problem.tex`
- [ ] `derived/{parent_id}_{type}/parent.yaml`
- [ ] `derived/{parent_id}_{type}/solution.tex` (if applicable)

## 🧪 Testing Done

- [ ] LaTeX compilation tested
- [ ] Problem displays correctly in Maya CLI
- [ ] Parent relationship verified
- [ ] Answer key validated
- [ ] Git hooks pass

## 🔗 Parent Problem Link

<!-- Link to parent problem or PR that created it -->
Parent: #{parent_pr_number}

---

**Note for Reviewers:** Please verify that this derived problem maintains the educational value of the parent while adapting to the new format appropriately.
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_github_variant_template(self) -> None:
        """Create GitHub template for problem variants."""
        template_path = self.github_templates_dir / "variant_problem.md"
        
        template_content = """# Problem Variant

## 📋 Variant Details

**Parent Problem ID:** <!-- e.g., phy_001 -->
**Variant ID:** <!-- e.g., phy_001_var_001 -->
**Variant Strategy:** <!-- numerical, conceptual, context, etc. -->

## 🔄 Variant Information

**Generation Method:** <!-- manual, AI-assisted, automated -->
**AI Model Used:** <!-- if applicable, e.g., gpt-4 -->
**Generation Date:** <!-- YYYY-MM-DD -->
**Reviewer:** <!-- person who reviewed the variant -->

## 📝 Variant Strategy Details

### Numerical Variants
- [ ] Numbers changed while maintaining problem structure
- [ ] Solution method remains the same
- [ ] Difficulty level is preserved
- [ ] Units and scales are appropriate

### Conceptual Variants
- [ ] Core concept is the same
- [ ] Context or scenario is different
- [ ] Solution approach is similar
- [ ] Learning objectives are maintained

### Context Variants
- [ ] Problem setting is changed
- [ ] Mathematical relationships preserved
- [ ] Cultural/regional relevance considered
- [ ] Accessibility maintained

### Other Strategy: ___________
- [ ] Strategy is clearly defined
- [ ] Changes are systematic
- [ ] Educational value is preserved
- [ ] Variant is sufficiently different

## 🎯 Quality Checks

### Content Quality
- [ ] Variant maintains educational value
- [ ] Problem is solvable and well-posed
- [ ] Difficulty level is appropriate
- [ ] No mathematical errors introduced

### Uniqueness
- [ ] Variant is sufficiently different from parent
- [ ] Variant doesn't duplicate existing problems
- [ ] Changes are meaningful, not superficial
- [ ] Variant adds value to problem set

### Technical Quality
- [ ] LaTeX compiles without errors
- [ ] Mathematical notation is consistent
- [ ] Images/diagrams updated if needed
- [ ] Metadata is complete and accurate

## 📋 Files Changed

- [ ] `variants/{parent_id}_var_{number}/metadata.yaml`
- [ ] `variants/{parent_id}_var_{number}/problem.tex`
- [ ] `variants/{parent_id}_var_{number}/parent.yaml`
- [ ] `variants/{parent_id}_var_{number}/solution.tex` (if applicable)
- [ ] `variants/{parent_id}_var_{number}/assets/` (if applicable)

## 🧪 Testing Done

- [ ] LaTeX compilation tested
- [ ] Problem displays correctly in Maya CLI
- [ ] Parent relationship verified
- [ ] Solution verified (if provided)
- [ ] Git hooks pass

## 🔗 Parent Problem Link

<!-- Link to parent problem or PR that created it -->
Parent: #{parent_pr_number}

## 📊 Variant Comparison

| Aspect | Parent Problem | This Variant |
|--------|----------------|--------------|
| Context | | |
| Numbers | | |
| Difficulty | | |
| Solution Method | | |

---

**Note for Reviewers:** Please ensure this variant provides meaningful practice while maintaining the core learning objectives of the parent problem.
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_github_bulk_template(self) -> None:
        """Create GitHub template for bulk changes."""
        template_path = self.github_templates_dir / "bulk_changes.md"
        
        template_content = """# Bulk Problem Changes

## 📋 Change Summary

**Number of Problems Affected:** <!-- e.g., 15 problems -->
**Change Type:** <!-- metadata update, template fix, migration, etc. -->
**Scope:** <!-- subject, chapter, problem type, etc. -->

## 🔄 Change Details

### What Changed
<!-- Describe the bulk change being made -->

### Why This Change
<!-- Explain the reason for the bulk change -->

### Problems Affected
<!-- List problem IDs or provide criteria -->
- Problem IDs: 
- OR Criteria: 

## 📋 Change Checklist

### Planning
- [ ] Change scope is well-defined
- [ ] Impact analysis completed
- [ ] Backup/rollback plan exists
- [ ] Testing strategy defined

### Implementation
- [ ] Changes applied consistently
- [ ] No unintended side effects
- [ ] All affected files updated
- [ ] Commit messages are descriptive

### Validation
- [ ] Sample problems tested manually
- [ ] Automated validation passes
- [ ] No broken relationships
- [ ] LaTeX compilation verified

## 🧪 Testing Strategy

### Automated Testing
- [ ] Git hooks pass for all changes
- [ ] CI/CD pipeline passes (if configured)
- [ ] Validation scripts run successfully

### Manual Testing
- [ ] Sample of problems tested manually
- [ ] Edge cases verified
- [ ] Relationships still work
- [ ] No regression in functionality

## 📊 Impact Analysis

### Files Changed
- **Total files:** 
- **Problem directories:** 
- **Metadata files:** 
- **LaTeX files:** 
- **Other files:** 

### Risk Assessment
- **Risk Level:** <!-- Low/Medium/High -->
- **Potential Issues:** 
- **Mitigation:** 

## 🔄 Rollback Plan

<!-- Describe how to rollback if issues are found -->
1. 
2. 
3. 

## 📚 Related Issues

<!-- Link to issues that prompted this bulk change -->
Addresses #
Related to #

## 👥 Review Requirements

**Required Reviewers:** <!-- Number and type of reviewers needed -->
- [ ] Content expert review
- [ ] Technical review
- [ ] QA review

**Review Focus Areas:**
- [ ] Change consistency
- [ ] No unintended consequences
- [ ] Proper testing coverage
- [ ] Documentation updates

---

**Note for Reviewers:** This is a bulk change affecting multiple problems. Please pay special attention to consistency and potential side effects.
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_gitlab_problem_template(self) -> None:
        """Create main GitLab problem review template."""
        template_path = self.gitlab_templates_dir / "Problem_Review.md"
        
        # GitLab template is similar to GitHub but with GitLab-specific features
        template_content = """# Maya Problem Review

## 📋 Problem Summary

**Problem ID(s):** <!-- e.g., phy_001, math_042 -->
**Problem Type(s):** <!-- canonical, derived, variant -->
**Subject/Chapter:** <!-- e.g., Physics - Rotational Motion -->

## 🔄 Change Type

- [ ] New canonical problem
- [ ] New derived problem (MCQ, Integer, Subjective, etc.)
- [ ] New problem variant
- [ ] Problem content update
- [ ] Metadata update
- [ ] LaTeX template fix
- [ ] Asset update (images, diagrams)
- [ ] Other: ___________

## 📝 Description

<!-- Provide a clear description of what this MR changes -->

### Problems Added/Modified:
<!-- List each problem with a brief description -->
- **Problem ID**: Description of changes

### Key Changes:
<!-- Highlight the most important changes -->
- 
- 
- 

## 🎯 Learning Objectives

<!-- For new problems, describe what students should learn -->
- 
- 
- 

## 🔍 Review Checklist

### Content Quality
- [ ] Problem statement is clear and unambiguous
- [ ] Mathematical notation is correct and consistent
- [ ] Difficulty level is appropriate for target audience
- [ ] Solution (if provided) is accurate and complete
- [ ] Images/diagrams are clear and properly referenced

### Technical Quality
- [ ] LaTeX compiles without errors
- [ ] Metadata follows Maya schema requirements
- [ ] File structure follows Maya conventions
- [ ] All required files are present (metadata.yaml, problem.tex, etc.)
- [ ] Parent relationships are correctly defined (for derived/variants)

### Collaboration
- [ ] Changes don't conflict with existing problems
- [ ] Commit messages follow Maya conventions
- [ ] Branch name is descriptive
- [ ] No sensitive information in commit history

## 🧪 Testing

### Manual Testing
- [ ] LaTeX renders correctly
- [ ] Problem displays properly in Maya CLI
- [ ] Metadata validates successfully
- [ ] Relationships work as expected

### Automated Testing
- [ ] Git hooks pass validation
- [ ] CI/CD pipeline passes (if configured)
- [ ] No linting errors

## 📚 Related Issues

<!-- Link to related issues, discussions, or requirements -->
Closes #
Related to #

## 🎨 Screenshots/Examples

<!-- If applicable, add screenshots of rendered problems or examples -->

## 📋 Deployment Notes

<!-- Any special considerations for deployment -->
- [ ] No breaking changes
- [ ] Backward compatible
- [ ] Documentation updated (if needed)

/label ~"maya-problem" ~"needs-review"
/assign @reviewer1

---

### Review Guidelines for Reviewers

**Content Review:**
1. Check problem accuracy and clarity
2. Verify learning objectives alignment
3. Ensure appropriate difficulty level
4. Review mathematical correctness

**Technical Review:**
1. Validate file structure and naming
2. Check LaTeX syntax and compilation
3. Verify metadata completeness
4. Test problem relationships

**Collaboration Review:**
1. Ensure commit quality
2. Check for conflicts
3. Verify branch hygiene
4. Review documentation updates
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_gitlab_canonical_template(self) -> None:
        """Create GitLab template for new canonical problems."""
        template_path = self.gitlab_templates_dir / "New_Canonical.md"
        
        # Similar to GitHub but with GitLab quick actions
        template_content = """# New Canonical Problem

## 📋 Problem Details

**Problem ID:** <!-- e.g., phy_001 -->
**Subject:** <!-- e.g., Physics -->
**Chapter:** <!-- e.g., Rotational Motion -->
**Topics:** <!-- e.g., Angular Momentum, Kepler's Laws -->
**Difficulty:** <!-- 1-5 scale -->

## 📚 Source Information

**Original Source:** <!-- textbook, exam, custom creation -->
**Source File:** <!-- if ingested from image/document -->
**Author/Creator:** <!-- if known -->
**License/Permissions:** <!-- if applicable -->

## 🎯 Learning Objectives

What should students learn from this problem?
- 
- 
- 

## 📝 Problem Content

### Problem Statement
<!-- Brief description of the problem -->

### Key Concepts Tested
- 
- 
- 

### Expected Solution Approach
<!-- High-level approach without giving away the solution -->

## 🔍 Quality Checklist

### Content
- [ ] Problem statement is mathematically sound
- [ ] Difficulty level is appropriate
- [ ] Learning objectives are clear
- [ ] Problem is unique (not duplicate)

### Technical
- [ ] LaTeX compiles without errors
- [ ] All mathematical symbols render correctly
- [ ] Images/diagrams are high quality
- [ ] Metadata is complete and valid

### Future Derivations
- [ ] Problem is suitable for MCQ derivation
- [ ] Problem can generate integer-type questions
- [ ] Problem allows for subjective variations
- [ ] Problem supports numerical variants

## 📋 Files Changed

- [ ] `canonical/{problem_id}/metadata.yaml`
- [ ] `canonical/{problem_id}/problem.tex`
- [ ] `canonical/{problem_id}/solution.tex` (if applicable)
- [ ] `canonical/{problem_id}/assets/` (if applicable)

## 🧪 Testing Done

- [ ] LaTeX compilation tested
- [ ] Problem displays correctly in Maya CLI
- [ ] Metadata validation passes
- [ ] Git hooks pass

## 📚 Related Work

<!-- Link to related problems, issues, or discussions -->

/label ~"maya-problem" ~"canonical" ~"needs-review"
/assign @content-reviewer

---

**Note for Reviewers:** This is a new canonical problem that will serve as the foundation for derived problems and variants. Please pay special attention to content accuracy and technical quality.
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_gitlab_derived_template(self) -> None:
        """Create GitLab template for derived problems."""
        template_path = self.gitlab_templates_dir / "Derived_Problem.md"
        
        # Similar content with GitLab-specific features
        template_content = """# Derived Problem

## 📋 Problem Details

**Parent Problem ID:** <!-- e.g., phy_001 -->
**Derived Problem ID:** <!-- e.g., phy_001_mcq_single -->
**Derivation Type:** <!-- mcq_single, mcq_multi, integer, subjective, match, assertion_reason -->

## 🔄 Derivation Information

**Generation Method:** <!-- manual, AI-assisted, automated -->
**AI Model Used:** <!-- if applicable, e.g., gpt-4 -->
**Generation Date:** <!-- YYYY-MM-DD -->
**Reviewer:** <!-- person who reviewed the derivation -->

## 📝 Derivation Quality

### Content Accuracy
- [ ] Derived problem tests same concepts as parent
- [ ] Options/answers are mathematically correct
- [ ] Distractors are plausible but incorrect
- [ ] Difficulty level is maintained

### Format Compliance
- [ ] Follows Maya derivation templates
- [ ] LaTeX structure is correct
- [ ] Metadata includes all required fields
- [ ] Parent relationship is properly defined

## 🎯 Problem-Specific Checks

### For MCQ Problems
- [ ] Question stem is clear and complete
- [ ] All options are grammatically parallel
- [ ] Correct answer is unambiguous
- [ ] Distractors represent common misconceptions
- [ ] Options are in logical order (if applicable)

### For Integer Problems
- [ ] Answer is a whole number
- [ ] Problem has unique integer solution
- [ ] Range of possible answers is reasonable
- [ ] Units are clearly specified (if applicable)

### For Subjective Problems
- [ ] Question allows for detailed explanation
- [ ] Rubric/marking scheme is clear
- [ ] Expected answer length is appropriate
- [ ] Key points are well-defined

## 📋 Files Changed

- [ ] `derived/{parent_id}_{type}/metadata.yaml`
- [ ] `derived/{parent_id}_{type}/problem.tex`
- [ ] `derived/{parent_id}_{type}/parent.yaml`
- [ ] `derived/{parent_id}_{type}/solution.tex` (if applicable)

## 🧪 Testing Done

- [ ] LaTeX compilation tested
- [ ] Problem displays correctly in Maya CLI
- [ ] Parent relationship verified
- [ ] Answer key validated
- [ ] Git hooks pass

## 🔗 Parent Problem Link

<!-- Link to parent problem or MR that created it -->
Parent: !{parent_mr_number}

/label ~"maya-problem" ~"derived" ~"needs-review"
/assign @content-reviewer

---

**Note for Reviewers:** Please verify that this derived problem maintains the educational value of the parent while adapting to the new format appropriately.
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_gitlab_variant_template(self) -> None:
        """Create GitLab template for problem variants."""
        template_path = self.gitlab_templates_dir / "Variant_Problem.md"
        
        template_content = """# Problem Variant

## 📋 Variant Details

**Parent Problem ID:** <!-- e.g., phy_001 -->
**Variant ID:** <!-- e.g., phy_001_var_001 -->
**Variant Strategy:** <!-- numerical, conceptual, context, etc. -->

## 🔄 Variant Information

**Generation Method:** <!-- manual, AI-assisted, automated -->
**AI Model Used:** <!-- if applicable, e.g., gpt-4 -->
**Generation Date:** <!-- YYYY-MM-DD -->
**Reviewer:** <!-- person who reviewed the variant -->

## 📝 Variant Strategy Details

### Numerical Variants
- [ ] Numbers changed while maintaining problem structure
- [ ] Solution method remains the same
- [ ] Difficulty level is preserved
- [ ] Units and scales are appropriate

### Conceptual Variants
- [ ] Core concept is the same
- [ ] Context or scenario is different
- [ ] Solution approach is similar
- [ ] Learning objectives are maintained

### Context Variants
- [ ] Problem setting is changed
- [ ] Mathematical relationships preserved
- [ ] Cultural/regional relevance considered
- [ ] Accessibility maintained

## 🎯 Quality Checks

### Content Quality
- [ ] Variant maintains educational value
- [ ] Problem is solvable and well-posed
- [ ] Difficulty level is appropriate
- [ ] No mathematical errors introduced

### Uniqueness
- [ ] Variant is sufficiently different from parent
- [ ] Variant doesn't duplicate existing problems
- [ ] Changes are meaningful, not superficial
- [ ] Variant adds value to problem set

## 📋 Files Changed

- [ ] `variants/{parent_id}_var_{number}/metadata.yaml`
- [ ] `variants/{parent_id}_var_{number}/problem.tex`
- [ ] `variants/{parent_id}_var_{number}/parent.yaml`
- [ ] `variants/{parent_id}_var_{number}/solution.tex` (if applicable)

## 🧪 Testing Done

- [ ] LaTeX compilation tested
- [ ] Problem displays correctly in Maya CLI
- [ ] Parent relationship verified
- [ ] Solution verified (if provided)
- [ ] Git hooks pass

## 🔗 Parent Problem Link

<!-- Link to parent problem or MR that created it -->
Parent: !{parent_mr_number}

/label ~"maya-problem" ~"variant" ~"needs-review"
/assign @content-reviewer

---

**Note for Reviewers:** Please ensure this variant provides meaningful practice while maintaining the core learning objectives of the parent problem.
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def _create_gitlab_bulk_template(self) -> None:
        """Create GitLab template for bulk changes."""
        template_path = self.gitlab_templates_dir / "Bulk_Changes.md"
        
        template_content = """# Bulk Problem Changes

## 📋 Change Summary

**Number of Problems Affected:** <!-- e.g., 15 problems -->
**Change Type:** <!-- metadata update, template fix, migration, etc. -->
**Scope:** <!-- subject, chapter, problem type, etc. -->

## 🔄 Change Details

### What Changed
<!-- Describe the bulk change being made -->

### Why This Change
<!-- Explain the reason for the bulk change -->

### Problems Affected
<!-- List problem IDs or provide criteria -->
- Problem IDs: 
- OR Criteria: 

## 📋 Change Checklist

### Planning
- [ ] Change scope is well-defined
- [ ] Impact analysis completed
- [ ] Backup/rollback plan exists
- [ ] Testing strategy defined

### Implementation
- [ ] Changes applied consistently
- [ ] No unintended side effects
- [ ] All affected files updated
- [ ] Commit messages are descriptive

### Validation
- [ ] Sample problems tested manually
- [ ] Automated validation passes
- [ ] No broken relationships
- [ ] LaTeX compilation verified

## 🧪 Testing Strategy

### Automated Testing
- [ ] Git hooks pass for all changes
- [ ] CI/CD pipeline passes (if configured)
- [ ] Validation scripts run successfully

### Manual Testing
- [ ] Sample of problems tested manually
- [ ] Edge cases verified
- [ ] Relationships still work
- [ ] No regression in functionality

## 📊 Impact Analysis

### Files Changed
- **Total files:** 
- **Problem directories:** 
- **Metadata files:** 
- **LaTeX files:** 
- **Other files:** 

### Risk Assessment
- **Risk Level:** <!-- Low/Medium/High -->
- **Potential Issues:** 
- **Mitigation:** 

## 🔄 Rollback Plan

<!-- Describe how to rollback if issues are found -->
1. 
2. 
3. 

## 📚 Related Issues

<!-- Link to issues that prompted this bulk change -->
Closes #
Related to #

/label ~"maya-problem" ~"bulk-change" ~"needs-review"
/assign @tech-lead @content-reviewer

---

**Note for Reviewers:** This is a bulk change affecting multiple problems. Please pay special attention to consistency and potential side effects.
"""
        
        with open(template_path, 'w') as f:
            f.write(template_content)
    
    def create_all_templates(self) -> None:
        """Create both GitHub and GitLab templates."""
        self.create_github_templates()
        self.create_gitlab_templates()
        logger.info("All PR/MR templates created successfully")
    
    def get_problem_changes(self, file_paths: List[str]) -> List[ProblemChange]:
        """
        Analyze file changes to identify problem modifications.
        
        Args:
            file_paths: List of changed file paths
            
        Returns:
            List of ProblemChange objects
        """
        changes = []
        problem_dirs = {}
        
        for file_path in file_paths:
            path = Path(file_path)
            
            # Skip non-Maya files
            if not any(part in str(path) for part in ['canonical/', 'derived/', 'variants/']):
                continue
            
            # Determine problem type and ID
            parts = path.parts
            if 'canonical' in parts:
                problem_type = 'canonical'
                problem_id = parts[parts.index('canonical') + 1]
            elif 'derived' in parts:
                problem_type = 'derived'
                problem_id = parts[parts.index('derived') + 1]
            elif 'variants' in parts:
                problem_type = 'variant'
                problem_id = parts[parts.index('variants') + 1]
            else:
                continue
            
            # Group by problem directory
            if problem_id not in problem_dirs:
                problem_dirs[problem_id] = {
                    'type': problem_type,
                    'files': [],
                    'change_type': 'modified'  # Default, will be refined
                }
            
            problem_dirs[problem_id]['files'].append(file_path)
        
        # Convert to ProblemChange objects
        for problem_id, info in problem_dirs.items():
            changes.append(ProblemChange(
                problem_id=problem_id,
                change_type=info['change_type'],
                problem_type=info['type'],
                file_paths=info['files']
            ))
        
        return changes
    
    def suggest_template(self, changes: List[ProblemChange]) -> str:
        """
        Suggest the most appropriate template based on changes.
        
        Args:
            changes: List of problem changes
            
        Returns:
            Suggested template name
        """
        if not changes:
            return "problem_review"
        
        # If many problems changed, suggest bulk template
        if len(changes) > 5:
            return "bulk_changes"
        
        # If all changes are the same type, suggest specific template
        change_types = set(change.change_type for change in changes)
        problem_types = set(change.problem_type for change in changes)
        
        if len(change_types) == 1 and len(problem_types) == 1:
            change_type = list(change_types)[0]
            problem_type = list(problem_types)[0]
            
            if change_type == 'added':
                if problem_type == 'canonical':
                    return "new_canonical"
                elif problem_type == 'derived':
                    return "derived_problem"
                elif problem_type == 'variant':
                    return "variant_problem"
        
        # Default to general problem review
        return "problem_review"


def main():
    """Main entry point for PR template management."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: pr_templates.py <command> [repo_path]")
        print("Commands: create-github, create-gitlab, create-all")
        sys.exit(1)
    
    command = sys.argv[1]
    repo_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd()
    
    manager = PRTemplateManager(repo_path)
    
    if command == "create-github":
        manager.create_github_templates()
        print("GitHub PR templates created successfully!")
    elif command == "create-gitlab":
        manager.create_gitlab_templates()
        print("GitLab MR templates created successfully!")
    elif command == "create-all":
        manager.create_all_templates()
        print("All PR/MR templates created successfully!")
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()