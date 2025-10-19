# Maya Git-Based Workflow Tutorial: Team Collaboration

## Overview

This tutorial demonstrates how teams can collaborate on Maya problem repositories using Git-based workflows. You'll learn about branching strategies, review processes, and conflict resolution.

**Time Required:** 45-60 minutes  
**Prerequisites:** Completed "Getting Started" tutorial, basic Git knowledge  
**Skill Level:** Intermediate

## Scenario

You're part of a 3-person physics teaching team:
- **Alice** (Team Lead): Creates and reviews problems
- **Bob** (Content Creator): Focuses on mechanics problems  
- **Carol** (Content Creator): Focuses on thermodynamics problems

## Tutorial Steps

### Step 1: Team Repository Setup (Alice)

Alice sets up the shared repository:

```bash
# Create team repository
mkdir team-physics-problems
cd team-physics-problems

# Initialize with team configuration
maya local init --remote-url https://github.com/physics-team/problems.git

# Configure for team collaboration
cat > .maya/config.yaml << 'EOF'
project_name: "Physics Team Problems"
storage_type: "git"
default_subject: "physics"

git_workflow:
  default_branch: "main"
  draft_branch: "draft"
  review_branch_prefix: "review/"
  auto_commit: false
  require_review: true

collaboration:
  min_reviewers: 1
  auto_merge: false
  
validation:
  latex_syntax: true
  metadata_schema: true
  require_solution: true
EOF

# Commit initial setup
maya local commit "Initial team repository setup"

# Push to remote
maya local sync
```

### Step 2: Team Members Join (Bob & Carol)

Bob and Carol clone the repository:

```bash
# Each team member clones
git clone https://github.com/physics-team/problems.git team-physics-problems
cd team-physics-problems

# Verify Maya setup
maya local status
```

**Expected Output:**
```
📊 Maya Git Repository Status

🔧 Git Status:
   Branch: main
   Commits: 1
   Remote: origin (https://github.com/physics-team/problems.git)
   Status: Clean working directory

👥 Collaboration Settings:
   Review required: Yes
   Min reviewers: 1
   Auto-merge: No
```

### Step 3: Feature Branch Workflow (Bob)

Bob creates mechanics problems on a feature branch:

```bash
# Create feature branch for mechanics
maya local branch --create --checkout feature/mechanics-kinematics

# Create sample mechanics problem
cat > kinematics_problem.tex << 'EOF'
\documentclass{article}
\usepackage{amsmath}
\begin{document}

\textbf{Problem:} A car accelerates from rest at 2 m/s² for 10 seconds. 
Calculate the distance traveled.

\textbf{Solution:} 
Using $s = ut + \frac{1}{2}at^2$
Where $u = 0$, $a = 2$ m/s², $t = 10$ s

$s = 0 + \frac{1}{2}(2)(10)^2 = 100$ m

\end{document}
EOF

# Ingest the problem
maya local ingest --generate-latex --subject physics --auto-commit

# Create derived problems
maya local derive mech_001 --to-type mcq_single --use-llm --auto-commit
maya local derive mech_001 --to-type integer_type --generate-latex --auto-commit

# Create variants
maya local variant mech_001 --strategy numerical --count 2 --use-llm --auto-commit

# Push feature branch
git push -u origin feature/mechanics-kinematics
```

### Step 4: Parallel Development (Carol)

While Bob works on mechanics, Carol works on thermodynamics:

```bash
# Carol creates her own feature branch from main
maya local branch --checkout main
maya local branch --create --checkout feature/thermodynamics-basics

# Create thermodynamics problem
cat > thermo_problem.tex << 'EOF'
\documentclass{article}
\usepackage{amsmath}
\begin{document}

\textbf{Problem:} An ideal gas undergoes isothermal expansion from 2 L to 8 L 
at 300 K. If the initial pressure is 4 atm, find the final pressure.

\textbf{Solution:} 
For isothermal process: $P_1V_1 = P_2V_2$
$P_2 = \frac{P_1V_1}{V_2} = \frac{4 \times 2}{8} = 1$ atm

\end{document}
EOF

# Ingest and develop
maya local ingest --generate-latex --subject physics --auto-commit
maya local derive thermo_001 --to-type mcq_single --use-llm --auto-commit
maya local variant thermo_001 --strategy contextual --count 3 --use-llm --auto-commit

# Push feature branch
git push -u origin feature/thermodynamics-basics
```

### Step 5: Code Review Process (Alice)

Alice reviews Bob's mechanics problems:

```bash
# Checkout Bob's branch for review
maya local branch --checkout feature/mechanics-kinematics

# Review the changes
maya local status --verbose
maya local diff main

# Test problem generation
maya local derive mech_001 --to-type subjective_type --generate-latex

# Check problem quality
maya local validate --all

# If satisfied, create review branch
maya local branch --create review/mechanics-kinematics
git push -u origin review/mechanics-kinematics
```

Alice adds review comments:

