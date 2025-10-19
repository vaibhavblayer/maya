"""
Example integration of LaTeX Template Engine with Git-based workflow.

This module demonstrates how to use the LaTeX template engine in the context
of Maya's Git-based problem storage system.
"""

from pathlib import Path
from typing import Dict, Any

from maya.core.latex_templates import (
    LaTeXTemplateEngine, 
    TemplateContext, 
    TemplateType,
    TemplateFileManager
)
from maya.core.schemas import ProblemFormType, Subject
from maya.core.git_directory import GitDirectoryManager


class GitTemplateIntegration:
    """
    Integration class for using LaTeX templates with Git-based storage.
    
    This class demonstrates how to combine the template engine with
    Git directory management for complete problem creation workflow.
    """
    
    def __init__(self, repo_root: Path):
        """
        Initialize the integration.
        
        Args:
            repo_root: Root path of the Git repository
        """
        self.repo_root = Path(repo_root)
        self.maya_dir = self.repo_root / ".maya"
        
        # Initialize components
        self.template_engine = LaTeXTemplateEngine()
        self.template_manager = TemplateFileManager(self.maya_dir)
        
        # Ensure .maya/templates directory exists
        self.template_manager.templates_dir.mkdir(parents=True, exist_ok=True)
    
    def create_canonical_problem_files(
        self, 
        problem_id: str,
        subject: str,
        chapter: str,
        topics: list,
        difficulty: int,
        statement: str,
        solution: str = None,
        **kwargs
    ) -> Dict[str, Path]:
        """
        Create all files for a canonical problem using templates.
        
        Args:
            problem_id: Unique problem identifier
            subject: Subject name
            chapter: Chapter name
            topics: List of topics
            difficulty: Difficulty level (1-3)
            statement: Problem statement
            solution: Solution text
            **kwargs: Additional context data
            
        Returns:
            Dictionary mapping file types to their paths
        """
        # Create template context
        context = TemplateContext(
            problem_id=problem_id,
            subject=subject,
            chapter=chapter,
            topics=topics,
            difficulty=difficulty,
            statement=statement,
            solution=solution,
            **kwargs
        )
        
        # Generate LaTeX content
        latex_content = self.template_engine.generate_canonical_template(context)
        
        # Create problem directory
        problem_dir = self.repo_root / "canonical" / problem_id
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Write files
        files_created = {}
        
        # Write problem.tex
        problem_file = problem_dir / "problem.tex"
        problem_file.write_text(latex_content, encoding='utf-8')
        files_created['problem'] = problem_file
        
        # Write metadata.yaml
        metadata_content = self._generate_metadata_yaml(context)
        metadata_file = problem_dir / "metadata.yaml"
        metadata_file.write_text(metadata_content, encoding='utf-8')
        files_created['metadata'] = metadata_file
        
        return files_created
    
    def create_derived_problem_files(
        self,
        parent_id: str,
        problem_type: ProblemFormType,
        context_data: Dict[str, Any]
    ) -> Dict[str, Path]:
        """
        Create files for a derived problem using templates.
        
        Args:
            parent_id: ID of the parent canonical problem
            problem_type: Type of derived problem
            context_data: Context data for template rendering
            
        Returns:
            Dictionary mapping file types to their paths
        """
        # Create derived problem ID
        derived_id = f"{parent_id}_{problem_type.value}"
        
        # Create template context
        context = TemplateContext(
            problem_id=derived_id,
            parent_id=parent_id,
            **context_data
        )
        
        # Generate LaTeX content
        latex_content = self.template_engine.generate_derived_template(problem_type, context)
        
        # Create problem directory
        problem_dir = self.repo_root / "derived" / derived_id
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Write files
        files_created = {}
        
        # Write problem.tex
        problem_file = problem_dir / "problem.tex"
        problem_file.write_text(latex_content, encoding='utf-8')
        files_created['problem'] = problem_file
        
        # Write metadata.yaml
        metadata_content = self._generate_metadata_yaml(context)
        metadata_file = problem_dir / "metadata.yaml"
        metadata_file.write_text(metadata_content, encoding='utf-8')
        files_created['metadata'] = metadata_file
        
        # Write parent.yaml
        parent_content = self._generate_parent_yaml(parent_id, "derived", problem_type.value)
        parent_file = problem_dir / "parent.yaml"
        parent_file.write_text(parent_content, encoding='utf-8')
        files_created['parent'] = parent_file
        
        return files_created
    
    def create_variant_problem_files(
        self,
        parent_id: str,
        strategy: str,
        variant_number: int,
        context_data: Dict[str, Any]
    ) -> Dict[str, Path]:
        """
        Create files for a variant problem using templates.
        
        Args:
            parent_id: ID of the parent problem
            strategy: Variant generation strategy
            variant_number: Variant number
            context_data: Context data for template rendering
            
        Returns:
            Dictionary mapping file types to their paths
        """
        # Create variant problem ID
        variant_id = f"{parent_id}_var_{variant_number:03d}"
        
        # Create template context
        context = TemplateContext(
            problem_id=variant_id,
            parent_id=parent_id,
            variant_strategy=strategy,
            **context_data
        )
        
        # Generate LaTeX content
        latex_content = self.template_engine.generate_variant_template(strategy, context)
        
        # Create problem directory
        problem_dir = self.repo_root / "variants" / variant_id
        problem_dir.mkdir(parents=True, exist_ok=True)
        
        # Write files
        files_created = {}
        
        # Write problem.tex
        problem_file = problem_dir / "problem.tex"
        problem_file.write_text(latex_content, encoding='utf-8')
        files_created['problem'] = problem_file
        
        # Write metadata.yaml
        metadata_content = self._generate_metadata_yaml(context)
        metadata_file = problem_dir / "metadata.yaml"
        metadata_file.write_text(metadata_content, encoding='utf-8')
        files_created['metadata'] = metadata_file
        
        # Write parent.yaml
        parent_content = self._generate_parent_yaml(parent_id, "variant", strategy)
        parent_file = problem_dir / "parent.yaml"
        parent_file.write_text(parent_content, encoding='utf-8')
        files_created['parent'] = parent_file
        
        return files_created
    
    def setup_default_templates(self) -> None:
        """Set up default template files in .maya/templates directory."""
        self.template_manager.create_default_templates()
        print(f"✅ Default templates created in {self.template_manager.templates_dir}")
    
    def _generate_metadata_yaml(self, context: TemplateContext) -> str:
        """Generate metadata.yaml content."""
        return f"""# Problem Metadata
problem_id: {context.problem_id}
type: {"canonical" if not context.parent_id else ("derived" if "_var_" not in context.problem_id else "variant")}
subject: {context.subject.lower() if context.subject else "unknown"}
chapter: "{context.chapter or "Unknown"}"
topics:
{self._format_yaml_list(context.topics)}
difficulty: {context.difficulty or 1}
tags:
{self._format_yaml_list(context.tags)}
concepts:
{self._format_yaml_list(context.concepts)}
created_at: "{self._get_current_timestamp()}"
status: "draft"
"""
    
    def _generate_parent_yaml(self, parent_id: str, relationship_type: str, subtype: str) -> str:
        """Generate parent.yaml content."""
        return f"""# Parent Relationship Metadata
parent_id: {parent_id}
relationship_type: {relationship_type}
{relationship_type}_type: {subtype}
generation_timestamp: "{self._get_current_timestamp()}"
"""
    
    def _format_yaml_list(self, items: list) -> str:
        """Format a list for YAML output."""
        if not items:
            return "  []"
        return "\n".join(f"  - \"{item}\"" for item in items)
    
    def _get_current_timestamp(self) -> str:
        """Get current timestamp in ISO format."""
        from datetime import datetime
        return datetime.now().isoformat()


