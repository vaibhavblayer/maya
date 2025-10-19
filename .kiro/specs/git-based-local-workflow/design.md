# Git-Based Local Workflow Design

## Overview

This design transforms Maya's local workflow from SQLite-based storage to Git-native storage, enabling seamless collaboration, web deployment, and natural developer workflows. The system leverages Git's built-in versioning, branching, and remote capabilities while maintaining Maya's problem management features.

## Architecture

### High-Level Architecture

```
Maya Git-Based Workflow
├── Git Repository (Storage Layer)
│   ├── .git/ (Git internals)
│   ├── .maya/ (Maya configuration)
│   ├── canonical/ (Original problems)
│   ├── derived/ (Generated variations)
│   └── variants/ (Problem variants)
├── Maya CLI (Interface Layer)
│   ├── Git Integration Commands
│   ├── LaTeX Template Generation
│   └── Problem Management
└── Web/API Layer (Optional)
    ├── Static Site Generation
    ├── REST API from Git
    └── Collaboration Interface
```

### Storage Architecture

**Git Repository Structure:**
```
problem-repository/
├── .git/                          # Git internals
├── .maya/
│   ├── config.yaml                # Project configuration
│   ├── templates/                 # LaTeX templates
│   └── hooks/                     # Git hooks for validation
├── canonical/
│   ├── phy_001/
│   │   ├── problem.tex           # LaTeX content
│   │   ├── metadata.yaml         # Problem metadata
│   │   ├── solution.tex          # Solution (optional)
│   │   └── assets/               # Images, diagrams
│   └── phy_002/...
├── derived/
│   ├── phy_001_mcq_single/
│   │   ├── problem.tex
│   │   ├── metadata.yaml
│   │   └── parent.yaml           # Parent relationship
│   └── phy_001_integer_type/...
├── variants/
│   ├── phy_001_var_001/
│   │   ├── problem.tex
│   │   ├── metadata.yaml
│   │   └── parent.yaml
│   └── phy_001_var_002/...
└── README.md                      # Repository documentation
```

## Components and Interfaces

### 1. Git Integration Layer

**GitRepository Class:**
```python
class GitRepository:
    def __init__(self, path: Path)
    def init_repository(self) -> None
    def add_files(self, patterns: List[str]) -> None
    def commit(self, message: str, author: str = None) -> str
    def create_branch(self, name: str) -> None
    def merge_branch(self, branch: str) -> None
    def get_status(self) -> GitStatus
    def get_history(self, path: str = None) -> List[GitCommit]
    def push(self, remote: str = "origin") -> None
    def pull(self, remote: str = "origin") -> None
```

**GitStatus Class:**
```python
class GitStatus:
    modified: List[Path]
    added: List[Path]
    deleted: List[Path]
    untracked: List[Path]
    current_branch: str
    is_clean: bool
```

### 2. Problem Storage Layer

**GitProblemRepository Class:**
```python
class GitProblemRepository:
    def __init__(self, git_repo: GitRepository)
    def create_canonical_problem(self, problem: ProblemRecord) -> Path
    def create_derived_problem(self, parent_id: str, derived: DerivedProblemRecord) -> Path
    def create_variant_problem(self, parent_id: str, variant: VariantRecord) -> Path
    def get_problem(self, problem_id: str) -> ProblemRecord
    def list_problems(self, problem_type: str = None) -> List[ProblemRecord]
    def get_problem_relationships(self, problem_id: str) -> RelationshipGraph
```

### 3. LaTeX Template System

**TemplateGenerator Class:**
```python
class TemplateGenerator:
    def generate_canonical_template(self, problem_id: str, source_file: Path = None) -> str
    def generate_derived_template(self, parent_id: str, derived_type: ProblemFormType) -> str
    def generate_variant_template(self, parent_id: str, strategy: str) -> str
    def render_template(self, template_name: str, context: Dict) -> str
```

### 4. CLI Command Layer

**Enhanced Local Commands:**
```python
@click.group()
def local():
    """Git-based local problem management."""

@local.command()
def init(directory: str, remote_url: str = None) -> None
    """Initialize Git-based Maya repository."""

@local.command() 
def status() -> None
    """Show Git and Maya status."""

@local.command()
def commit(message: str, files: List[str] = None) -> None
    """Commit changes with Maya enhancements."""

@local.command()
def sync(remote: str = "origin") -> None
    """Sync with remote Git repository."""

@local.command()
def branch(name: str, checkout: bool = False) -> None
    """Manage Git branches for workflows."""
```

