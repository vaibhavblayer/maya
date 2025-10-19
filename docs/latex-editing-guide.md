# LaTeX Editing Guide for Content Creators

This guide helps content creators edit LaTeX files effectively in Maya's Git-based workflow.

## Quick Start

### Basic Commands

```bash
# Validate LaTeX file
maya latex validate problem_dir/

# Edit with validation
maya latex edit problem_dir/ --validate-on-save

# Compile to PDF
maya latex compile problem_dir/ --open

# Check for issues
maya latex check problem_dir/

# Get editing tips
maya latex tips

# Format code
maya latex format problem_dir/ --backup
```

### Watch Mode for Live Validation

```bash
# Watch file for changes and auto-validate
maya latex validate problem_dir/ --watch
```

## LaTeX Basics for Maya

### Document Structure

Maya automatically wraps your LaTeX content, so you don't need `\documentclass` or `\begin{document}`. Just write the problem content:

```latex
% Problem statement
A particle moves with velocity $v = 10$ m/s. Find the distance traveled in 5 seconds.

% Solution
\begin{solution}
Distance = velocity × time = 10 × 5 = 50 m
\end{solution}
```

### Problem Types

#### 1. Multiple Choice Questions (MCQ)

```latex
Which of the following is correct?

\begin{tasks}(2)
\task Option A
\task Option B \ans
\task Option C
\task Option D
\end{tasks}

\begin{solution}
Option B is correct because...
\end{solution}
```

**Key points:**
- Use `\begin{tasks}(n)` where n is number of columns
- Use `\task` for each option
- Mark correct answer with `\ans`

#### 2. Integer Type Problems

```latex
A ball is thrown upward with initial velocity 20 m/s. 
Find the maximum height reached. \underline{\hspace{3cm}} m.

\textbf{Answer:} 20.4 m

\begin{solution}
Using $v^2 = u^2 + 2as$:
At maximum height, $v = 0$
$0 = 20^2 + 2(-9.8)h$
$h = \frac{400}{19.6} = 20.4$ m
\end{solution}
```

**Key points:**
- Use `\underline{\hspace{3cm}}` for answer blanks
- Include units after the blank
- Use `\textbf{Answer:}` to mark the answer section

#### 3. Subjective Problems

```latex
Derive the equation for kinetic energy starting from Newton's second law.

\begin{solution}
\textbf{Given:} Newton's second law: $F = ma$

\textbf{Derivation:}
Starting with $F = ma$ and using $a = \frac{dv}{dt}$:
$F = m\frac{dv}{dt}$

Work done: $W = \int F \, dx = \int m\frac{dv}{dt} \, dx$

Since $dx = v \, dt$:
$W = \int mv \, dv = \frac{1}{2}mv^2$

Therefore, kinetic energy $KE = \frac{1}{2}mv^2$
\end{solution}
```

### Mathematical Expressions

#### Inline Math
Use single dollar signs: `$E = mc^2$`

#### Display Math
Use double dollar signs or equation environments:
```latex
$$F = G\frac{m_1 m_2}{r^2}$$

\begin{equation}
\nabla \cdot \vec{E} = \frac{\rho}{\epsilon_0}
\end{equation}
```

#### Aligned Equations
```latex
\begin{align}
F &= ma \\
&= m \cdot \frac{dv}{dt} \\
&= m \cdot \frac{d^2x}{dt^2}
\end{align}
```

### Common Math Symbols

| Symbol | LaTeX | Symbol | LaTeX |
|--------|-------|--------|-------|
| α | `\alpha` | ∞ | `\infty` |
| β | `\beta` | ∑ | `\sum` |
| γ | `\gamma` | ∫ | `\int` |
| δ | `\delta` | ∂ | `\partial` |
| θ | `\theta` | ∇ | `\nabla` |
| λ | `\lambda` | ± | `\pm` |
| μ | `\mu` | × | `\times` |
| π | `\pi` | · | `\cdot` |
| σ | `\sigma` | ≤ | `\leq` |
| φ | `\phi` | ≥ | `\geq` |
| ω | `\omega` | ≠ | `\neq` |

### Fractions and Roots

```latex
% Fractions
\frac{numerator}{denominator}
\frac{1}{2}mv^2

% Square roots
\sqrt{expression}
\sqrt{x^2 + y^2}

% nth roots
\sqrt[n]{expression}
\sqrt[3]{8} = 2
```

### Diagrams with TikZ

```latex
\begin{center}
\begin{tikzpicture}
% Coordinate system
\draw[->] (0,0) -- (3,0) node[right] {$x$};
\draw[->] (0,0) -- (0,2) node[above] {$y$};

% Objects
\draw[fill=blue] (1,0.5) circle (0.1) node[above] {$m$};
\draw[->] (1,0.5) -- (2,0.5) node[midway,above] {$\vec{v}$};

% Labels
\node at (1.5,-0.3) {Ground};
\end{tikzpicture}
\end{center}
```

## Best Practices

### 1. Code Organization

