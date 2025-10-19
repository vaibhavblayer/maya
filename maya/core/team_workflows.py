"""
Team workflow documentation and examples for Maya collaboration.

This module provides utilities for generating team workflow documentation,
examples, and best practices for collaborative Maya problem development.
"""

from pathlib import Path
from typing import Dict, List, Optional
import yaml
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class WorkflowExample:
    """Represents a team workflow example."""
    name: str
    description: str
    steps: List[str]
    commands: List[str]
    files_involved: List[str]
    best_practices: List[str]


class TeamWorkflowManager:
    """Manages team workflow documentation and examples."""
    
    def __init__(self, repo_path: Path):
        """
        Initialize team workflow manager.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path)
        self.docs_dir = self.repo_path / "docs" / "workflows"
        self.examples_dir = self.repo_path / "examples" / "workflows"
    
    def create_all_documentation(self) -> None:
        """Create all team workflow documentation."""
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        self.examples_dir.mkdir(parents=True, exist_ok=True)
        
        # Create main documentation files
        self._create_main_workflow_guide()
        self._create_collaboration_guide()
        self._create_review_guidelines()
        self._create_conflict_resolution_guide()
        
        # Create example workflows
        self._create_workflow_examples()
        
        logger.info("Team workflow documentation created successfully")    

    def _create_main_workflow_guide(self) -> None:
        """Create the main team workflow guide."""
        guide_path = self.docs_dir / "team_workflow_guide.md"
        
        guide_content = """# Maya Team Workflow Guide

## Overview

This guide describes best practices for collaborative Maya problem development using Git-based workflows. Maya's Git-native approach enables teams to work together effectively on educational content creation.

## Team Roles

### Content Creator
- Creates and edits canonical problems
- Reviews problem accuracy and educational value
- Ensures mathematical correctness

### Derivation Specialist  
- Creates derived problems (MCQ, integer, subjective)
- Maintains consistency with parent problems
- Optimizes for different assessment formats

### Variant Developer
- Creates problem variants using different strategies
- Ensures appropriate difficulty progression
- Maintains educational objectives

### Technical Reviewer
- Reviews LaTeX syntax and compilation
- Validates metadata and file structure
- Ensures Git workflow compliance

### Content Reviewer
- Reviews educational quality and accuracy
- Validates learning objectives alignment
- Ensures appropriate difficulty levels

## Core Workflow Principles

### 1. Branch-Based Development
- Use feature branches for all changes
- Keep main branch stable and deployable
- Use descriptive branch names

### 2. Problem-Centric Commits
- One problem per commit when possible
- Clear, descriptive commit messages
- Include problem ID in commit messages

### 3. Collaborative Review
- All changes require peer review
- Use pull/merge requests for all changes
- Document review decisions

### 4. Automated Quality Checks
- Git hooks validate all changes
- CI/CD pipelines ensure quality
- Automated testing prevents regressions

## Getting Started

### Repository Setup
```bash
# Clone the Maya repository
git clone <repository-url>
cd maya-problems

# Install Maya Git hooks
python -m maya.core.git_hooks install

# Verify setup
maya local status
```

### Team Member Onboarding
1. Clone repository and install hooks
2. Review team guidelines and standards
3. Complete practice workflow
4. Get repository write access
5. Join team communication channels

## Daily Workflow

### Starting Work
```bash
# Update local repository
git pull origin main

# Create feature branch
git checkout -b feature/add-physics-problem-001

# Check Maya status
maya local status
```

### Making Changes
```bash
# Create or modify problems
maya local ingest source_image.png
maya local derive phy_001 --type mcq_single

# Stage changes
git add canonical/phy_001/
git add derived/phy_001_mcq_single/

# Commit with descriptive message
git commit -m "feat(physics): add rotational motion problem phy_001

- Add canonical problem about angular momentum
- Include solution and detailed explanation
- Add MCQ derivation with 4 options"
```

### Submitting Changes
```bash
# Push feature branch
git push origin feature/add-physics-problem-001

# Create pull request via web interface
# Request appropriate reviewers
# Wait for review and approval
```

## Branch Strategy

### Main Branches
- **main**: Production-ready problems
- **develop**: Integration branch for features
- **staging**: Pre-production testing