```bash
# Add review feedback
cat > canonical/mech_001/REVIEW.md << 'EOF'
# Review Comments for mech_001

## Reviewer: Alice
## Date: 2024-01-15

### Strengths:
- Clear problem statement
- Correct solution methodology
- Good use of kinematic equations

### Suggestions:
- Add diagram for better visualization
- Include units in intermediate steps
- Consider adding a conceptual variant

### Status: APPROVED with minor suggestions

### Action Items:
- [ ] Add diagram to assets/
- [ ] Update solution with unit annotations
- [ ] Generate conceptual variant
EOF

# Commit review
maya local commit "Review: Approve mechanics problems with suggestions"
git push origin review/mechanics-kinematics
```

### Step 6: Addressing Review Feedback (Bob)

Bob addresses Alice's feedback:

```bash
# Switch back to feature branch
maya local branch --checkout feature/mechanics-kinematics

# Pull latest changes
git pull origin feature/mechanics-kinematics

# Address feedback - add diagram
mkdir -p canonical/mech_001/assets
cat > canonical/mech_001/assets/diagram.tex << 'EOF'
\begin{tikzpicture}
\draw[->] (0,0) -- (5,0) node[right] {$x$};
\draw[->] (0,0) -- (0,2) node[above] {$v$};
\draw[thick] (0,0) -- (4,1.6) node[right] {$v = at$};
\end{tikzpicture}
EOF

# Update solution with units
sed -i 's/s = 100/s = 100 \text{ m}/' canonical/mech_001/solution.tex

# Generate conceptual variant
maya local variant mech_001 --strategy conceptual --count 1 --use-llm

# Commit improvements
maya local commit "Address review feedback: add diagram and conceptual variant"

# Push updates
git push origin feature/mechanics-kinematics
```

### Step 7: Merge Approved Changes (Alice)

Alice merges the approved changes:

```bash
# Switch to main branch
maya local branch --checkout main

# Merge Bob's feature branch
maya local merge feature/mechanics-kinematics

# Push merged changes
maya local sync

# Clean up feature branch
maya local branch --delete feature/mechanics-kinematics
git push origin --delete feature/mechanics-kinematics
```

### Step 8: Handling Merge Conflicts (Carol)

Carol's branch now has conflicts with main:

```bash
# Carol tries to merge her changes
maya local branch --checkout main
git pull origin main  # Get Alice's merged changes

maya local branch --checkout feature/thermodynamics-basics
maya local merge main  # This creates conflicts
```

**Conflict Output:**
```
⚠️ Merge conflicts detected in:
   .maya/config.yaml
   README.md

🔧 Resolve conflicts and commit the merge
```

Carol resolves conflicts:

```bash
# Use Maya's conflict resolution helper
maya local merge --resolve-conflicts main

# Or manually resolve
vim .maya/config.yaml  # Resolve conflicts manually

# Mark conflicts as resolved
git add .maya/config.yaml README.md

# Complete the merge
maya local commit "Merge main into thermodynamics feature branch"

# Push resolved branch
git push origin feature/thermodynamics-basics
```

### Step 9: Pull Request Workflow

Using GitHub/GitLab interface, Carol creates a pull request:

**Pull Request Title:** "Add thermodynamics basics problem set"

**Description:**
```markdown
## Changes
- Added canonical thermodynamics problem (thermo_001)
- Generated MCQ derived problem
- Created 3 contextual variants

## Problem Details
- **Subject:** Physics - Thermodynamics
- **Topic:** Ideal Gas Laws
- **Difficulty:** 2/5
- **Problem Type:** Calculation

## Testing
- [x] LaTeX compiles correctly
- [x] All variants generated successfully
- [x] Metadata validation passes

## Review Checklist
- [ ] Problem accuracy verified
- [ ] Solution methodology correct
- [ ] Appropriate difficulty level
- [ ] Metadata complete

## Related Issues
Closes #15 (Add thermodynamics content)
```

### Step 10: Collaborative Review

Alice and Bob review Carol's pull request:

```bash
# Alice checks out the PR branch
git fetch origin
maya local branch --checkout feature/thermodynamics-basics

# Review changes
maya local diff main
maya local validate --all

# Test problem generation
maya local derive thermo_001 --to-type integer_type --generate-latex
```

Alice adds inline comments via GitHub interface and approves.

Bob also reviews and suggests improvements:

```bash
# Bob's review
maya local branch --checkout feature/thermodynamics-basics

# Test variant generation
maya local variant thermo_001 --strategy numerical --count 2

# Add review comment
echo "Suggestion: Add pressure-volume diagram" > canonical/thermo_001/REVIEW_BOB.md
maya local commit "Review suggestion: Add P-V diagram"
git push origin feature/thermodynamics-basics
```

### Step 11: Final Merge and Cleanup

After approval, Alice merges the pull request:

```bash
# Merge via GitHub interface or command line
maya local branch --checkout main
git pull origin main  # Get the merged changes

# Verify merge
maya local status --verbose
maya local log --oneline --limit 10

# Clean up local branches
maya local branch --delete feature/thermodynamics-basics
```

