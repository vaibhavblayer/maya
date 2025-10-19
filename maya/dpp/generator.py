"""Enhanced DPP (Daily Practice Problem) generator with structured output.

This module creates comprehensive DPP packages with organized directory structure,
individual problem files, answer keys, and metadata.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from maya.core import schemas


class DPPGenerator:
    """Enhanced DPP generator with structured output."""
    
    def __init__(self, base_dir: Optional[Path] = None):
        """Initialize DPP generator.
        
        Args:
            base_dir: Base directory for DPP output (defaults to current directory)
        """
        self.base_dir = base_dir or Path.cwd()
        
    def generate_structured_dpp(
        self,
        problems: List[schemas.ProblemRecord],
        title: str = "Daily Practice Problems",
        subject: str = "Physics",
        topics: Optional[List[str]] = None,
        difficulty_range: Optional[str] = None,
        include_solutions: bool = True,
        include_answer_key: bool = True,
        custom_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate a structured DPP with organized files.
        
        Args:
            problems: List of problem records to include
            title: DPP title
            subject: Subject area
            topics: List of topics covered
            difficulty_range: Difficulty description (e.g., "Easy to Medium")
            include_solutions: Whether to include detailed solutions
            include_answer_key: Whether to create separate answer key
            custom_metadata: Additional metadata to include
            
        Returns:
            Dictionary with generation results and file paths
        """
        if not problems:
            return {"status": "empty", "message": "No problems provided"}
            
        # Create DPP directory structure
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dpp_name = f"dpp_{timestamp}"
        dpp_dir = self.base_dir / dpp_name
        
        # Create directory structure
        self._create_directory_structure(dpp_dir)
        
        # Generate metadata
        metadata = self._generate_metadata(
            problems, title, subject, topics, difficulty_range, custom_metadata
        )
        
        # Write metadata file
        self._write_metadata(dpp_dir, metadata)
        
        # Generate individual problem files
        problem_files = self._generate_problem_files(dpp_dir, problems, include_solutions)
        
        # Generate main DPP file
        main_file = self._generate_main_file(dpp_dir, problems, metadata, include_solutions)
        
        # Generate answer key if requested
        answer_key_file = None
        if include_answer_key:
            answer_key_file = self._generate_answer_key(dpp_dir, problems)
            
        # Generate summary files
        summary_files = self._generate_summary_files(dpp_dir, problems, metadata)
        
        return {
            "status": "success",
            "dpp_directory": str(dpp_dir),
            "main_file": str(main_file),
            "problem_files": [str(f) for f in problem_files],
            "answer_key_file": str(answer_key_file) if answer_key_file else None,
            "summary_files": {k: str(v) for k, v in summary_files.items()},
            "metadata": metadata,
            "total_problems": len(problems),
        }
        
    def _create_directory_structure(self, dpp_dir: Path) -> None:
        """Create the DPP directory structure."""
        directories = [
            dpp_dir,
            dpp_dir / "src",
            dpp_dir / "solutions", 
            dpp_dir / "metadata",
            dpp_dir / "assets",
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            
    def _generate_metadata(
        self,
        problems: List[schemas.ProblemRecord],
        title: str,
        subject: str,
        topics: Optional[List[str]],
        difficulty_range: Optional[str],
        custom_metadata: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate comprehensive metadata for the DPP."""
        # Analyze problems
        chapters = list(set(p.metadata.chapter for p in problems if p.metadata.chapter))
        all_topics = []
        for p in problems:
            if p.metadata.topics:
                all_topics.extend(p.metadata.topics)
        unique_topics = list(set(all_topics))
        
        problem_types = list(set(p.original_form.type.value for p in problems))
        difficulties = [p.metadata.difficulty for p in problems if p.metadata.difficulty]
        
        metadata = {
            "title": title,
            "subject": subject,
            "generated_at": datetime.now().isoformat(),
            "total_problems": len(problems),
            "chapters": chapters,
            "topics": topics or unique_topics,
            "difficulty_range": difficulty_range or self._analyze_difficulty_range(difficulties),
            "problem_types": problem_types,
            "statistics": {
                "chapters_covered": len(chapters),
                "topics_covered": len(unique_topics),
                "difficulty_distribution": self._analyze_difficulty_distribution(difficulties),
                "type_distribution": self._analyze_type_distribution(problem_types),
            },
            "problem_ids": [p.problem_id for p in problems],
        }
        
        if custom_metadata:
            metadata.update(custom_metadata)
            
        return metadata
        
    def _write_metadata(self, dpp_dir: Path, metadata: Dict[str, Any]) -> None:
        """Write metadata files."""
        # JSON metadata
        json_file = dpp_dir / "metadata" / "dpp_info.json"
        json_file.write_text(json.dumps(metadata, indent=2))
        
        # Human-readable metadata
        readme_file = dpp_dir / "README.md"
        readme_content = self._generate_readme(metadata)
        readme_file.write_text(readme_content)
        
    def _generate_problem_files(
        self, 
        dpp_dir: Path, 
        problems: List[schemas.ProblemRecord],
        include_solutions: bool
    ) -> List[Path]:
        """Generate individual problem files."""
        problem_files = []
        
        for i, problem in enumerate(problems, 1):
            # Problem file
            problem_file = dpp_dir / "src" / f"problem_{i:02d}.tex"
            problem_content = self._format_individual_problem(problem, i, include_solutions)
            problem_file.write_text(problem_content)
            problem_files.append(problem_file)
            
            # Solution file (if solutions are separate)
            if include_solutions and problem.original_form.solution_text:
                solution_file = dpp_dir / "solutions" / f"solution_{i:02d}.tex"
                solution_content = self._format_individual_solution(problem, i)
                solution_file.write_text(solution_content)
                
        return problem_files
        
    def _generate_main_file(
        self,
        dpp_dir: Path,
        problems: List[schemas.ProblemRecord], 
        metadata: Dict[str, Any],
        include_solutions: bool
    ) -> Path:
        """Generate the main DPP LaTeX file."""
        main_file = dpp_dir / "main.tex"
        
        content_parts = [
            self._generate_latex_preamble(metadata),
            self._generate_latex_header(metadata),
            "\\begin{document}",
            "\\maketitle",
            "",
            self._generate_instructions_section(),
            "",
            "\\section{Problems}",
            "\\begin{enumerate}",
        ]
        
        # Add problems
        for i, problem in enumerate(problems, 1):
            content_parts.append(f"\\input{{src/problem_{i:02d}.tex}}")
            
        content_parts.extend([
            "\\end{enumerate}",
            "",
        ])
        
        # Add solutions section if included
        if include_solutions:
            content_parts.extend([
                "\\newpage",
                "\\section{Solutions}",
                "\\begin{enumerate}",
            ])
            
            for i, problem in enumerate(problems, 1):
                if problem.original_form.solution_text:
                    content_parts.append(f"\\input{{solutions/solution_{i:02d}.tex}}")
                else:
                    content_parts.append(f"\\item Solution for Problem {i} not available.")
                    
            content_parts.append("\\end{enumerate}")
            
        content_parts.append("\\end{document}")
        
        main_file.write_text("\n".join(content_parts))
        return main_file
        
    def _generate_answer_key(
        self, 
        dpp_dir: Path, 
        problems: List[schemas.ProblemRecord]
    ) -> Path:
        """Generate a separate answer key file."""
        answer_key_file = dpp_dir / "answer_key.tex"
        
        content_parts = [
            "\\documentclass[12pt]{article}",
            "\\usepackage[margin=1in]{geometry}",
            "\\usepackage{amsmath,amssymb}",
            "\\usepackage{enumitem}",
            "\\usepackage{booktabs}",
            "",
            "\\title{Answer Key}",
            "\\date{\\today}",
            "",
            "\\begin{document}",
            "\\maketitle",
            "",
            "\\begin{center}",
            "\\begin{tabular}{@{}cc@{}}",
            "\\toprule",
            "Problem & Answer \\\\",
            "\\midrule",
        ]
        
        # Add answers
        for i, problem in enumerate(problems, 1):
            answer = self._extract_answer(problem)
            content_parts.append(f"{i} & {answer} \\\\")
            
        content_parts.extend([
            "\\bottomrule",
            "\\end{tabular}",
            "\\end{center}",
            "",
            "\\end{document}",
        ])
        
        answer_key_file.write_text("\n".join(content_parts))
        return answer_key_file
        
    def _generate_summary_files(
        self, 
        dpp_dir: Path, 
        problems: List[schemas.ProblemRecord],
        metadata: Dict[str, Any]
    ) -> Dict[str, Path]:
        """Generate summary and analysis files."""
        summary_files = {}
        
        # Topic-wise breakdown
        topic_file = dpp_dir / "metadata" / "topic_breakdown.json"
        topic_breakdown = self._analyze_topic_breakdown(problems)
        topic_file.write_text(json.dumps(topic_breakdown, indent=2))
        summary_files["topic_breakdown"] = topic_file
        
        # Difficulty analysis
        difficulty_file = dpp_dir / "metadata" / "difficulty_analysis.json"
        difficulty_analysis = self._analyze_difficulty_breakdown(problems)
        difficulty_file.write_text(json.dumps(difficulty_analysis, indent=2))
        summary_files["difficulty_analysis"] = difficulty_file
        
        # LaTeX compilation script
        compile_script = dpp_dir / "compile.sh"
        script_content = self._generate_compile_script()
        compile_script.write_text(script_content)
        compile_script.chmod(0o755)  # Make executable
        summary_files["compile_script"] = compile_script
        
        return summary_files
        
    def _format_individual_problem(
        self, 
        problem: schemas.ProblemRecord, 
        number: int,
        include_solutions: bool
    ) -> str:
        """Format an individual problem for inclusion."""
        # Extract the problem text without the \item prefix if present
        problem_text = problem.original_form.problem_text.strip()
        if problem_text.startswith("\\item"):
            problem_text = problem_text[5:].strip()
            
        # Remove solution from problem text if it's embedded
        if "\\begin{solution}" in problem_text and not include_solutions:
            problem_text = problem_text.split("\\begin{solution}")[0].strip()
            
        return f"\\item {problem_text}"
        
    def _format_individual_solution(
        self, 
        problem: schemas.ProblemRecord, 
        number: int
    ) -> str:
        """Format an individual solution."""
        if not problem.original_form.solution_text:
            return f"\\item Solution for Problem {number} not available."
            
        solution_text = problem.original_form.solution_text.strip()
        
        # Clean up solution text
        if solution_text.startswith("\\begin{solution}"):
            solution_text = solution_text.replace("\\begin{solution}", "").replace("\\end{solution}", "").strip()
            
        return f"\\item {solution_text}"
        
    def _extract_answer(self, problem: schemas.ProblemRecord) -> str:
        """Extract the answer from a problem."""
        if problem.original_form.answer_raw:
            return problem.original_form.answer_raw
            
        # Try to extract from problem text
        problem_text = problem.original_form.problem_text
        
        # Look for \ans marker
        if "\\ans" in problem_text:
            # This is a common pattern in LaTeX problems
            return "See problem"
            
        # Look for answer in options (for MCQ)
        if problem.original_form.type in [schemas.ProblemFormType.MCQ_SINGLE, schemas.ProblemFormType.MCQ_MULTI]:
            return "See options"
            
        return "Not specified"
        
    def _generate_latex_preamble(self, metadata: Dict[str, Any]) -> str:
        """Generate LaTeX preamble."""
        return """\\documentclass[12pt]{article}
\\usepackage[margin=1in]{geometry}
\\usepackage{amsmath,amssymb,amsthm}
\\usepackage{enumitem}
\\usepackage{graphicx}
\\usepackage{tikz}
\\usepackage{tasks}
\\usepackage{fancyhdr}
\\usepackage{hyperref}

\\pagestyle{fancy}
\\fancyhf{}
\\rhead{\\thepage}
\\lhead{DPP - """ + metadata.get("subject", "Physics") + """}

\\setlength{\\parindent}{0pt}
\\setlength{\\parskip}{6pt}"""

    def _generate_latex_header(self, metadata: Dict[str, Any]) -> str:
        """Generate LaTeX document header."""
        topics_str = ", ".join(metadata.get("topics", [])[:5])  # Limit to first 5 topics
        if len(metadata.get("topics", [])) > 5:
            topics_str += ", ..."
            
        return f"""
\\title{{{metadata.get("title", "Daily Practice Problems")}}}
\\author{{Subject: {metadata.get("subject", "Physics")} \\\\ Topics: {topics_str} \\\\ Problems: {metadata.get("total_problems", 0)}}}
\\date{{Generated: {datetime.now().strftime("%B %d, %Y")}}}"""

    def _generate_instructions_section(self) -> str:
        """Generate instructions section."""
        return """\\section*{Instructions}
\\begin{itemize}
\\item Attempt all problems within the given time limit
\\item Show all working clearly
\\item Use appropriate units in your final answers
\\item For multiple choice questions, select the best answer
\\item Refer to the answer key for verification
\\end{itemize}"""

    def _generate_readme(self, metadata: Dict[str, Any]) -> str:
        """Generate README content."""
        topics_list = "\n".join(f"- {topic}" for topic in metadata.get("topics", []))
        chapters_list = "\n".join(f"- {chapter}" for chapter in metadata.get("chapters", []))
        
        return f"""# {metadata.get("title", "Daily Practice Problems")}

## Overview
- **Subject**: {metadata.get("subject", "Physics")}
- **Total Problems**: {metadata.get("total_problems", 0)}
- **Generated**: {metadata.get("generated_at", "Unknown")}
- **Difficulty Range**: {metadata.get("difficulty_range", "Mixed")}

## Topics Covered
{topics_list}

## Chapters Covered  
{chapters_list}

## File Structure
- `main.tex` - Main DPP document with all problems
- `answer_key.tex` - Separate answer key
- `src/` - Individual problem files
- `solutions/` - Individual solution files
- `metadata/` - Analysis and metadata files
- `compile.sh` - LaTeX compilation script

## Usage
1. Compile the main document: `pdflatex main.tex`
2. Or use the provided script: `./compile.sh`
3. View the generated PDF

## Statistics
- **Chapters Covered**: {metadata.get("statistics", {}).get("chapters_covered", 0)}
- **Topics Covered**: {metadata.get("statistics", {}).get("topics_covered", 0)}
- **Problem Types**: {", ".join(metadata.get("problem_types", []))}

## Problem Distribution
{self._format_distribution_for_readme(metadata.get("statistics", {}))}
"""

    def _generate_compile_script(self) -> str:
        """Generate LaTeX compilation script."""
        return """#!/bin/bash
# LaTeX compilation script for DPP

echo "Compiling main DPP document..."
pdflatex main.tex
pdflatex main.tex  # Second pass for references

echo "Compiling answer key..."
pdflatex answer_key.tex

echo "Cleaning up auxiliary files..."
rm -f *.aux *.log *.out *.toc

echo "Compilation complete!"
echo "Generated files:"
echo "  - main.pdf (Main DPP document)"
echo "  - answer_key.pdf (Answer key)"
"""

    def _analyze_difficulty_range(self, difficulties: List[int]) -> str:
        """Analyze difficulty range from difficulty values."""
        if not difficulties:
            return "Mixed"
            
        min_diff = min(difficulties)
        max_diff = max(difficulties)
        
        diff_map = {1: "Easy", 2: "Medium", 3: "Hard"}
        
        if min_diff == max_diff:
            return diff_map.get(min_diff, "Unknown")
        else:
            return f"{diff_map.get(min_diff, 'Unknown')} to {diff_map.get(max_diff, 'Unknown')}"
            
    def _analyze_difficulty_distribution(self, difficulties: List[int]) -> Dict[str, int]:
        """Analyze distribution of difficulties."""
        distribution = {"Easy": 0, "Medium": 0, "Hard": 0}
        diff_map = {1: "Easy", 2: "Medium", 3: "Hard"}
        
        for diff in difficulties:
            level = diff_map.get(diff, "Unknown")
            if level in distribution:
                distribution[level] += 1
                
        return distribution
        
    def _analyze_type_distribution(self, problem_types: List[str]) -> Dict[str, int]:
        """Analyze distribution of problem types."""
        distribution = {}
        for ptype in problem_types:
            distribution[ptype] = distribution.get(ptype, 0) + 1
        return distribution
        
    def _analyze_topic_breakdown(self, problems: List[schemas.ProblemRecord]) -> Dict[str, Any]:
        """Analyze topic breakdown."""
        topic_counts = {}
        topic_problems = {}
        
        for problem in problems:
            if problem.metadata.topics:
                for topic in problem.metadata.topics:
                    topic_counts[topic] = topic_counts.get(topic, 0) + 1
                    if topic not in topic_problems:
                        topic_problems[topic] = []
                    topic_problems[topic].append(problem.problem_id)
                    
        return {
            "topic_counts": topic_counts,
            "topic_problems": topic_problems,
            "total_topics": len(topic_counts),
        }
        
    def _analyze_difficulty_breakdown(self, problems: List[schemas.ProblemRecord]) -> Dict[str, Any]:
        """Analyze difficulty breakdown."""
        difficulty_counts = {}
        difficulty_problems = {}
        
        for problem in problems:
            diff = problem.metadata.difficulty
            if diff:
                diff_name = {1: "Easy", 2: "Medium", 3: "Hard"}.get(diff, "Unknown")
                difficulty_counts[diff_name] = difficulty_counts.get(diff_name, 0) + 1
                if diff_name not in difficulty_problems:
                    difficulty_problems[diff_name] = []
                difficulty_problems[diff_name].append(problem.problem_id)
                
        return {
            "difficulty_counts": difficulty_counts,
            "difficulty_problems": difficulty_problems,
            "total_difficulties": len(difficulty_counts),
        }
        
    def _format_distribution_for_readme(self, stats: Dict[str, Any]) -> str:
        """Format distribution statistics for README."""
        lines = []
        
        if "difficulty_distribution" in stats:
            lines.append("### Difficulty Distribution")
            for level, count in stats["difficulty_distribution"].items():
                lines.append(f"- {level}: {count} problems")
            lines.append("")
            
        if "type_distribution" in stats:
            lines.append("### Problem Type Distribution")
            for ptype, count in stats["type_distribution"].items():
                lines.append(f"- {ptype}: {count} problems")
                
        return "\n".join(lines)