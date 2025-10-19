# Maya CLI Git-Based Commands Documentation

## Overview

Maya's Git-based workflow provides a modern approach to problem management using Git as the primary storage and versioning system. This enables seamless collaboration, web deployment, and natural developer workflows while maintaining all problem management capabilities.

## Prerequisites

- Git installed and configured
- Maya CLI installed
- Basic familiarity with Git concepts (repositories, commits, branches)

## Core Commands

### `maya local init`

Initialize a Maya project with Git-based storage.

**Syntax:**
```bash
maya local init [OPTIONS] [DIRECTORY]
```

**Options:**
- `--directory, -d PATH`: Directory to initialize (default: current directory)
- `--remote-url, -r URL`: Optional Git remote URL to add
- `--git-only`: Initialize Git-based storage only (no SQLite fallback)

**Examples:**
```bash
# Initialize in current directory
maya local init

# Initialize in specific directory with remote
maya local init --directory ./my-problems --remote-url https://github.com/user/problems.git

# Initialize with Git-only storage
maya local init --git-only
```

**What it does:**
- Creates Git repository if not exists
- Sets up Maya directory structure (canonical/, derived/, variants/)
- Creates `.maya/config.yaml` configuration
- Adds Git remote if specified
- Creates initial commit with README and .gitignore
- Configures Git hooks for problem validation

### `maya local status`

Show both Git and Maya status information.

**Syntax:**
```bash
maya local status [OPTIONS]
```

**Options:**
- `--verbose, -v`: Show detailed status information
- `--problems-only`: Show only Maya problem status
- `--git-only`: Show only Git status

**Examples:**
```bash
# Show combined status
maya local status

# Verbose output with details
maya local status --verbose

# Only Maya problem information
maya local status --problems-only
```

**Output includes:**
- Git repository status (branch, commits ahead/behind)
- Modified, added, deleted files
- Problem counts by type (canonical, derived, variants)
- Uncommitted changes summary
- Remote synchronization status

### `maya local ingest`

Ingest problems from files into Git-based storage.

**Syntax:**
```bash
maya local ingest [OPTIONS]
```

**Options:**
- `--recursive, -r`: Recursively scan subdirectories
- `--image-pattern TEXT`: Image file patterns (default: "*.png,*.jpg,*.jpeg")
- `--tex-pattern TEXT`: LaTeX file patterns (default: "*.tex")
- `--generate-latex`: Generate LaTeX templates for ingested problems
- `--auto-commit`: Automatically commit ingested problems
- `--subject TEXT`: Default subject for ingested problems (default: "physics")

**Examples:**
```bash
# Basic ingestion with LaTeX generation
maya local ingest --generate-latex

# Recursive ingestion with auto-commit
maya local ingest --recursive --auto-commit --subject mathematics

# Custom file patterns
maya local ingest --image-pattern "*.png,*.svg" --tex-pattern "*.tex,*.latex"
```

**Process:**
1. Scans for image and LaTeX files
2. Creates canonical problems in Git storage
3. Generates problem IDs and metadata
4. Copies assets to problem directories
5. Optionally commits changes to Git

### `maya local derive`

Generate derived problems from canonical problems.

**Syntax:**
```bash
maya local derive PROBLEM_ID [OPTIONS]
```

**Arguments:**
- `PROBLEM_ID`: ID of the canonical problem to derive from

**Options:**
- `--to-type CHOICE`: Type of derived problem (mcq_single, mcq_multi, integer_type, subjective_type)
- `--generate-latex`: Generate LaTeX template for derived problem
- `--auto-commit`: Automatically commit the derived problem
- `--use-llm`: Use LLM to generate derived problem content
- `--model TEXT`: LLM model to use (default: "gpt-4")

**Examples:**
```bash
# Create MCQ single choice from canonical problem
maya local derive phy_001 --to-type mcq_single --generate-latex

# Use AI to generate content and auto-commit
maya local derive phy_001 --to-type integer_type --use-llm --auto-commit

# Generate with specific model
maya local derive phy_001 --to-type subjective_type --use-llm --model gpt-3.5-turbo
```

**Process:**
1. Validates canonical problem exists
2. Generates derived problem content (template or AI)
3. Creates derived problem directory structure
4. Generates LaTeX templates and metadata
5. Optionally commits to Git

### `maya local variant`

Generate variants from canonical or derived problems.

**Syntax:**
```bash
maya local variant PROBLEM_ID [OPTIONS]
```

**Arguments:**
- `PROBLEM_ID`: ID of the problem to create variants from

