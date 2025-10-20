"""
LaTeX Editor Commands for Maya Git-Based Workflow.

This module provides commands to help content creators edit LaTeX files effectively,
including validation, preview, and editing assistance.
"""

import click
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Any
import yaml
import os

from maya.core.content.latex_templates import LaTeXTemplateEngine, TemplateContext, TemplateType
from maya.core.content.latex_pipeline import LaTeXValidator, ValidationResult
from maya.core.content.latex_editor_helpers import LaTeXEditingAssistant, LaTeXSnippetManager
from maya.core.schemas import ProblemFormType, Subject


@click.group()
def latex():
    """LaTeX editing and validation commands."""
    pass


@latex.command()
@click.argument('problem_path', type=click.Path(exists=True, path_type=Path))
@click.option('--watch', '-w', is_flag=True, help='Watch file for changes and auto-validate')
@click.option('--compile', '-c', is_flag=True, help='Compile to PDF for preview')
def validate(problem_path: Path, watch: bool, compile: bool):
    """
    Validate LaTeX file for syntax and compilation errors.
    
    PROBLEM_PATH: Path to problem directory or LaTeX file
    """
    try:
        # Determine if path is directory or file
        if problem_path.is_dir():
            latex_file = problem_path / "problem.tex"
            if not latex_file.exists():
                click.echo(f"❌ No problem.tex found in {problem_path}")
                return
        else:
            latex_file = problem_path
            
        if not latex_file.exists():
            click.echo(f"❌ LaTeX file not found: {latex_file}")
            return
            
        validator = LaTeXValidator()
        
        def validate_file():
            """Validate the LaTeX file and show results."""
            click.echo(f"🔍 Validating {latex_file}...")
            
            try:
                content = latex_file.read_text(encoding='utf-8')
                result = validator.validate_problem(content)
                
                # Show validation results
                if result.is_valid:
                    click.echo("✅ LaTeX validation passed!")
                    if result.preview_path and result.preview_path.exists():
                        click.echo(f"📄 PDF preview: {result.preview_path}")
                        if compile:
                            _open_pdf_preview(result.preview_path)
                else:
                    click.echo("❌ LaTeX validation failed:")
                    for error in result.errors or []:
                        click.echo(f"   • {error}")
                        
                # Show detailed results
                click.echo(f"   Syntax: {'✅' if result.syntax_valid else '❌'}")
                click.echo(f"   Compiles: {'✅' if result.compiles else '❌'}")
                click.echo(f"   Content: {'✅' if result.content_complete else '❌'}")
                click.echo(f"   TikZ: {'✅' if result.tikz_valid else '❌'}")
                
            except Exception as e:
                click.echo(f"❌ Error during validation: {e}")
                
        # Initial validation
        validate_file()
        
        # Watch mode
        if watch:
            click.echo(f"👀 Watching {latex_file} for changes... (Press Ctrl+C to stop)")
            try:
                import time
                last_modified = latex_file.stat().st_mtime
                
                while True:
                    time.sleep(1)
                    current_modified = latex_file.stat().st_mtime
                    if current_modified > last_modified:
                        click.echo("\n📝 File changed, re-validating...")
                        validate_file()
                        last_modified = current_modified
                        
            except KeyboardInterrupt:
                click.echo("\n👋 Stopped watching file.")
                
    except Exception as e:
        click.echo(f"❌ Error: {e}")


@latex.command()
@click.argument('problem_path', type=click.Path(exists=True, path_type=Path))
@click.option('--editor', '-e', help='Editor to use (default: $EDITOR or vim)')
@click.option('--validate-on-save', is_flag=True, help='Validate after editing')
def edit(problem_path: Path, editor: Optional[str], validate_on_save: bool):
    """
    Open LaTeX file in editor with validation support.
    
    PROBLEM_PATH: Path to problem directory or LaTeX file
    """
    try:
        # Determine LaTeX file path
        if problem_path.is_dir():
            latex_file = problem_path / "problem.tex"
            if not latex_file.exists():
                click.echo(f"❌ No problem.tex found in {problem_path}")
                return
        else:
            latex_file = problem_path
            
        if not latex_file.exists():
            click.echo(f"❌ LaTeX file not found: {latex_file}")
            return
            
        # Determine editor
        if not editor:
            editor = os.environ.get('EDITOR', 'vim')
            
        # Show file info before editing
        click.echo(f"📝 Opening {latex_file} in {editor}")
        
        # Get file modification time before editing
        original_mtime = latex_file.stat().st_mtime
        
        # Open in editor
        try:
            subprocess.run([editor, str(latex_file)], check=True)
        except subprocess.CalledProcessError:
            click.echo(f"❌ Failed to open {editor}")
            return
        except FileNotFoundError:
            click.echo(f"❌ Editor '{editor}' not found")
            return
            
        # Check if file was modified
        new_mtime = latex_file.stat().st_mtime
        if new_mtime > original_mtime:
            click.echo("📝 File was modified")
            
            if validate_on_save:
                click.echo("🔍 Validating changes...")
                validator = LaTeXValidator()
                content = latex_file.read_text(encoding='utf-8')
                result = validator.validate_problem(content)
                
                if result.is_valid:
                    click.echo("✅ Validation passed!")
                else:
                    click.echo("❌ Validation failed:")
                    for error in result.errors or []:
                        click.echo(f"   • {error}")
        else:
            click.echo("📄 No changes made")
            
    except Exception as e:
        click.echo(f"❌ Error: {e}")


