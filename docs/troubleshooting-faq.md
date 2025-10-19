# Maya Git-Based Workflow: Troubleshooting & FAQ

## Table of Contents

1. [Common Issues](#common-issues)
2. [Git-Related Problems](#git-related-problems)
3. [LaTeX and Content Issues](#latex-and-content-issues)
4. [Performance Problems](#performance-problems)
5. [Collaboration Issues](#collaboration-issues)
6. [Configuration Problems](#configuration-problems)
7. [Frequently Asked Questions](#frequently-asked-questions)
8. [Error Messages Reference](#error-messages-reference)
9. [Recovery Procedures](#recovery-procedures)
10. [Getting Help](#getting-help)

---

## Common Issues

### Issue: "Not a Git repository" Error

**Symptoms:**
```bash
❌ Not a Git repository. Run 'maya local init' to initialize Git storage.
```

**Causes:**
- Working in wrong directory
- Git repository not initialized
- `.git` directory corrupted or missing

**Solutions:**
```bash
# Check current directory
pwd
ls -la .git

# If no .git directory exists, initialize
maya local init

# If in wrong directory, navigate to correct location
cd /path/to/your/maya/project
maya local status
```

### Issue: Maya Commands Not Working

**Symptoms:**
```bash
maya: command not found
```

**Solutions:**
```bash
# Check if Maya is installed
which maya
pip list | grep maya

# Install Maya if missing
pip install maya-cli

# Check PATH configuration
echo $PATH

# Reinstall if corrupted
pip uninstall maya-cli
pip install maya-cli
```

### Issue: Permission Denied Errors

**Symptoms:**
```bash
❌ Permission denied when accessing Git repository
fatal: could not create work tree dir 'project': Permission denied
```

**Solutions:**
```bash
# Check directory permissions
ls -la
ls -la .git

# Fix permissions
chmod -R 755 .
chmod -R 755 .git

# Check ownership
ls -la
sudo chown -R $USER:$USER .

# For macOS/Linux, check if directory is in protected location
pwd  # Avoid system directories like /System, /usr, etc.
```

---

## Git-Related Problems

### Issue: Merge Conflicts in LaTeX Files

**Symptoms:**
```bash
⚠️ Merge conflicts detected in LaTeX files
Auto-merging canonical/phy_001/problem.tex
CONFLICT (content): Merge conflict in canonical/phy_001/problem.tex
```

**Solutions:**

**Option 1: Use Maya's conflict resolution:**
```bash
maya local merge --resolve-conflicts main
```

**Option 2: Manual resolution:**
```bash
# Edit the conflicted file
vim canonical/phy_001/problem.tex

# Look for conflict markers:
# <<<<<<< HEAD
# Your changes
# =======
# Their changes
# >>>>>>> branch-name

# Choose the correct version or combine both
# Remove conflict markers

# Mark as resolved
git add canonical/phy_001/problem.tex
maya local commit "Resolve merge conflict in phy_001"
```

**Option 3: Use specialized LaTeX diff tools:**
```bash
# Install latexdiff
# macOS: brew install latexdiff
# Ubuntu: sudo apt-get install latexdiff

# Compare versions
latexdiff old_version.tex new_version.tex > diff.tex

# Use the diff to understand changes and resolve manually
```

### Issue: Large Files Causing Git Issues

**Symptoms:**
```bash
⚠️ Large binary files detected. Consider using Git LFS.
remote: error: File assets/large_diagram.png is 156.78 MB; this exceeds GitHub's file size limit of 100.00 MB
```

**Solutions:**

**Enable Git LFS:**
```bash
# Install Git LFS (if not already installed)
# macOS: brew install git-lfs
# Ubuntu: sudo apt-get install git-lfs

# Initialize Git LFS
git lfs install

# Track large file types
git lfs track "*.png"
git lfs track "*.jpg"
git lfs track "*.pdf"
git lfs track "assets/**"

# Add .gitattributes
git add .gitattributes
maya local commit "Configure Git LFS for large files"

# Re-add large files
git rm --cached assets/large_diagram.png
git add assets/large_diagram.png
maya local commit "Move large files to Git LFS"
```

**Alternative: Compress or remove large files:**
```bash
# Compress images
maya optimize --images --quality 85

# Remove large files from history (use carefully!)
git filter-branch --force --index-filter \
  'git rm --cached --ignore-unmatch assets/large_diagram.png' \
  --prune-empty --tag-name-filter cat -- --all
```

### Issue: Remote Push/Pull Failures

**Symptoms:**
```bash
❌ Failed to push to remote repository
fatal: Authentication failed for 'https://github.com/user/repo.git'
```

**Solutions:**

**Authentication issues:**
```bash
# Check remote URL
git remote -v

# Update remote URL with token (GitHub)
git remote set-url origin https://TOKEN@github.com/user/repo.git

# Or use SSH
git remote set-url origin git@github.com:user/repo.git

# Test connection
git remote show origin
```

**Network issues:**
```bash
# Check network connectivity
ping github.com

# Try different remote
git remote add backup https://gitlab.com/user/repo.git
git push backup main

# Use different protocol
git remote set-url origin git@github.com:user/repo.git
```

---

## LaTeX and Content Issues

### Issue: LaTeX Compilation Errors

**Symptoms:**
```bash
❌ LaTeX compilation failed for problem phy_001
! Undefined control sequence.
l.15 \invalidcommand
```

**Solutions:**

**Check LaTeX syntax:**
```bash
# Validate specific problem
maya local validate --latex-only phy_001

# Validate all problems
maya local validate --latex-only

# Check LaTeX installation
latex --version
pdflatex --version
```

**Common LaTeX fixes:**
```bash
# Missing packages
# Add to problem.tex:
\usepackage{amsmath}
\usepackage{amsfonts}
\usepackage{siunitx}

# Invalid commands
# Check for typos in LaTeX commands
# Ensure proper escaping: \$ \% \& \# \_ \{ \}

# Encoding issues
# Ensure UTF-8 encoding
file canonical/phy_001/problem.tex
# Should show: UTF-8 Unicode text
```

**Test LaTeX compilation manually:**
```bash
cd canonical/phy_001/
pdflatex problem.tex
# Check for errors in output
```

### Issue: Metadata Validation Errors

**Symptoms:**
```bash
❌ Metadata validation failed for phy_001
Invalid subject: 'PHYSIC' (should be 'PHYSICS')
Missing required field: 'difficulty'
```

**Solutions:**

**Fix metadata format:**
```bash
# Edit metadata file
vim canonical/phy_001/metadata.yaml

# Check required fields:
problem_id: phy_001
subject: PHYSICS  # Must be: PHYSICS, MATHEMATICS, CHEMISTRY, BIOLOGY
difficulty: 2     # Must be 1-5
tags: ["calculation", "mechanics"]  # Must be array
```

**Validate metadata:**
```bash
# Check specific problem
maya local validate --metadata-only phy_001

# Auto-fix common issues
maya local validate --metadata-only --fix-auto

# Check schema
maya local validate --schema
```

### Issue: Problem Relationships Broken

**Symptoms:**
```bash
❌ Relationship validation failed
Derived problem phy_001_mcq_single references non-existent parent phy_001
```

**Solutions:**

**Check parent.yaml files:**
```bash
# Verify parent exists
ls canonical/phy_001/

# Check parent.yaml content
cat derived/phy_001_mcq_single/parent.yaml

# Fix parent reference
vim derived/phy_001_mcq_single/parent.yaml
# Ensure parent_id matches existing canonical problem
```

**Rebuild relationships:**
```bash
# Scan and rebuild relationship index
maya local validate --relationships --rebuild

# Remove orphaned problems
maya local validate --relationships --clean-orphans
```

---

## Performance Problems

### Issue: Slow Git Operations

**Symptoms:**
- Git commands taking very long time
- Large repository size
- Slow cloning/fetching

**Solutions:**

**Repository optimization:**
```bash
# Clean up repository
git gc --aggressive --prune=now

# Check repository size
du -sh .git
git count-objects -vH

# Optimize for large repositories
git config core.preloadindex true
git config core.fscache true
git config gc.auto 256
```

**Use sparse checkout:**
```bash
# Enable sparse checkout
git config core.sparseCheckout true

# Define what to checkout
echo "canonical/*" > .git/info/sparse-checkout
echo "derived/phy_*" >> .git/info/sparse-checkout

# Apply sparse checkout
git read-tree -m -u HEAD
```

**Enable Git LFS for better performance:**
```bash
git lfs install
git lfs track "*.png" "*.jpg" "*.pdf"
git add .gitattributes
maya local commit "Enable Git LFS"
```

### Issue: Maya Commands Running Slowly

**Symptoms:**
- `maya local status` takes long time
- Problem generation is slow
- Validation takes too long

**Solutions:**

**Enable caching:**
```bash
# Edit .maya/config.yaml
vim .maya/config.yaml

# Add performance settings:
performance:
  enable_cache: true
  cache_problems: true
  parallel_processing: true
  max_workers: 4
```

**Optimize problem indexing:**
```bash
# Rebuild problem index
maya local index --rebuild

# Clean up temporary files
maya local clean --temp-files

# Check for corrupted cache
rm -rf .maya/cache/
maya local status  # Will rebuild cache
```

---

## Collaboration Issues

### Issue: Team Members Can't Access Repository

**Symptoms:**
```bash
fatal: repository 'https://github.com/team/problems.git' not found
Permission denied (publickey)
```

**Solutions:**

**Check repository permissions:**
```bash
# Verify repository URL
git remote -v

# Check if repository exists and is accessible
curl -I https://github.com/team/problems.git

# For private repositories, ensure team members have access
# Add collaborators in GitHub/GitLab settings
```

**SSH key issues:**
```bash
# Generate SSH key if needed
ssh-keygen -t ed25519 -C "your_email@example.com"

# Add to SSH agent
ssh-add ~/.ssh/id_ed25519

# Test SSH connection
ssh -T git@github.com

# Add public key to GitHub/GitLab account
cat ~/.ssh/id_ed25519.pub
```

### Issue: Conflicting Work Between Team Members

**Symptoms:**
- Frequent merge conflicts
- Overwriting each other's work
- Inconsistent problem formats

**Solutions:**

**Establish workflow guidelines:**
```bash
# Create team workflow document
cat > TEAM_WORKFLOW.md << 'EOF'
# Team Workflow Guidelines

## Branch Strategy
- main: Production-ready problems
- feature/*: New problem development
- review/*: Problems under review

## Before Starting Work
1. git pull origin main
2. maya local branch --create feature/your-topic
3. Work on your feature branch

## Before Committing
1. maya local validate --all
2. maya local status --verbose
3. Write descriptive commit messages

## Collaboration Rules
- One person per problem at a time
- Use feature branches for all changes
- Require review before merging to main
- Communicate in team chat about work
EOF
```

**Use branch protection:**
```bash
# In GitHub/GitLab, enable branch protection for main:
# - Require pull request reviews
# - Require status checks to pass
# - Restrict pushes to main branch
```

---

## Configuration Problems

### Issue: Maya Configuration Not Loading

**Symptoms:**
```bash
⚠️ Configuration file not found or invalid
Using default settings
```

**Solutions:**

**Check configuration file:**
```bash
# Verify config exists
ls -la .maya/config.yaml

# Check syntax
yaml-lint .maya/config.yaml

# Recreate if missing
maya local init --reconfigure
```

**Fix common configuration errors:**
```bash
# Edit configuration
vim .maya/config.yaml

# Common fixes:
# - Use spaces, not tabs for indentation
# - Quote string values with special characters
# - Ensure proper YAML structure
# - Check for trailing spaces

# Example valid configuration:
project_name: "My Problems"
storage_type: "git"
default_subject: "physics"
```

### Issue: Template Loading Errors

**Symptoms:**
```bash
❌ Template 'physics_standard' not found
Using default template
```

**Solutions:**

**Check template configuration:**
```bash
# List available templates
ls .maya/templates/

# Check template configuration
grep -A 5 "templates:" .maya/config.yaml

# Create missing template
mkdir -p .maya/templates/
cp examples/templates/physics_standard.tex .maya/templates/
```

---

## Frequently Asked Questions

### Q: Can I use Maya without Git?

**A:** Yes, Maya supports both SQLite and Git-based storage. However, Git-based storage is recommended for collaboration and version control benefits.

```bash
# Initialize with SQLite (legacy)
maya init --database sqlite

# Initialize with Git (recommended)
maya local init
```

### Q: How do I migrate from SQLite to Git storage?

**A:** Use the migration workflow:

```bash
# 1. Backup existing data
cp -r .maya .maya.backup

# 2. Export current problems
maya export --all --format yaml --output backup.yaml

# 3. Initialize Git storage
maya local init --git-only

# 4. Import problems
maya local import --from-yaml backup.yaml

# 5. Verify migration
maya local status --verbose
```

### Q: Can I edit LaTeX files directly?

**A:** Yes! That's one of the main benefits of Git-based storage.

```bash
# Edit any LaTeX file directly
vim canonical/phy_001/problem.tex

# Maya will detect changes
maya local status

# Commit your changes
maya local commit "Update problem statement"
```

### Q: How do I handle large image files?

**A:** Use Git LFS for optimal performance:

```bash
# Enable Git LFS
git lfs install
git lfs track "*.png" "*.jpg" "*.pdf"

# Add existing large files
git add .gitattributes
git add assets/
maya local commit "Enable Git LFS for images"
```

### Q: Can I use Maya with GitHub/GitLab?

**A:** Absolutely! Maya is designed to work seamlessly with Git hosting platforms:

```bash
# Initialize with remote
maya local init --remote-url https://github.com/user/problems.git

# Sync with remote
maya local sync

# Use GitHub/GitLab features like issues, pull requests, etc.
```

### Q: How do I set up automated testing?

**A:** Create GitHub Actions or GitLab CI workflows:

```yaml
# .github/workflows/validate.yml
name: Validate Problems
on: [push, pull_request]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Setup Maya
        run: pip install maya-cli
      - name: Validate
        run: maya local validate --all --strict
```

### Q: What's the difference between derived problems and variants?

**A:** 
- **Derived problems**: Different question types (MCQ, integer, subjective) from the same source
- **Variants**: Same question type with different parameters (numerical, contextual, conceptual changes)

```bash
# Create derived problem (different type)
maya local derive phy_001 --to-type mcq_single

# Create variant (same type, different parameters)
maya local variant phy_001 --strategy numerical --count 3
```

### Q: How do I customize LaTeX templates?

**A:** Edit templates in `.maya/templates/`:

```bash
# Copy default template
cp .maya/templates/default.tex .maya/templates/custom.tex

# Edit template
vim .maya/templates/custom.tex

# Update configuration
vim .maya/config.yaml
# Set: latex_template: "custom"
```

### Q: Can I use Maya offline?

**A:** Yes, most Maya operations work offline:

- Problem creation and editing
- LaTeX generation
- Local validation
- Git operations (commit, branch, etc.)

Only these require internet:
- AI-powered problem generation (`--use-llm`)
- Remote synchronization (`maya local sync`)
- Package updates

### Q: How do I backup my work?

**A:** Multiple backup strategies:

```bash
# 1. Git remotes (automatic)
maya local sync

# 2. Local backup
cp -r . ../backup-$(date +%Y%m%d)

# 3. Git bundle
git bundle create backup.bundle --all

# 4. Cloud sync
rclone sync . cloud:maya-backup/
```

---

## Error Messages Reference

### Git Errors

| Error | Meaning | Solution |
|-------|---------|----------|
| `fatal: not a git repository` | Not in Git directory | `cd` to correct directory or `maya local init` |
| `fatal: remote origin already exists` | Remote already configured | `git remote set-url origin <new-url>` |
| `error: failed to push some refs` | Push rejected | `git pull` first, then `git push` |
| `CONFLICT (content): Merge conflict` | Files have conflicts | Resolve conflicts manually |

### Maya Errors

| Error | Meaning | Solution |
|-------|---------|----------|
| `❌ Problem not found` | Problem ID doesn't exist | Check `maya local list` for valid IDs |
| `❌ LaTeX compilation failed` | LaTeX syntax error | Check LaTeX syntax and packages |
| `❌ Metadata validation failed` | Invalid metadata format | Fix YAML syntax and required fields |
| `⚠️ Large binary files detected` | Files too large for Git | Enable Git LFS |

### Configuration Errors

| Error | Meaning | Solution |
|-------|---------|----------|
| `Configuration file not found` | Missing `.maya/config.yaml` | Run `maya local init` |
| `Invalid YAML syntax` | Malformed config file | Fix YAML indentation and syntax |
| `Template not found` | Missing LaTeX template | Check template path in config |

---

## Recovery Procedures

### Corrupted Git Repository

```bash
# 1. Check repository integrity
git fsck --full

# 2. If corrupted, try repair
git gc --aggressive

# 3. If still broken, restore from backup
rm -rf .git
git clone backup.bundle .
```

### Lost Work (Uncommitted Changes)

```bash
# 1. Check Git stash
git stash list
git stash pop

# 2. Check reflog
git reflog
git checkout <commit-hash>

# 3. Check temporary files
ls .maya/temp/
```

### Broken Problem Relationships

```bash
# 1. Validate and identify issues
maya local validate --relationships --verbose

# 2. Rebuild relationship index
maya local validate --relationships --rebuild

# 3. Remove orphaned problems
maya local validate --relationships --clean-orphans
```

### Configuration Reset

```bash
# 1. Backup current config
cp .maya/config.yaml .maya/config.yaml.backup

# 2. Reset to defaults
rm .maya/config.yaml
maya local init --reconfigure

# 3. Restore custom settings
vim .maya/config.yaml
```

---

## Getting Help

### Self-Help Resources

1. **Command Help:**
   ```bash
   maya --help
   maya local --help
   maya local COMMAND --help
   ```

2. **Verbose Output:**
   ```bash
   maya local status --verbose
   maya local validate --all --verbose
   ```

3. **Documentation:**
   - CLI Commands: `docs/cli-git-commands.md`
   - Workflow Guides: `docs/workflow-guides.md`
   - Tutorials: `examples/tutorial-*.md`

### Community Support

1. **GitHub Issues:**
   - Bug reports: Use issue templates
   - Feature requests: Describe use case
   - Questions: Check existing issues first

2. **Discussion Forums:**
   - General questions
   - Best practices
   - Community examples

3. **Documentation:**
   - Official documentation
   - Community wiki
   - Video tutorials

### Professional Support

For institutional or enterprise users:
- Priority support channels
- Custom training sessions
- Implementation consulting
- Custom feature development

### Reporting Bugs

When reporting issues, include:

```bash
# System information
maya --version
git --version
python --version
uname -a

# Maya status
maya local status --verbose

# Error logs
maya local validate --all --verbose > debug.log 2>&1
```

**Bug Report Template:**
```markdown
## Bug Description
Brief description of the issue

## Steps to Reproduce
1. Step one
2. Step two
3. Step three

## Expected Behavior
What should happen

## Actual Behavior
What actually happens

## Environment
- Maya version: 
- Git version:
- OS:
- Python version:

## Additional Context
- Error logs
- Screenshots
- Configuration files
```

---

## Conclusion

This troubleshooting guide covers the most common issues encountered when using Maya's Git-based workflow. For issues not covered here:

1. Check the verbose output for more details
2. Search existing documentation and issues
3. Try the recovery procedures
4. Reach out to the community or support

Remember: Git-based storage provides excellent recovery options through version history, so most issues can be resolved without data loss.