# Example usage
def example_usage():
    """Demonstrate how to use the Git template integration."""
    
    # Initialize integration (assuming we have a Git repo at ./test_repo)
    repo_path = Path("./test_repo")
    integration = GitTemplateIntegration(repo_path)
    
    # Set up default templates
    integration.setup_default_templates()
    
    # Create a canonical problem
    canonical_files = integration.create_canonical_problem_files(
        problem_id="phy_001",
        subject="Physics",
        chapter="Mechanics",
        topics=["Force", "Newton's Laws"],
        difficulty=2,
        statement="A block of mass 5 kg is pushed with a force of 20 N. Find the acceleration.",
        solution="Using F = ma, we get a = F/m = 20/5 = 4 m/s²",
        tags=["mechanics", "force"],
        concepts=["Newton's second law"]
    )
    
    print("✅ Canonical problem created:")
    for file_type, path in canonical_files.items():
        print(f"  {file_type}: {path}")
    
    # Create a derived MCQ problem
    derived_files = integration.create_derived_problem_files(
        parent_id="phy_001",
        problem_type=ProblemFormType.MCQ_SINGLE,
        context_data={
            "subject": "Physics",
            "chapter": "Mechanics", 
            "topics": ["Force", "Newton's Laws"],
            "difficulty": 2,
            "statement": "A block of mass 5 kg is pushed with a force of 20 N. What is the acceleration?",
            "solution": "Using F = ma, we get a = F/m = 20/5 = 4 m/s²",
            "options": {
                "A": "2 m/s²",
                "B": "4 m/s²",
                "C": "6 m/s²", 
                "D": "8 m/s²"
            },
            "correct_answer": "B"
        }
    )
    
    print("\n✅ Derived MCQ problem created:")
    for file_type, path in derived_files.items():
        print(f"  {file_type}: {path}")
    
    # Create a numerical variant
    variant_files = integration.create_variant_problem_files(
        parent_id="phy_001",
        strategy="numerical",
        variant_number=1,
        context_data={
            "subject": "Physics",
            "chapter": "Mechanics",
            "topics": ["Force", "Newton's Laws"],
            "difficulty": 2,
            "statement": "A block of mass 8 kg is pushed with a force of 32 N. Find the acceleration.",
            "solution": "Using F = ma, we get a = F/m = 32/8 = 4 m/s²",
            "options": {
                "A": "2 m/s²",
                "B": "4 m/s²",
                "C": "6 m/s²",
                "D": "8 m/s²"
            },
            "correct_answer": "B"
        }
    )
    
    print("\n✅ Variant problem created:")
    for file_type, path in variant_files.items():
        print(f"  {file_type}: {path}")


if __name__ == "__main__":
    example_usage()