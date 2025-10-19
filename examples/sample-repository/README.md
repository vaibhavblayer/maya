# Sample Maya Physics Problems Repository

This is an example Maya repository demonstrating the Git-based workflow with a complete set of physics problems.

## Repository Structure

```
sample-repository/
├── README.md                    # This file
├── .maya/
│   ├── config.yaml             # Maya configuration
│   └── templates/              # Custom LaTeX templates
├── canonical/                  # Original problems
│   ├── phy_mechanics_001/      # Kinematics problem
│   ├── phy_mechanics_002/      # Dynamics problem
│   └── phy_thermo_001/         # Thermodynamics problem
├── derived/                    # Generated variations
│   ├── phy_mechanics_001_mcq_single/
│   ├── phy_mechanics_001_integer_type/
│   └── phy_thermo_001_mcq_single/
└── variants/                   # Problem variants
    ├── phy_mechanics_001_var_001/
    ├── phy_mechanics_001_var_002/
    └── phy_thermo_001_var_001/
```

## Problem Collection

### Mechanics Problems

1. **phy_mechanics_001**: Kinematics - Projectile Motion
   - **Type**: Calculation
   - **Difficulty**: 2/5
   - **Topics**: Projectile motion, kinematic equations
   - **Derived**: MCQ Single, Integer Type
   - **Variants**: 2 numerical variants

2. **phy_mechanics_002**: Dynamics - Newton's Laws
   - **Type**: Conceptual + Calculation
   - **Difficulty**: 3/5
   - **Topics**: Newton's laws, force analysis
   - **Derived**: MCQ Single
   - **Variants**: 1 contextual variant

### Thermodynamics Problems

1. **phy_thermo_001**: Ideal Gas Laws
   - **Type**: Calculation
   - **Difficulty**: 2/5
   - **Topics**: Ideal gas law, isothermal processes
   - **Derived**: MCQ Single
   - **Variants**: 1 numerical variant

## Getting Started

### Clone and Setup

```bash
# Clone this example repository
git clone https://github.com/maya-examples/sample-physics-problems.git
cd sample-physics-problems

# Verify Maya setup
maya local status
```

### Explore Problems

```bash
# List all problems
maya local list

# View a specific problem
cat canonical/phy_mechanics_001/problem.tex

# Check problem relationships
maya local relationships phy_mechanics_001
```

### Generate New Content

```bash
# Create more derived problems
maya local derive phy_mechanics_002 --to-type integer_type --use-llm

# Generate additional variants
maya local variant phy_thermo_001 --strategy contextual --count 2

# Commit your changes
maya local commit "Add new derived problems and variants"
```

## Problem Details

### phy_mechanics_001: Projectile Motion

**Problem Statement:**
A ball is thrown horizontally from a height of 20 m with an initial velocity of 15 m/s. Calculate the time of flight and the horizontal distance traveled.

**Learning Objectives:**
- Apply kinematic equations to projectile motion
- Understand independence of horizontal and vertical motion
- Calculate time of flight and range

**Solution Approach:**
1. Analyze vertical motion to find time of flight
2. Use time to calculate horizontal distance
3. Apply kinematic equations: h = ½gt², x = vt

**Metadata:**
```yaml
problem_id: phy_mechanics_001
subject: PHYSICS
chapter: "Mechanics"
topics:
  - "Projectile Motion"
  - "Kinematics"
difficulty: 2
tags:
  - "calculation"
  - "2d_motion"
created_by: "example_author"
```

### phy_mechanics_002: Newton's Laws

**Problem Statement:**
A 5 kg block rests on a rough horizontal surface with coefficient of friction μ = 0.3. A horizontal force of 20 N is applied. Determine if the block will move and calculate its acceleration.

**Learning Objectives:**
- Apply Newton's laws of motion
- Understand static and kinetic friction
- Analyze force equilibrium

**Solution Approach:**
1. Calculate maximum static friction force
2. Compare applied force with friction
3. Apply Newton's second law if motion occurs

### phy_thermo_001: Ideal Gas Laws

**Problem Statement:**
An ideal gas at 300 K and 2 atm pressure occupies 5 L. If the gas is compressed isothermally to 2 L, find the final pressure.

