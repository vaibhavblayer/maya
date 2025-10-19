# Enhanced LaTeX-First Pipeline Design

## 🚀 **New Pipeline Architecture**

```
Raw LaTeX → LLM Processing → Canonical Format → Derived Generation → LaTeX Validation
    ↓              ↓               ↓                ↓                    ↓
  Input         Extract &       Structured      Type-Specific      Testable
  Files         Normalize       Database        LaTeX Output       LaTeX
```

## 📝 **Stage 1: LaTeX Input Processing**

### **Input Format (Your Current)**
```latex
% type: mcq_sc
% subject: physics
% topic: rotational motion - angular displacement
% difficulty: easy
% contains_diagram: False
% source_image: images/Problem_1.png
\item A wheel rotates with...
\begin{tasks}(2)
\task $\pi\ \mathrm{rad}$
\task $5\pi\ \mathrm{rad}$
\task $10\pi\ \mathrm{rad}$ \ans
\task $20\pi\ \mathrm{rad}$
\end{tasks}
\begin{solution}...\end{solution}
```

### **LLM Processing Prompt**
```
Extract and normalize this LaTeX problem into structured format:

INPUT: [LaTeX content]

OUTPUT FORMAT:
{
  "metadata": {
    "subject": "physics",
    "chapter": "Rotational Motion", 
    "topics": ["angular displacement", "angular velocity", "unit conversion"],
    "difficulty": 1,
    "tags": ["rpm", "rad/s", "conversion"],
    "concepts": ["angular kinematics", "unit conversion"]
  },
  "problem": {
    "statement": "Clean problem text without LaTeX formatting",
    "latex_statement": "LaTeX formatted problem text",
    "type": "mcq_single",
    "has_diagram": false,
    "diagram_description": null
  },
  "solution": {
    "approach": "Unit conversion and angular kinematics",
    "steps": ["Convert rpm to rad/s", "Apply θ = ωt"],
    "latex_solution": "Full LaTeX solution with align*"
  },
  "answer": {
    "options": ["π rad", "5π rad", "10π rad", "20π rad"],
    "correct": "C",
    "correct_value": "10π rad"
  }
}
```

## 🏗️ **Stage 2: Canonical Database Storage**

### **Enhanced Canonical Format**
```python
class CanonicalProblem(BaseModel):
    # Core identification
    problem_id: str  # phy_{uuid}
    
    # Metadata
    subject: Subject
    chapter: str
    topics: List[str]
    difficulty: int  # 1-3
    tags: List[str]
    concepts: List[str]
    
    # Content
    statement_text: str      # Clean text
    statement_latex: str     # LaTeX formatted
    original_type: ProblemFormType
    
    # Visual content
    has_diagram: bool
    diagram_description: Optional[str]
    tikz_code: Optional[str]
    
    # Solution
    solution_approach: str
    solution_steps: List[str]
    solution_latex: str
    
    # Answer (type-agnostic)
    answer_data: Dict[str, Any]  # Flexible answer structure
    
    # Source tracking
    source_file: Optional[str]
    created_by: str
    quality_score: float  # 0-1 based on completeness
```

## 🎯 **Stage 3: Derived Problem Generation**

### **MCQ Single Choice Format**
```python
class MCQSingleDerived(BaseModel):
    problem_text: str           # LaTeX formatted problem
    options: Dict[str, str]     # {"A": "π rad", "B": "5π rad", ...}
    correct_option: str         # "C"
    correct_answer: str         # "10π rad"
    problem_diagram: bool
    tikz_code: Optional[str]    # Pure TikZ if diagram needed
    
    solutions: List[Solution]   # Multiple solution approaches
    concept_explanation: str    # LaTeX formatted concept
    
    # LaTeX output format
    latex_output: str          # Complete testable LaTeX

class Solution(BaseModel):
    method_name: str           # "Energy Method", "Force Method"
    idea: str                  # "Apply Work-Energy Theorem"
    latex_content: str         # align* environment with intertext
    solution_diagram: bool
    tikz_code: Optional[str]
```

### **Generated LaTeX Format**
```latex
% Generated MCQ Single Choice
\documentclass[preview, margin=2mm]{standalone}
\usepackage{amsmath, tikz, tasks}

\begin{document}
\begin{minipage}{0.8\textwidth}

% Problem Statement
A wheel rotates with a constant angular velocity of $300\,\mathrm{rpm}$. 
The angle through which the wheel rotates in $1\,\mathrm{s}$ is

% Diagram (if needed)
\begin{center}
\begin{tikzpicture}
% Pure TikZ code here
\draw[thick] (0,0) circle (1);
\draw[->] (0,0) -- (0.7,0.7) node[above right] {$\omega$};
\end{tikzpicture}
\end{center}

% Options using tasks package
\begin{tasks}(2)
\task $\pi\ \mathrm{rad}$
\task $5\pi\ \mathrm{rad}$
\task $10\pi\ \mathrm{rad}$ \ans
\task $20\pi\ \mathrm{rad}$
\end{tasks}

% Solutions
\textbf{Solution 1: Direct Conversion Method}
\begin{align*}
\intertext{Convert $300\,\mathrm{rpm}$ to $\mathrm{rad\,s^{-1}}$.}
\omega &= 300 \times \frac{2\pi\ \mathrm{rad}}{1\ \mathrm{rev}} \times \frac{1\ \mathrm{min}}{60\ \mathrm{s}} \\
&= 10\pi\ \mathrm{rad\,s^{-1}}
\intertext{For constant angular velocity, $\theta = \omega t$.}
\theta &= 10\pi \times 1 = 10\pi\ \mathrm{rad}
\end{align*}

\textbf{Concept:}
\begin{align*}
\intertext{Angular displacement is the product of angular velocity and time.}
\theta &= \omega \cdot t \quad \text{(for constant $\omega$)}
\end{align*}

\end{minipage}
\end{document}
```