**Options:**
- `--count, -c INTEGER`: Number of variants to generate (default: 3)
- `--strategy CHOICE`: Variant generation strategy (numerical, contextual, conceptual)
- `--generate-latex`: Generate LaTeX templates for variants
- `--auto-commit`: Automatically commit variant problems
- `--use-llm`: Use LLM to generate variant content
- `--model TEXT`: LLM model to use (default: "gpt-4")

**Examples:**
```bash
# Generate 3 numerical variants
maya local variant phy_001 --strategy numerical --count 3

# Generate contextual variants with AI
maya local variant phy_001 --strategy contextual --use-llm --auto-commit

# Generate many conceptual variants
maya local variant phy_001 --strategy conceptual --count 10 --generate-latex
```

**Strategies:**
- **Numerical**: Changes numerical values while keeping structure
- **Contextual**: Changes context/scenario while keeping concepts
- **Conceptual**: Explores different conceptual approaches

### `maya local commit`

Commit changes with Maya-specific enhancements.

**Syntax:**
```bash
maya local commit [OPTIONS] [MESSAGE]
```

**Arguments:**
- `MESSAGE`: Commit message (optional, will prompt if not provided)

**Options:**
- `--files, -f TEXT`: Specific files to commit (default: all changes)
- `--amend`: Amend the last commit
- `--author TEXT`: Override commit author
- `--validate`: Validate problems before committing

**Examples:**
```bash
# Commit all changes with message
maya local commit "Add new physics problems"

# Commit specific files
maya local commit --files "canonical/phy_001/" "Added problem phy_001"

# Amend last commit
maya local commit --amend "Updated problem metadata"

# Commit with validation
maya local commit --validate "Reviewed and validated problems"
```

**Features:**
- Validates LaTeX syntax before committing
- Checks metadata schema compliance
- Generates commit statistics (problems added/modified)
- Supports conventional commit message format

### `maya local sync`

Synchronize with Git remote repositories.

**Syntax:**
```bash
maya local sync [OPTIONS]
```

**Options:**
- `--remote TEXT`: Remote name (default: "origin")
- `--push-only`: Only push changes, don't pull
- `--pull-only`: Only pull changes, don't push
- `--force`: Force push/pull (use with caution)
- `--dry-run`: Show what would be done without executing

**Examples:**
```bash
# Full synchronization (pull then push)
maya local sync

# Push only to origin
maya local sync --push-only

# Pull from specific remote
maya local sync --remote upstream --pull-only

# Dry run to see what would happen
maya local sync --dry-run
```

**Process:**
1. Pulls latest changes from remote
2. Handles merge conflicts if any
3. Pushes local commits to remote
4. Reports synchronization status

### `maya local branch`

Manage Git branches for different workflows.

**Syntax:**
```bash
maya local branch [OPTIONS] [BRANCH_NAME]
```

**Arguments:**
- `BRANCH_NAME`: Name of branch to create/switch to

**Options:**
- `--list, -l`: List all branches
- `--create, -c`: Create new branch
- `--delete, -d`: Delete branch
- `--checkout`: Switch to branch
- `--merge`: Merge branch into current

**Examples:**
```bash
# List all branches
maya local branch --list

# Create and switch to new branch
maya local branch --create --checkout feature/new-problems

# Switch to existing branch
maya local branch --checkout main

# Merge branch
maya local branch --merge feature/new-problems

# Delete branch
maya local branch --delete feature/old-work
```

**Common Workflows:**
- `main`: Production-ready problems
- `draft`: Work-in-progress problems
- `review`: Problems under review
- `feature/*`: Feature-specific branches

### `maya local merge`

Merge branches with conflict resolution support.

**Syntax:**
```bash
maya local merge [OPTIONS] BRANCH_NAME
```

**Arguments:**
- `BRANCH_NAME`: Branch to merge into current branch

**Options:**
- `--no-ff`: Create merge commit even for fast-forward
- `--squash`: Squash commits from merged branch
- `--strategy TEXT`: Merge strategy (ours, theirs, recursive)
- `--resolve-conflicts`: Interactive conflict resolution

**Examples:**
```bash
# Standard merge
maya local merge feature/new-problems

# Merge with conflict resolution
maya local merge --resolve-conflicts feature/updates

# Squash merge
maya local merge --squash feature/small-fixes
```

### `maya local diff`

Compare problems and show differences.

**Syntax:**
```bash
maya local diff [OPTIONS] [PROBLEM_ID]
```

**Arguments:**
- `PROBLEM_ID`: Specific problem to compare (optional)

**Options:**
- `--cached`: Show staged changes
- `--branch TEXT`: Compare with specific branch
- `--latex-only`: Show only LaTeX content differences
- `--metadata-only`: Show only metadata differences