### Step 12: Team Synchronization

All team members sync their local repositories:

```bash
# Everyone runs this to stay up-to-date
maya local branch --checkout main
maya local sync --pull-only

# Check current state
maya local status
```

**Expected Output:**
```
📊 Maya Git Repository Status

🔧 Git Status:
   Branch: main
   Commits: 8
   Remote: origin (synchronized)
   Status: Clean working directory

📚 Problem Statistics:
   Canonical: 2 (mechanics: 1, thermodynamics: 1)
   Derived: 4 (mcq_single: 2, integer_type: 2)
   Variants: 6 (numerical: 2, contextual: 3, conceptual: 1)
   Total: 12

👥 Recent Contributors:
   Alice: 3 commits (setup, reviews, merges)
   Bob: 4 commits (mechanics problems)
   Carol: 3 commits (thermodynamics problems)
```

## Advanced Collaboration Features

### Branch Protection Rules

Set up branch protection in GitHub/GitLab:

```yaml
# .github/branch-protection.yml
protection_rules:
  main:
    required_reviews: 2
    dismiss_stale_reviews: true
    require_code_owner_reviews: true
    required_status_checks:
      - maya-validation
      - latex-compilation
```

### Automated Validation

Create GitHub Actions workflow:

```yaml
# .github/workflows/validate.yml
name: Maya Problem Validation

on:
  pull_request:
    branches: [ main ]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Setup Maya
        run: pip install maya-cli
        
      - name: Validate Problems
        run: |
          maya local validate --all --strict
          maya local status --verbose
```

### Team Templates

Create standardized templates:

```bash
# Create team templates directory
mkdir -p .maya/templates/team/

# Physics problem template
cat > .maya/templates/team/physics_problem.tex << 'EOF'
\documentclass{article}
\usepackage{amsmath, amsfonts, tikz}

\begin{document}

\section*{Problem}
% Problem statement here
% Include units and clear variable definitions

\section*{Given}
% List given values and constants

\section*{Solution}
% Step-by-step solution
% Show all work and intermediate steps
% Include final answer with units

\section*{Verification}
% Check answer reasonableness
% Alternative solution method (if applicable)

\end{document}
EOF

# Commit templates
maya local commit "Add team problem templates"
```

## Best Practices for Team Collaboration

### 1. Communication

- Use descriptive commit messages
- Reference issues in commits
- Add clear pull request descriptions
- Use team chat for coordination

### 2. Branch Naming

```bash
# Feature branches
feature/topic-description
feature/mechanics-rotation
feature/thermodynamics-cycles

# Review branches
review/feature-name
review/mechanics-rotation

# Hotfix branches
hotfix/problem-id-fix
hotfix/phy_001-solution-error
```

### 3. Commit Message Format

```bash
# Use conventional commits
feat: add rotational mechanics problems
fix: correct solution for thermo_001
docs: update problem metadata schema
refactor: reorganize thermodynamics directory
review: approve mechanics problem set
```

### 4. Review Guidelines

- Check mathematical accuracy
- Verify LaTeX compilation
- Test problem generation
- Validate metadata completeness
- Ensure appropriate difficulty
- Review solution methodology

### 5. Conflict Resolution

- Communicate before making large changes
- Use feature branches for isolated work
- Resolve conflicts promptly
- Test after conflict resolution
- Document resolution decisions

## Troubleshooting Team Issues

### Common Collaboration Problems

**Problem: Merge conflicts in LaTeX files**
```bash
# Use Maya's LaTeX-aware merge tools
maya local merge --resolve-conflicts --latex-mode main

# Or use specialized LaTeX diff tools
latexdiff old.tex new.tex > diff.tex
```

**Problem: Inconsistent metadata**
```bash
# Validate all problems
maya local validate --metadata-only --fix-auto

# Standardize metadata format
maya local standardize --metadata
```

**Problem: Large binary files causing issues**
```bash
# Configure Git LFS for team
git lfs track "*.png" "*.jpg" "*.pdf"
git add .gitattributes
maya local commit "Configure Git LFS for binary files"
```

**Problem: Synchronization issues**
```bash
# Force sync (use carefully)
maya local sync --force

# Or reset to remote state
git fetch origin
git reset --hard origin/main
```

## Summary

This tutorial covered:

- ✅ Setting up team repositories
- ✅ Feature branch workflows
- ✅ Code review processes
- ✅ Conflict resolution
- ✅ Pull request workflows
- ✅ Team synchronization
- ✅ Advanced collaboration features

### Key Takeaways

1. **Isolation**: Use feature branches for independent work
2. **Review**: Always review changes before merging
3. **Communication**: Clear commit messages and PR descriptions
4. **Validation**: Automated and manual quality checks
5. **Synchronization**: Regular syncing prevents conflicts

### Next Steps

- Set up automated testing workflows
- Implement advanced branch protection
- Create team-specific templates
- Establish review guidelines
- Set up deployment pipelines

**Next Tutorial**: [Web Deployment with Maya Git](tutorial-web-deployment.md)