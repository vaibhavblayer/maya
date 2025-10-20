# Maya Complete Workflow Guide

## 🎯 **Project Overview**

Maya is an AI-powered STEM problem management system that helps educators create, manage, and deploy educational content using Git-native workflows. It transforms images and LaTeX files into structured problem repositories with AI-powered classification, transcription, and variant generation.

## 🏗️ **Core Architecture**

```
Maya Project Structure:
├── 📁 canonical/          # Original problems
├── 📁 derived/           # AI-generated variants (MCQ, integer, etc.)
├── 📁 variants/          # Problem variations with different strategies
├── 📁 .maya/            # Configuration and templates
├── 📁 assets/           # Images, diagrams, resources
└── 📄 Git Repository    # Version control and collaboration
```

## 🚀 **Complete Command Reference**

### **1. SETUP & INITIALIZATION**

#### `maya local init` - Initialize Repository
```bash
maya local init                           # Initialize in current directory
maya local init --directory ./my-repo    # Initialize in specific directory
maya local init --remote-url <git-url>   # Initialize with remote Git repository
maya local init --git-only               # Git-only mode (no SQLite)
```

**What it does:**
- Creates Git repository
- Sets up Maya directory structure (canonical/, derived/, variants/)
- Creates .maya/config.yaml configuration
- Generates .gitignore and README.md
- Adds remote repository if specified
- Creates initial commit

**Output Structure:**
```
my-repo/
├── .git/                 # Git repository
├── .maya/
│   └── config.yaml      # Maya configuration
├── canonical/           # Original problems
├── derived/             # Generated variants
├── variants/            # Problem variations
├── .gitignore
└── README.md
```

#### `maya onboard` - Interactive Setup
```bash
maya onboard tutorial     # Interactive tutorial for new users
maya onboard cheatsheet   # Quick reference guide
maya onboard check        # Verify Maya setup
maya onboard migrate      # Migrate from SQLite to Git
```

**What it does:**
- Guides new users through Maya setup
- Provides interactive tutorials
- Validates installation and configuration
- Helps migrate from older versions

---

### **2. STATUS & MONITORING**

#### `maya status show` - Unified Status (NEW CONSOLIDATED)
```bash
maya status show                          # System status (default)
maya status show --mode git               # Git repository status
maya status show --mode smart             # Smart status with suggestions
maya status show --mode problems          # Maya problems only
maya status show --watch                  # Real-time monitoring
maya status show --detailed               # Detailed information
```

**What it shows:**
- Git repository status (branch, commits, changes)
- Problem counts (canonical, derived, variants)
- Recent activity and commit history
- Smart suggestions for next actions
- System performance metrics

#### `maya status pipeline` - Pipeline Status
```bash
maya status pipeline                      # Current pipeline status
```

#### `maya status export` - Export Status Data
```bash
maya status export report.json           # Export status to JSON
```

---

### **3. PROBLEM INGESTION**

#### `maya local ingest` - Git-Native Ingestion (RECOMMENDED)
```bash
maya local ingest                         # Scan current directory
maya local ingest --recursive             # Scan subdirectories
maya local ingest --generate-latex        # Generate LaTeX templates
maya local ingest --auto-commit           # Auto-commit ingested problems
maya local ingest --subject physics       # Set default subject
maya local ingest --image-pattern "*.png,*.jpg"  # Custom image patterns
maya local ingest --tex-pattern "*.tex"   # Custom LaTeX patterns
```

**What it does:**
- Scans directory for images and LaTeX files
- Creates problem records in Git repository
- Generates LaTeX templates for images
- Copies assets to problem directories
- Creates canonical problems with metadata
- Optionally commits changes to Git

**Example Workflow:**
```bash
# 1. Put your problem files in a directory
ls problems/
# problem1.png  problem2.tex  problem3.jpg

# 2. Ingest them into Maya
maya local ingest --recursive --generate-latex --auto-commit

# 3. Check what was created
maya status show --mode problems
```

#### `maya ingest` - AI-Powered Ingestion (DEPRECATED)
```bash
maya ingest image problem.png             # AI classify + transcribe image
maya ingest pair img.png solution.tex     # Process image + LaTeX pair
maya ingest tex document.tex              # Process LaTeX file
maya ingest batch --image-dir ./problems  # Batch process directory
```

