# Maya Git-Based Workflow Tutorial: Getting Started

## Overview

This tutorial will walk you through creating your first Maya problem repository using Git-based storage. You'll learn how to set up a repository, create problems, generate variations, and collaborate with others.

**Time Required:** 30-45 minutes  
**Prerequisites:** Git installed, Maya CLI installed  
**Skill Level:** Beginner

## What You'll Learn

- How to initialize a Maya Git repository
- Creating canonical problems from source materials
- Generating derived problems (MCQ, integer, subjective)
- Creating problem variants
- Basic Git workflow with Maya
- Collaborating with others

## Tutorial Steps

### Step 1: Initialize Your First Repository

Let's create a new Maya repository for physics problems.

```bash
# Create a new directory for your problems
mkdir my-physics-problems
cd my-physics-problems

# Initialize Maya with Git storage
maya local init --remote-url https://github.com/yourusername/physics-problems.git
```

**Expected Output:**
```
🔧 Initializing Git repository in /path/to/my-physics-problems
📁 Directory structure: canonical/, derived/, variants/
⚙️  Configuration: .maya/config.yaml
🔧 Git repository: .git
🌐 Remote configured: https://github.com/yourusername/physics-problems.git
📝 Created initial commit: a1b2c3d4

✅ Initialized Maya Git repository in /path/to/my-physics-problems
🚀 Ready to start managing problems with Git!
   Run 'maya local status' to see current state
```

**What happened:**
- Git repository was initialized
- Maya directory structure was created
- Configuration file was set up
- Initial commit was made with README and .gitignore

### Step 2: Check Your Repository Status

```bash
# Check the current status
maya local status
```

**Expected Output:**
```
📊 Maya Git Repository Status

🔧 Git Status:
   Branch: main
   Commits: 1
   Remote: origin (https://github.com/yourusername/physics-problems.git)
   Status: Clean working directory

📚 Problem Statistics:
   Canonical: 0
   Derived: 0
   Variants: 0
   Total: 0

📁 Directory Structure:
   ✅ canonical/ (empty)
   ✅ derived/ (empty)
   ✅ variants/ (empty)
   ✅ .maya/config.yaml
```

### Step 3: Create Your First Problem

Let's create a sample physics problem. First, create a source file:

```bash
# Create a sample LaTeX problem file
cat > sample_problem.tex << 'EOF'
\documentclass{article}
\usepackage{amsmath}
\begin{document}

\textbf{Problem:} A ball is thrown vertically upward with an initial velocity of 20 m/s. 
Calculate the maximum height reached by the ball. (Take g = 10 m/s²)

\textbf{Solution:} 
Using the kinematic equation: $v^2 = u^2 + 2as$

At maximum height, final velocity $v = 0$
Initial velocity $u = 20$ m/s
Acceleration $a = -g = -10$ m/s²

$0 = (20)^2 + 2(-10)s$
$0 = 400 - 20s$
$s = 20$ m

Therefore, the maximum height is 20 meters.

\end{document}
EOF
```

Now ingest this problem into Maya:

```bash
# Ingest the problem with LaTeX generation
maya local ingest --generate-latex --subject physics
```

**Expected Output:**
```
🔍 Found 1 files to process
📄 Processing: sample_problem.tex -> local_sample_problem_1234
  ✅ Created: canonical/local_sample_problem_1234/

✅ Created 1 canonical problems
💡 Run 'maya local commit' to save changes to Git
```

### Step 4: Examine the Created Problem

```bash
# Check what was created
ls -la canonical/local_sample_problem_1234/

# View the problem content
cat canonical/local_sample_problem_1234/problem.tex

# View the metadata
cat canonical/local_sample_problem_1234/metadata.yaml
```

**Expected Files:**
```
canonical/local_sample_problem_1234/
├── problem.tex      # LaTeX content
├── metadata.yaml    # Problem metadata
└── solution.tex     # Solution (if available)
```

### Step 5: Commit Your First Problem

```bash
# Commit the new problem to Git
maya local commit "Add first physics problem: projectile motion"
```

**Expected Output:**
```
📝 Validating problems before commit...
✅ All problems passed validation

📊 Commit Summary:
   Files added: 3
   Problems added: 1 canonical
   
📝 Created commit: b2c3d4e5
💬 Commit message: Add first physics problem: projectile motion
```

### Step 6: Create a Derived Problem (MCQ)

Now let's create a multiple-choice version of our problem:

```bash
# Generate MCQ version using AI
maya local derive local_sample_problem_1234 --to-type mcq_single --use-llm --generate-latex
```

**Expected Output:**
```
📄 Found canonical problem: local_sample_problem_1234
🤖 Generating mcq_single variant using gpt-4...
✅ Generated content using gpt-4
✅ Created derived problem: local_sample_problem_1234_mcq_single
📁 Directory: derived/local_sample_problem_1234_mcq_single/
  📄 derived/local_sample_problem_1234_mcq_single/problem.tex
  📄 derived/local_sample_problem_1234_mcq_single/metadata.yaml
  📄 derived/local_sample_problem_1234_mcq_single/parent.yaml

💡 Run 'maya local commit' to save changes to Git
```

### Step 7: Create Problem Variants

Let's create some numerical variants of our original problem:

```bash
# Generate 3 numerical variants
maya local variant local_sample_problem_1234 --strategy numerical --count 3 --use-llm
```

