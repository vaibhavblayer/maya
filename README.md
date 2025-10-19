# Maya - Git-Native Problem Management System

Maya is a comprehensive system for creating, managing, and deploying mathematical problems using Git-based workflows. It transforms traditional database-driven problem management into a Git-native experience that enables natural collaboration and deployment.

## 🚀 Quick Start

### Installation
```bash
# Clone the repository
git clone <repository-url>
cd maya

# Install dependencies
pip install -e .
```

### Initialize a Problem Repository
```bash
# Initialize a new Maya repository
maya local init

# Check status
maya local status
```

### Create Your First Problem
```bash
# Ingest a problem from LaTeX
maya local ingest problem.tex

# Generate derived problems
maya local derive phy_001 --type mcq_single

# Create variants
maya local variant phy_001 --count 3
```

## 🏗️ Architecture

Maya uses **Git as the primary storage system**, eliminating the need for databases while providing:

- **Version Control**: Full history of all problem changes
- **Collaboration**: Standard Git workflows (branches, pull requests, merges)
- **Deployment**: Static site generation directly from Git repositories
- **Backup**: Distributed storage through Git remotes

### Repository Structure
```
problem-repository/
├── .maya/                    # Configuration and templates
├── canonical/                # Original problems
│   └── phy_001/
│       ├── problem.tex      # LaTeX content
│       ├── metadata.yaml    # Problem metadata
│       └── solution.tex     # Solution
├── derived/                  # Generated variations
│   └── phy_001_mcq_single/
└── variants/                 # Problem variants
    └── phy_001_var_001/
```

## 📚 Key Features

### Problem Management
- **Canonical Problems**: Original problem content with metadata
- **Derived Problems**: AI-generated variations (MCQ, integer, subjective)
- **Variants**: Modified versions with different contexts or data
- **Relationships**: Automatic tracking of problem hierarchies

### Git Integration
- **Native Workflows**: Use standard Git commands alongside Maya
- **Branch Management**: Organize work using Git branches
- **Collaboration**: Team workflows through Git remotes
- **History**: Complete audit trail of all changes

### Web Deployment
- **Static Sites**: Generate websites from Git repositories
- **REST API**: Programmatic access to problem data
- **Mobile Support**: Responsive design for all devices
- **Hosting**: Deploy to GitHub Pages, GitLab Pages, or custom servers

### LaTeX Support
- **Template Generation**: Automatic LaTeX template creation
- **Editor Integration**: Vim and VSCode configurations
- **Live Preview**: Real-time LaTeX rendering
- **Asset Management**: Images, diagrams, and other resources

## 🛠️ Commands

### Repository Management
```bash
maya local init              # Initialize Maya repository
maya local status            # Show repository status
maya local commit            # Commit changes with Maya enhancements
maya local sync              # Sync with remote repositories
```

### Problem Operations
```bash
maya local ingest <file>     # Add new problems
maya local derive <id>       # Generate derived problems
maya local variant <id>      # Create problem variants
maya local list              # List all problems
```

### Web Deployment
```bash
maya web deploy              # Deploy to web
maya web serve               # Local development server
maya api start               # Start REST API server
```

### Analytics
```bash
maya analytics overview      # Repository statistics
maya analytics subjects     # Subject-wise breakdown
maya analytics topics       # Topic analysis
```

## 📖 Documentation

- **[Workflow Guides](docs/workflow-guides.md)**: Step-by-step workflows
- **[Git Commands](docs/cli-git-commands.md)**: Git integration details
- **[LaTeX Editing](docs/latex-editing-guide.md)**: LaTeX editing setup
- **[Web Deployment](docs/web-deployment-guide.md)**: Deployment instructions
- **[Analytics Guide](docs/analytics-guide.md)**: Analytics and reporting
- **[Troubleshooting](docs/troubleshooting-faq.md)**: Common issues and solutions

## 🎯 Benefits

### For Content Creators
- **Familiar Tools**: Use Git workflows you already know
- **LaTeX Focus**: Direct editing of mathematical content
- **Version Control**: Never lose work, track all changes
- **Collaboration**: Work with teams using standard Git practices

### For Developers
- **Simple Architecture**: No database setup or management
- **Git Integration**: Works with existing development tools
- **API Access**: Programmatic access to all problem data
- **Extensible**: Plugin architecture for custom features

### For Teams
- **Standard Workflows**: Pull requests, code reviews, branches
- **Conflict Resolution**: Git-based merge conflict handling
- **Access Control**: Repository-level permissions
- **Backup**: Distributed storage across team members

## 🚀 Advanced Features

### Performance Optimization
- **Git LFS**: Large file support for images and assets
- **Sparse Checkout**: Work with subsets of large repositories
- **Caching**: Intelligent caching for frequently accessed problems
- **Indexing**: Fast search across problem content

### Collaboration Tools
- **Git Hooks**: Automatic validation and formatting
- **PR Templates**: Standardized review processes
- **Conflict Resolution**: Tools for resolving LaTeX conflicts
- **Team Workflows**: Branch strategies and review processes

## 📊 System Status

✅ **Production Ready**: All core features implemented and tested  
✅ **Git-Native**: Complete migration from database to Git storage  
✅ **Web Deployment**: Full static site generation capabilities  
✅ **Team Collaboration**: Git-based workflows for teams  
✅ **Performance Optimized**: Efficient operations for large repositories  

## 🤝 Contributing

Maya uses Git-native development workflows:

1. **Fork** the repository
2. **Create** a feature branch
3. **Make** your changes
4. **Test** thoroughly
5. **Submit** a pull request

See our [development documentation](docs/) for detailed contribution guidelines.

## 📄 License

[License information to be added]

---

**Maya**: Transforming mathematical problem management through Git-native workflows.