```latex
% Use comments to organize sections
% Problem Statement
A particle moves...

% Given Information
% - Mass: 2 kg
% - Velocity: 10 m/s

% Solution
\begin{solution}
% Step 1: Apply conservation of energy
% Step 2: Solve for final velocity
\end{solution}
```

### 2. Consistent Formatting

- Use consistent spacing around operators: `$a + b$` not `$a+b$`
- Use `\cdot` for multiplication: `$F \cdot d$`
- Use `\times` for cross products: `$\vec{A} \times \vec{B}$`

### 3. Units and Numbers

```latex
% Good
The velocity is $v = 25$ m/s.
The force is $F = 100$ N.

% Avoid
The velocity is $v = 25 m/s$.  % Units inside math mode
```

### 4. Problem Structure

```latex
% Clear problem statement
A block of mass 5 kg slides down a frictionless incline...

% Visual aid if needed
\begin{center}
\begin{tikzpicture}
% Diagram here
\end{tikzpicture}
\end{center}

% Solution with clear steps
\begin{solution}
\textbf{Given:}
- Mass: $m = 5$ kg
- Angle: $\theta = 30°$

\textbf{Find:} Acceleration down the incline

\textbf{Solution:}
Forces acting on the block:
1. Weight: $mg = 5 \times 9.8 = 49$ N
2. Component along incline: $mg\sin\theta = 49 \times \sin(30°) = 24.5$ N

Using Newton's second law:
$F = ma$
$24.5 = 5a$
$a = 4.9$ m/s²

\textbf{Answer:} The acceleration is 4.9 m/s² down the incline.
\end{solution}
```

## Common Mistakes and Fixes

### 1. Unbalanced Braces
```latex
% Wrong
\frac{1}{2mv^2}

% Correct
\frac{1}{2}mv^2
```

### 2. Missing Math Mode
```latex
% Wrong
The energy is E = mc^2

% Correct
The energy is $E = mc^2$
```

### 3. Incorrect Environment Usage
```latex
% Wrong
\begin{equation}
F = ma
G = mg
\end{equation}

% Correct
\begin{align}
F &= ma \\
G &= mg
\end{align}
```

### 4. Poor Spacing
```latex
% Wrong
$F=ma$, $E=mc^2$

% Correct
$F = ma$, $E = mc^2$
```

## Validation and Debugging

### Using Maya's Validation Tools

```bash
# Check for syntax errors
maya latex validate problem_dir/

# Get detailed analysis
maya latex check problem_dir/

# Watch for changes while editing
maya latex validate problem_dir/ --watch
```

### Common Error Messages

1. **"Unbalanced braces"**: Check that every `{` has a matching `}`
2. **"Unbalanced environments"**: Ensure every `\begin{}` has a matching `\end{}`
3. **"LaTeX compilation failed"**: Check for typos in command names
4. **"Missing math mode"**: Wrap math expressions in `$` or `\[ \]`

### Debugging Tips

1. **Comment out sections**: Use `%` to temporarily disable parts of your code
2. **Check line by line**: The error message usually indicates the line number
3. **Validate frequently**: Use watch mode to catch errors as you type
4. **Use formatting**: Run `maya latex format` to improve readability

## Advanced Features

### Custom Commands (if needed)

```latex
% Define shortcuts for commonly used expressions
\newcommand{\kineticenergy}{\frac{1}{2}mv^2}

% Use in problems
The kinetic energy is $\kineticenergy$.
```

### Including Images

```latex
% For external images (place in problem directory)
\includegraphics[width=0.5\textwidth]{diagram.png}

% For TikZ diagrams (preferred)
\begin{tikzpicture}
% Diagram code here
\end{tikzpicture}
```

### Tables for Data

```latex
\begin{center}
\begin{tabular}{|c|c|c|}
\hline
Time (s) & Position (m) & Velocity (m/s) \\
\hline
0 & 0 & 10 \\
1 & 10 & 10 \\
2 & 20 & 10 \\
\hline
\end{tabular}
\end{center}
```

## Getting Help

### Maya Commands
- `maya latex tips` - General editing tips
- `maya latex tips --problem-type mcq` - Type-specific tips
- `maya latex snippets` - Available code snippets
- `maya latex snippet physics_diagram` - Insert specific snippet

### Resources
- LaTeX documentation: https://www.latex-project.org/help/documentation/
- TikZ manual: https://tikz.dev/
- Math symbols: https://oeis.org/wiki/List_of_LaTeX_mathematical_symbols

### Common Workflows

#### Creating a New Problem
1. Generate template: `maya latex template mcq_single -o problem.tex`
2. Edit content: `maya latex edit problem.tex --validate-on-save`
3. Validate: `maya latex validate problem.tex`
4. Compile preview: `maya latex compile problem.tex --open`

#### Editing Existing Problem
1. Check current state: `maya latex check problem_dir/`
2. Edit with live validation: `maya latex validate problem_dir/ --watch`
3. Format code: `maya latex format problem_dir/ --backup`
4. Final validation: `maya latex validate problem_dir/`

This guide should help you create high-quality LaTeX content efficiently within Maya's Git-based workflow.