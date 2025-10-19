# Maya Web Deployment Browser Testing

This directory contains tools for testing Maya's web deployment functionality in an actual browser.

## Quick Start

### 1. Static Site Testing

Generate and view a static website:

```bash
# Generate static site and open in browser
python demo/web_deployment_demo.py --mode static

# Generate without opening browser
python demo/web_deployment_demo.py --mode static --no-browser
```

This will:
- Create a sample Maya repository with physics, math, and chemistry problems
- Generate a complete static website with HTML pages
- Open the site in your default browser
- Show problem listings, individual problem pages, and API endpoints

### 2. REST API Testing

Start the REST API server:

```bash
# Start API server and open test page
python demo/web_deployment_demo.py --mode api

# Start on custom port
python demo/web_deployment_demo.py --mode api --port 8000
```

Then open the API test page in your browser:
```bash
# Open the interactive API test page
open demo/api_test.html
# or navigate to file://path/to/demo/api_test.html
```

### 3. Complete Demo

Run both static site generation and API server:

```bash
python demo/web_deployment_demo.py --mode both
```

## What You'll See

### Static Site Features

The generated static site includes:

1. **Home Page** (`index.html`)
   - Overview of all problems
   - Statistics by type (canonical, derived, variants)
   - Search functionality
   - Problem listings with filtering

2. **Individual Problem Pages** (`problems/*.html`)
   - LaTeX-rendered problem statements
   - Solutions (if enabled)
   - Problem metadata (subject, difficulty, tags)
   - Related problems navigation

3. **Documentation Page** (`documentation.html`)
   - Repository structure explanation
   - API reference
   - Contributing guidelines
   - Usage examples

4. **JSON API Endpoints** (`api/*.json`)
   - `/api/problems.json` - All problems list
   - `/api/problems/{id}.json` - Individual problem data
   - `/api/subjects.json` - Available subjects
   - `/api/tags.json` - Available tags

### REST API Features

The REST API server provides:

1. **Health Check** - `/api/health`
   - Server status and basic info

2. **Repository Info** - `/api/info`
   - Problem counts by type
   - Git repository status
   - Last update timestamp

3. **Problem Endpoints**
   - `/api/problems` - List all problems with filtering
   - `/api/problems/{id}` - Get specific problem with content
   - `/api/problems/{id}/content` - Get just LaTeX content
   - `/api/problems/{id}/relationships` - Get related problems

4. **Search & Discovery**
   - `/api/search?q={query}` - Full-text search
   - `/api/subjects` - List all subjects
   - `/api/tags` - List all tags
   - `/api/stats` - Repository statistics

## Sample Problems

The demo creates these sample problems:

### Physics - Classical Mechanics
- **phy_mechanics_001**: Kinematics problem about car acceleration
- **phy_mechanics_001_mcq_single**: Multiple choice version

### Mathematics - Algebra  
- **math_algebra_001**: Quadratic equation solving

### Chemistry - Stoichiometry
- **chem_stoichiometry_001**: Chemical reaction calculations

## Browser Testing Scenarios

### 1. Static Site Navigation
- Browse the home page and problem listings
- Click on individual problems to view details
- Test the search functionality
- Check responsive design on different screen sizes
- Verify LaTeX rendering with MathJax

### 2. API Interaction
- Use the interactive test page (`api_test.html`)
- Test all API endpoints
- Try different search queries
- Filter problems by type and subject
- Check JSON response formatting

### 3. Performance Testing
- Load the site with browser dev tools open
- Check network requests and loading times
- Test with browser cache disabled
- Verify CORS headers for API requests

### 4. Mobile Testing
- Open on mobile devices or use browser dev tools
- Test responsive layout
- Check touch interactions
- Verify mobile-friendly navigation

## Deployment Testing

### GitHub Pages Simulation
```bash
# Generate GitHub Pages configuration
python demo/web_deployment_demo.py --mode static
# Check generated .github/workflows/deploy.yml
```

### GitLab Pages Simulation  
```bash
# Generate GitLab CI configuration
python -c "
from demo.web_deployment_demo import MayaWebDemo
demo = MayaWebDemo()
demo.setup_demo_repository()
from maya.core.web_deployment import WebDeploymentManager
manager = WebDeploymentManager(demo.repo_path)
manager.deploy('gitlab-pages')
"
# Check generated .gitlab-ci.yml
```

## Troubleshooting

### Static Site Issues
- **LaTeX not rendering**: Check MathJax CDN connection
- **Images not loading**: Verify asset paths in generated HTML
- **Search not working**: Check JavaScript console for errors

### API Server Issues
- **CORS errors**: Ensure flask-cors is installed
- **Port conflicts**: Use `--port` to specify different port
- **Connection refused**: Check if server is running on correct port

### Browser Compatibility
- **Modern browsers**: Chrome 80+, Firefox 75+, Safari 13+
- **JavaScript required**: For search and API interactions
- **Local file restrictions**: Some browsers limit local file access

## Cleanup

Remove demo files:
```bash
python demo/web_deployment_demo.py --cleanup
```

## Advanced Usage

### Custom Configuration
Edit the generated `.maya/web_config.yaml` to customize:
- Site title and description
- Theme and styling
- Feature toggles (API, search, solutions)
- Navigation menu

### Adding More Problems
The demo script can be extended to create more sample problems:
1. Edit `_create_sample_problems()` method
2. Add new problem data dictionaries
3. Run the demo script again

### Integration with Real Repository
To test with a real Maya repository:
1. Initialize a Maya repository: `maya local init`
2. Add real problems: `maya local ingest`
3. Use the deployment commands directly:
   ```bash
   maya local deploy --platform static
   maya local serve --port 5000
   ```

## Next Steps

After browser testing, you can:
1. Deploy to actual hosting platforms (GitHub Pages, GitLab Pages, Netlify)
2. Customize themes and styling
3. Add authentication for private repositories
4. Integrate with CI/CD pipelines
5. Add analytics and monitoring