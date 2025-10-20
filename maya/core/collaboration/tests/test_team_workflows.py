"""
Tests for the TeamWorkflowManager class.

This module tests team workflow documentation and example generation
for Maya collaboration features.
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, mock_open

from maya.core.collaboration.team_workflows import TeamWorkflowManager, WorkflowExample


class TestWorkflowExample:
    """Test WorkflowExample dataclass."""
    
    def test_workflow_example_creation(self):
        """Test WorkflowExample creation."""
        example = WorkflowExample(
            name="Add Canonical Problem",
            description="How to add a new canonical problem",
            steps=["Step 1", "Step 2"],
            commands=["git checkout -b feature/new-problem", "maya local ingest"],
            files_involved=["metadata.yaml", "problem.tex"],
            best_practices=["Use descriptive commit messages", "Validate before committing"]
        )
        
        assert example.name == "Add Canonical Problem"
        assert example.description == "How to add a new canonical problem"
        assert len(example.steps) == 2
        assert len(example.commands) == 2
        assert len(example.files_involved) == 2
        assert len(example.best_practices) == 2


class TestTeamWorkflowManager:
    """Test TeamWorkflowManager class."""
    
    @pytest.fixture
    def temp_repo_path(self, tmp_path):
        """Create temporary repository path."""
        return tmp_path / "test_repo"
    
    @pytest.fixture
    def workflow_manager(self, temp_repo_path):
        """Create TeamWorkflowManager instance."""
        temp_repo_path.mkdir(parents=True, exist_ok=True)
        return TeamWorkflowManager(temp_repo_path)
    
    def test_initialization(self, temp_repo_path):
        """Test TeamWorkflowManager initialization."""
        manager = TeamWorkflowManager(temp_repo_path)
        
        assert manager.repo_path == temp_repo_path
        assert manager.docs_dir == temp_repo_path / "docs" / "workflows"
        assert manager.examples_dir == temp_repo_path / "examples" / "workflows"
    
    def test_create_all_documentation(self, workflow_manager):
        """Test creating all workflow documentation."""
        with patch.object(workflow_manager, '_create_main_workflow_guide') as mock_main:
            with patch.object(workflow_manager, '_create_collaboration_guide') as mock_collab:
                with patch.object(workflow_manager, '_create_review_guidelines') as mock_review:
                    with patch.object(workflow_manager, '_create_conflict_resolution_guide') as mock_conflict:
                        with patch.object(workflow_manager, '_create_workflow_examples') as mock_examples:
                            
                            workflow_manager.create_all_documentation()
                            
                            # Check that directories are created
                            assert workflow_manager.docs_dir.exists()
                            assert workflow_manager.examples_dir.exists()
                            
                            # Check that all methods were called
                            mock_main.assert_called_once()
                            mock_collab.assert_called_once()
                            mock_review.assert_called_once()
                            mock_conflict.assert_called_once()
                            mock_examples.assert_called_once()
    
    def test_create_main_workflow_guide(self, workflow_manager):
        """Test creating main workflow guide."""
        workflow_manager._create_main_workflow_guide()
        
        guide_path = workflow_manager.docs_dir / "team_workflow_guide.md"
        assert guide_path.exists()
        
        content = guide_path.read_text()
        
        # Check that guide contains expected sections
        assert "# Maya Team Workflow Guide" in content
        assert "## Team Roles" in content
        assert "## Core Workflow Principles" in content
        assert "## Getting Started" in content
        assert "## Daily Workflow" in content
        assert "## Branch Strategy" in content
        assert "## Commit Message Standards" in content
        assert "## Quality Standards" in content
        assert "## Communication" in content
        assert "## Troubleshooting" in content
        assert "## Best Practices" in content
        assert "## Advanced Workflows" in content
        
        # Check for specific role definitions
        assert "Content Creator" in content
        assert "Derivation Specialist" in content
        assert "Variant Developer" in content
        assert "Technical Reviewer" in content
        assert "Content Reviewer" in content
        
        # Check for workflow principles
        assert "Branch-Based Development" in content
        assert "Problem-Centric Commits" in content
        assert "Collaborative Review" in content
        assert "Automated Quality Checks" in content
        
        # Check for practical commands
        assert "git clone" in content
        assert "maya local" in content
        assert "git checkout -b" in content
        assert "git commit -m" in content
    
    def test_create_collaboration_guide(self, workflow_manager):
        """Test creating collaboration guide."""
        workflow_manager._create_collaboration_guide()
        
        guide_path = workflow_manager.docs_dir / "collaboration_guide.md"
        assert guide_path.exists()
        
        content = guide_path.read_text()
        
        # Check that guide contains expected sections
        assert "# Maya Collaboration Guide" in content
        assert "## Effective Problem Collaboration" in content
        assert "### Pair Problem Creation" in content
        assert "### Review Process" in content
        assert "### Communication Patterns" in content
        assert "### Conflict Resolution" in content
        assert "### Knowledge Sharing" in content
        assert "### Quality Assurance" in content
        assert "## Remote Collaboration" in content
        assert "## Team Dynamics" in content
        assert "## Success Metrics" in content
        
        # Check for specific collaboration patterns
        assert "Driver-Navigator Pattern" in content
        assert "Parallel Development" in content
        assert "Synchronous Collaboration" in content
        assert "Asynchronous Collaboration" in content
        
        # Check for review checklists
        assert "Content Review Checklist" in content
        assert "Technical Review Checklist" in content
        assert "Educational Review Checklist" in content
    
    def test_create_review_guidelines(self, workflow_manager):
        """Test creating review guidelines."""
        workflow_manager._create_review_guidelines()
        
        guide_path = workflow_manager.docs_dir / "review_guidelines.md"
        assert guide_path.exists()
        
        content = guide_path.read_text()
        
        # Check that guide contains expected sections
        assert "# Maya Review Guidelines" in content
        assert "## Review Process Overview" in content
        assert "## Review Types" in content
        assert "### 1. Content Review" in content
        assert "### 2. Technical Review" in content
        assert "### 3. Educational Review" in content
        assert "## Review Workflow" in content
        assert "## Review Best Practices" in content
        assert "### For Authors" in content
        assert "### For Reviewers" in content
        assert "### Review Checklist" in content
        assert "## Review Tools and Resources" in content
        assert "## Common Review Issues" in content
        
        # Check for specific review criteria
        assert "Mathematical Accuracy" in content
        assert "Conceptual Clarity" in content
        assert "LaTeX Compilation" in content
        assert "Metadata Compliance" in content
        assert "Learning Objectives" in content
        assert "Cognitive Level" in content
        
        # Check for practical guidance
        assert "PR Description Template" in content
        assert "Review Comment Guidelines" in content
        assert "Content Review Checklist" in content
        assert "Technical Review Checklist" in content
    
    def test_create_conflict_resolution_guide(self, workflow_manager):
        """Test creating conflict resolution guide."""
        workflow_manager._create_conflict_resolution_guide()
        
        guide_path = workflow_manager.docs_dir / "conflict_resolution_guide.md"
        assert guide_path.exists()
        
        content = guide_path.read_text()
        
        # Check that guide contains expected sections
        assert "# Maya Conflict Resolution Guide" in content
        assert "## Understanding Git Conflicts in Maya" in content
        assert "## Types of Conflicts" in content
        assert "### 1. LaTeX Content Conflicts" in content
        assert "### 2. Metadata Conflicts" in content
        assert "### 3. Directory Structure Conflicts" in content
        assert "## Maya Conflict Resolution Tools" in content
        assert "### Automatic Resolution" in content
        assert "### Manual Resolution Process" in content
        assert "## Resolution Strategies by File Type" in content
        assert "## Advanced Conflict Scenarios" in content
        assert "## Prevention Strategies" in content
        assert "## Conflict Resolution Workflow" in content
        
        # Check for specific conflict types and examples
        assert "LaTeX Content Conflicts" in content
        assert "Metadata Conflicts" in content
        assert "Binary File Conflicts" in content
        
        # Check for Maya-specific tools
        assert "maya.core.conflict_resolution" in content
        assert "python -m maya.core.conflict_resolution" in content
        
        # Check for practical examples
        assert "<<<<<<< HEAD" in content
        assert "=======" in content
        assert ">>>>>>> " in content
    
    def test_create_workflow_examples(self, workflow_manager):
        """Test creating workflow examples."""
        workflow_manager._create_workflow_examples()
        
        # Check that example directories are created
        example1_dir = workflow_manager.examples_dir / "01_new_canonical_problem"
        example2_dir = workflow_manager.examples_dir / "02_collaborative_development"
        example3_dir = workflow_manager.examples_dir / "03_conflict_resolution"
        
        assert example1_dir.exists()
        assert example2_dir.exists()
        assert example3_dir.exists()
        
        # Check example 1: New canonical problem
        example1_readme = example1_dir / "README.md"
        assert example1_readme.exists()
        
        content1 = example1_readme.read_text()
        assert "# Example 1: Adding a New Canonical Problem" in content1
        assert "## Scenario" in content1
        assert "Sarah, a physics teacher" in content1
        assert "## Step-by-Step Workflow" in content1
        assert "### 1. Preparation" in content1
        assert "### 2. Problem Creation" in content1
        assert "maya local ingest" in content1
        assert "git checkout -b feature/add-physics-projectile-001" in content1
        
        # Check example 2: Collaborative development
        example2_readme = example2_dir / "README.md"
        assert example2_readme.exists()
        
        content2 = example2_readme.read_text()
        assert "# Example 2: Collaborative Problem Development" in content2
        assert "## Scenario" in content2
        assert "Alice: Creates canonical problems" in content2
        assert "Bob: Creates derived MCQ versions" in content2
        assert "Carol: Creates problem variants" in content2
        assert "## Collaborative Workflow" in content2
        assert "#### Alice's Workflow" in content2
        assert "#### Bob's Workflow" in content2
        assert "#### Carol's Workflow" in content2
        
        # Check example 3: Conflict resolution
        example3_readme = example3_dir / "README.md"
        assert example3_readme.exists()
        
        content3 = example3_readme.read_text()
        assert "# Example 3: Complex Conflict Resolution" in content3
        assert "## Scenario" in content3
        assert "David: Fixed a mathematical error" in content3
        assert "Emma: Improved the problem statement" in content3
        assert "## Conflict Resolution Workflow" in content3
        assert "### 1. Conflict Detection" in content3
        assert "### 2. Conflict Analysis" in content3
        assert "### 3. Resolve LaTeX Conflicts" in content3
    
    def test_workflow_examples_contain_practical_commands(self, workflow_manager):
        """Test that workflow examples contain practical Git and Maya commands."""
        workflow_manager._create_workflow_examples()
        
        example1_readme = workflow_manager.examples_dir / "01_new_canonical_problem" / "README.md"
        content = example1_readme.read_text()
        
        # Check for Git commands
        git_commands = [
            "git checkout main",
            "git pull origin main",
            "git checkout -b",
            "git add",
            "git commit -m",
            "git push origin"
        ]
        
        for cmd in git_commands:
            assert cmd in content
        
        # Check for Maya commands
        maya_commands = [
            "maya local ingest",
            "maya local validate",
            "maya local derive",
            "maya local status"
        ]
        
        for cmd in maya_commands:
            assert cmd in content
        
        # Check for LaTeX content examples
        assert "\\documentclass{article}" in content
        assert "\\begin{document}" in content
        assert "\\end{document}" in content
        
        # Check for YAML metadata examples
        assert "problem_id:" in content
        assert "type: canonical" in content
        assert "difficulty:" in content
        assert "tags:" in content
    
    def test_collaborative_example_shows_team_coordination(self, workflow_manager):
        """Test that collaborative example shows proper team coordination."""
        workflow_manager._create_workflow_examples()
        
        example2_readme = workflow_manager.examples_dir / "02_collaborative_development" / "README.md"
        content = example2_readme.read_text()
        
        # Check for team coordination elements
        coordination_elements = [
            "epic/calculus-integration-set",  # Epic branch
            "feature/canonical-integration-problems",  # Feature branches
            "feature/integration-mcq-problems",
            "feature/integration-variants",
            "Daily Standups",  # Communication
            "Async Updates",
            "Code Review Comments",
            "Cross-Review",  # Quality assurance
            "Integration Testing",
            "Conflict Prevention"
        ]
        
        for element in coordination_elements:
            assert element in content
        
        # Check for proper workflow sequencing
        assert "Alice merges first" in content
        assert "Bob merges after Alice" in content
        assert "Carol merges after Alice" in content
    
    def test_conflict_resolution_example_shows_practical_resolution(self, workflow_manager):
        """Test that conflict resolution example shows practical resolution steps."""
        workflow_manager._create_workflow_examples()
        
        example3_readme = workflow_manager.examples_dir / "03_conflict_resolution" / "README.md"
        content = example3_readme.read_text()
        
        # Check for conflict markers and resolution
        conflict_elements = [
            "<<<<<<< HEAD",
            "=======",
            ">>>>>>> ",
            "python -m maya.core.conflict_resolution",
            "git status",
            "git add",
            "git commit"
        ]
        
        for element in conflict_elements:
            assert element in content
        
        # Check for different conflict types
        assert "LaTeX Conflicts" in content
        assert "Metadata Conflicts" in content
        assert "Binary File Conflicts" in content
        
        # Check for resolution strategies
        assert "Resolution Strategy" in content
        assert "Combine both improvements" in content
        assert "Use Maya's intelligent YAML merger" in content
    
    def test_documentation_structure_consistency(self, workflow_manager):
        """Test that all documentation follows consistent structure."""
        workflow_manager.create_all_documentation()
        
        # Check that all main guides exist
        guides = [
            "team_workflow_guide.md",
            "collaboration_guide.md", 
            "review_guidelines.md",
            "conflict_resolution_guide.md"
        ]
        
        for guide_name in guides:
            guide_path = workflow_manager.docs_dir / guide_name
            assert guide_path.exists()
            
            content = guide_path.read_text()
            
            # Check that each guide has a proper title
            assert content.startswith("# Maya")
            
            # Check that guides have multiple sections
            section_count = content.count("## ")
            assert section_count >= 3  # At least 3 main sections
            
            # Check that guides contain practical examples
            assert "```" in content  # Code blocks
            
            # Check that guides are substantial
            assert len(content) > 1000  # At least 1000 characters
    
    def test_examples_structure_consistency(self, workflow_manager):
        """Test that all examples follow consistent structure."""
        workflow_manager._create_workflow_examples()
        
        example_dirs = [
            "01_new_canonical_problem",
            "02_collaborative_development",
            "03_conflict_resolution"
        ]
        
        for example_dir_name in example_dirs:
            example_dir = workflow_manager.examples_dir / example_dir_name
            assert example_dir.exists()
            
            readme_path = example_dir / "README.md"
            assert readme_path.exists()
            
            content = readme_path.read_text()
            
            # Check that each example has proper structure
            assert content.startswith("# Example")
            assert "## Scenario" in content
            assert "## " in content  # Multiple sections
            
            # Check that examples contain practical commands
            assert "```bash" in content or "```" in content
            
            # Check that examples are substantial
            assert len(content) > 2000  # At least 2000 characters
    
    def test_error_handling_in_documentation_creation(self, workflow_manager):
        """Test error handling during documentation creation."""
        # Test with permission error
        with patch('pathlib.Path.mkdir', side_effect=PermissionError("Permission denied")):
            with pytest.raises(PermissionError):
                workflow_manager.create_all_documentation()
        
        # Test with write error
        with patch('builtins.open', side_effect=Exception("Write failed")):
            with pytest.raises(Exception):
                workflow_manager._create_main_workflow_guide()
    
    def test_documentation_content_quality(self, workflow_manager):
        """Test that documentation content meets quality standards."""
        workflow_manager.create_all_documentation()
        
        # Check main workflow guide quality
        guide_path = workflow_manager.docs_dir / "team_workflow_guide.md"
        content = guide_path.read_text()
        
        # Check for comprehensive coverage
        quality_indicators = [
            "git clone",  # Basic Git operations
            "maya local",  # Maya CLI usage
            "feat(physics):",  # Commit message examples
            "Content Creator",  # Role definitions
            "Branch-Based Development",  # Workflow principles
            "Daily Standups",  # Communication practices
            "Mathematical accuracy",  # Quality standards
            "Cross-Team Collaboration",  # Advanced workflows
        ]
        
        for indicator in quality_indicators:
            assert indicator in content
        
        # Check that content is well-structured
        assert content.count("###") >= 10  # Multiple subsections
        assert content.count("```") >= 10  # Multiple code examples
        assert content.count("- ") >= 20  # Multiple bullet points
    
    def test_integration_with_maya_ecosystem(self, workflow_manager):
        """Test that documentation integrates well with Maya ecosystem."""
        workflow_manager.create_all_documentation()
        
        # Check that documentation references Maya components
        guide_path = workflow_manager.docs_dir / "team_workflow_guide.md"
        content = guide_path.read_text()
        
        maya_components = [
            "maya local ingest",
            "maya local derive", 
            "maya local variant",
            "maya local validate",
            "maya local status",
            "maya.core.git_hooks",
            "maya.core.conflict_resolution",
            "canonical/",
            "derived/",
            "variants/",
            "metadata.yaml",
            "problem.tex",
            "parent.yaml"
        ]
        
        for component in maya_components:
            assert component in content
        
        # Check conflict resolution guide references Maya tools
        conflict_guide_path = workflow_manager.docs_dir / "conflict_resolution_guide.md"
        conflict_content = conflict_guide_path.read_text()
        
        assert "python -m maya.core.conflict_resolution" in conflict_content
        assert "LaTeX Content Conflicts" in conflict_content
        assert "Metadata Conflicts" in conflict_content