**Expected Output:**
```
📄 Found canonical problem: local_sample_problem_1234
🔄 Generating 3 variants using numerical strategy...
🤖 Generating variant 1/3 using gpt-4...
  ✅ Generated content for variant 1
  ✅ Created variant: local_sample_problem_1234_var_001
     📁 Directory: variants/local_sample_problem_1234_var_001/

🤖 Generating variant 2/3 using gpt-4...
  ✅ Generated content for variant 2
  ✅ Created variant: local_sample_problem_1234_var_002
     📁 Directory: variants/local_sample_problem_1234_var_002/

🤖 Generating variant 3/3 using gpt-4...
  ✅ Generated content for variant 3
  ✅ Created variant: local_sample_problem_1234_var_003
     📁 Directory: variants/local_sample_problem_1234_var_003/

✅ Created 3 variants for local_sample_problem_1234
📁 Variants: local_sample_problem_1234_var_001, local_sample_problem_1234_var_002, local_sample_problem_1234_var_003

💡 Run 'maya local commit' to save changes to Git
```

### Step 8: Review Your Work

```bash
# Check current status
maya local status --verbose
```

**Expected Output:**
```
📊 Maya Git Repository Status

🔧 Git Status:
   Branch: main
   Commits: 1
   Modified files: 0
   Untracked files: 12
   Status: Changes to be committed

📚 Problem Statistics:
   Canonical: 1
   Derived: 1 (mcq_single: 1)
   Variants: 3 (numerical: 3)
   Total: 5

📁 Recent Changes:
   + canonical/local_sample_problem_1234/
   + derived/local_sample_problem_1234_mcq_single/
   + variants/local_sample_problem_1234_var_001/
   + variants/local_sample_problem_1234_var_002/
   + variants/local_sample_problem_1234_var_003/
```

### Step 9: Commit All Changes

```bash
# Commit all the generated problems
maya local commit "Generate derived problem and variants for projectile motion"
```

### Step 10: Sync with Remote Repository

```bash
# Push your work to GitHub
maya local sync
```

**Expected Output:**
```
🔄 Syncing with remote repository...
📤 Pushing to origin/main...
✅ Successfully pushed 2 commits
🌐 Repository synchronized with https://github.com/yourusername/physics-problems.git
```

### Step 11: Explore Your Repository Structure

```bash
# View the complete directory structure
tree -a
```

**Expected Structure:**
```
.
├── .git/                    # Git repository data
├── .gitignore              # Git ignore rules
├── .maya/
│   └── config.yaml         # Maya configuration
├── README.md               # Repository documentation
├── canonical/
│   └── local_sample_problem_1234/
│       ├── problem.tex
│       ├── metadata.yaml
│       └── solution.tex
├── derived/
│   └── local_sample_problem_1234_mcq_single/
│       ├── problem.tex
│       ├── metadata.yaml
│       └── parent.yaml
├── variants/
│   ├── local_sample_problem_1234_var_001/
│   │   ├── problem.tex
│   │   ├── metadata.yaml
│   │   └── parent.yaml
│   ├── local_sample_problem_1234_var_002/
│   │   ├── problem.tex
│   │   ├── metadata.yaml
│   │   └── parent.yaml
│   └── local_sample_problem_1234_var_003/
│       ├── problem.tex
│       ├── metadata.yaml
│       └── parent.yaml
└── sample_problem.tex      # Original source file
```

## Next Steps

Congratulations! You've successfully:
- ✅ Created your first Maya Git repository
- ✅ Ingested a problem from a LaTeX file
- ✅ Generated a derived MCQ problem
- ✅ Created numerical variants
- ✅ Committed everything to Git
- ✅ Synchronized with a remote repository

### What to Try Next

1. **Edit Problems**: Modify the LaTeX content in any problem directory
2. **Create More Types**: Try `--to-type integer_type` or `--to-type subjective_type`
3. **Different Strategies**: Use `--strategy contextual` or `--strategy conceptual` for variants
4. **Collaboration**: Share your repository URL with colleagues
5. **Web Deployment**: Set up GitHub Pages to display your problems online

### Advanced Features to Explore

- **Branching**: Use `maya local branch` for different problem sets
- **Review Process**: Set up pull requests for problem review
- **Batch Operations**: Process multiple problems at once
- **Custom Templates**: Modify LaTeX templates in `.maya/templates/`
- **Analytics**: Use `maya analytics` to analyze your problem collection

## Troubleshooting

### Common Issues

**Problem: "Not a Git repository" error**
```bash
# Solution: Make sure you're in the right directory
pwd
ls -la .git  # Should exist

# If not, initialize again
maya local init
```

**Problem: LaTeX compilation errors**
```bash
# Solution: Check LaTeX syntax
maya local validate --latex-only

# Fix syntax errors in problem.tex files
vim canonical/problem_id/problem.tex
```

**Problem: Remote push fails**
```bash
# Solution: Check remote configuration
git remote -v

# Add remote if missing
git remote add origin https://github.com/yourusername/repo.git
```

### Getting Help

- Use `maya local COMMAND --help` for command-specific help
- Check the full documentation in `docs/cli-git-commands.md`
- Review workflow guides in `docs/workflow-guides.md`
- Visit the Maya community forums for support

## Summary

This tutorial introduced you to Maya's Git-based workflow. You learned how to:

- Initialize repositories with proper structure
- Ingest problems from source files
- Generate derived problems and variants
- Use Git for version control and collaboration
- Sync with remote repositories

The Git-based approach provides powerful version control, collaboration features, and deployment options that make Maya suitable for individual creators and large teams alike.

**Next Tutorial**: [Team Collaboration with Maya Git](tutorial-collaboration.md)