**Examples:**
```bash
# Show all uncommitted changes
maya local diff

# Compare specific problem
maya local diff phy_001

# Compare with another branch
maya local diff --branch main

# Show only LaTeX changes
maya local diff --latex-only phy_001
```

### `maya local log`

Show problem history and changes.

**Syntax:**
```bash
maya local log [OPTIONS] [PROBLEM_ID]
```

**Arguments:**
- `PROBLEM_ID`: Show history for specific problem (optional)

**Options:**
- `--limit, -n INTEGER`: Limit number of commits shown
- `--oneline`: Show compact one-line format
- `--graph`: Show branch graph
- `--author TEXT`: Filter by author
- `--since TEXT`: Show commits since date

**Examples:**
```bash
# Show recent history
maya local log --limit 10

# Show history for specific problem
maya local log phy_001

# Show compact format with graph
maya local log --oneline --graph

# Show commits by author
maya local log --author "user@example.com"
```

## Advanced Features

### Git Hooks Integration

Maya automatically installs Git hooks for:
- **Pre-commit**: Validates LaTeX syntax and metadata
- **Pre-push**: Ensures all problems are properly formatted
- **Post-merge**: Updates problem indices and caches

### Conflict Resolution

When merging branches with conflicting LaTeX files:
1. Maya detects LaTeX-specific conflicts
2. Provides specialized merge tools
3. Validates merged content
4. Suggests resolution strategies

### Performance Optimization

For large repositories:
- **Git LFS**: Automatically handles large binary files
- **Sparse Checkout**: Downloads only needed directories
- **Indexing**: Fast problem search and filtering
- **Caching**: Optimized repeated operations

## Configuration

### `.maya/config.yaml`

```yaml
project_name: "My Problems"
storage_type: "git"
default_subject: "physics"
latex_template: "default"
auto_generate_derived: false

git_workflow:
  default_branch: "main"
  draft_branch: "draft"
  auto_commit: false
  remote_url: "https://github.com/user/problems.git"
  
validation:
  latex_syntax: true
  metadata_schema: true
  problem_relationships: true

performance:
  enable_lfs: true
  sparse_checkout: false
  cache_problems: true
```

## Best Practices

### Branch Strategy
- Use `main` for production-ready problems
- Create feature branches for new problem sets
- Use `draft` branch for work-in-progress
- Tag releases for problem set versions

### Commit Messages
Follow conventional commit format:
```
feat: add new thermodynamics problems
fix: correct solution for phy_001
docs: update problem metadata
refactor: reorganize problem structure
```

### Collaboration
- Use pull requests for problem review
- Add reviewers for quality control
- Use issue tracking for problem feedback
- Document problem creation guidelines

### File Organization
```
canonical/
├── phy_001/          # Physics problem 1
│   ├── problem.tex   # LaTeX content
│   ├── metadata.yaml # Problem metadata
│   ├── solution.tex  # Solution (optional)
│   └── assets/       # Images, diagrams
└── phy_002/          # Physics problem 2

derived/
├── phy_001_mcq_single/    # MCQ derived from phy_001
└── phy_001_integer_type/  # Integer type from phy_001

variants/
├── phy_001_var_001/  # First variant of phy_001
└── phy_001_var_002/  # Second variant of phy_001
```

## Troubleshooting

### Common Issues

**Repository not initialized:**
```bash
❌ Not a Git repository. Run 'maya local init' to initialize Git storage.
```
Solution: Run `maya local init` in your project directory.

**Merge conflicts:**
```bash
⚠️ Merge conflicts detected in LaTeX files
```
Solution: Use `maya local merge --resolve-conflicts` for guided resolution.

**Large file warnings:**
```bash
⚠️ Large binary files detected. Consider using Git LFS.
```
Solution: Enable Git LFS in configuration or use `--enable-lfs` flag.

**Permission errors:**
```bash
❌ Permission denied when accessing Git repository
```
Solution: Check file permissions and Git configuration.

### Getting Help

- Use `maya local COMMAND --help` for command-specific help
- Check `maya local status --verbose` for detailed diagnostics
- Review `.maya/config.yaml` for configuration issues
- Check Git status with `git status` for underlying Git issues

## Migration from SQLite

To migrate existing SQLite-based projects:

1. **Backup existing data:**
   ```bash
   cp -r .maya .maya.backup
   ```

2. **Initialize Git storage:**
   ```bash
   maya local init --git-only
   ```

3. **Export and re-import problems:**
   ```bash
   maya export --format yaml --output problems.yaml
   maya local ingest --from-yaml problems.yaml
   ```

4. **Verify migration:**
   ```bash
   maya local status --verbose
   ```

5. **Commit migrated data:**
   ```bash
   maya local commit "Migrate from SQLite to Git storage"
   ```