**Advanced AI Features:**
- AI classification (subject, chapter, difficulty, type)
- Image-to-LaTeX transcription using LLM
- Interactive confirmation mode
- Automatic variant generation
- Rich progress reporting

---

### **4. PROBLEM GENERATION**

#### `maya local derive` - Create Problem Variants (RECOMMENDED)
```bash
maya local derive problem_id --to-type mcq_single     # Create MCQ version
maya local derive problem_id --to-type integer_type   # Create integer answer
maya local derive problem_id --to-type subjective_type # Create subjective
maya local derive problem_id --use-llm --model gpt-4  # Use AI generation
maya local derive problem_id --generate-latex         # Generate LaTeX template
maya local derive problem_id --auto-commit            # Auto-commit result
```

**Supported Types:**
- `mcq_single` - Multiple choice (single answer)
- `mcq_multi` - Multiple choice (multiple answers)
- `integer_type` - Integer answer problems
- `subjective_type` - Open-ended problems

#### `maya local variant` - Create Problem Variations
```bash
maya local variant problem_id --strategy numerical --count 3    # Numerical variations
maya local variant problem_id --strategy contextual --count 2   # Context variations
maya local variant problem_id --strategy conceptual --count 5   # Concept variations
maya local variant problem_id --use-llm --model gpt-4          # AI-generated variants
```

**Variation Strategies:**
- `numerical` - Change numbers/values
- `contextual` - Change problem context/scenario
- `conceptual` - Change underlying concepts

#### `maya generate` - Legacy Generation (DEPRECATED)
```bash
maya generate derived problem_id --to mcq_single     # DEPRECATED
maya generate batch prob1 prob2 --types mcq,integer  # DEPRECATED
```

---

### **5. GIT WORKFLOW MANAGEMENT**

#### `maya local commit` - Enhanced Git Commit
```bash
maya local commit                                     # Interactive commit
maya local commit -m "Add new physics problems"      # Commit with message
maya local commit --all                               # Commit all changes
maya local commit --files file1.tex file2.yaml      # Commit specific files
maya local commit --problem-id phy_001               # Commit specific problem
maya local commit --dry-run                          # Preview what would be committed
```

**Maya-Specific Features:**
- Tracks problem-related changes
- Generates intelligent commit messages
- Shows problem files in commit summary
- Updates Maya commit log

#### `maya local sync` - Git Remote Synchronization
```bash
maya local sync                                       # Auto-detect sync direction
maya local sync --push                               # Push to remote
maya local sync --pull                               # Pull from remote
maya local sync --remote origin --branch main        # Specific remote/branch
maya local sync --dry-run                            # Preview sync operations
maya local sync --force                              # Force sync (dangerous)
```

**Smart Sync Features:**
- Auto-detects ahead/behind status
- Handles merge conflicts gracefully
- Shows Maya-specific sync summary
- Tracks problem changes across commits

#### `maya local branch` - Git Branch Management
```bash
maya local branch --list                             # List all branches
maya local branch feature-new-problems --create     # Create new branch
maya local branch main --checkout                    # Switch to branch
maya local branch old-feature --delete              # Delete branch
maya local branch --workflow draft                  # Create workflow branch
maya local branch --merge feature-branch            # Merge branch
```

**Workflow Branches:**
- `draft` - Work-in-progress problems
- `review` - Problems ready for review
- `main` - Production-ready problems

#### `maya local log` - Enhanced Git History
```bash
maya local log                                       # Show commit history
maya local log --oneline                            # Compact format
maya local log --limit 10                           # Limit number of commits
maya local log --problem-id phy_001                 # History for specific problem
maya local log --author "John Doe"                  # Filter by author
```

#### `maya local diff` - Show Changes
```bash
maya local diff                                      # Show working directory changes
maya local diff HEAD~1                              # Compare with previous commit
maya local diff main..feature                       # Compare branches
maya local diff --problem-id phy_001                # Changes for specific problem
```

---

### **6. QUICK WORKFLOWS**

