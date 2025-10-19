# Maya Enhanced DPP Generator

## Overview

The Maya DPP (Daily Practice Problem) generator has been completely redesigned to create professional, structured problem sets with comprehensive organization and metadata.

## 🚀 Key Features

### Structured Output
- **Organized Directory Structure**: Problems, solutions, metadata, and assets in separate folders
- **Individual Problem Files**: Each problem in its own LaTeX file for easy editing
- **Comprehensive Metadata**: JSON files with detailed analysis and statistics
- **Professional LaTeX**: Publication-ready documents with proper formatting

### Enhanced Functionality
- **Answer Keys**: Separate answer key generation with tabular format
- **Solution Integration**: Optional detailed solutions with proper formatting
- **Compilation Scripts**: Automated LaTeX compilation with cleanup
- **README Generation**: Human-readable documentation for each DPP

### Smart Analysis
- **Topic Breakdown**: Detailed analysis of topics and chapters covered
- **Difficulty Distribution**: Statistical analysis of problem difficulty
- **Problem Type Analysis**: Distribution of MCQ, subjective, integer types
- **Custom Metadata**: Support for exam-specific information

## 📁 Directory Structure

When you generate a structured DPP, you get:

```
dpp_20241018_143022/
├── main.tex                    # Main DPP document
├── answer_key.tex             # Separate answer key
├── README.md                  # Human-readable documentation
├── compile.sh                 # LaTeX compilation script
├── src/                       # Individual problem files
│   ├── problem_01.tex
│   ├── problem_02.tex
│   └── ...
├── solutions/                 # Individual solution files
│   ├── solution_01.tex
│   ├── solution_02.tex
│   └── ...
├── metadata/                  # Analysis and metadata
│   ├── dpp_info.json         # Complete DPP metadata
│   ├── topic_breakdown.json  # Topic analysis
│   └── difficulty_analysis.json # Difficulty statistics
└── assets/                    # Future: images, diagrams
```

## 🛠 Usage

### Basic Structured DPP

```python
from maya.agentic import invoke_agent_tool

result = invoke_agent_tool("create_dpp", {
    "format": "structured",
    "count": 10,
    "topics": ["Kinematics", "Forces"],
    "title": "Mechanics Practice Set",
    "include_solutions": True,
    "include_answer_key": True,
})
```

### Advanced Options

```python
result = invoke_agent_tool("create_dpp", {
    "format": "structured",
    "count": 15,
    "topics": ["Electrostatics", "Current Electricity"],
    "difficulty_max": 2,
    "title": "JEE Main - Electricity & Magnetism",
    "subject": "Physics",
    "include_solutions": True,
    "include_answer_key": True,
})
```

### Using Workflows

```python
from maya.agentic import ProblemGenerationWorkflow

workflow = ProblemGenerationWorkflow()
result = workflow.generate_dpp_with_variants(
    topics=["Rotational Motion"],
    count=12,
    title="Advanced Mechanics - Mixed Practice",
    include_mcq=True,
    include_integer=True,
    structured=True,
)
```

### Direct Generator Usage

```python
from maya.dpp import DPPGenerator
from pathlib import Path

generator = DPPGenerator(Path("./output"))
result = generator.generate_structured_dpp(
    problems=problem_list,
    title="Custom Practice Set",
    subject="Physics",
    topics=["Waves", "Oscillations"],
    custom_metadata={
        "exam": "JEE Advanced",
        "time_limit": "3 hours",
        "instructor": "Dr. Smith",
    }
)
```

## 📋 Format Options

### Structured Format (Recommended)
- **Output**: Complete directory with organized files
- **Features**: All enhanced features available
- **Best for**: Professional DPPs, exam preparation, teaching

### Simple Format (Legacy)
- **Output**: Single LaTeX file
- **Features**: Basic problem compilation
- **Best for**: Quick problem sets, simple usage

### JSON Format
- **Output**: JSON data file
- **Features**: Machine-readable problem data
- **Best for**: Data analysis, custom processing

## 🎯 Generated Files

### Main Document (`main.tex`)
- Professional LaTeX document with proper preamble
- Title page with metadata
- Instructions section
- Problems section with numbered items
- Optional solutions section
- Proper page formatting and headers

### Answer Key (`answer_key.tex`)
- Clean tabular format
- Problem number and answer columns
- Easy to print and distribute
- Separate from main document

### Individual Files (`src/problem_*.tex`)
- Each problem in separate file
- Easy to edit or replace individual problems
- Modular structure for customization
- Clean LaTeX formatting