## 🔄 **Stage 4: Type-Specific Derived Formats**

### **MCQ Multiple Choice**
```latex
% Multiple correct answers
\begin{tasks}(2)
\task $\pi\ \mathrm{rad}$ \ans
\task $5\pi\ \mathrm{rad}$
\task $10\pi\ \mathrm{rad}$ \ans
\task $20\pi\ \mathrm{rad}$
\end{tasks}
% Multiple solutions for different scenarios
```

### **Integer Type**
```latex
% Numerical answer with units
The angle through which the wheel rotates in $1\,\mathrm{s}$ is \underline{\hspace{3cm}} rad.

\textbf{Answer:} $10\pi$ rad (Accept: $31.4 \pm 0.1$ rad)

\textbf{Solution:}
\begin{align*}
\intertext{Convert and calculate:}
\omega &= 300 \times \frac{2\pi}{60} = 10\pi\ \mathrm{rad\,s^{-1}} \\
\theta &= 10\pi \times 1 = 10\pi\ \mathrm{rad}
\end{align*}
```

### **Assertion-Reason**
```latex
\textbf{Assertion (A):} The angular displacement is $10\pi$ rad.

\textbf{Reason (R):} Angular displacement equals angular velocity times time.

\begin{tasks}(1)
\task Both A and R are true, and R explains A \ans
\task Both A and R are true, but R does not explain A
\task A is true, but R is false
\task A is false, but R is true
\end{tasks}
```

### **Subjective Type**
```latex
A wheel rotates at $300\,\mathrm{rpm}$. Derive the expression for angular 
displacement and calculate the angle rotated in $1\,\mathrm{s}$.

\textbf{Marking Scheme:} [5 marks]
\begin{itemize}
\item Unit conversion: 2 marks
\item Formula application: 2 marks  
\item Final answer: 1 mark
\end{itemize}

\textbf{Model Answer:}
\begin{align*}
\intertext{Step 1: Convert rpm to rad/s}
\omega &= 300 \times \frac{2\pi}{60} = 10\pi\ \mathrm{rad\,s^{-1}}
\intertext{Step 2: Apply kinematic equation}
\theta &= \omega t = 10\pi \times 1 = 10\pi\ \mathrm{rad}
\end{align*}
```

## ✅ **Stage 5: LaTeX Validation Pipeline**

### **Validation Template**
```latex
\documentclass[preview, margin=2mm]{standalone}
\usepackage{amsmath, amssymb, tikz, tasks, enumitem}
\usetikzlibrary{arrows.meta, positioning, shapes}

\begin{document}
\begin{minipage}{0.8\textwidth}
% GENERATED CONTENT INSERTED HERE
\end{minipage}
\end{document}
```

### **Validation Process**
```python
class LaTeXValidator:
    def validate_problem(self, latex_content: str) -> ValidationResult:
        # 1. Syntax check
        syntax_valid = self.check_latex_syntax(latex_content)
        
        # 2. Compile test
        pdf_generated = self.compile_latex(latex_content)
        
        # 3. Content validation
        has_required_elements = self.check_required_elements(latex_content)
        
        # 4. TikZ validation (if present)
        tikz_valid = self.validate_tikz_code(latex_content)
        
        return ValidationResult(
            syntax_valid=syntax_valid,
            compiles=pdf_generated,
            content_complete=has_required_elements,
            tikz_valid=tikz_valid,
            preview_path=self.get_preview_path()
        )
```

## 🛠️ **Implementation Architecture**

### **Enhanced Pipeline Classes**
```python
class EnhancedLaTeXPipeline:
    def __init__(self):
        self.llm_processor = LLMProcessor()
        self.canonical_store = CanonicalStore()
        self.derived_generator = DerivedGenerator()
        self.latex_validator = LaTeXValidator()
    
    def process_latex_file(self, file_path: str) -> ProcessingResult:
        # Stage 1: Extract and normalize
        raw_latex = self.read_latex_file(file_path)
        canonical_data = self.llm_processor.extract_canonical(raw_latex)
        
        # Stage 2: Store canonical
        canonical_id = self.canonical_store.save(canonical_data)
        
        # Stage 3: Generate derived problems
        derived_problems = {}
        for problem_type in ProblemFormType:
            derived = self.derived_generator.generate(
                canonical_data, problem_type
            )
            
            # Stage 4: Validate LaTeX
            validation = self.latex_validator.validate_problem(
                derived.latex_output
            )
            
            if validation.is_valid:
                derived_problems[problem_type] = derived
            else:
                # Retry with corrections
                corrected = self.llm_processor.fix_latex(
                    derived.latex_output, validation.errors
                )
                derived_problems[problem_type] = corrected
        
        return ProcessingResult(
            canonical_id=canonical_id,
            derived_problems=derived_problems,
            validation_results=validation
        )
```

## 🎯 **Benefits of This Approach**

### **1. Quality Assurance**
- Every problem is LaTeX-validated before storage
- Preview generation ensures visual correctness
- Multiple solution approaches for better understanding

### **2. Consistency**
- Standardized LaTeX formatting across all problem types
- Pure TikZ for diagrams (no external images)
- Consistent use of `align*` and `intertext`

### **3. Flexibility**
- Type-specific formatting for each derived problem
- Multiple solution methods per problem
- Extensible for new problem types

### **4. Testability**
- Every generated LaTeX can be compiled standalone
- Preview generation for immediate visual feedback
- Automated validation catches errors early

This enhanced pipeline ensures that every problem in your database is high-quality, properly formatted, and immediately usable for DPP generation or standalone compilation.