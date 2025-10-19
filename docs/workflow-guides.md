# Maya Git-Based Workflow Guides

## Overview

This guide provides step-by-step workflows for common Maya use cases using Git-based storage. Each workflow is designed for specific user roles and scenarios.

## Table of Contents

1. [Individual Content Creator Workflow](#individual-content-creator-workflow)
2. [Team Collaboration Workflow](#team-collaboration-workflow)
3. [Educational Institution Workflow](#educational-institution-workflow)
4. [Problem Review and Quality Control](#problem-review-and-quality-control)
5. [Web Deployment Workflow](#web-deployment-workflow)
6. [Large-Scale Problem Management](#large-scale-problem-management)
7. [Migration and Backup Strategies](#migration-and-backup-strategies)

---

## Individual Content Creator Workflow

**Use Case:** A teacher or content creator working alone to create and manage problems.

### Initial Setup

1. **Create a new problem repository:**
   ```bash
   mkdir my-physics-problems
   cd my-physics-problems
   maya local init --remote-url https://github.com/username/physics-problems.git
   ```

2. **Configure your preferences:**
   ```bash
   # Edit .maya/config.yaml
   vim .maya/config.yaml
   ```
   ```yaml
   project_name: "Physics Problems Collection"
   default_subject: "physics"
   auto_generate_derived: true
   git_workflow:
     auto_commit: false  # Manual control over commits
     default_branch: "main"
   ```

### Daily Workflow

#### Creating New Problems

1. **Prepare source materials:**
   ```bash
   # Place images or LaTeX files in a staging directory
   mkdir staging
   cp ~/Desktop/problem_images/*.png staging/
   ```

2. **Ingest problems:**
   ```bash
   # Ingest with LaTeX generation
   maya local ingest --recursive --generate-latex --subject physics
   
   # Review what was created
   maya local status
   ```

3. **Edit and refine problems:**
   ```bash
   # Edit the LaTeX content
   vim canonical/phy_001/problem.tex
   
   # Update metadata
   vim canonical/phy_001/metadata.yaml
   ```

4. **Generate derived problems:**
   ```bash
   # Create MCQ version
   maya local derive phy_001 --to-type mcq_single --use-llm
   
   # Create integer type version
   maya local derive phy_001 --to-type integer_type --generate-latex
   ```

5. **Create variants:**
   ```bash
   # Generate numerical variants
   maya local variant phy_001 --strategy numerical --count 5 --use-llm
   
   # Generate contextual variants
   maya local variant phy_001 --strategy contextual --count 3
   ```

#### Review and Commit Cycle

1. **Review changes:**
   ```bash
   # Check what's been modified
   maya local status --verbose
   
   # Review specific changes
   maya local diff phy_001
   ```

2. **Commit your work:**
   ```bash
   # Commit with validation
   maya local commit --validate "Add thermodynamics problem set"
   ```

3. **Sync with remote:**
   ```bash
   # Push to GitHub/remote
   maya local sync
   ```

#### Weekly Maintenance

1. **Review problem quality:**
   ```bash
   # Check recent history
   maya local log --limit 20 --oneline
   
   # Review specific problems
   maya local diff --branch main~7  # Compare with week ago
   ```

2. **Backup and organize:**
   ```bash
   # Ensure everything is synced
   maya local sync
   
   # Tag weekly releases
   git tag -a v2024.01.15 -m "Weekly problem set release"
   git push origin v2024.01.15
   ```

---

## Team Collaboration Workflow

**Use Case:** Multiple teachers or content creators working together on a shared problem repository.

### Team Setup

1. **Repository owner initializes:**
   ```bash
   mkdir team-problems
   cd team-problems
   maya local init --remote-url https://github.com/school/team-problems.git
   
   # Create initial structure and push
   maya local commit "Initial repository setup"
   maya local sync
   ```

2. **Team members clone:**
   ```bash
   git clone https://github.com/school/team-problems.git
   cd team-problems
   
   # Verify Maya setup
   maya local status
   ```

### Collaborative Development

#### Feature Branch Workflow

1. **Create feature branch for new problem set:**
   ```bash
   # Create branch for new topic
   maya local branch --create --checkout feature/quantum-mechanics
   ```

2. **Work on problems:**
   ```bash
   # Ingest and create problems
   maya local ingest --generate-latex --subject physics
   maya local derive phy_qm_001 --to-type mcq_single --use-llm
   
   # Commit frequently
   maya local commit "Add quantum mechanics basics"
   ```

3. **Push feature branch:**
   ```bash
   # Push feature branch for collaboration
   git push -u origin feature/quantum-mechanics
   ```

4. **Collaborate on the branch:**
   ```bash
   # Other team members can checkout and contribute
   maya local branch --checkout feature/quantum-mechanics
   
   # Pull latest changes
   maya local sync --pull-only
   
   # Add their contributions
   maya local variant phy_qm_001 --strategy contextual --count 3
   maya local commit "Add contextual variants for quantum problems"
   ```

#### Review and Merge Process

1. **Create pull request:**
   - Use GitHub/GitLab interface to create PR from feature branch
   - Add reviewers and description
   - Include problem statistics and changes

2. **Review process:**
   ```bash
   # Reviewers checkout the branch
   maya local branch --checkout feature/quantum-mechanics
   
   # Review changes
   maya local diff main
   maya local log --oneline
   
   # Test problem generation
   maya local derive phy_qm_001 --to-type integer_type --generate-latex
   ```

3. **Merge approved changes:**
   ```bash
   # Switch to main branch
   maya local branch --checkout main
   
   # Merge feature branch
   maya local merge feature/quantum-mechanics
   
   # Push merged changes
   maya local sync
   
   # Clean up feature branch
   maya local branch --delete feature/quantum-mechanics
   ```

### Conflict Resolution

When multiple people edit the same problems:

1. **Detect conflicts:**
   ```bash
   # Pull latest changes
   maya local sync --pull-only
   
   # If conflicts occur
   ⚠️ Merge conflicts detected in LaTeX files
   ```

2. **Resolve conflicts:**
   ```bash
   # Use Maya's conflict resolution
   maya local merge --resolve-conflicts main
   
   # Or manually resolve
   vim canonical/phy_001/problem.tex  # Edit conflicted file
   
   # Mark as resolved
   git add canonical/phy_001/problem.tex
   maya local commit "Resolve merge conflict in phy_001"
   ```

---

## Educational Institution Workflow

**Use Case:** Large educational institution with multiple departments and standardized processes.

### Institutional Setup

1. **Create organization structure:**
   ```bash
   # Main repository for approved problems
   mkdir institution-problems
   cd institution-problems
   maya local init --remote-url https://github.com/institution/problems.git
   
   # Configure for institutional use
   ```

2. **Department-specific configuration:**
   ```yaml
   # .maya/config.yaml
   project_name: "Institution Problem Bank"
   default_subject: "physics"
   
   git_workflow:
     default_branch: "main"
     draft_branch: "draft"
     review_branch: "review"
     auto_commit: false
   
   validation:
     latex_syntax: true
     metadata_schema: true
     problem_relationships: true
     require_review: true
   
   quality_control:
     min_reviewers: 2
     require_solution: true
     difficulty_validation: true
   ```

### Content Creation Pipeline

#### Phase 1: Draft Creation

1. **Faculty creates drafts:**
   ```bash
   # Work on draft branch
   maya local branch --checkout draft
   
   # Create problems
   maya local ingest --generate-latex --subject mathematics
   maya local derive math_001 --to-type mcq_single --use-llm
   
   # Commit to draft
   maya local commit "Draft: Linear algebra problem set"
   ```

#### Phase 2: Internal Review

1. **Move to review branch:**
   ```bash
   # Create review branch from draft
   maya local branch --create review/linear-algebra
   maya local branch --checkout review/linear-algebra
   
   # Cherry-pick specific commits from draft
   git cherry-pick <commit-hash>
   
   # Push for review
   git push -u origin review/linear-algebra
   ```

2. **Review process:**
   ```bash
   # Reviewers check out review branch
   maya local branch --checkout review/linear-algebra
   
   # Comprehensive review
   maya local status --verbose
   maya local diff main
   
   # Test all derived problems
   for problem in $(ls canonical/); do
     maya local derive $problem --to-type mcq_single --generate-latex
   done
   ```

#### Phase 3: Quality Assurance

1. **Automated validation:**
   ```bash
   # Run comprehensive validation
   maya local commit --validate "QA: Validate linear algebra set"
   
   # Performance testing
   maya local status --performance-check
   ```

2. **Manual quality checks:**
   - LaTeX compilation testing
   - Mathematical accuracy review
   - Difficulty level assessment
   - Metadata completeness

#### Phase 4: Production Release

1. **Merge to main:**
   ```bash
   maya local branch --checkout main
   maya local merge review/linear-algebra
   
   # Tag release
   git tag -a v2024.spring.1 -m "Spring 2024 Release 1"
   
   # Deploy
   maya local sync
   git push origin v2024.spring.1
   ```

### Semester Management

#### Beginning of Semester

1. **Create semester branch:**
   ```bash
   maya local branch --create semester/2024-spring
   maya local branch --checkout semester/2024-spring
   ```

2. **Plan problem sets:**
   ```bash
   # Create planning document
   echo "# Spring 2024 Problem Plan" > SEMESTER_PLAN.md
   
   # Track in Git
   git add SEMESTER_PLAN.md
   maya local commit "Plan: Spring 2024 semester outline"
   ```

#### During Semester

1. **Weekly problem releases:**
   ```bash
   # Create weekly branches
   maya local branch --create week/2024-spring-01
   
   # Add problems for the week
   maya local ingest --subject physics --auto-commit
   
   # Merge to semester branch
   maya local branch --checkout semester/2024-spring
   maya local merge week/2024-spring-01
   ```

#### End of Semester

1. **Archive semester work:**
   ```bash
   # Final semester commit
   maya local commit "Complete: Spring 2024 semester"
   
   # Create archive tag
   git tag -a archive/2024-spring -m "Spring 2024 Archive"
   
   # Merge to main for permanent storage
   maya local branch --checkout main
   maya local merge semester/2024-spring
   ```

---

## Problem Review and Quality Control

**Use Case:** Systematic review process for ensuring problem quality and consistency.

### Review Workflow Setup

1. **Configure review branches:**
   ```yaml
   # .maya/config.yaml
   git_workflow:
     review_required: true
     min_reviewers: 2
     auto_merge: false
   
   review_criteria:
     latex_compilation: true
     solution_accuracy: true
     difficulty_appropriate: true
     metadata_complete: true
   ```

### Review Process

#### Automated Pre-Review

1. **Validation checks:**
   ```bash
   # Before submitting for review
   maya local commit --validate "Pre-review: Thermodynamics set"
   
   # Automated checks include:
   # - LaTeX syntax validation
   # - Metadata schema compliance
   # - Problem relationship integrity
   # - Asset file existence
   ```

#### Human Review Process

1. **Assign reviewers:**
   ```bash
   # Create review branch
   maya local branch --create review/thermodynamics-set
   
   # Push for review (triggers notifications)
   git push -u origin review/thermodynamics-set
   ```

2. **Reviewer workflow:**
   ```bash
   # Checkout review branch
   maya local branch --checkout review/thermodynamics-set
   
   # Review each problem
   maya local diff main canonical/thermo_001/
   
   # Test problem generation
   maya local derive thermo_001 --to-type mcq_single --generate-latex
   maya local variant thermo_001 --strategy numerical --count 2
   
   # Add review comments
   echo "Review: Problem difficulty appropriate" >> canonical/thermo_001/REVIEW.md
   ```

3. **Review feedback:**
   ```bash
   # Commit review feedback
   maya local commit "Review: Add feedback for thermodynamics set"
   
   # Request changes if needed
   git push origin review/thermodynamics-set
   ```

#### Addressing Review Feedback

1. **Author addresses feedback:**
   ```bash
   # Make requested changes
   vim canonical/thermo_001/problem.tex
   vim canonical/thermo_001/metadata.yaml
   
   # Commit fixes
   maya local commit "Fix: Address review feedback for thermo_001"
   ```

2. **Re-review process:**
   ```bash
   # Reviewers check fixes
   maya local diff HEAD~1
   
   # Approve if satisfied
   maya local commit "Approve: Thermodynamics set ready for merge"
   ```

### Quality Metrics

#### Problem Quality Checklist

- [ ] LaTeX compiles without errors
- [ ] Mathematical notation is correct
- [ ] Solution is accurate and complete
- [ ] Difficulty level is appropriate
- [ ] Metadata is complete and accurate
- [ ] Assets are properly referenced
- [ ] Problem relationships are correct

#### Automated Quality Checks

```bash
# Run comprehensive quality check
maya local validate --comprehensive

# Checks include:
# - LaTeX compilation
# - Metadata schema validation
# - Problem relationship integrity
# - Asset file validation
# - Difficulty level consistency
# - Tag standardization
```

---

## Web Deployment Workflow

**Use Case:** Deploying Maya problems to web platforms for student access.

### Static Site Deployment

#### GitHub Pages Setup

1. **Configure for GitHub Pages:**
   ```bash
   # Create gh-pages branch
   maya local branch --create gh-pages
   maya local branch --checkout gh-pages
   
   # Configure for static site generation
   mkdir _site
   echo "# Maya Problems Website" > _site/index.md
   ```

2. **Generate static site:**
   ```bash
   # Use Maya's web generation
   maya web generate --output _site --format html
   
   # Commit generated site
   git add _site/
   maya local commit "Deploy: Generate static site"
   
   # Push to GitHub Pages
   git push origin gh-pages
   ```

#### Custom Domain Setup

1. **Configure custom domain:**
   ```bash
   # Add CNAME file
   echo "problems.myschool.edu" > _site/CNAME
   
   # Update configuration
   vim .maya/config.yaml
   ```
   ```yaml
   web_deployment:
     domain: "problems.myschool.edu"
     base_url: "https://problems.myschool.edu"
     enable_search: true
     enable_api: true
   ```

### API Deployment

#### REST API Setup

1. **Configure API endpoints:**
   ```yaml
   # .maya/config.yaml
   api:
     enable: true
     base_path: "/api/v1"
     endpoints:
       - problems
       - subjects
       - search
       - relationships
   ```

2. **Deploy API:**
   ```bash
   # Generate API configuration
   maya api generate --output api/
   
   # Deploy to cloud platform
   maya deploy --platform vercel --api-only
   ```

### Continuous Deployment

#### GitHub Actions Setup

1. **Create deployment workflow:**
   ```yaml
   # .github/workflows/deploy.yml
   name: Deploy Maya Problems
   
   on:
     push:
       branches: [ main ]
   
   jobs:
     deploy:
       runs-on: ubuntu-latest
       steps:
         - uses: actions/checkout@v2
         
         - name: Setup Maya
           run: pip install maya-cli
           
         - name: Generate site
           run: maya web generate --output _site
           
         - name: Deploy to GitHub Pages
           uses: peaceiris/actions-gh-pages@v3
           with:
             github_token: ${{ secrets.GITHUB_TOKEN }}
             publish_dir: ./_site
   ```

2. **Configure secrets and variables:**
   - Add API keys for LLM services
   - Configure deployment credentials
   - Set up domain verification

### Content Delivery Network (CDN)

#### Asset Optimization

1. **Optimize images:**
   ```bash
   # Compress images before deployment
   maya optimize --images --quality 85
   
   # Generate multiple formats
   maya optimize --images --formats webp,png,jpg
   ```

2. **LaTeX rendering:**
   ```bash
   # Pre-render LaTeX to images
   maya render --latex-to-svg --output assets/rendered/
   
   # Generate MathJax-compatible output
   maya render --mathjax --output assets/math/
   ```

---

## Large-Scale Problem Management

**Use Case:** Managing thousands of problems across multiple subjects and years.

### Repository Architecture

#### Monorepo vs Multi-repo Strategy

**Monorepo Approach:**
```bash
# Single large repository
institution-problems/
├── subjects/
│   ├── physics/
│   ├── mathematics/
│   ├── chemistry/
│   └── biology/
├── years/
│   ├── 2024/
│   ├── 2023/
│   └── 2022/
└── shared/
    ├── templates/
    └── assets/
```

**Multi-repo Approach:**
```bash
# Separate repositories per subject
physics-problems/
mathematics-problems/
chemistry-problems/
biology-problems/

# Shared repository for common resources
shared-resources/
```

### Performance Optimization

#### Git LFS Configuration

1. **Configure large file handling:**
   ```bash
   # Initialize Git LFS
   git lfs install
   
   # Track large files
   git lfs track "*.png"
   git lfs track "*.jpg"
   git lfs track "*.pdf"
   git lfs track "assets/**"
   
   # Commit LFS configuration
   git add .gitattributes
   maya local commit "Configure Git LFS for large files"
   ```

#### Sparse Checkout

1. **Configure selective checkout:**
   ```bash
   # Enable sparse checkout
   git config core.sparseCheckout true
   
   # Define sparse checkout patterns
   echo "subjects/physics/*" > .git/info/sparse-checkout
   echo "shared/templates/*" >> .git/info/sparse-checkout
   
   # Apply sparse checkout
   git read-tree -m -u HEAD
   ```

### Batch Operations

#### Bulk Problem Processing

1. **Batch ingestion:**
   ```bash
   # Process multiple directories
   for subject in physics mathematics chemistry; do
     cd subjects/$subject
     maya local ingest --recursive --subject $subject --auto-commit
     cd ../..
   done
   ```

2. **Batch derivation:**
   ```bash
   # Generate derived problems for all canonical problems
   maya local list --type canonical | while read problem_id; do
     maya local derive $problem_id --to-type mcq_single --use-llm
     maya local derive $problem_id --to-type integer_type
   done
   ```

3. **Batch variant generation:**
   ```bash
   # Generate variants for high-priority problems
   maya local list --tags priority | while read problem_id; do
     maya local variant $problem_id --strategy numerical --count 5
     maya local variant $problem_id --strategy contextual --count 3
   done
   ```

### Monitoring and Analytics

#### Repository Health Monitoring

1. **Performance metrics:**
   ```bash
   # Check repository size and performance
   maya local status --performance
   
   # Analyze problem distribution
   maya analytics --repository-stats
   
   # Check Git repository health
   git fsck --full
   git gc --aggressive
   ```

2. **Quality metrics:**
   ```bash
   # Validate all problems
   maya local validate --all --report quality_report.json
   
   # Check for broken relationships
   maya local validate --relationships
   
   # Analyze problem coverage
   maya analytics --coverage-report
   ```

---

## Migration and Backup Strategies

**Use Case:** Moving from legacy systems and ensuring data safety.

### Migration from SQLite

#### Pre-migration Assessment

1. **Analyze existing data:**
   ```bash
   # Export current database schema
   maya export --schema --output current_schema.sql
   
   # Count problems by type
   maya analytics --problem-counts
   
   # Identify potential issues
   maya validate --legacy-check
   ```

#### Migration Process

1. **Backup existing data:**
   ```bash
   # Create full backup
   cp -r .maya .maya.backup.$(date +%Y%m%d)
   
   # Export all problems
   maya export --all --format yaml --output migration_backup.yaml
   ```

2. **Initialize Git storage:**
   ```bash
   # Initialize Git alongside SQLite
   maya local init --git-only
   
   # Verify Git setup
   maya local status
   ```

3. **Migrate problems:**
   ```bash
   # Import problems to Git storage
   maya local import --from-yaml migration_backup.yaml
   
   # Verify migration
   maya local status --verbose
   maya local validate --all
   ```

4. **Parallel operation:**
   ```bash
   # Run both systems in parallel for verification
   maya local status  # Git-based
   maya status        # SQLite-based
   
   # Compare outputs
   diff <(maya local list) <(maya list)
   ```

5. **Complete migration:**
   ```bash
   # After verification, commit migrated data
   maya local commit "Complete migration from SQLite to Git"
   
   # Remove SQLite database
   rm .maya/local.db
   
   # Update configuration
   vim .maya/config.yaml  # Set storage_type: "git"
   ```

### Backup Strategies

#### Local Backups

1. **Automated local backups:**
   ```bash
   #!/bin/bash
   # backup_script.sh
   
   DATE=$(date +%Y%m%d_%H%M%S)
   BACKUP_DIR="backups/maya_backup_$DATE"
   
   # Create backup directory
   mkdir -p $BACKUP_DIR
   
   # Backup Git repository
   git bundle create $BACKUP_DIR/repository.bundle --all
   
   # Backup Maya configuration
   cp -r .maya $BACKUP_DIR/
   
   # Create backup manifest
   maya local status --verbose > $BACKUP_DIR/status.txt
   maya local log --oneline > $BACKUP_DIR/history.txt
   
   echo "Backup created: $BACKUP_DIR"
   ```

2. **Schedule regular backups:**
   ```bash
   # Add to crontab
   0 2 * * * cd /path/to/maya/project && ./backup_script.sh
   ```

#### Remote Backups

1. **Multiple remote repositories:**
   ```bash
   # Add multiple remotes for redundancy
   git remote add github https://github.com/user/problems.git
   git remote add gitlab https://gitlab.com/user/problems.git
   git remote add backup https://backup-server.com/user/problems.git
   
   # Push to all remotes
   git push --all github
   git push --all gitlab
   git push --all backup
   ```

2. **Cloud storage integration:**
   ```bash
   # Sync to cloud storage
   rclone sync . cloud-storage:maya-problems/ --exclude .git/
   
   # Or use cloud-specific tools
   aws s3 sync . s3://my-bucket/maya-problems/
   ```

### Disaster Recovery

#### Recovery Procedures

1. **From Git bundle:**
   ```bash
   # Clone from bundle backup
   git clone repository.bundle recovered-repository
   cd recovered-repository
   
   # Restore Maya configuration
   cp -r ../backup/.maya .
   
   # Verify recovery
   maya local status
   ```

2. **From remote repository:**
   ```bash
   # Clone from remote
   git clone https://github.com/user/problems.git recovered-problems
   cd recovered-problems
   
   # Verify Maya setup
   maya local status
   
   # If configuration is missing, reinitialize
   maya local init --git-only
   ```

3. **Partial recovery:**
   ```bash
   # Recover specific problems or time periods
   git log --oneline --since="2024-01-01"
   git checkout <commit-hash> -- canonical/specific_problem/
   
   # Recover from specific branch
   git checkout backup-branch -- subjects/physics/
   ```

### Data Integrity Verification

#### Regular Integrity Checks

1. **Automated verification:**
   ```bash
   #!/bin/bash
   # integrity_check.sh
   
   echo "Running Maya integrity check..."
   
   # Validate all problems
   maya local validate --all --strict
   
   # Check Git repository integrity
   git fsck --full --strict
   
   # Verify remote synchronization
   git fetch --all
   git status
   
   # Check for data corruption
   find . -name "*.yaml" -exec yaml-lint {} \;
   find . -name "*.tex" -exec latex-check {} \;
   
   echo "Integrity check complete"
   ```

2. **Checksum verification:**
   ```bash
   # Generate checksums for important files
   find canonical derived variants -type f -exec sha256sum {} \; > checksums.sha256
   
   # Verify checksums
   sha256sum -c checksums.sha256
   
   # Track checksums in Git
   git add checksums.sha256
   maya local commit "Update file checksums"
   ```

---

## Conclusion

These workflow guides provide comprehensive approaches for different Maya use cases. Each workflow can be adapted based on specific needs and organizational requirements. The key principles across all workflows are:

1. **Version Control**: Use Git's powerful versioning capabilities
2. **Collaboration**: Enable multiple contributors through branching strategies
3. **Quality Control**: Implement review processes and validation
4. **Automation**: Reduce manual work through scripting and CI/CD
5. **Backup**: Ensure data safety through multiple backup strategies
6. **Documentation**: Maintain clear documentation and change logs

For additional help with any workflow, consult the CLI documentation or reach out to the Maya community.