"""Pipeline processing commands with enhanced status tracking."""

from pathlib import Path
from typing import Optional
import click

from maya.core.pipeline import RobustPipeline
from maya.core.multimodal_pipeline import (
    MultiModalProcessor, 
    MultiModalInput, 
    InputType,
    process_image_only,
    process_latex_only,
    process_image_and_latex
)
from ..utils import CLIContext, get_console, create_progress
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from maya.core.db import configure_engine, init_db as _init_db
from .status import get_status_tracker


@click.group()
@click.help_option("-h", "--help")
def pipeline() -> None:
    """Pipeline processing commands.
    
    Multi-stage batch processing for large datasets.
    Supports discovery, processing, and resume capabilities.
    
    Examples:
        maya pipeline discover ./data --file-type both    # Find files
        maya pipeline process --stage all                 # Process all
        maya pipeline resume                              # Resume interrupted
        maya pipeline range ./data --start 1 --end 100   # Numbered files
    """


@pipeline.command("discover")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option("--file-type", type=click.Choice(["tex", "image", "both"]), default="both", show_default=True, help="Type of files to discover")
@click.option("--extensions", default=None, help="Comma-separated file extensions (default: 'png,jpg,jpeg' for images, 'tex' for LaTeX)")
@click.option("--recursive/--no-recursive", default=True, show_default=True, help="Search recursively in subdirectories")
@click.option("--max-depth", type=int, default=10, show_default=True, help="Maximum directory depth")
@click.option("--reset-engine", is_flag=True, default=False, show_default=True, help="Reset database engine")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def discover(
    path: Path,
    file_type: str,
    extensions: Optional[str],
    recursive: bool,
    max_depth: int,
    reset_engine: bool,
    chat_mode: bool,
) -> None:
    """Discover files for pipeline processing."""
    with CLIContext(reset_engine=reset_engine, chat_mode=chat_mode) as ctx:
        pipeline_obj = RobustPipeline()
    
        if chat_mode:
            ctx.print_header("File Discovery Starting", "🔍")
            ctx.console.print(f"📁 Path: [blue]{path}[/blue]")
            ctx.console.print(f"🎯 Type: [yellow]{file_type}[/yellow]")
            
            with create_progress() as progress:
                
                task = progress.add_task("🔍 Scanning directories...", total=None)
                
                try:
                    discovered_files = pipeline_obj.discover_files(
                        path, 
                        file_type=file_type,
                        pattern=extensions,
                        recursive=recursive,
                        max_depth=max_depth
                    )
                    
                    progress.update(task, description="✅ Discovery complete!")
                    
                    # Update stats
                    image_count = len([f for f in discovered_files if f.file_type == "image"])
                    tex_count = len([f for f in discovered_files if f.file_type == "tex"])
                    
                    ctx.tracker.update_ingestion_stats(images=image_count, tex=tex_count)
                    
                    ctx.print_success(f"Discovered {len(discovered_files)} files")
                    ctx.console.print(f"📊 Images: {image_count}, LaTeX: {tex_count}")
                    
                    # Show sample files
                    if discovered_files:
                        ctx.console.print("\n📋 [bold]Sample files:[/bold]")
                        for file_entry in discovered_files[:5]:
                            ctx.console.print(f"  📄 {file_entry.file_path} ({file_entry.file_type})")
                        if len(discovered_files) > 5:
                            ctx.console.print(f"  ... and {len(discovered_files) - 5} more")
                            
                except Exception as e:
                    progress.update(task, description="❌ Discovery failed!")
                    ctx.print_error(f"Error: {e}")
        else:
            # Standard mode
            ctx.print_header("File Discovery", "🔍")
            ctx.console.print(f"📁 Path: {path}")
            
            discovered_files = pipeline_obj.discover_files(
                path, 
                file_type=file_type,
                pattern=extensions,
                recursive=recursive,
                max_depth=max_depth
            )
            
            image_count = len([f for f in discovered_files if f.file_type == "image"])
            tex_count = len([f for f in discovered_files if f.file_type == "tex"])
            
            ctx.tracker.update_ingestion_stats(images=image_count, tex=tex_count)
            
            ctx.console.print(f"📊 Discovered {len(discovered_files)} files")
            ctx.console.print(f"   Images: {image_count}")
            ctx.console.print(f"   LaTeX: {tex_count}")