### Metadata Files
- **`dpp_info.json`**: Complete DPP information and statistics
- **`topic_breakdown.json`**: Detailed topic analysis
- **`difficulty_analysis.json`**: Difficulty distribution data

### Compilation Script (`compile.sh`)
- Automated LaTeX compilation
- Handles multiple passes for references
- Cleans up auxiliary files
- Generates both main and answer key PDFs

## 📊 Metadata and Analysis

### Automatic Analysis
- **Topic Coverage**: Which topics are included and how many problems each
- **Difficulty Distribution**: Easy/Medium/Hard problem counts
- **Problem Types**: MCQ/Subjective/Integer type distribution
- **Chapter Coverage**: Which chapters are represented

### Custom Metadata
Add your own metadata for specific needs:

```python
custom_metadata = {
    "exam_type": "JEE Main",
    "year": 2024,
    "time_limit": "3 hours",
    "max_marks": "300",
    "instructor": "Physics Department",
    "difficulty_target": "Medium to Hard",
}
```

## 🔧 Compilation

### Using the Script
```bash
cd dpp_directory
./compile.sh
```

### Manual Compilation
```bash
pdflatex main.tex
pdflatex main.tex  # Second pass for references
pdflatex answer_key.tex
```

### Output Files
- `main.pdf` - Complete DPP document
- `answer_key.pdf` - Separate answer key

## 🎨 Customization

### LaTeX Customization
- Modify `main.tex` for custom formatting
- Edit individual problem files in `src/`
- Customize preamble and packages

### Content Customization
- Add/remove problems by editing `src/` files
- Modify solutions in `solutions/` directory
- Update metadata in JSON files

### Styling Options
The generator includes:
- Professional document formatting
- Proper mathematical typesetting
- Clean problem numbering
- Consistent spacing and layout

## 🔍 Quality Features

### Problem Text Cleaning
- Removes embedded solutions when not wanted
- Cleans LaTeX formatting inconsistencies
- Handles different problem text formats
- Preserves mathematical expressions

### Answer Extraction
- Automatically extracts answers from various formats
- Handles MCQ options and markers
- Supports different answer notations
- Fallback for missing answers

### Error Handling
- Graceful handling of missing solutions
- Validation of problem data
- Clear error messages
- Fallback options for incomplete data

## 📈 Benefits

### For Educators
- **Professional Output**: Publication-ready documents
- **Easy Customization**: Modular file structure
- **Comprehensive Analysis**: Detailed problem statistics
- **Time Saving**: Automated formatting and compilation

### For Students
- **Clear Organization**: Easy to navigate problem sets
- **Separate Answer Keys**: Independent answer checking
- **Complete Solutions**: Detailed explanations when included
- **Professional Format**: Exam-like presentation

### For Institutions
- **Standardized Format**: Consistent DPP structure
- **Metadata Tracking**: Detailed problem analytics
- **Easy Distribution**: Multiple output formats
- **Quality Assurance**: Automated validation and formatting

## 🚀 Migration from Legacy

### Backward Compatibility
- All existing code continues to work
- Legacy formats still supported
- Gradual migration possible

### Recommended Migration
1. **Start with structured format** for new DPPs
2. **Use enhanced options** like answer keys and solutions
3. **Leverage metadata** for better organization
4. **Adopt workflows** for complex operations

### Migration Example
```python
# Old way
result = invoke_agent_tool("create_dpp", {
    "format": "latex",
    "count": 10,
})

# New way (enhanced)
result = invoke_agent_tool("create_dpp", {
    "format": "structured",
    "count": 10,
    "title": "Practice Set",
    "include_solutions": True,
    "include_answer_key": True,
})
```

## 🎯 Best Practices

### DPP Creation
1. **Use descriptive titles** that indicate content and difficulty
2. **Include solutions** for comprehensive practice sets
3. **Generate answer keys** for easy checking
4. **Specify topics clearly** for better organization
5. **Set appropriate difficulty ranges** for target audience

### File Management
1. **Use structured format** for professional output
2. **Keep source files** for future modifications
3. **Version control** DPP directories for tracking changes
4. **Backup metadata** for analysis and reporting

### Quality Assurance
1. **Review generated content** before distribution
2. **Test LaTeX compilation** to ensure no errors
3. **Verify answer keys** against solutions
4. **Check metadata accuracy** for proper categorization

---

The enhanced DPP generator transforms Maya from a simple problem database into a comprehensive educational content creation system, providing professional-quality output suitable for any educational institution or exam preparation program.