@latex.command()
@click.argument('problem_path', type=click.Path(exists=True, path_type=Path))
@click.option('--output', '-o', type=click.Path(path_type=Path), help='Output PDF path')
@click.option('--open', '-p', 'open_pdf', is_flag=True, help='Open PDF after compilation')
def compile(problem_path: Path, output: Optional[Path], open_pdf: bool):
    """
    Compile LaTeX file to PDF.
    
    PROBLEM_PATH: Path to problem directory or LaTeX file
    """
    try:
        # Determine LaTeX file path
        if problem_path.is_dir():
            latex_file = problem_path / "problem.tex"
            if not latex_file.exists():
                click.echo(f"❌ No problem.tex found in {problem_path}")
                return
        else:
            latex_file = problem_path
            
        if not latex_file.exists():
            click.echo(f"❌ LaTeX file not found: {latex_file}")
            return
            
        click.echo(f"🔨 Compiling {latex_file}...")
        
        # Use validator to compile (it handles template wrapping)
        validator = LaTeXValidator()
        content = latex_file.read_text(encoding='utf-8')
        result = validator.validate_problem(content)
        
        if result.compiles and result.preview_path:
            if output:
                # Copy to specified output path
                import shutil
                shutil.copy2(result.preview_path, output)
                click.echo(f"✅ PDF saved to: {output}")
                pdf_path = output
            else:
                click.echo(f"✅ PDF compiled: {result.preview_path}")
                pdf_path = result.preview_path
                
            if open_pdf:
                _open_pdf_preview(pdf_path)
        else:
            click.echo("❌ Compilation failed:")
            for error in result.errors or []:
                click.echo(f"   • {error}")
                
    except Exception as e:
        click.echo(f"❌ Error: {e}")


@latex.command()
@click.argument('problem_type', type=click.Choice([
    'canonical', 'mcq_single', 'mcq_multi', 'integer', 'subjective',
    'assertion_reason', 'match_type', 'comprehension'
]))
@click.option('--output', '-o', type=click.Path(path_type=Path), help='Output file path')
def template(problem_type: str, output: Optional[Path]):
    """
    Generate LaTeX template for a specific problem type.
    
    PROBLEM_TYPE: Type of problem template to generate
    """
    try:
        engine = LaTeXTemplateEngine()
        
        # Map string to TemplateType
        template_type = TemplateType(problem_type)
        
        # Create sample context
        context = engine.create_sample_context(template_type)
        
        # Generate template
        if template_type == TemplateType.CANONICAL:
            template_content = engine.generate_canonical_template(context)
        elif template_type.value.startswith('variant'):
            strategy = template_type.value.split('_')[1]
            template_content = engine.generate_variant_template(strategy, context)
        else:
            # Map to ProblemFormType
            form_type_map = {
                'mcq_single': ProblemFormType.MCQ_SINGLE,
                'mcq_multi': ProblemFormType.MCQ_MULTI,
                'integer': ProblemFormType.INTEGER,
                'subjective': ProblemFormType.SUBJECTIVE,
                'assertion_reason': ProblemFormType.ASSERTION_REASON,
                'match_type': ProblemFormType.MATCH_TYPE,
                'comprehension': ProblemFormType.COMPREHENSION,
            }
            form_type = form_type_map[problem_type]
            template_content = engine.generate_derived_template(form_type, context)
        
        # Output template
        if output:
            output.write_text(template_content, encoding='utf-8')
            click.echo(f"✅ Template saved to: {output}")
        else:
            click.echo("📄 Generated template:")
            click.echo("=" * 50)
            click.echo(template_content)
            click.echo("=" * 50)
            
    except Exception as e:
        click.echo(f"❌ Error: {e}")