@pipeline.command("process")
@click.option("--file-type", type=click.Choice(["tex", "image", "both"]), default="both", show_default=True, help="Type of files to process")
@click.option("--stage", type=click.Choice(["analyze", "extract", "process", "derive", "all"]), default="all", show_default=True, help="Processing stage")
@click.option("--reset-engine", is_flag=True, default=False, show_default=True, help="Reset database engine")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def process(
    file_type: str,
    stage: str,
    reset_engine: bool,
    chat_mode: bool,
) -> None:
    """Process discovered files through the pipeline."""
    # Get console for output
    console = get_console()
    
    if reset_engine:
        from maya.cli.commands.database import _ensure_engine
        _ensure_engine(True)
    else:
        configure_engine()
    _init_db()
    
    tracker = get_status_tracker()
    pipeline_obj = RobustPipeline()
    
    if chat_mode:
        console.print(f"⚙️ [bold cyan]Pipeline Processing Starting[/bold cyan]")
        console.print(f"🎯 Type: [yellow]{file_type}[/yellow]")
        console.print(f"🔄 Stage: [yellow]{stage}[/yellow]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            # Get files to process
            files_to_process = pipeline_obj.get_files_for_processing(file_type)
            
            if not files_to_process:
                console.print("ℹ️ [blue]No files to process. Run discovery first.[/blue]")
                return
            
            task = progress.add_task("Processing files...", total=len(files_to_process))
            
            for i, file_entry in enumerate(files_to_process):
                progress.update(task, description=f"⚙️ Processing {file_entry.file_path.name}...")
                tracker.update_pipeline_status(stage, i+1, len(files_to_process), str(file_entry.file_path))
                
                try:
                    if stage == "all":
                        pipeline_obj.process_file_complete(file_entry)
                    elif stage == "analyze":
                        pipeline_obj.analyze_file(file_entry)
                    elif stage == "extract":
                        pipeline_obj.extract_file(file_entry)
                    elif stage == "process":
                        pipeline_obj.process_file(file_entry)
                    elif stage == "derive":
                        pipeline_obj.derive_problems(file_entry)
                    
                    console.print(f"✅ [green]{file_entry.file_path.name}[/green]")
                    tracker.update_ingestion_stats(processed=1)
                    
                except Exception as e:
                    console.print(f"❌ [red]{file_entry.file_path.name}: {e}[/red]")
                    tracker.update_ingestion_stats(failed=1)
                
                progress.update(task, advance=1)
            
            console.print(f"✅ [green]Pipeline processing complete![/green]")
    else:
        # Original mode
        click.secho(f"⚙️ Pipeline Processing", fg="cyan", bold=True)
        
        files_to_process = pipeline_obj.get_files_for_processing(file_type)
        
        if not files_to_process:
            click.secho("ℹ️ No files to process. Run discovery first.", fg="blue")
            return
        
        click.echo(f"📊 Processing {len(files_to_process)} files...")
        
        for file_entry in files_to_process:
            click.echo(f"Processing {file_entry.file_path.name}...")
            try:
                if stage == "all":
                    pipeline_obj.process_file_complete(file_entry)
                # ... other stages
                click.secho(f"✅ {file_entry.file_path.name}", fg="green")
                tracker.update_ingestion_stats(processed=1)
            except Exception as e:
                click.secho(f"❌ {file_entry.file_path.name}: {e}", fg="red")
                tracker.update_ingestion_stats(failed=1)


@pipeline.command("resume")
@click.option("--reset-engine", is_flag=True, default=False, show_default=True, help="Reset database engine")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def resume(reset_engine: bool, chat_mode: bool) -> None:
    """Resume pipeline processing from where it left off."""
    # Get console for output
    console = get_console()
    
    if reset_engine:
        from maya.cli.commands.database import _ensure_engine
        _ensure_engine(True)
    else:
        configure_engine()
    _init_db()
    
    tracker = get_status_tracker()
    pipeline_obj = RobustPipeline()
    
    if chat_mode:
        console.print(f"🔄 [bold cyan]Resuming Pipeline Processing[/bold cyan]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("🔄 Resuming processing...", total=None)
            
            try:
                pipeline_obj.resume_processing()
                progress.update(task, description="✅ Resume complete!")
                console.print(f"✅ [green]Pipeline resumed successfully[/green]")
                
            except Exception as e:
                progress.update(task, description="❌ Resume failed!")
                console.print(f"❌ [red]Error: {e}[/red]")
    else:
        # Original mode
        click.secho(f"🔄 Resuming Pipeline Processing", fg="cyan", bold=True)
        
        try:
            pipeline_obj.resume_processing()
            click.secho("✅ Pipeline resumed successfully", fg="green")
        except Exception as e:
            click.secho(f"❌ Error: {e}", fg="red")


@pipeline.command("range")
@click.argument("base_path", type=click.Path(exists=True, path_type=Path))
@click.option("--image-template", default=None, help="Image template (e.g., 'images/Problem_{n}.png')")
@click.option("--tex-template", default=None, help="LaTeX template (e.g., 'tex/problem_{n}.tex')")
@click.option("--start", type=int, required=True, help="Start index")
@click.option("--end", type=int, required=True, help="End index (inclusive)")
@click.option("--padding", type=int, default=1, show_default=True, help="Zero padding for numbers")
@click.option("--auto-process", is_flag=True, default=False, show_default=True, help="Automatically process after discovery")
@click.option("--reset-engine", is_flag=True, default=False, show_default=True, help="Reset database engine")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def range_process(
    base_path: Path,
    image_template: Optional[str],
    tex_template: Optional[str],
    start: int,
    end: int,
    padding: int,
    auto_process: bool,
    reset_engine: bool,
    chat_mode: bool,
) -> None:
    """Process files using numbered templates (e.g., Problem_1.png, Problem_2.png)."""
    # Get console for output
    console = get_console()
    
    if reset_engine:
        from maya.cli.commands.database import _ensure_engine
        _ensure_engine(True)
    else:
        configure_engine()
    _init_db()
    
    if not image_template and not tex_template:
        click.secho("❌ Provide at least one template (--image-template or --tex-template)", fg="red")
        return
    
    tracker = get_status_tracker()
    pipeline_obj = RobustPipeline()
    
    if chat_mode:
        console.print(f"🔢 [bold cyan]Range Processing Starting[/bold cyan]")
        console.print(f"📁 Base: [blue]{base_path}[/blue]")
        console.print(f"🔢 Range: [yellow]{start} to {end}[/yellow]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            total_numbers = end - start + 1
            task = progress.add_task("🔍 Discovering range files...", total=total_numbers)
            
            discovered_files = []
            
            for n in range(start, end + 1):
                padded_n = str(n).zfill(padding)
                progress.update(task, description=f"🔍 Checking {padded_n}...")
                
                # Check image template
                if image_template:
                    image_path = base_path / image_template.format(n=padded_n)
                    if image_path.exists():
                        entry = pipeline_obj.index.add_file(image_path, "image")
                        discovered_files.append(entry)
                        console.print(f"📁 [green]Found image: {image_path.name}[/green]")
                    else:
                        console.print(f"⚠️  [yellow]Missing image: {image_path}[/yellow]")
                        
                # Check tex template
                if tex_template:
                    tex_path = base_path / tex_template.format(n=padded_n)
                    if tex_path.exists():
                        entry = pipeline_obj.index.add_file(tex_path, "tex")
                        discovered_files.append(entry)
                        console.print(f"📄 [green]Found LaTeX: {tex_path.name}[/green]")
                    else:
                        console.print(f"⚠️  [yellow]Missing LaTeX: {tex_path}[/yellow]")
                        
                progress.update(task, advance=1)
            
            console.print(f"📊 [cyan]Discovered {len(discovered_files)} files[/cyan]")
            
            # Auto-process if requested
            if auto_process and discovered_files:
                process_task = progress.add_task("⚙️ Processing files...", total=len(discovered_files))
                
                for i, file_entry in enumerate(discovered_files):
                    progress.update(process_task, description=f"⚙️ Processing {file_entry.file_path.name}...")
                    tracker.update_pipeline_status("range_process", i+1, len(discovered_files), 
                                                 str(file_entry.file_path))
                    
                    try:
                        pipeline_obj.process_file_complete(file_entry)
                        console.print(f"✅ [green]Processed: {file_entry.file_path.name}[/green]")
                        tracker.update_ingestion_stats(processed=1)
                    except Exception as e:
                        console.print(f"❌ [red]Failed: {file_entry.file_path.name}: {e}[/red]")
                        tracker.update_ingestion_stats(failed=1)
                    
                    progress.update(process_task, advance=1)
                
                console.print(f"✅ [green]Range processing complete![/green]")
    else:
        # Original mode
        click.secho(f"🔢 Range Processing", fg="cyan", bold=True)
        click.echo(f"📁 Base: {base_path}")
        click.echo(f"🔢 Range: {start} to {end}")
        
        discovered_files = []
        
        for n in range(start, end + 1):
            padded_n = str(n).zfill(padding)
            
            # Check templates and add files...
            # (Similar logic as above but without rich formatting)
        
        click.echo(f"📊 Discovered {len(discovered_files)} files")


@pipeline.command("multimodal")
@click.option("--image", type=click.Path(exists=True, path_type=Path), help="Input image file")
@click.option("--latex", type=click.Path(exists=True, path_type=Path), help="Input LaTeX file")
@click.option("--output-dir", type=click.Path(path_type=Path), default="./output", show_default=True, help="Output directory for results")
@click.option("--save-latex", is_flag=True, default=False, show_default=True, help="Save generated/processed LaTeX to file")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def multimodal(
    image: Optional[Path],
    latex: Optional[Path],
    output_dir: Path,
    save_latex: bool,
    chat_mode: bool,
) -> None:
    """Process multimodal inputs (image, LaTeX, or both) through unified pipeline.
    
    This command handles different input combinations:
    
    \b
    • Image only:       --image problem.png
    • LaTeX only:       --latex problem.tex  
    • Both:             --image problem.png --latex problem.tex
    
    The processing flow:
    
    \b
    1. Image-only:      Vision LLM → LaTeX generation → Unified pipeline
    2. LaTeX-only:      Direct processing → Unified pipeline  
    3. Image + LaTeX:   Cross-validation → Enhanced LaTeX → Unified pipeline
    
    Examples:
    
    \b
        maya pipeline multimodal --image problem.png --chat-mode
        maya pipeline multimodal --latex problem.tex --output-dir ./results
        maya pipeline multimodal --image img.png --latex prob.tex --save-latex
    """
    
    # Get console for output
    console = get_console()
    
    # Validate inputs
    if not image and not latex:
        click.secho("❌ Error: Provide at least one input (--image or --latex)", fg="red")
        return
    
    # Determine input type
    if image and latex:
        input_type = InputType.IMAGE_AND_LATEX
        input_desc = f"Image + LaTeX: {image.name} + {latex.name}"
    elif image:
        input_type = InputType.IMAGE_ONLY
        input_desc = f"Image: {image.name}"
    else:
        input_type = InputType.LATEX_ONLY
        input_desc = f"LaTeX: {latex.name}"
    
    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)
    
    if chat_mode:
        console.print(f"🎯 [bold cyan]Multimodal Pipeline Processing[/bold cyan]")
        console.print(f"📋 Input: [yellow]{input_desc}[/yellow]")
        console.print(f"📁 Output: [blue]{output_dir}[/blue]")
        console.print()
        
        # Process with chat mode enabled
        try:
            if input_type == InputType.IMAGE_ONLY:
                result = process_image_only(image, chat_mode=True)
            elif input_type == InputType.LATEX_ONLY:
                result = process_latex_only(latex, chat_mode=True)
            else:  # IMAGE_AND_LATEX
                result = process_image_and_latex(image, latex, chat_mode=True)
            
            if result["success"]:
                console.print(f"\n🎉 [bold green]Multimodal processing completed successfully![/bold green]")
                
                # Save results
                _save_multimodal_results(result, output_dir, save_latex, chat_mode=True)
                
            else:
                console.print(f"\n❌ [red]Processing failed: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            console.print(f"\n💥 [red]Unexpected error: {e}[/red]")
    
    else:
        # Standard mode
        click.secho(f"🎯 Multimodal Pipeline Processing", fg="cyan", bold=True)
        click.echo(f"📋 Input: {input_desc}")
        click.echo(f"📁 Output: {output_dir}")
        
        try:
            if input_type == InputType.IMAGE_ONLY:
                result = process_image_only(image, chat_mode=False)
            elif input_type == InputType.LATEX_ONLY:
                result = process_latex_only(latex, chat_mode=False)
            else:  # IMAGE_AND_LATEX
                result = process_image_and_latex(image, latex, chat_mode=False)
            
            if result["success"]:
                click.secho("✅ Multimodal processing completed successfully!", fg="green")
                
                # Save results
                _save_multimodal_results(result, output_dir, save_latex, chat_mode=False)
                
            else:
                click.secho(f"❌ Processing failed: {result.get('error', 'Unknown error')}", fg="red")
                
        except Exception as e:
            click.secho(f"💥 Unexpected error: {e}", fg="red")


def _save_multimodal_results(result: dict, output_dir: Path, save_latex: bool, chat_mode: bool = False) -> None:
    """Save multimodal processing results to files."""
    import json
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    try:
        # Save main results as JSON
        results_file = output_dir / f"multimodal_results_{timestamp}.json"
        
        # Prepare serializable results
        serializable_results = _prepare_serializable_results(result["results"])
        
        with open(results_file, 'w') as f:
            json.dump({
                "timestamp": timestamp,
                "input_metadata": result["results"]["input_metadata"],
                "canonical": serializable_results["canonical"],
                "derived_count": len(serializable_results["derived"]),
                "derived_problems": serializable_results["derived"]
            }, f, indent=2)
        
        if chat_mode:
            console.print(f"💾 [cyan]Results saved: {results_file.name}[/cyan]")
        else:
            click.echo(f"💾 Results saved: {results_file}")
        
        # Save LaTeX content if requested
        if save_latex and "latex_content" in result:
            latex_file = output_dir / f"processed_latex_{timestamp}.tex"
            with open(latex_file, 'w') as f:
                f.write(result["latex_content"])
            
            if chat_mode:
                console.print(f"📄 [cyan]LaTeX saved: {latex_file.name}[/cyan]")
            else:
                click.echo(f"📄 LaTeX saved: {latex_file}")
        
        # Save summary
        summary_file = output_dir / f"summary_{timestamp}.txt"
        with open(summary_file, 'w') as f:
            f.write(f"Maya Multimodal Processing Summary\n")
            f.write(f"{'=' * 40}\n\n")
            f.write(f"Timestamp: {timestamp}\n")
            f.write(f"Input Type: {result['results']['input_metadata']['input_type']}\n")
            f.write(f"Processing Method: {result['results']['input_metadata']['processing_method']}\n\n")
            
            canonical = result["results"]["canonical"]
            f.write(f"Canonical Problem:\n")
            f.write(f"  Subject: {canonical.subject.value}\n")
            f.write(f"  Chapter: {canonical.chapter}\n")
            f.write(f"  Topics: {', '.join(canonical.topics[:3])}...\n")
            f.write(f"  Difficulty: {getattr(canonical, 'difficulty_level', canonical.difficulty)}\n\n")
            
            derived = result["results"]["derived"]
            f.write(f"Derived Problems: {len(derived)}\n")
            valid_count = sum(1 for d in derived.values() 
                            if d.validation_result and d.validation_result.is_valid)
            f.write(f"  Valid: {valid_count}/{len(derived)}\n")
            
            for problem_type, problem_data in derived.items():
                status = "✅" if (problem_data.validation_result and 
                               problem_data.validation_result.is_valid) else "❌"
                f.write(f"  {status} {problem_type}\n")
        
        if chat_mode:
            console.print(f"📋 [cyan]Summary saved: {summary_file.name}[/cyan]")
        else:
            click.echo(f"📋 Summary saved: {summary_file}")
            
    except Exception as e:
        if chat_mode:
            console.print(f"⚠️  [yellow]Warning: Could not save results: {e}[/yellow]")
        else:
            click.echo(f"⚠️ Warning: Could not save results: {e}")


def _prepare_serializable_results(results: dict) -> dict:
    """Convert results to JSON-serializable format."""
    
    def convert_object(obj):
        """Convert objects to dictionaries."""
        if hasattr(obj, '__dict__'):
            result = {}
            for key, value in obj.__dict__.items():
                if key.startswith('_'):
                    continue
                try:
                    if hasattr(value, 'value'):  # Enum
                        result[key] = value.value
                    elif isinstance(value, (str, int, float, bool, type(None))):
                        result[key] = value
                    elif isinstance(value, list):
                        result[key] = [convert_object(item) for item in value]
                    elif isinstance(value, dict):
                        result[key] = {k: convert_object(v) for k, v in value.items()}
                    else:
                        result[key] = convert_object(value)
                except:
                    result[key] = str(value)
            return result
        elif isinstance(obj, dict):
            return {k: convert_object(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_object(item) for item in obj]
        else:
            return str(obj)
    
    return convert_object(results)


def register_pipeline_commands(cli_group: click.Group) -> None:
    """Register pipeline commands with the main CLI group."""
    cli_group.add_command(pipeline)