### Feature Branches
- **feature/**: New problems or major changes
- **fix/**: Bug fixes and corrections
- **docs/**: Documentation updates
- **refactor/**: Code/structure improvements

### Branch Naming Convention
```
feature/add-{subject}-{topic}-{problem_id}
fix/correct-{problem_id}-{issue}
docs/update-{section}
refactor/improve-{component}
```

## Commit Message Standards

### Format
```
<type>(<scope>): <description>

<body>

<footer>
```

### Types
- **feat**: New problem or feature
- **fix**: Bug fix or correction
- **docs**: Documentation changes
- **style**: Formatting changes
- **refactor**: Code restructuring
- **test**: Test additions or changes

### Examples
```
feat(physics): add thermodynamics problem thermo_001

Add canonical problem about ideal gas law with:
- Clear problem statement
- Step-by-step solution
- Conceptual explanation

Closes #123

fix(math): correct equation in calc_042

Fixed integration bounds in problem statement.
The upper limit should be π, not 2π.

Fixes #456
```

## Quality Standards

### Problem Quality
- Mathematical accuracy verified
- Clear, unambiguous statements
- Appropriate difficulty level
- Educational value confirmed

### Technical Quality
- LaTeX compiles without errors
- Metadata follows schema
- File structure is correct
- Git hooks pass validation

### Collaboration Quality
- Descriptive commit messages
- Proper branch usage
- Thorough code review
- Documentation updates

## Communication

### Channels
- **Issues**: Bug reports and feature requests
- **Discussions**: General questions and ideas
- **Pull Requests**: Code review and collaboration
- **Wiki**: Team knowledge base

### Meeting Cadence
- **Daily Standups**: Progress and blockers
- **Weekly Reviews**: Quality and process
- **Monthly Planning**: Roadmap and priorities
- **Quarterly Retrospectives**: Process improvement

## Troubleshooting

### Common Issues
1. **Merge Conflicts**: Use Maya conflict resolution tools
2. **Hook Failures**: Fix validation errors before committing
3. **LaTeX Errors**: Validate syntax and compilation
4. **Metadata Issues**: Check YAML schema compliance

### Getting Help
1. Check documentation and examples
2. Search existing issues and discussions
3. Ask team members in chat
4. Create issue for persistent problems

## Best Practices

### Do's
✅ Use descriptive branch and commit messages
✅ Review changes before submitting
✅ Test LaTeX compilation locally
✅ Follow naming conventions
✅ Document complex changes
✅ Communicate with team members

### Don'ts
❌ Commit directly to main branch
❌ Skip code review process
❌ Ignore Git hook failures
❌ Use generic commit messages
❌ Work on multiple problems in one branch
❌ Leave conflicts unresolved

## Advanced Workflows

### Large Problem Sets
For adding many problems at once:
1. Create epic branch from main
2. Create feature branches from epic
3. Merge features to epic branch
4. Review epic as a whole
5. Merge epic to main

### Cross-Team Collaboration
When working with external teams:
1. Fork repository to team account
2. Create feature branches in fork
3. Submit pull requests to main repo
4. Follow same review process
5. Maintain sync with upstream

### Release Management
For versioned problem releases:
1. Create release branch from main
2. Finalize problems and documentation
3. Tag release with version number
4. Deploy to production systems
5. Merge back to main and develop

## Metrics and Monitoring

### Quality Metrics
- Problem accuracy rate
- Review turnaround time
- Hook failure rate
- Conflict resolution time

### Team Metrics
- Contribution frequency
- Review participation
- Knowledge sharing
- Process adherence

### Continuous Improvement
- Regular retrospectives
- Process refinement
- Tool improvements
- Training updates
"""
        
        with open(guide_path, 'w') as f:
            f.write(guide_content)    

    def _create_collaboration_guide(self) -> None:
        """Create collaboration best practices guide."""
        guide_path = self.docs_dir / "collaboration_guide.md"
        
        guide_content = """# Maya Collaboration Guide

## Effective Problem Collaboration

### Pair Problem Creation
When creating complex problems, consider pair collaboration:

1. **Driver-Navigator Pattern**
   - Driver: Creates the LaTeX and metadata
   - Navigator: Reviews content and suggests improvements
   - Switch roles every 30 minutes

2. **Parallel Development**
   - One person creates canonical problem
   - Another creates derived versions simultaneously
   - Coordinate through shared branch

### Review Process

#### Content Review Checklist
- [ ] Mathematical accuracy verified
- [ ] Problem statement is clear and unambiguous
- [ ] Difficulty level is appropriate
- [ ] Learning objectives are met
- [ ] Solution is correct and complete
- [ ] Images/diagrams are clear and relevant

#### Technical Review Checklist
- [ ] LaTeX compiles without errors
- [ ] Metadata follows Maya schema
- [ ] File structure is correct
- [ ] Naming conventions followed
- [ ] Git hooks pass
- [ ] No merge conflicts

#### Educational Review Checklist
- [ ] Aligns with curriculum standards
- [ ] Appropriate for target audience
- [ ] Promotes conceptual understanding
- [ ] Includes relevant real-world context
- [ ] Supports diverse learning styles

### Communication Patterns

#### Synchronous Collaboration
- **Screen Sharing**: For complex LaTeX editing
- **Voice Chat**: For discussing problem concepts
- **Pair Programming**: For technical implementations

#### Asynchronous Collaboration
- **Pull Request Comments**: For detailed feedback
- **Issue Discussions**: For planning and coordination
- **Documentation**: For knowledge sharing

### Conflict Resolution

#### Content Disagreements
1. **Discuss Rationale**: Share reasoning behind choices
2. **Consult References**: Use authoritative sources
3. **Seek Third Opinion**: Involve subject matter expert
4. **Document Decision**: Record rationale for future reference

#### Technical Conflicts
1. **Use Maya Tools**: Leverage conflict resolution utilities
2. **Test Both Versions**: Verify functionality
3. **Prefer Simpler Solution**: Choose maintainable approach
4. **Update Documentation**: Reflect any changes

### Knowledge Sharing

#### Documentation
- **Problem Creation Guides**: Step-by-step instructions
- **LaTeX Templates**: Standardized formats
- **Best Practices**: Lessons learned
- **Troubleshooting**: Common issues and solutions

#### Training
- **Onboarding Sessions**: For new team members
- **Skill Workshops**: Advanced techniques
- **Tool Training**: Maya and Git features
- **Domain Expertise**: Subject-specific knowledge

### Quality Assurance

#### Peer Review
- Every problem reviewed by at least one other person
- Subject matter expert review for complex topics
- Technical review for LaTeX and metadata
- Educational review for pedagogical effectiveness

#### Testing
- LaTeX compilation testing
- Problem display verification
- Relationship validation
- Integration testing

#### Continuous Improvement
- Regular retrospectives on collaboration process
- Feedback collection from team members
- Process refinement based on lessons learned
- Tool and template improvements

## Remote Collaboration

### Time Zone Coordination
- **Overlap Hours**: Identify common working hours
- **Handoff Protocols**: Clear status communication
- **Async Updates**: Regular progress reports
- **Documentation**: Comprehensive change logs

### Tool Usage
- **Git**: Version control and collaboration
- **Pull Requests**: Code review and discussion
- **Issues**: Task tracking and bug reports
- **Wiki**: Knowledge base and documentation

### Communication Etiquette
- **Clear Subjects**: Descriptive titles for issues/PRs
- **Context Sharing**: Provide sufficient background
- **Timely Responses**: Acknowledge within 24 hours
- **Respectful Feedback**: Constructive and specific

## Team Dynamics

### Role Clarity
- **Clear Responsibilities**: Well-defined roles
- **Skill Complementarity**: Diverse expertise
- **Backup Coverage**: Cross-training for continuity
- **Growth Opportunities**: Skill development paths

### Decision Making
- **Consensus Building**: Involve all stakeholders
- **Clear Authority**: Designated decision makers
- **Documentation**: Record decisions and rationale
- **Review Process**: Regular evaluation of outcomes

### Conflict Management
- **Early Intervention**: Address issues promptly
- **Open Communication**: Encourage honest feedback
- **Mediation**: Use neutral third parties when needed
- **Learning Focus**: Treat conflicts as growth opportunities

## Success Metrics

### Collaboration Effectiveness
- **Review Turnaround Time**: Speed of feedback
- **Conflict Resolution Time**: Efficiency of problem solving
- **Knowledge Sharing**: Documentation and training frequency
- **Team Satisfaction**: Regular surveys and feedback

### Quality Outcomes
- **Problem Accuracy**: Error rates and corrections
- **Educational Effectiveness**: Learning outcome achievement
- **Technical Quality**: Compilation success and standards compliance
- **User Satisfaction**: Feedback from problem users

### Process Improvement
- **Retrospective Actions**: Implementation of improvements
- **Tool Adoption**: Usage of collaboration features
- **Best Practice Sharing**: Cross-team knowledge transfer
- **Innovation**: New approaches and techniques
"""
        
        with open(guide_path, 'w') as f:
            f.write(guide_content) 
   
    def _create_review_guidelines(self) -> None:
        """Create detailed review guidelines."""
        guide_path = self.docs_dir / "review_guidelines.md"
        
        guide_content = """# Maya Review Guidelines

## Review Process Overview

All changes to Maya problems must go through peer review before being merged. This ensures quality, accuracy, and consistency across the problem database.

## Review Types

### 1. Content Review
**Focus**: Educational quality and mathematical accuracy
**Reviewers**: Subject matter experts, educators
**Timeline**: 2-3 business days

#### Content Review Criteria
- **Mathematical Accuracy**: All equations, calculations, and solutions are correct
- **Conceptual Clarity**: Problem tests intended learning objectives
- **Difficulty Appropriateness**: Level matches target audience
- **Educational Value**: Problem contributes to learning goals
- **Real-world Relevance**: Context is meaningful and current

#### Content Review Process
1. **Initial Assessment**: Quick scan for obvious issues
2. **Detailed Review**: Line-by-line content examination
3. **Solution Verification**: Work through problem independently
4. **Pedagogical Evaluation**: Assess educational effectiveness
5. **Feedback Provision**: Specific, actionable comments

### 2. Technical Review
**Focus**: LaTeX syntax, metadata, and file structure
**Reviewers**: Technical team members, Maya experts
**Timeline**: 1-2 business days

#### Technical Review Criteria
- **LaTeX Compilation**: Code compiles without errors
- **Metadata Compliance**: Follows Maya schema requirements
- **File Structure**: Correct directory organization and naming
- **Git Compliance**: Proper commit structure and messages
- **Hook Validation**: All automated checks pass

#### Technical Review Process
1. **Automated Checks**: Verify hook and CI results
2. **Manual Compilation**: Test LaTeX rendering
3. **Metadata Validation**: Check YAML structure and content
4. **File Organization**: Verify directory structure
5. **Integration Testing**: Ensure compatibility with Maya tools

### 3. Educational Review
**Focus**: Pedagogical effectiveness and curriculum alignment
**Reviewers**: Curriculum specialists, instructional designers
**Timeline**: 3-5 business days

#### Educational Review Criteria
- **Learning Objectives**: Clear alignment with educational goals
- **Cognitive Level**: Appropriate complexity for target audience
- **Assessment Validity**: Problem effectively measures intended skills
- **Accessibility**: Content is inclusive and accessible
- **Curriculum Integration**: Fits within broader educational context

## Review Workflow

### 1. Pull Request Creation
```bash
# Create feature branch
git checkout -b feature/add-calculus-problem-001

# Make changes and commit
git add .
git commit -m "feat(calculus): add integration by parts problem"

# Push and create PR
git push origin feature/add-calculus-problem-001
```

### 2. Automated Validation
- Git hooks run automatically
- CI/CD pipeline executes
- Automated tests validate changes
- Quality gates must pass

### 3. Reviewer Assignment
- **Content Reviewer**: Subject matter expert
- **Technical Reviewer**: Maya technical team member
- **Educational Reviewer**: Curriculum specialist (for new problems)

### 4. Review Execution
- Reviewers examine changes thoroughly
- Comments provided inline and in summary
- Approval or change requests given
- Discussion facilitated as needed

### 5. Revision Cycle
- Author addresses feedback
- Updates pushed to same branch
- Re-review of changes
- Approval when criteria met

### 6. Merge and Deployment
- Final approval from all required reviewers
- Merge to main branch
- Automated deployment (if configured)
- Notification to stakeholders

## Review Best Practices

### For Authors

#### Before Submitting
- [ ] Self-review all changes
- [ ] Test LaTeX compilation locally
- [ ] Verify metadata completeness
- [ ] Check Git hook compliance
- [ ] Write clear PR description

#### During Review
- [ ] Respond promptly to feedback
- [ ] Ask clarifying questions
- [ ] Make requested changes thoroughly
- [ ] Test changes after modifications
- [ ] Thank reviewers for their time

#### PR Description Template
```markdown
## Problem Summary
- **Problem ID**: calc_001
- **Subject**: Calculus
- **Topic**: Integration by Parts
- **Difficulty**: 3/5

## Changes Made
- Added canonical problem about integration by parts
- Created step-by-step solution
- Added conceptual explanation

## Review Focus
Please pay special attention to:
- Mathematical accuracy of integration steps
- Clarity of problem statement
- Appropriateness of difficulty level

## Testing Done
- [x] LaTeX compiles successfully
- [x] Maya CLI displays correctly
- [x] Git hooks pass
- [x] Metadata validates
```

### For Reviewers

#### Review Preparation
- [ ] Understand the change context
- [ ] Review related problems if applicable
- [ ] Set aside adequate time
- [ ] Have necessary tools ready

#### During Review
- [ ] Be thorough but efficient
- [ ] Provide specific, actionable feedback
- [ ] Explain reasoning behind suggestions
- [ ] Acknowledge good work
- [ ] Be respectful and constructive

#### Review Comment Guidelines
```markdown
# Good Comments
"The integration in step 3 has an error. The constant of integration should be included after the first integral."

"Consider adding a diagram to illustrate the geometric interpretation of this problem."

"The difficulty level seems high for the target audience. Consider simplifying the numerical values."

# Avoid
"This is wrong."
"Fix this."
"I don't like this approach."
```

### Review Checklist

#### Content Review Checklist
- [ ] **Problem Statement**
  - [ ] Clear and unambiguous
  - [ ] All necessary information provided
  - [ ] Appropriate context given
  
- [ ] **Mathematical Content**
  - [ ] All equations are correct
  - [ ] Calculations verified independently
  - [ ] Units and notation consistent
  
- [ ] **Solution**
  - [ ] Step-by-step approach clear
  - [ ] All steps mathematically sound
  - [ ] Final answer correct
  
- [ ] **Educational Value**
  - [ ] Tests intended learning objectives
  - [ ] Appropriate difficulty level
  - [ ] Promotes conceptual understanding

#### Technical Review Checklist
- [ ] **LaTeX Quality**
  - [ ] Compiles without errors or warnings
  - [ ] Proper mathematical notation
  - [ ] Consistent formatting
  
- [ ] **File Structure**
  - [ ] Correct directory placement
  - [ ] Proper file naming
  - [ ] All required files present
  
- [ ] **Metadata**
  - [ ] YAML syntax correct
  - [ ] All required fields present
  - [ ] Values are appropriate
  
- [ ] **Git Compliance**
  - [ ] Commit messages follow standards
  - [ ] Branch naming appropriate
  - [ ] No merge conflicts

## Review Tools and Resources

### Maya-Specific Tools
- **Conflict Resolution**: `maya.core.conflict_resolution`
- **Validation Hooks**: `maya.core.git_hooks`
- **Problem Templates**: `maya.core.latex_templates`

### External Tools
- **LaTeX Editors**: TeXstudio, Overleaf, VS Code with LaTeX Workshop
- **Math Verification**: Wolfram Alpha, Mathematica, MATLAB
- **Collaboration**: GitHub/GitLab web interface, command line tools

### Reference Materials
- **Maya Documentation**: Problem creation guidelines
- **LaTeX References**: Comprehensive LaTeX symbol guide
- **Mathematical Standards**: Curriculum alignment documents
- **Style Guides**: Institutional formatting requirements

## Common Review Issues

### Content Issues
1. **Mathematical Errors**: Incorrect calculations or formulas
2. **Ambiguous Statements**: Unclear problem descriptions
3. **Inappropriate Difficulty**: Too easy or too hard for audience
4. **Missing Context**: Insufficient background information

### Technical Issues
1. **LaTeX Errors**: Compilation failures or warnings
2. **Metadata Problems**: Missing or incorrect YAML fields
3. **File Organization**: Incorrect directory structure
4. **Git Issues**: Poor commit messages or merge conflicts

### Educational Issues
1. **Learning Objective Mismatch**: Problem doesn't test intended skills
2. **Cognitive Overload**: Too many concepts in one problem
3. **Accessibility Barriers**: Content not inclusive or accessible
4. **Curriculum Misalignment**: Doesn't fit educational sequence

## Review Metrics and Improvement

### Tracking Metrics
- **Review Turnaround Time**: Time from PR creation to approval
- **Revision Cycles**: Number of back-and-forth iterations
- **Defect Escape Rate**: Issues found after merge
- **Reviewer Participation**: Distribution of review workload

### Continuous Improvement
- **Regular Retrospectives**: Monthly review process evaluation
- **Reviewer Training**: Ongoing skill development
- **Process Refinement**: Based on metrics and feedback
- **Tool Enhancement**: Improving review support tools

### Quality Gates
- **Minimum Review Requirements**: At least one content and one technical review
- **Approval Thresholds**: All required reviewers must approve
- **Automated Checks**: All hooks and CI must pass
- **Documentation Updates**: Related docs must be updated
"""
        
        with open(guide_path, 'w') as f:
            f.write(guide_content)    

    def _create_conflict_resolution_guide(self) -> None:
        """Create conflict resolution guide."""
        guide_path = self.docs_dir / "conflict_resolution_guide.md"
        
        guide_content = """# Maya Conflict Resolution Guide

## Understanding Git Conflicts in Maya

Git conflicts occur when multiple team members modify the same files simultaneously. Maya's specialized conflict resolution tools help resolve these conflicts intelligently, especially for LaTeX and metadata files.

## Types of Conflicts

### 1. LaTeX Content Conflicts
**Common Causes:**
- Multiple people editing the same problem
- Simultaneous formatting changes
- Mathematical notation updates

**Example:**
```latex
<<<<<<< HEAD
\\begin{equation}
E = mc^2
\\end{equation}
=======
\\begin{equation}
E = m c^{2}
\\end{equation}
>>>>>>> feature/spacing-fix
```

### 2. Metadata Conflicts
**Common Causes:**
- Updating problem difficulty or tags
- Changing creation timestamps
- Modifying author information

**Example:**
```yaml
<<<<<<< HEAD
difficulty: 3
tags: ["calculus", "integration"]
=======
difficulty: 4
tags: ["calculus", "integration", "by-parts"]
>>>>>>> feature/update-metadata
```

### 3. Directory Structure Conflicts
**Common Causes:**
- Renaming problem directories
- Moving files between locations
- Creating problems with similar IDs

## Maya Conflict Resolution Tools

### Automatic Resolution
Maya's conflict resolution tools can automatically resolve many common conflicts:

```bash
# Find conflicted files
python -m maya.core.conflict_resolution find

# Automatically resolve high-confidence conflicts
python -m maya.core.conflict_resolution resolve --auto

# Generate detailed conflict report
python -m maya.core.conflict_resolution report
```

### Manual Resolution Process

#### Step 1: Identify Conflicts
```bash
# Check Git status
git status

# List conflicted files
git diff --name-only --diff-filter=U

# Use Maya tools
maya local status
```

#### Step 2: Analyze Conflicts
```bash
# View conflict details
git diff <conflicted-file>

# Use Maya conflict analyzer
python -m maya.core.conflict_resolution analyze <file>
```

#### Step 3: Resolve Conflicts
Choose the appropriate resolution strategy:

1. **Accept Ours**: Keep your version
2. **Accept Theirs**: Use incoming version  
3. **Manual Merge**: Combine both versions
4. **Custom Solution**: Create new version

#### Step 4: Validate Resolution
```bash
# Test LaTeX compilation
pdflatex problem.tex

# Validate metadata
python -m maya.core.git_hooks validate metadata.yaml

# Run Maya validation
maya local validate
```

#### Step 5: Complete Merge
```bash
# Stage resolved files
git add <resolved-files>

# Complete the merge
git commit -m "resolve: merge conflicts in problem calc_001"
```

## Resolution Strategies by File Type

### LaTeX Files (.tex)

#### Mathematical Content
- **Strategy**: Prefer mathematically correct version
- **Validation**: Verify equations independently
- **Testing**: Compile and check output

```latex
# Resolution Example
# Original conflict:
<<<<<<< HEAD
\\frac{d}{dx}(x^2) = 2x
=======
\\frac{d}{dx}(x^{2}) = 2x
>>>>>>> feature/notation-fix

# Resolved (prefer consistent notation):
\\frac{d}{dx}(x^{2}) = 2x
```

#### Formatting Changes
- **Strategy**: Follow Maya style guide
- **Consistency**: Maintain uniform formatting
- **Automation**: Use Maya formatting tools

#### Content Additions
- **Strategy**: Merge complementary additions
- **Review**: Ensure coherent flow
- **Validation**: Check educational value

### Metadata Files (.yaml)

#### Field Updates
- **Strategy**: Merge non-conflicting fields
- **Validation**: Ensure schema compliance
- **Review**: Verify accuracy of changes

```yaml
# Resolution Example
# Merge complementary metadata:
problem_id: calc_001
type: canonical
difficulty: 4  # Use higher difficulty (more conservative)
tags: ["calculus", "integration", "by-parts"]  # Merge all tags
created_at: "2024-01-15T10:30:00Z"  # Keep original timestamp
updated_at: "2024-01-16T14:20:00Z"  # Use latest update time
```

#### Relationship Changes
- **Strategy**: Preserve parent-child relationships
- **Validation**: Check relationship integrity
- **Testing**: Verify navigation works

### Binary Files (images, PDFs)

#### Image Conflicts
- **Strategy**: Manual review required
- **Process**: Compare versions visually
- **Decision**: Choose higher quality version

```bash
# Handle binary conflicts
git checkout --ours image.png    # Keep our version
git checkout --theirs image.png  # Use their version
git add image.png
```

## Advanced Conflict Scenarios

### Three-Way Conflicts
When conflicts involve a common ancestor:

```bash
# View three-way diff
git show :1:file.tex  # Common ancestor
git show :2:file.tex  # Our version
git show :3:file.tex  # Their version

# Use merge tool
git mergetool
```

### Multiple File Conflicts
For conflicts across multiple related files:

1. **Resolve in dependency order**: Parent problems before derived
2. **Maintain consistency**: Ensure related files align
3. **Test integration**: Verify all files work together

### Semantic Conflicts
When files merge cleanly but create logical conflicts:

1. **Review combined result**: Check for semantic issues
2. **Test functionality**: Ensure problems still work
3. **Validate relationships**: Check parent-child links

## Prevention Strategies

### Communication
- **Coordinate Changes**: Discuss overlapping work
- **Branch Strategy**: Use feature branches effectively
- **Regular Sync**: Pull changes frequently

### Technical Practices
- **Small Commits**: Make focused, atomic changes
- **Clear Messages**: Use descriptive commit messages
- **Regular Merges**: Keep branches up to date

### Team Processes
- **Work Assignment**: Avoid overlapping assignments
- **Review Process**: Catch conflicts early
- **Documentation**: Keep team informed of changes

## Conflict Resolution Workflow

### 1. Detection Phase
```bash
# During merge/pull
git pull origin main
# Auto-merging problem.tex
# CONFLICT (content): Merge conflict in problem.tex
# Automatic merge failed; fix conflicts and then commit the result.
```

### 2. Analysis Phase
```bash
# Identify all conflicts
git status
# Unmerged paths:
#   both modified:   canonical/calc_001/problem.tex
#   both modified:   canonical/calc_001/metadata.yaml

# Analyze each conflict
python -m maya.core.conflict_resolution analyze canonical/calc_001/problem.tex
```

### 3. Resolution Phase
```bash
# Use Maya tools for automatic resolution
python -m maya.core.conflict_resolution resolve canonical/calc_001/problem.tex

# Or resolve manually
vim canonical/calc_001/problem.tex
```

### 4. Validation Phase
```bash
# Validate resolved files
maya local validate canonical/calc_001/

# Test LaTeX compilation
cd canonical/calc_001/
pdflatex problem.tex
```

### 5. Completion Phase
```bash
# Stage resolved files
git add canonical/calc_001/

# Commit resolution
git commit -m "resolve: merge conflicts in calc_001

- Merged LaTeX formatting changes
- Combined metadata updates
- Validated problem compilation"
```

## Best Practices

### Do's
✅ **Communicate Early**: Discuss potential conflicts with team
✅ **Use Maya Tools**: Leverage specialized conflict resolution
✅ **Test Thoroughly**: Validate all resolved files
✅ **Document Decisions**: Explain resolution rationale
✅ **Learn from Conflicts**: Improve prevention strategies

### Don'ts
❌ **Rush Resolution**: Take time to understand conflicts
❌ **Ignore Context**: Consider the broader impact
❌ **Skip Validation**: Always test resolved files
❌ **Lose Information**: Preserve valuable content when possible
❌ **Repeat Mistakes**: Learn from conflict patterns

## Troubleshooting

### Common Issues

#### "Cannot resolve conflict automatically"
- **Cause**: Complex semantic conflicts
- **Solution**: Manual review and resolution required
- **Prevention**: Better coordination and smaller changes

#### "LaTeX compilation fails after resolution"
- **Cause**: Syntax errors introduced during merge
- **Solution**: Careful review of LaTeX syntax
- **Prevention**: Use Maya validation tools

#### "Metadata schema validation fails"
- **Cause**: Invalid YAML structure after merge
- **Solution**: Fix YAML syntax and validate schema
- **Prevention**: Use structured merge tools

### Getting Help

1. **Documentation**: Review Maya conflict resolution docs
2. **Team Members**: Ask colleagues for assistance
3. **Tools**: Use Maya's built-in conflict analysis
4. **Issues**: Create GitHub/GitLab issues for persistent problems

## Metrics and Improvement

### Tracking Conflicts
- **Frequency**: Number of conflicts per week/month
- **Resolution Time**: Average time to resolve conflicts
- **Type Distribution**: Most common conflict types
- **Prevention Success**: Reduction in conflict frequency

### Process Improvement
- **Regular Reviews**: Analyze conflict patterns
- **Tool Enhancement**: Improve resolution automation
- **Team Training**: Share resolution techniques
- **Prevention Focus**: Reduce conflict occurrence
"""
        
        with open(guide_path, 'w') as f:
            f.write(guide_content) 
   
    def _create_workflow_examples(self) -> None:
        """Create practical workflow examples."""
        
        # Create example 1: Adding a new canonical problem
        example1_dir = self.examples_dir / "01_new_canonical_problem"
        example1_dir.mkdir(parents=True, exist_ok=True)
        
        example1_content = """# Example 1: Adding a New Canonical Problem

This example demonstrates the complete workflow for adding a new canonical problem to Maya.

## Scenario
Sarah, a physics teacher, wants to add a new problem about projectile motion to the Maya database.

## Step-by-Step Workflow

### 1. Preparation
```bash
# Update local repository
git checkout main
git pull origin main

# Create feature branch
git checkout -b feature/add-physics-projectile-001
```

### 2. Problem Creation
```bash
# Create problem from source image
maya local ingest projectile_motion_source.png --problem-id phy_proj_001

# This creates:
# canonical/phy_proj_001/
# ├── metadata.yaml
# ├── problem.tex
# └── assets/
#     └── projectile_motion_source.png
```

### 3. Content Development
Edit the generated files:

**metadata.yaml:**
```yaml
problem_id: phy_proj_001
type: canonical
subject: physics
chapter: "Projectile Motion"
topics:
  - "Kinematics"
  - "Parabolic Motion"
difficulty: 3
tags:
  - "projectile"
  - "kinematics"
  - "2d-motion"
created_at: "2024-01-15T10:30:00Z"
created_by: "sarah@school.edu"
source_file: "projectile_motion_source.png"
status: "draft"
```

**problem.tex:**
```latex
\\documentclass{article}
\\usepackage{amsmath}
\\usepackage{graphicx}

\\begin{document}

\\section*{Projectile Motion Problem}

A ball is thrown horizontally from the top of a building that is 45 m high. 
The ball lands 60 m from the base of the building.

\\begin{enumerate}
\\item Find the initial horizontal velocity of the ball.
\\item Calculate the time of flight.
\\item Determine the velocity of the ball just before it hits the ground.
\\end{enumerate}

\\subsection*{Given Information}
\\begin{itemize}
\\item Height of building: $h = 45$ m
\\item Horizontal distance: $x = 60$ m
\\item Initial vertical velocity: $v_{y0} = 0$ m/s (horizontal throw)
\\item Acceleration due to gravity: $g = 9.8$ m/s²
\\end{itemize}

\\end{document}
```

### 4. Validation and Testing
```bash
# Validate the problem
maya local validate canonical/phy_proj_001/

# Test LaTeX compilation
cd canonical/phy_proj_001/
pdflatex problem.tex
cd ../..

# Check Git hooks
git add canonical/phy_proj_001/
# Hooks will run automatically and validate the files
```

### 5. Commit Changes
```bash
git commit -m "feat(physics): add projectile motion problem phy_proj_001

- Add canonical problem about horizontal projectile motion
- Include building height and landing distance scenario
- Cover initial velocity, time of flight, and final velocity
- Appropriate for introductory physics course

Closes #123"
```

### 6. Create Derived Problems (Optional)
```bash
# Create MCQ version
maya local derive phy_proj_001 --type mcq_single

# Create integer answer version
maya local derive phy_proj_001 --type integer

# Commit derived problems
git add derived/
git commit -m "feat(physics): add derived problems for phy_proj_001

- Add MCQ version with 4 options
- Add integer answer version for time calculation
- Maintain same difficulty level and learning objectives"
```

### 7. Push and Create Pull Request
```bash
# Push feature branch
git push origin feature/add-physics-projectile-001

# Create pull request via web interface with:
# - Clear title and description
# - Request appropriate reviewers
# - Use problem review template
```

### 8. Review Process
- Content reviewer checks physics accuracy
- Technical reviewer validates LaTeX and metadata
- Educational reviewer confirms learning objectives
- Address any feedback and make revisions

### 9. Merge and Cleanup
```bash
# After approval, merge via web interface
# Then cleanup local branches
git checkout main
git pull origin main
git branch -d feature/add-physics-projectile-001
```

## Key Takeaways
- Use descriptive branch names and commit messages
- Validate problems before committing
- Follow the review process completely
- Clean up branches after merging
- Document the problem creation rationale
"""
        
        with open(example1_dir / "README.md", 'w') as f:
            f.write(example1_content)
        
        # Create example 2: Collaborative problem development
        example2_dir = self.examples_dir / "02_collaborative_development"
        example2_dir.mkdir(parents=True, exist_ok=True)
        
        example2_content = """# Example 2: Collaborative Problem Development

This example shows how multiple team members can collaborate on developing a complex problem set.

## Scenario
The math team needs to create a comprehensive calculus problem set covering integration techniques. The work will be divided among three team members:
- Alice: Creates canonical problems
- Bob: Creates derived MCQ versions
- Carol: Creates problem variants

## Collaborative Workflow

### 1. Planning and Coordination
```bash
# Team lead creates epic branch
git checkout main
git pull origin main
git checkout -b epic/calculus-integration-set

# Push epic branch for team coordination
git push origin epic/calculus-integration-set
```

### 2. Parallel Development

#### Alice's Workflow (Canonical Problems)
```bash
# Create feature branch from epic
git checkout epic/calculus-integration-set
git pull origin epic/calculus-integration-set
git checkout -b feature/canonical-integration-problems

# Create multiple canonical problems
maya local ingest integration_by_parts_1.png --problem-id calc_int_001
maya local ingest integration_by_substitution_1.png --problem-id calc_int_002
maya local ingest integration_partial_fractions_1.png --problem-id calc_int_003

# Develop and commit each problem
git add canonical/calc_int_001/
git commit -m "feat(calculus): add integration by parts problem calc_int_001"

git add canonical/calc_int_002/
git commit -m "feat(calculus): add u-substitution problem calc_int_002"

git add canonical/calc_int_003/
git commit -m "feat(calculus): add partial fractions problem calc_int_003"

# Push feature branch
git push origin feature/canonical-integration-problems
```

#### Bob's Workflow (Derived Problems)
```bash
# Create feature branch from epic
git checkout epic/calculus-integration-set
git pull origin epic/calculus-integration-set
git checkout -b feature/integration-mcq-problems

# Wait for Alice's canonical problems or work with drafts
# Create MCQ versions as canonical problems become available
maya local derive calc_int_001 --type mcq_single
maya local derive calc_int_002 --type mcq_single
maya local derive calc_int_003 --type mcq_single

# Commit derived problems
git add derived/
git commit -m "feat(calculus): add MCQ versions for integration problems

- Create MCQ for integration by parts (calc_int_001)
- Create MCQ for u-substitution (calc_int_002)  
- Create MCQ for partial fractions (calc_int_003)
- All MCQs have 4 options with plausible distractors"

# Push feature branch
git push origin feature/integration-mcq-problems
```

#### Carol's Workflow (Variants)
```bash
# Create feature branch from epic
git checkout epic/calculus-integration-set
git pull origin epic/calculus-integration-set
git checkout -b feature/integration-variants

# Create numerical variants
maya local variant calc_int_001 --strategy numerical
maya local variant calc_int_002 --strategy numerical
maya local variant calc_int_003 --strategy numerical

# Create conceptual variants
maya local variant calc_int_001 --strategy conceptual
maya local variant calc_int_002 --strategy conceptual

# Commit variants
git add variants/
git commit -m "feat(calculus): add variants for integration problems

- Add numerical variants with different coefficients
- Add conceptual variants with different contexts
- Maintain same difficulty and solution techniques"

# Push feature branch
git push origin feature/integration-variants
```

### 3. Integration and Review

#### Merge Feature Branches to Epic
```bash
# Alice merges first (canonical problems are foundation)
# Create PR: feature/canonical-integration-problems → epic/calculus-integration-set

# Bob merges after Alice (derived problems depend on canonical)
# Create PR: feature/integration-mcq-problems → epic/calculus-integration-set

# Carol merges after Alice (variants depend on canonical)
# Create PR: feature/integration-variants → epic/calculus-integration-set
```

#### Epic Branch Review
```bash
# Team lead reviews complete problem set
git checkout epic/calculus-integration-set
git pull origin epic/calculus-integration-set

# Validate entire problem set
maya local validate canonical/calc_int_*
maya local validate derived/calc_int_*
maya local validate variants/calc_int_*

# Test relationships and consistency
maya local analyze-relationships calc_int_001
maya local analyze-relationships calc_int_002
maya local analyze-relationships calc_int_003
```

### 4. Conflict Resolution
When team members modify related files:

```bash
# Bob encounters conflict when merging Alice's updates
git checkout feature/integration-mcq-problems
git pull origin epic/calculus-integration-set
# CONFLICT in derived/calc_int_001_mcq_single/parent.yaml

# Use Maya conflict resolution
python -m maya.core.conflict_resolution resolve derived/calc_int_001_mcq_single/parent.yaml

# Validate resolution
maya local validate derived/calc_int_001_mcq_single/

# Commit resolution
git add derived/calc_int_001_mcq_single/parent.yaml
git commit -m "resolve: merge parent relationship updates for calc_int_001"
```

### 5. Final Integration
```bash
# Create PR from epic to main
# Epic PR: epic/calculus-integration-set → main

# Comprehensive review by senior team members
# - Content accuracy across all problems
# - Consistency in difficulty progression
# - Proper relationships between problems
# - Educational effectiveness of the set

# After approval, merge to main
git checkout main
git pull origin main
# Epic is now integrated

# Cleanup
git branch -d epic/calculus-integration-set
git push origin --delete epic/calculus-integration-set
```

## Communication During Collaboration

### Daily Standups
- **Alice**: "Completed calc_int_001 and calc_int_002, working on calc_int_003"
- **Bob**: "Created MCQs for first two problems, waiting for calc_int_003"
- **Carol**: "Finished numerical variants, starting conceptual variants"

### Async Updates
```markdown
# In team chat or issue comments
**Alice**: @bob @carol - calc_int_003 is ready for derivation and variants. 
The problem focuses on partial fractions with quadratic factors.

**Bob**: @alice - Thanks! I'll create the MCQ version today. 
Should I focus on the decomposition process or the final integration?

**Carol**: @alice - I'll create variants with different polynomial degrees. 
Any preference for the conceptual variant context?
```

### Code Review Comments
```markdown
# In pull request reviews
**Reviewer**: The MCQ options for calc_int_001 look good, but option C 
might be too obviously wrong. Consider making it a more plausible mistake.

**Bob**: Good point! I'll change option C to reflect the common error 
of forgetting the +C constant. That's a mistake students actually make.
```

## Key Collaboration Principles

### Coordination
- **Clear Ownership**: Each person owns specific problem types
- **Dependencies**: Understand what work depends on what
- **Communication**: Regular updates on progress and blockers
- **Flexibility**: Adapt to changes and help teammates when needed

### Quality Assurance
- **Cross-Review**: Team members review each other's work
- **Integration Testing**: Verify problems work together
- **Consistency Checks**: Maintain uniform style and difficulty
- **Educational Alignment**: Ensure coherent learning progression

### Conflict Prevention
- **Regular Sync**: Pull changes frequently
- **Clear Boundaries**: Avoid overlapping file modifications
- **Communication**: Discuss potential conflicts early
- **Small Changes**: Make focused, atomic commits

## Success Metrics
- **Delivery Time**: Complete problem set in planned timeframe
- **Quality Score**: High review ratings and low defect rate
- **Team Satisfaction**: Positive collaboration experience
- **Educational Impact**: Effective learning outcomes for students
"""
        
        with open(example2_dir / "README.md", 'w') as f:
            f.write(example2_content)
        
        # Create example 3: Handling complex conflicts
        example3_dir = self.examples_dir / "03_conflict_resolution"
        example3_dir.mkdir(parents=True, exist_ok=True)
        
        example3_content = """# Example 3: Complex Conflict Resolution

This example demonstrates how to handle complex merge conflicts in Maya problems.

## Scenario
Two team members simultaneously updated the same calculus problem:
- David: Fixed a mathematical error in the solution
- Emma: Improved the problem statement clarity and added a diagram

When Emma tries to merge David's changes, conflicts occur in multiple files.

## Conflict Resolution Workflow

### 1. Conflict Detection
```bash
# Emma pulls David's changes
git checkout feature/improve-calc-problem-clarity
git pull origin main

# Conflicts detected
# Auto-merging canonical/calc_001/problem.tex
# CONFLICT (content): Merge conflict in canonical/calc_001/problem.tex
# Auto-merging canonical/calc_001/metadata.yaml
# CONFLICT (content): Merge conflict in canonical/calc_001/metadata.yaml
# Automatic merge failed; fix conflicts and then commit the result.
```

### 2. Conflict Analysis
```bash
# Check conflict status
git status
# Unmerged paths:
#   both modified:   canonical/calc_001/problem.tex
#   both modified:   canonical/calc_001/metadata.yaml
#   both added:      canonical/calc_001/assets/diagram.png

# Use Maya conflict analysis
python -m maya.core.conflict_resolution find
# Found conflicts in:
# - canonical/calc_001/problem.tex (LaTeX content)
# - canonical/calc_001/metadata.yaml (metadata fields)
# - canonical/calc_001/assets/diagram.png (binary file)
```

### 3. Resolve LaTeX Conflicts

#### View the conflict in problem.tex:
```latex
\\documentclass{article}
\\usepackage{amsmath}
\\usepackage{graphicx}

\\begin{document}

\\section*{Integration Problem}

<<<<<<< HEAD
Find the integral of $\\frac{x^2 + 1}{x^3 + x}$.

\\textbf{Hint:} Use partial fraction decomposition.
=======
Calculate the following integral using partial fractions:

$$\\int \\frac{x^2 + 1}{x^3 + x} dx$$

\\begin{figure}[h]
\\centering
\\includegraphics[width=0.6\\textwidth]{assets/diagram.png}
\\caption{Partial fraction decomposition visualization}
\\end{figure}

\\textbf{Approach:} First factor the denominator, then decompose into partial fractions.
>>>>>>> feature/improve-calc-problem-clarity

\\subsection*{Solution}

<<<<<<< HEAD
First, factor the denominator:
$x^3 + x = x(x^2 + 1)$

Using partial fractions:
$\\frac{x^2 + 1}{x(x^2 + 1)} = \\frac{A}{x} + \\frac{Bx + C}{x^2 + 1}$

Solving for coefficients:
$x^2 + 1 = A(x^2 + 1) + (Bx + C)x$
$x^2 + 1 = Ax^2 + A + Bx^2 + Cx$
$x^2 + 1 = (A + B)x^2 + Cx + A$

Comparing coefficients:
$A + B = 1$, $C = 0$, $A = 1$
Therefore: $A = 1$, $B = 0$, $C = 0$

$\\int \\frac{x^2 + 1}{x^3 + x} dx = \\int \\frac{1}{x} dx = \\ln|x| + C$
=======
Step 1: Factor the denominator
$x^3 + x = x(x^2 + 1)$

Step 2: Set up partial fraction decomposition
$\\frac{x^2 + 1}{x(x^2 + 1)} = \\frac{A}{x} + \\frac{Bx + C}{x^2 + 1}$

Step 3: Solve for coefficients
Multiplying both sides by $x(x^2 + 1)$:
$x^2 + 1 = A(x^2 + 1) + (Bx + C)x$

Expanding: $x^2 + 1 = Ax^2 + A + Bx^2 + Cx$
Collecting terms: $x^2 + 1 = (A + B)x^2 + Cx + A$

Comparing coefficients:
- $x^2$: $A + B = 1$
- $x^1$: $C = 0$  
- $x^0$: $A = 1$

Solving: $A = 1$, $B = 0$, $C = 0$

Step 4: Integrate
$\\int \\frac{x^2 + 1}{x^3 + x} dx = \\int \\frac{1}{x} dx = \\ln|x| + C$
>>>>>>> feature/improve-calc-problem-clarity

\\end{document}
```

#### Resolution Strategy:
The conflict shows both valuable improvements:
- David fixed the mathematical presentation (HEAD)
- Emma improved clarity and added visualization (incoming)

**Resolution:** Combine both improvements
```latex
\\documentclass{article}
\\usepackage{amsmath}
\\usepackage{graphicx}

\\begin{document}

\\section*{Integration Problem}

Calculate the following integral using partial fractions:

$$\\int \\frac{x^2 + 1}{x^3 + x} dx$$

\\begin{figure}[h]
\\centering
\\includegraphics[width=0.6\\textwidth]{assets/diagram.png}
\\caption{Partial fraction decomposition visualization}
\\end{figure}

\\textbf{Approach:} First factor the denominator, then decompose into partial fractions.

\\subsection*{Solution}

Step 1: Factor the denominator
$x^3 + x = x(x^2 + 1)$

Step 2: Set up partial fraction decomposition
$\\frac{x^2 + 1}{x(x^2 + 1)} = \\frac{A}{x} + \\frac{Bx + C}{x^2 + 1}$

Step 3: Solve for coefficients
Multiplying both sides by $x(x^2 + 1)$:
$x^2 + 1 = A(x^2 + 1) + (Bx + C)x$

Expanding: $x^2 + 1 = Ax^2 + A + Bx^2 + Cx$
Collecting terms: $x^2 + 1 = (A + B)x^2 + Cx + A$

Comparing coefficients:
- $x^2$: $A + B = 1$
- $x^1$: $C = 0$  
- $x^0$: $A = 1$

Solving: $A = 1$, $B = 0$, $C = 0$

Step 4: Integrate
$\\int \\frac{x^2 + 1}{x^3 + x} dx = \\int \\frac{1}{x} dx = \\ln|x| + C$

\\end{document}
```

### 4. Resolve Metadata Conflicts

#### View the conflict in metadata.yaml:
```yaml
problem_id: calc_001
type: canonical
subject: mathematics
chapter: "Integration Techniques"
topics:
  - "Partial Fractions"
  - "Integration"
<<<<<<< HEAD
difficulty: 3
tags:
  - "calculus"
  - "integration"
  - "partial-fractions"
created_at: "2024-01-10T09:00:00Z"
updated_at: "2024-01-15T14:30:00Z"
updated_by: "david@university.edu"
=======
difficulty: 2
tags:
  - "calculus"
  - "integration"
  - "partial-fractions"
  - "visualization"
created_at: "2024-01-10T09:00:00Z"
updated_at: "2024-01-15T16:45:00Z"
updated_by: "emma@university.edu"
assets:
  - "diagram.png"
>>>>>>> feature/improve-calc-problem-clarity
```

#### Resolution Strategy:
Use Maya's intelligent YAML merger:
```bash
python -m maya.core.conflict_resolution resolve canonical/calc_001/metadata.yaml
```

**Resolved metadata.yaml:**
```yaml
problem_id: calc_001
type: canonical
subject: mathematics
chapter: "Integration Techniques"
topics:
  - "Partial Fractions"
  - "Integration"
difficulty: 3  # Keep David's assessment (more conservative)
tags:
  - "calculus"
  - "integration"
  - "partial-fractions"
  - "visualization"  # Add Emma's tag
created_at: "2024-01-10T09:00:00Z"
updated_at: "2024-01-15T16:45:00Z"  # Use latest timestamp
updated_by: "emma@university.edu"  # Current merger
assets:
  - "diagram.png"  # Include Emma's asset
```

### 5. Resolve Binary File Conflicts

#### Handle diagram.png conflict:
```bash
# Check if file was added by both (different content)
git show :2:canonical/calc_001/assets/diagram.png > diagram_david.png
git show :3:canonical/calc_001/assets/diagram.png > diagram_emma.png

# Compare files visually (both are different diagrams)
# Decision: Emma's diagram is more comprehensive, use hers
git checkout --theirs canonical/calc_001/assets/diagram.png
git add canonical/calc_001/assets/diagram.png
```

### 6. Validation and Testing
```bash
# Validate resolved problem
maya local validate canonical/calc_001/

# Test LaTeX compilation
cd canonical/calc_001/
pdflatex problem.tex
# Check that diagram displays correctly
cd ../..

# Run Git hooks validation
git add canonical/calc_001/
# Hooks validate the resolved files
```

### 7. Complete the Merge
```bash
git commit -m "resolve: merge mathematical fixes and clarity improvements for calc_001

Resolved conflicts by combining:
- David's mathematical accuracy improvements
- Emma's clarity enhancements and visualization
- Merged metadata preserving both contributions
- Included Emma's diagram for better understanding

Both mathematical correctness and educational clarity maintained."
```

## Advanced Conflict Scenarios

### Semantic Conflicts
Sometimes files merge without Git conflicts but create logical inconsistencies:

```bash
# After automatic merge, validate semantic consistency
maya local analyze-consistency canonical/calc_001/

# Check for issues like:
# - Problem statement doesn't match solution
# - Metadata difficulty doesn't match actual complexity
# - Assets referenced but not included
```

### Multi-File Relationship Conflicts
When changes affect problem relationships:

```bash
# Validate all related problems
maya local validate-relationships calc_001

# Check derived problems still work with canonical changes
maya local validate derived/calc_001_mcq_single/
maya local validate variants/calc_001_var_001/

# Update derived problems if needed
maya local regenerate-derived calc_001 --type mcq_single
```

### Cross-Branch Conflicts
When multiple feature branches conflict:

```bash
# Create integration branch for complex merges
git checkout main
git checkout -b integration/resolve-calc-001-conflicts

# Merge branches one by one, resolving conflicts
git merge feature/david-math-fixes
git merge feature/emma-clarity-improvements

# Test complete integration
maya local validate canonical/calc_001/

# Create PR from integration branch
```

## Key Lessons

### Communication is Critical
- **Early Coordination**: Discuss overlapping work before starting
- **Regular Updates**: Share progress and potential conflicts
- **Clear Documentation**: Explain resolution decisions

### Use Maya Tools
- **Automated Resolution**: Let Maya handle simple conflicts
- **Validation**: Always validate resolved files
- **Relationship Checking**: Ensure problem relationships remain intact

### Test Thoroughly
- **LaTeX Compilation**: Verify mathematical content renders correctly
- **Educational Quality**: Ensure merged content maintains learning value
- **Integration**: Check that resolved problems work with Maya tools

### Learn and Improve
- **Conflict Patterns**: Identify common conflict sources
- **Prevention**: Improve coordination to reduce conflicts
- **Tool Enhancement**: Suggest improvements to Maya conflict resolution
"""
        
        with open(example3_dir / "README.md", 'w') as f:
            f.write(example3_content)


def main():
    """Main entry point for team workflow documentation generation."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: team_workflows.py <command> [repo_path]")
        print("Commands: create-docs, create-examples, create-all")
        sys.exit(1)
    
    command = sys.argv[1]
    repo_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.cwd()
    
    manager = TeamWorkflowManager(repo_path)
    
    if command == "create-docs":
        manager._create_main_workflow_guide()
        manager._create_collaboration_guide()
        manager._create_review_guidelines()
        manager._create_conflict_resolution_guide()
        print("Team workflow documentation created successfully!")
    elif command == "create-examples":
        manager._create_workflow_examples()
        print("Workflow examples created successfully!")
    elif command == "create-all":
        manager.create_all_documentation()
        print("All team workflow documentation and examples created!")
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()