## Data Models

### File-Based Data Models

**metadata.yaml Structure:**
```yaml
# Canonical Problem Metadata
problem_id: phy_001
type: canonical
subject: physics
chapter: "Rotational Motion"
topics:
  - "Angular Momentum"
  - "Kepler's Laws"
difficulty: 2
tags:
  - "conceptual"
  - "derivation"
created_at: "2024-01-15T10:30:00Z"
created_by: "user@example.com"
source_file: "original_image.png"
status: "draft"  # draft, review, approved
```

**parent.yaml Structure (for derived/variants):**
```yaml
# Relationship Metadata
parent_id: phy_001
relationship_type: derived  # derived, variant
derived_type: mcq_single    # for derived problems
variant_strategy: numerical # for variants
generation_model: gpt-4
generation_timestamp: "2024-01-15T11:00:00Z"
```

### Git-Based Relationships

**Problem Relationships via Directory Structure:**
- `canonical/phy_001/` → `derived/phy_001_mcq_single/`
- `canonical/phy_001/` → `variants/phy_001_var_001/`
- Relationships tracked through naming conventions and parent.yaml files

## Error Handling

### Git Operation Errors
- **Merge Conflicts:** Provide Maya-specific conflict resolution tools
- **Network Issues:** Graceful handling of remote operations
- **Repository Corruption:** Validation and repair tools
- **Permission Issues:** Clear error messages and solutions

### File System Errors
- **Missing Files:** Automatic template regeneration
- **Invalid LaTeX:** Syntax validation before commit
- **Metadata Corruption:** Schema validation and repair
- **Large Files:** Automatic Git LFS integration

## Testing Strategy

### Unit Tests
- Git repository operations
- LaTeX template generation
- File-based problem storage
- Metadata validation
- CLI command functionality

### Integration Tests
- End-to-end workflow testing
- Git remote synchronization
- Multi-user collaboration scenarios
- Migration from SQLite to Git
- Web deployment pipeline

### Performance Tests
- Large repository handling (1000+ problems)
- Git operations with binary files
- Search and indexing performance
- Memory usage with large datasets
- Network synchronization speed

## Implementation Benefits

### For Developers
✅ **Familiar Workflow:** Uses Git commands developers already know
✅ **Version Control:** Full history of all problem changes
✅ **Branching:** Natural workflow states (draft, review, approved)
✅ **Collaboration:** Multiple contributors using Git workflows
✅ **Backup:** Git remotes provide automatic backup

### For Content Creators
✅ **LaTeX Editing:** Direct editing of mathematical content
✅ **Visual Diffs:** See exactly what changed in problems
✅ **Rollback:** Easy reversion to previous versions
✅ **Templates:** Structured LaTeX templates for consistency
✅ **Asset Management:** Images and diagrams tracked with problems

### For Deployment
✅ **Web Ready:** Push to GitHub/GitLab for web deployment
✅ **Static Sites:** Generate websites directly from Git repository
✅ **APIs:** REST APIs can read directly from Git
✅ **CDN:** Static assets served efficiently
✅ **Collaboration:** GitHub/GitLab issues and pull requests

### For Organizations
✅ **Scalability:** Git handles large repositories efficiently
✅ **Security:** Repository-level access control
✅ **Audit Trail:** Complete history of all changes
✅ **Integration:** Works with existing Git infrastructure
✅ **Standards:** Follows established version control practices

## Migration Strategy

### Phase 1: Parallel Implementation
- Implement Git-based system alongside SQLite
- Provide migration tools for existing data
- Allow users to choose storage backend

### Phase 2: Feature Parity
- Ensure all Maya features work with Git storage
- Performance optimization for Git operations
- Comprehensive testing and validation

### Phase 3: Default Migration
- Make Git storage the default for new projects
- Provide clear migration path for existing users
- Deprecate SQLite storage with timeline

### Phase 4: SQLite Removal
- Remove SQLite dependencies
- Clean up legacy code
- Update documentation and examples