#### `maya quick` - Developer-Friendly Commands
```bash
maya quick status                                    # Smart status with suggestions
maya quick commit                                    # Smart commit with auto-message
maya quick commit -m "Custom message"               # Commit with message
maya quick push                                      # Quick push to remote
maya quick pull                                      # Quick pull from remote
maya quick sync                                      # Full sync (commit + pull + push)
maya quick add-problem --interactive                 # Interactive problem creation
maya quick derive problem_id --type mcq_single      # Quick derive problem
maya quick help                                     # Quick help guide
```

**Smart Features:**
- Auto-generates commit messages
- Provides actionable suggestions
- Handles common Git workflows
- Shows next-step recommendations

---

### **7. COLLABORATION**

#### `maya collaboration` - Team Collaboration
```bash
maya collaboration resolve-conflicts                 # Resolve merge conflicts
maya collaboration resolve-conflicts --auto          # Auto-resolve safe conflicts
maya collaboration setup-team --github              # Setup GitHub collaboration
maya collaboration validate-hooks                   # Validate Git hooks
maya collaboration team-status                      # Show team activity
maya collaboration sync-team                        # Sync with team changes
```

**Team Features:**
- Automated conflict resolution
- Git hooks for validation
- Team activity tracking
- Collaboration templates

---

### **8. LATEX EDITING**

#### `maya latex` - LaTeX Tools
```bash
maya latex validate problem.tex                     # Validate LaTeX syntax
maya latex edit problem.tex                         # Edit with configured editor
maya latex compile problem.tex                      # Compile to PDF
maya latex template --type canonical                 # Generate LaTeX template
maya latex template --type mcq_single               # Generate MCQ template
```

#### `maya lsp` - Language Server Protocol
```bash
maya lsp start                                       # Start LaTeX LSP server
maya lsp stop                                        # Stop LSP server
maya lsp status                                      # Check LSP status
```

---

### **9. WEB DEPLOYMENT**

#### `maya local deploy` - Deploy to Web
```bash
maya local deploy --platform github-pages           # Deploy to GitHub Pages
maya local deploy --platform netlify                # Deploy to Netlify
maya local deploy --platform vercel                 # Deploy to Vercel
maya local deploy --custom-domain example.com       # Custom domain
maya local deploy --preview                         # Preview deployment
```

#### `maya local serve` - Local Development Server
```bash
maya local serve                                     # Start local server
maya local serve --port 8080                        # Custom port
maya local serve --host 0.0.0.0                     # Bind to all interfaces
```

---

### **10. ANALYTICS & REPORTING**

#### `maya analytics` - Repository Analytics
```bash
maya analytics overview                              # Repository overview
maya analytics subjects                             # Subject distribution
maya analytics topics                              # Topic analysis
maya analytics difficulty                          # Difficulty distribution
maya analytics variants                             # Variant analysis
maya analytics --timeframe last-month              # Time-based analysis
maya analytics --export report.json                # Export analytics
```

---

### **11. TESTING & VALIDATION**

#### `maya test` - Centralized Testing
```bash
maya test unit                                       # Run unit tests
maya test integration                               # Run integration tests
maya test system                                    # Run system tests
maya test performance                               # Run performance tests
maya test coverage                                  # Generate coverage report
maya test discover                                  # Discover available tests
```

#### `maya local validate` - Repository Validation
```bash
maya local validate                                  # Validate repository
maya local validate --all                           # Validate all problems
maya local validate --problem-id phy_001            # Validate specific problem
maya local validate --fix                           # Auto-fix issues
```

---

### **12. PERFORMANCE & MONITORING**

#### `maya performance` - Performance Tools
```bash
maya performance benchmark                           # Run performance benchmarks
maya performance cache-stats                        # Show cache statistics
maya performance clear-cache                        # Clear all caches
maya performance monitor                            # Monitor system performance
maya performance metrics                            # Show performance metrics
maya performance slow-operations                    # Find slow operations
```

---

### **13. PIPELINE PROCESSING**

#### `maya pipeline` - Batch Processing
```bash
maya pipeline discover ./problems                   # Discover processable files
maya pipeline process ./problems                    # Process all files
maya pipeline resume                                # Resume interrupted processing
maya pipeline multimodal --image img.png --latex tex.tex  # Multimodal processing
```

---