@latex.command()
@click.option('--problem-type', type=click.Choice(['mcq', 'integer', 'subjective', 'tikz']), help='Get tips for specific problem type')
def tips(problem_type: Optional[str]):
    """
    Show LaTeX editing tips for content creators.
    """
    assistant = LaTeXEditingAssistant()
    tips_list = assistant.get_editing_tips(problem_type)
    
    if problem_type:
        click.echo(f"💡 LaTeX editing tips for {problem_type.upper()} problems:")
    else:
        click.echo("💡 General LaTeX editing tips:")
        
    for i, tip in enumerate(tips_list, 1):
        click.echo(f"   {i}. {tip}")


@latex.command()
def snippets():
    """
    Show available LaTeX snippets for common patterns.
    """
    snippet_manager = LaTeXSnippetManager()
    snippets_list = snippet_manager.list_snippets()
    
    click.echo("📝 Available LaTeX snippets:")
    for name, description in snippets_list.items():
        click.echo(f"   • {name}: {description}")
        
    click.echo("\n💡 Use 'maya latex snippet <name>' to insert a snippet")


@latex.command()
@click.argument('snippet_name')
@click.option('--output', '-o', type=click.Path(path_type=Path), help='Save snippet to file')
def snippet(snippet_name: str, output: Optional[Path]):
    """
    Insert a LaTeX snippet for common patterns.
    
    SNIPPET_NAME: Name of the snippet to insert
    """
    snippet_manager = LaTeXSnippetManager()
    content = snippet_manager.get_snippet(snippet_name)
    
    if not content:
        available = list(snippet_manager.list_snippets().keys())
        click.echo(f"❌ Snippet '{snippet_name}' not found")
        click.echo(f"Available snippets: {', '.join(available)}")
        return
        
    if output:
        output.write_text(content, encoding='utf-8')
        click.echo(f"✅ Snippet saved to: {output}")
    else:
        click.echo(f"📝 Snippet '{snippet_name}':")
        click.echo("=" * 50)
        click.echo(content)
        click.echo("=" * 50)


@latex.command()
@click.argument('problem_path', type=click.Path(exists=True, path_type=Path))
def check(problem_path: Path):
    """
    Check LaTeX file for common issues and provide suggestions.
    
    PROBLEM_PATH: Path to problem directory or LaTeX file
    """
    try:
        # Determine LaTeX file path
        if problem_path.is_dir():
            latex_file = problem_path / "problem.tex"
            metadata_file = problem_path / "metadata.yaml"
        else:
            latex_file = problem_path
            metadata_file = problem_path.parent / "metadata.yaml"
            
        if not latex_file.exists():
            click.echo(f"❌ LaTeX file not found: {latex_file}")
            return
            
        content = latex_file.read_text(encoding='utf-8')
        
        click.echo(f"🔍 Checking {latex_file}...")
        
        # Use editing assistant for comprehensive checking
        assistant = LaTeXEditingAssistant()
        
        # Detect LaTeX errors
        latex_errors = assistant.detect_errors(content)
        
        # Basic checks
        issues = []
        suggestions = []
        
        # Add detected errors to issues
        for error in latex_errors:
            issues.append(f"Line {error.line_number}: {error.message}")
            if error.suggested_fix:
                suggestions.append(f"Fix for line {error.line_number}: {error.suggested_fix}")
        
        # Determine problem type from metadata or filename
        problem_type = None
        if metadata_file.exists():
            try:
                metadata = yaml.safe_load(metadata_file.read_text())
                if 'type' in metadata:
                    problem_type = metadata['type']
                elif 'mcq' in str(latex_file).lower():
                    problem_type = 'mcq_single'
                elif 'integer' in str(latex_file).lower():
                    problem_type = 'integer'
                elif 'subjective' in str(latex_file).lower():
                    problem_type = 'subjective'
            except Exception:
                issues.append("Could not read metadata.yaml")
        
        # Validate problem structure
        if problem_type:
            is_valid, structure_issues = assistant.validate_problem_structure(content, problem_type)
            issues.extend(structure_issues)
        
        # Check for required elements
        if '\\documentclass' not in content and len(content.strip()) > 0:
            suggestions.append("Consider adding document structure (will be auto-wrapped during compilation)")
            
        # Check for problem-specific elements
        if 'problem' in latex_file.name.lower():
            if not any(keyword in content.lower() for keyword in ['find', 'calculate', 'determine', 'show', 'prove']):
                suggestions.append("Problem statement might be missing action words (find, calculate, etc.)")
                
        # Check for solution
        if '\\begin{solution}' not in content and '\\textbf{Solution}' not in content:
            suggestions.append("Consider adding a solution section")
            
        # Check metadata consistency
        if metadata_file.exists():
            try:
                metadata = yaml.safe_load(metadata_file.read_text())
                if 'difficulty' in metadata:
                    difficulty = metadata['difficulty']
                    if difficulty == 3 and len(content) < 200:
                        suggestions.append("High difficulty problem seems short - consider adding more detail")
                    elif difficulty == 1 and len(content) > 1000:
                        suggestions.append("Low difficulty problem seems long - consider simplifying")
            except Exception:
                if "Could not read metadata.yaml" not in issues:
                    issues.append("Could not read metadata.yaml")
                
        # Show results
        if not issues and not suggestions:
            click.echo("✅ No issues found!")
        else:
            if issues:
                click.echo("❌ Issues found:")
                for issue in issues:
                    click.echo(f"   • {issue}")
                    
            if suggestions:
                click.echo("💡 Suggestions:")
                for suggestion in suggestions:
                    click.echo(f"   • {suggestion}")
                    
        # Show file stats
        lines = len(content.splitlines())
        chars = len(content)
        click.echo(f"\n📊 File stats: {lines} lines, {chars} characters")
        
        # Show editing tips if there are issues
        if issues or suggestions:
            click.echo(f"\n💡 Run 'maya latex tips' for general editing help")
            if problem_type:
                click.echo(f"💡 Run 'maya latex tips --problem-type {problem_type}' for specific tips")
        
    except Exception as e:
        click.echo(f"❌ Error: {e}")


