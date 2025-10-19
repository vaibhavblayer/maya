# Maya Web Deployment Guide

This guide explains how to deploy your Maya problem repository to various web platforms.

## Overview

Maya supports deploying your Git-based problem repository to:
- **GitHub Pages** - Free hosting for public repositories
- **GitLab Pages** - Free hosting with CI/CD integration
- **Static hosting** - Any web server or hosting platform

## Quick Start

### 1. Prepare Your Repository

Ensure your repository is properly set up:

```bash
# Initialize Maya repository with Git
maya local init --git-only

# Add some problems
maya local ingest --generate-latex

# Commit your work
maya local commit -m "Initial problems"
```

### 2. Deploy to GitHub Pages

```bash
# Deploy with automatic GitHub Actions setup
maya local deploy --platform github-pages

# Commit the workflow configuration
git add .github/workflows/deploy.yml .maya/deploy_config.yaml
git commit -m "Add GitHub Pages deployment"

# Push to GitHub
git push origin main
```

### 3. Deploy to GitLab Pages

```bash
# Deploy with automatic GitLab CI setup
maya local deploy --platform gitlab-pages

# Commit the CI configuration
git add .gitlab-ci.yml .maya/deploy_config.yaml
git commit -m "Add GitLab Pages deployment"

# Push to GitLab
git push origin main
```

### 4. Generate Static Site

```bash
# Generate static site for any hosting platform
maya local deploy --platform static --output ./public

# Serve locally for testing
python -m http.server 8000 --directory ./public
```

## Configuration

### Site Configuration

Create `.maya/web_config.yaml` to customize your site:

```yaml
site_title: "My Problem Repository"
description: "Mathematical problems for education"
theme: "default"
enable_api: true
enable_search: true
show_solutions: false
```

### GitHub Pages Configuration

For GitHub Pages, Maya automatically creates:
- `.github/workflows/deploy.yml` - GitHub Actions workflow
- `.maya/deploy_config.yaml` - Deployment settings

### GitLab Pages Configuration

For GitLab Pages, Maya automatically creates:
- `.gitlab-ci.yml` - GitLab CI configuration
- `.maya/deploy_config.yaml` - Deployment settings

## Advanced Features

### Custom Themes

Create custom templates in `.maya/web_templates/`:

```
.maya/
├── web_templates/
│   ├── base.html
│   ├── index.html
│   ├── problem.html
│   └── custom.css
└── web_config.yaml
```

### API Endpoints

When `enable_api: true`, your site includes JSON endpoints:

- `/api/problems.json` - List all problems
- `/api/problems/{id}.json` - Individual problem data
- `/api/subjects.json` - Available subjects
- `/api/tags.json` - Available tags

### Search Functionality

When `enable_search: true`, your site includes:
- Client-side search interface
- Search by problem ID, subject, topics, or tags
- Real-time filtering

## Platform-Specific Setup

### GitHub Pages Setup

1. **Repository Settings**:
   - Go to repository Settings → Pages
   - Select "GitHub Actions" as source
   - Your site will be available at `https://username.github.io/repository-name`

2. **Custom Domain** (optional):
   - Add `CNAME` file to repository root
   - Configure DNS settings
   - Enable HTTPS in repository settings

### GitLab Pages Setup

1. **CI/CD Pipeline**:
   - GitLab automatically detects `.gitlab-ci.yml`
   - Check CI/CD → Pipelines for build status
   - Your site will be available at `https://username.gitlab.io/repository-name`

2. **Custom Domain** (optional):
   - Go to Settings → Pages
   - Add custom domain
   - Configure DNS settings

## Troubleshooting

### Common Issues

**Build Fails**:
- Check that all problems have valid metadata
- Ensure LaTeX files are properly formatted
- Verify Git repository is clean

**Missing Problems**:
- Run `maya local status` to check Git tracking
- Ensure problems are committed to Git
- Check directory structure matches Maya conventions

**API Not Working**:
- Verify `enable_api: true` in configuration
- Check that JSON files are generated in `_site/api/`
- Ensure web server serves JSON files correctly

### Debug Mode

Generate site with debug information:

```bash
maya local deploy --platform static --output ./debug_site
```

Check generated files:
- `index.html` - Main page
- `problems/` - Individual problem pages
- `api/` - JSON API endpoints
- `assets/` - Static assets

## Performance Optimization

### Large Repositories

For repositories with many problems:

```bash
# Enable Git LFS for binary files
git lfs track "*.png" "*.jpg" "*.pdf"

# Use sparse checkout for large repositories
git config core.sparseCheckout true
```

### Caching

Configure caching headers for better performance:
- Cache static assets (CSS, JS, images) for 1 year
- Cache HTML pages for 1 hour
- Cache API responses for 5 minutes

## Security Considerations

### Public Repositories

When deploying publicly:
- Set `show_solutions: false` to hide solutions
- Review problem content for sensitive information
- Consider using private repositories for internal content

### Access Control

For private deployments:
- Use GitLab's access control features
- Configure web server authentication
- Consider using environment variables for sensitive configuration

## Examples

See the `examples/` directory for:
- `github-pages-config.yaml` - GitHub Pages configuration
- `gitlab-pages-config.yaml` - GitLab Pages configuration
- `sample-repository/` - Complete example repository

## REST API Server

For dynamic applications, run the REST API server:

```bash
# Start local API server
maya local serve --host 0.0.0.0 --port 5000

# API endpoints available at:
# http://localhost:5000/api/problems
# http://localhost:5000/api/problems/{id}
# http://localhost:5000/api/search?q=physics
```

This enables building dynamic web applications that read Maya data in real-time.