### **14. CHAT INTERFACE**

#### `maya chat` - Conversational Interface
```bash
maya chat                                           # Start interactive chat
maya --chat-mode [any-command]                     # Enable chat mode globally
```

**Chat Features:**
- Natural language command interpretation
- Interactive problem creation
- Guided workflows
- Context-aware help

---

### **15. ADVANCED TOOLS**

#### `maya tool` - Manifest Tools
```bash
maya tool list                                      # List available tools
maya tool run <tool-name>                          # Run specific tool
```

#### `maya privilege` - Privileged Commands
```bash
maya privilege queue                                # Show privilege queue
maya privilege execute                             # Execute privileged commands
```

---

## 🔄 **Complete Workflow Examples**

### **Workflow 1: Starting a New Repository**
```bash
# 1. Initialize repository
maya local init --remote-url https://github.com/user/physics-problems.git

# 2. Add your problem files to the directory
cp ~/problems/*.png .
cp ~/problems/*.tex .

# 3. Ingest problems
maya local ingest --recursive --generate-latex --auto-commit

# 4. Check status
maya status show --mode smart

# 5. Create variants
maya local derive phy_001 --to-type mcq_single --use-llm --auto-commit
maya local variant phy_001 --strategy numerical --count 3 --auto-commit

# 6. Deploy to web
maya local deploy --platform github-pages
```

### **Workflow 2: Daily Problem Development**
```bash
# 1. Check what needs to be done
maya quick status

# 2. Create new problems
maya quick add-problem --interactive

# 3. Generate variants
maya quick derive problem_id --type mcq_single

# 4. Save work
maya quick commit

# 5. Sync with team
maya quick sync
```

### **Workflow 3: Team Collaboration**
```bash
# 1. Get latest changes
maya quick pull

# 2. Create feature branch
maya local branch feature-quantum-physics --create --checkout

# 3. Add problems
maya local ingest --subject physics --chapter "Quantum Mechanics"

# 4. Create variants
maya local derive qm_001 --to-type mcq_single --use-llm
maya local derive qm_001 --to-type integer_type --use-llm

# 5. Commit and push
maya local commit -m "Add quantum mechanics problems"
maya local sync --push

# 6. Merge back to main
maya local branch main --checkout
maya local branch --merge feature-quantum-physics
```

### **Workflow 4: Repository Analysis**
```bash
# 1. Get overview
maya analytics overview

# 2. Check problem distribution
maya analytics subjects --detailed
maya analytics difficulty --export difficulty-report.json

# 3. Validate repository
maya local validate --all

# 4. Performance check
maya performance benchmark
maya performance metrics --export performance-report.json
```

---

## 🎯 **Key Concepts**

### **Problem Types:**
- **Canonical**: Original problems (source of truth)
- **Derived**: AI-generated variants (MCQ, integer, subjective)
- **Variants**: Numerical/contextual variations of problems

### **Storage Architecture:**
- **Git-Native**: Everything stored in Git repository
- **File-Based**: YAML metadata + LaTeX content
- **Directory Structure**: Organized by problem type and ID

### **AI Integration:**
- **Classification**: Auto-detect subject, difficulty, type
- **Transcription**: Convert images to LaTeX
- **Generation**: Create problem variants
- **Validation**: Check problem quality

### **Collaboration Features:**
- **Git Workflows**: Standard Git operations with Maya enhancements
- **Conflict Resolution**: Smart merge conflict handling
- **Team Sync**: Coordinated team development
- **Deployment**: One-click web deployment

---

## 🚀 **Getting Started Quick Reference**

```bash
# Complete setup in 5 commands:
maya local init --remote-url <your-repo>          # 1. Initialize
maya local ingest --recursive --generate-latex    # 2. Add problems  
maya local derive problem_id --to-type mcq_single # 3. Create variants
maya quick commit                                  # 4. Save work
maya local deploy --platform github-pages         # 5. Deploy

# Daily workflow:
maya quick status    # Check what to do
maya quick sync      # Stay in sync with team
maya quick help      # Get help when needed
```

This comprehensive guide covers every command and workflow in the Maya system. Each command is designed to work together in a cohesive ecosystem for managing educational content with Git-native workflows and AI-powered assistance.