**Learning Objectives:**
- Apply ideal gas law
- Understand isothermal processes
- Relate pressure and volume changes

**Solution Approach:**
1. Apply Boyle's law for isothermal process
2. Use P₁V₁ = P₂V₂
3. Solve for final pressure

## Usage Examples

### For Instructors

```bash
# Create a quiz from existing problems
maya local derive phy_mechanics_001 --to-type mcq_single
maya local derive phy_mechanics_002 --to-type mcq_single
maya local derive phy_thermo_001 --to-type mcq_single

# Generate practice problems
maya local variant phy_mechanics_001 --strategy numerical --count 5
maya local variant phy_thermo_001 --strategy numerical --count 3

# Export for use in LMS
maya export --format moodle --problems phy_mechanics_001,phy_mechanics_002
```

### For Content Developers

```bash
# Add new problems to existing categories
maya local ingest --subject physics --generate-latex

# Create problem series
maya local derive phy_mechanics_001 --to-type subjective_type
maya local variant phy_mechanics_001 --strategy conceptual --count 2

# Validate all content
maya local validate --all --strict
```

### For Students (Read-only)

```bash
# View problem content
cat canonical/phy_mechanics_001/problem.tex

# See solution (if available)
cat canonical/phy_mechanics_001/solution.tex

# Practice with variants
ls variants/phy_mechanics_001_var_*/problem.tex
```

## Configuration

### .maya/config.yaml

```yaml
project_name: "Sample Physics Problems"
storage_type: "git"
default_subject: "physics"
latex_template: "physics_standard"

git_workflow:
  default_branch: "main"
  draft_branch: "draft"
  auto_commit: false

validation:
  latex_syntax: true
  metadata_schema: true
  problem_relationships: true

templates:
  physics_standard: "templates/physics_problem.tex"
  mcq_template: "templates/mcq_problem.tex"

generation:
  default_model: "gpt-4"
  max_variants: 5
  auto_generate_derived: false
```

## Contributing

### Adding New Problems

1. Create source files (LaTeX or images)
2. Use `maya local ingest` to add to repository
3. Generate derived problems and variants
4. Commit changes with descriptive messages

### Improving Existing Problems

1. Edit LaTeX files directly
2. Update metadata if needed
3. Regenerate derived problems if necessary
4. Test changes with `maya local validate`

### Review Process

1. Create feature branch for changes
2. Make modifications
3. Create pull request
4. Address review feedback
5. Merge after approval

## Quality Standards

### Problem Requirements

- [ ] Clear, unambiguous problem statement
- [ ] Complete and accurate solution
- [ ] Appropriate difficulty level
- [ ] Proper LaTeX formatting
- [ ] Complete metadata
- [ ] Relevant tags and topics

### LaTeX Standards

- Use consistent notation
- Include proper units
- Format equations clearly
- Add diagrams when helpful
- Follow physics conventions

### Metadata Standards

```yaml
# Required fields
problem_id: string
subject: PHYSICS|MATHEMATICS|CHEMISTRY|BIOLOGY
chapter: string
topics: [string]
difficulty: 1-5
tags: [string]

# Optional fields
prerequisites: [string]
learning_objectives: [string]
time_estimate: integer (minutes)
```

## Deployment

### Web Deployment

```bash
# Generate static website
maya web generate --output docs/ --theme physics

# Deploy to GitHub Pages
git add docs/
maya local commit "Update website"
git push origin main
```

### LMS Integration

```bash
# Export for Moodle
maya export --format moodle --output moodle_export.xml

# Export for Canvas
maya export --format canvas --output canvas_export.zip

# Export for Blackboard
maya export --format blackboard --output bb_export.zip
```

## License

This example repository is provided under the MIT License. Feel free to use, modify, and distribute these problems for educational purposes.

## Support

For questions about this example repository:
- Check the main Maya documentation
- Review the tutorial guides
- Open an issue in the Maya repository
- Contact the Maya community

---

**Note**: This is a demonstration repository. The problems included are simplified examples for learning purposes. For production use, ensure all problems are reviewed by subject matter experts.