@latex.command()
@click.argument('problem_path', type=click.Path(exists=True, path_type=Path))
@click.option('--backup', '-b', is_flag=True, help='Create backup before formatting')
def format(problem_path: Path, backup: bool):
    """
    Format LaTeX file for better readability.
    
    PROBLEM_PATH: Path to problem directory or LaTeX file
    """
    try:
        # Determine LaTeX file path
        if problem_path.is_dir():
            latex_file = problem_path / "problem.tex"
            if not latex_file.exists():
                click.echo(f"❌ No problem.tex found in {problem_path}")
                return
        else:
            latex_file = problem_path
            
        if not latex_file.exists():
            click.echo(f"❌ LaTeX file not found: {latex_file}")
            return
            
        # Read original content
        original_content = latex_file.read_text(encoding='utf-8')
        
        # Create backup if requested
        if backup:
            backup_file = latex_file.with_suffix('.tex.bak')
            backup_file.write_text(original_content, encoding='utf-8')
            click.echo(f"💾 Backup created: {backup_file}")
        
        # Format the content
        assistant = LaTeXEditingAssistant()
        formatted_content = assistant.format_code(original_content)
        
        # Write formatted content
        latex_file.write_text(formatted_content, encoding='utf-8')
        
        click.echo(f"✅ Formatted {latex_file}")
        
        # Show diff stats
        original_lines = len(original_content.splitlines())
        formatted_lines = len(formatted_content.splitlines())
        
        if original_lines != formatted_lines:
            click.echo(f"📊 Lines changed: {original_lines} → {formatted_lines}")
        else:
            click.echo("📊 Indentation and spacing improved")
            
    except Exception as e:
        click.echo(f"❌ Error: {e}")


def _open_pdf_preview(pdf_path: Path) -> None:
    """Open PDF file with system default viewer."""
    try:
        import platform
        system = platform.system()
        
        if system == "Darwin":  # macOS
            subprocess.run(["open", str(pdf_path)])
        elif system == "Linux":
            subprocess.run(["xdg-open", str(pdf_path)])
        elif system == "Windows":
            subprocess.run(["start", str(pdf_path)], shell=True)
        else:
            click.echo(f"📄 PDF available at: {pdf_path}")
            
    except Exception:
        click.echo(f"📄 PDF available at: {pdf_path}")


# Add to main CLI
def register_latex_commands(cli_group):
    """Register LaTeX commands with main CLI."""
    cli_group.add_command(latex)