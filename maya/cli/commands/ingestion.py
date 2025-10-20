"""Ingestion commands with enhanced status tracking."""

import uuid
from pathlib import Path
from typing import Optional, List
import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

# Removed SQLite dependency - using Git-based storage
from maya.core import repository, schemas
from maya.core.ingestion import GitBasedIngestionWorkflow
from .status import get_status_tracker

console = Console()


@click.group()
@click.help_option("-h", "--help")
def ingest() -> None:
    """Problem ingestion commands.
    
    DEPRECATED: Use 'maya local ingest' instead.
    These commands will be removed in a future version.
    
    Ingest problems from images, LaTeX files, or batch directories.
    Supports AI classification, transcription, and metadata extraction.
    
    Examples:
        maya local ingest --generate-latex               # Recommended approach
        maya ingest image problem.png                    # DEPRECATED
        maya ingest pair image.png solution.tex         # DEPRECATED
        maya ingest batch --image-dir ./problems        # DEPRECATED
    """
    # Show deprecation warning for the group
    click.secho("⚠️  DEPRECATED: 'maya ingest' commands are deprecated.", fg="yellow")
    click.secho("   Use 'maya local ingest' instead for Git-based storage.", fg="yellow")
    click.secho("   These commands will be removed in a future version.", fg="yellow")
    click.echo()


@ingest.command("image")
@click.argument("image_path", type=click.Path(exists=True, path_type=Path))
@click.option("--subject", default=None, help="Override subject classification (default: AI-detected)")
@click.option("--chapter", default=None, help="Override chapter classification (default: AI-detected)")
@click.option("--topic", "topics", multiple=True, help="Override topics (repeat for multiple, default: AI-detected)")
@click.option("--difficulty", type=int, default=None, help="Override difficulty (1=Easy, 2=Medium, 3=Hard, default: AI-detected)")
@click.option("--problem-id", default=None, help="Custom problem ID (default: auto-generated)")
@click.option("--no-interactive", is_flag=True, default=False, show_default=True, help="Skip interactive confirmations")
@click.option("--auto-variants", is_flag=True, default=False, show_default=True, help="Automatically generate common variants")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def ingest_image(
    image_path: Path,
    subject: Optional[str],
    chapter: Optional[str],
    topics: tuple[str, ...],
    difficulty: Optional[int],
    problem_id: Optional[str],
    no_interactive: bool,
    auto_variants: bool,
    chat_mode: bool,
) -> None:
    """Ingest a single image with AI classification and transcription.
    
    This command:
    1. Classifies the image to determine subject, chapter, topics, type, difficulty
    2. Transcribes the image to LaTeX using configured models
    3. Saves the problem to Git repository
    4. Optionally generates variants
    
    Example:
        maya ingest image problem1.png
        maya ingest image problem1.png --subject physics --chapter "Kinematics"
    """
    # Git-based ingestion - no database setup needed
    tracker = get_status_tracker()
    workflow = GitBasedIngestionWorkflow(Path.cwd())
    
    if chat_mode:
        console.print("🚀 [bold cyan]Starting Image Ingestion[/bold cyan]")
        console.print(f"📁 Processing: [blue]{image_path}[/blue]")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            # Classification step
            classify_task = progress.add_task("🔍 Classifying image...", total=100)
            progress.update(classify_task, advance=30)
            
            # Transcription step  
            transcribe_task = progress.add_task("📝 Transcribing to LaTeX...", total=100)
            progress.update(transcribe_task, advance=50)
            
            # Git save step
            save_task = progress.add_task("💾 Saving to Git repository...", total=100)
            
            try:
                problem_id_result = workflow.ingest_image_with_templates(
                    image_path=image_path,
                    subject_override=subject,
                    chapter_override=chapter,
                    topics_override=list(topics) if topics else None,
                    difficulty_override=difficulty,
                    problem_id=problem_id,
                    interactive=not no_interactive,
                )
                
                progress.update(classify_task, completed=100)
                progress.update(transcribe_task, completed=100)
                progress.update(save_task, completed=100)
                
                if problem_id_result:
                    console.print(f"✅ [green]Successfully ingested as {problem_id_result}[/green]")
                    tracker.update_ingestion_stats(images=1, processed=1)
                    
                    if auto_variants:
                        variant_task = progress.add_task("🔄 Generating variants...", total=100)
                        workflow.generate_auto_variants([problem_id_result])
                        progress.update(variant_task, completed=100)
                        console.print("✅ [green]Variants generated[/green]")
                else:
                    console.print("❌ [red]Ingestion failed[/red]")
                    tracker.update_ingestion_stats(images=1, failed=1)
                    
            except Exception as e:
                console.print(f"❌ [red]Error: {e}[/red]")
                tracker.update_ingestion_stats(images=1, failed=1)
    else:
        # Original simple mode
        click.secho(f"🚀 Image Ingestion", fg="cyan", bold=True)
        click.secho(f"📁 Image: {image_path}", fg="blue")
        
        problem_id_result = workflow.ingest_image(
            image_path=image_path,
            subject_override=subject,
            chapter_override=chapter,
            topics_override=list(topics) if topics else None,
            difficulty_override=difficulty,
            problem_id=problem_id,
            interactive=not no_interactive,
        )
        
        if problem_id_result:
            tracker.update_ingestion_stats(images=1, processed=1)
            if auto_variants:
                workflow.generate_auto_variants([problem_id_result])
            else:
                workflow.ask_for_variants([problem_id_result])
        else:
            tracker.update_ingestion_stats(images=1, failed=1)
        
        click.echo(f"\n📊 Summary: {workflow.successes} succeeded, {workflow.failures} failed")


@ingest.command("pair")
@click.argument("image_path", type=click.Path(exists=True, path_type=Path))
@click.argument("tex_path", type=click.Path(exists=True, path_type=Path))
@click.option("--subject", default=None, help="Override subject (default: from LaTeX or AI-detected)")
@click.option("--chapter", default=None, help="Override chapter (default: from LaTeX or AI-detected)")
@click.option("--topic", "topics", multiple=True, help="Override topics (default: from LaTeX or AI-detected)")
@click.option("--difficulty", type=int, default=None, help="Override difficulty (default: from LaTeX or AI-detected)")
@click.option("--problem-id", default=None, help="Custom problem ID (default: auto-generated)")
@click.option("--no-interactive", is_flag=True, default=False, show_default=True, help="Skip interactive confirmations")
@click.option("--auto-variants", is_flag=True, default=False, show_default=True, help="Automatically generate variants")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def ingest_pair(
    image_path: Path,
    tex_path: Path,
    subject: Optional[str],
    chapter: Optional[str],
    topics: tuple[str, ...],
    difficulty: Optional[int],
    problem_id: Optional[str],
    no_interactive: bool,
    auto_variants: bool,
    chat_mode: bool,
) -> None:
    """Ingest image and LaTeX file together."""
    # Git-based ingestion - no database setup needed
    tracker = get_status_tracker()
    workflow = GitBasedIngestionWorkflow(Path.cwd())
    
    if chat_mode:
        console.print("🚀 [bold cyan]Starting Image+LaTeX Ingestion[/bold cyan]")
        console.print(f"📁 Image: [blue]{image_path}[/blue]")
        console.print(f"📄 LaTeX: [blue]{tex_path}[/blue]")
    else:
        click.secho(f"🚀 Image+LaTeX Ingestion", fg="cyan", bold=True)
        click.secho(f"📁 Image: {image_path}", fg="blue")
        click.secho(f"📄 LaTeX: {tex_path}", fg="blue")
    
    problem_id_result = workflow.ingest_image_and_tex(
        image_path=image_path,
        tex_path=tex_path,
        subject_override=subject,
        chapter_override=chapter,
        topics_override=list(topics) if topics else None,
        difficulty_override=difficulty,
        problem_id=problem_id,
        interactive=not no_interactive,
    )
    
    if problem_id_result:
        tracker.update_ingestion_stats(images=1, tex=1, processed=1)
        if auto_variants:
            workflow.generate_auto_variants([problem_id_result])
    else:
        tracker.update_ingestion_stats(images=1, tex=1, failed=1)
    
    if chat_mode:
        if problem_id_result:
            console.print(f"✅ [green]Successfully ingested as {problem_id_result}[/green]")
        else:
            console.print("❌ [red]Ingestion failed[/red]")
    else:
        click.echo(f"\n📊 Summary: {workflow.successes} succeeded, {workflow.failures} failed")


@ingest.command("tex")
@click.argument("tex_path", type=click.Path(exists=True, path_type=Path))
@click.option("--subject", default=None, help="Override subject (default: from LaTeX metadata)")
@click.option("--chapter", default=None, help="Override chapter (default: from LaTeX metadata)")
@click.option("--topic", "topics", multiple=True, help="Override topics (default: from LaTeX metadata)")
@click.option("--difficulty", type=int, default=None, help="Override difficulty (default: from LaTeX metadata)")
@click.option("--problem-id", default=None, help="Custom problem ID (default: auto-generated)")
@click.option("--no-interactive", is_flag=True, default=False, show_default=True, help="Skip interactive confirmations")
@click.option("--auto-variants", is_flag=True, default=False, show_default=True, help="Automatically generate variants")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress with LLM visibility")
@click.option("--resume", is_flag=True, default=False, show_default=True, help="Resume from previous processing state")
@click.option("--recursive", "-r", is_flag=True, default=False, show_default=True, help="Process directory recursively")
@click.help_option("-h", "--help")
def ingest_tex(
    tex_path: Path,
    subject: Optional[str],
    chapter: Optional[str],
    topics: tuple[str, ...],
    difficulty: Optional[int],
    problem_id: Optional[str],
    no_interactive: bool,
    auto_variants: bool,
    chat_mode: bool,
    resume: bool,
    recursive: bool,
) -> None:
    """Ingest LaTeX files with resumable processing and chat mode visibility."""
    # Git-based ingestion - no database setup needed
    
    # Import multi-modal processor
    from maya.core.content.multimodal_pipeline import MultiModalProcessor, MultiModalInput, InputType
    
    tracker = get_status_tracker()
    workflow = GitBasedIngestionWorkflow(Path.cwd())
    
    # Handle directory vs single file
    if tex_path.is_dir():
        if chat_mode:
            console.print(f"🚀 [bold cyan]Enhanced LaTeX Directory Ingestion[/bold cyan]")
            console.print(f"📁 Directory: [blue]{tex_path}[/blue]")
            console.print(f"🔄 Recursive: [yellow]{recursive}[/yellow]")
            console.print(f"📋 Resume Mode: [yellow]{resume}[/yellow]")
        else:
            click.secho(f"🚀 LaTeX Directory Ingestion", fg="cyan", bold=True)
            click.secho(f"📁 Directory: {tex_path}", fg="blue")
        
        # Process directory with resumable state
        # Note: Directory processing needs to be implemented for Git-based workflow
        # For now, process files individually
        results = {"processed": 0, "failed": 0, "skipped": 0}
        tex_files = list(tex_path.rglob("*.tex") if recursive else tex_path.glob("*.tex"))
        
        for tex_file in tex_files:
            try:
                problem_id_result = workflow.ingest_tex_with_templates(
                    tex_path=tex_file,
                    subject_override=subject,
                    chapter_override=chapter,
                    topics_override=list(topics) if topics else None,
                    difficulty_override=difficulty,
                    interactive=not no_interactive,
                )
                
                if problem_id_result:
                    results["processed"] += 1
                    if auto_variants:
                        workflow.generate_auto_variants([problem_id_result])
                else:
                    results["failed"] += 1
                    
            except Exception as e:
                results["failed"] += 1
                if chat_mode:
                    console.print(f"❌ [red]Error processing {tex_file.name}: {e}[/red]")
                else:
                    click.secho(f"❌ Error processing {tex_file.name}: {e}", fg="red")
        
        if chat_mode:
            console.print(f"\n✅ [green]Directory processing complete![/green]")
            console.print(f"📊 Results: {results['processed']} processed, {results['failed']} failed, {results['skipped']} skipped")
        else:
            click.echo(f"\n📊 Summary: {results['processed']} processed, {results['failed']} failed")
    
    else:
        # Single file processing
        if chat_mode:
            console.print(f"🚀 [bold cyan]Enhanced LaTeX File Ingestion[/bold cyan]")
            console.print(f"📄 File: [blue]{tex_path}[/blue]")
        else:
            click.secho(f"🚀 LaTeX Ingestion", fg="cyan", bold=True)
            click.secho(f"📄 LaTeX: {tex_path}", fg="blue")
        
        problem_id_result = workflow.ingest_tex_with_templates(
            tex_path=tex_path,
            subject_override=subject,
            chapter_override=chapter,
            topics_override=list(topics) if topics else None,
            difficulty_override=difficulty,
            problem_id=problem_id,
            interactive=not no_interactive,
        )
        
        if problem_id_result:
            tracker.update_ingestion_stats(tex=1, processed=1)
            if auto_variants:
                # Generate variants using the old workflow for now
                from maya.core.ingestion import IngestionWorkflow
                old_workflow = IngestionWorkflow()
                old_workflow.generate_auto_variants([problem_id_result])
            if chat_mode:
                console.print(f"✅ [green]Successfully ingested as {problem_id_result}[/green]")
        else:
            tracker.update_ingestion_stats(tex=1, failed=1)
            if chat_mode:
                console.print("❌ [red]Ingestion failed[/red]")
        
        if not chat_mode:
            click.echo(f"\n📊 Summary: {workflow.successes} succeeded, {workflow.failures} failed")


@ingest.command("batch")
@click.option("--image-dir", type=click.Path(exists=True, path_type=Path), default=None, help="Directory containing images")
@click.option("--tex-dir", type=click.Path(exists=True, path_type=Path), default=None, help="Directory containing LaTeX files")
@click.option("--pattern", default=None, help="File pattern to match (default: '*.png' for images, '*.tex' for LaTeX)")
@click.option("--subject", default=None, help="Override subject for all files (default: individual detection)")
@click.option("--chapter", default=None, help="Override chapter for all files (default: individual detection)")
@click.option("--auto-variants", is_flag=True, default=False, show_default=True, help="Auto-generate variants for all problems")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def ingest_batch(
    image_dir: Optional[Path],
    tex_dir: Optional[Path],
    pattern: Optional[str],
    subject: Optional[str],
    chapter: Optional[str],
    auto_variants: bool,
    chat_mode: bool,
) -> None:
    """Batch ingest multiple files from directories."""
    if not image_dir and not tex_dir:
        click.secho("❌ Provide at least one of --image-dir or --tex-dir", fg="red")
        return
    
    # Git-based ingestion - no database setup needed
    tracker = get_status_tracker()
    workflow = GitBasedIngestionWorkflow(Path.cwd())
    
    # Collect files
    files_to_process: List[Path] = []
    
    if image_dir:
        pattern_to_use = pattern or "*.png"
        image_files = list(image_dir.glob(pattern_to_use))
        files_to_process.extend(image_files)
        tracker.update_ingestion_stats(images=len(image_files))
    
    if tex_dir:
        pattern_to_use = pattern or "*.tex"
        tex_files = list(tex_dir.glob(pattern_to_use))
        files_to_process.extend(tex_files)
        tracker.update_ingestion_stats(tex=len(tex_files))
    
    if not files_to_process:
        click.secho("❌ No files found to process", fg="red")
        return
    
    if chat_mode:
        console.print(f"🚀 [bold cyan]Batch Ingestion Starting[/bold cyan]")
        console.print(f"📊 Found {len(files_to_process)} files to process")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:
            
            task = progress.add_task("Processing files...", total=len(files_to_process))
            
            for i, file_path in enumerate(files_to_process):
                progress.update(task, description=f"Processing {file_path.name}...")
                tracker.update_pipeline_status("batch_ingest", i+1, len(files_to_process), str(file_path))
                
                try:
                    if file_path.suffix.lower() in ['.png', '.jpg', '.jpeg']:
                        result = workflow.ingest_image_with_templates(
                            image_path=file_path,
                            subject_override=subject,
                            chapter_override=chapter,
                            interactive=False,
                        )
                    elif file_path.suffix.lower() == '.tex':
                        result = workflow.ingest_tex_with_templates(
                            tex_path=file_path,
                            subject_override=subject,
                            chapter_override=chapter,
                            interactive=False,
                        )
                    else:
                        console.print(f"⚠️  Skipping unsupported file: {file_path}")
                        continue
                    
                    if result:
                        tracker.update_ingestion_stats(processed=1)
                        console.print(f"✅ [green]{file_path.name} → {result}[/green]")
                    else:
                        tracker.update_ingestion_stats(failed=1)
                        console.print(f"❌ [red]Failed: {file_path.name}[/red]")
                        
                except Exception as e:
                    tracker.update_ingestion_stats(failed=1)
                    console.print(f"❌ [red]Error processing {file_path.name}: {e}[/red]")
                
                progress.update(task, advance=1)
            
            console.print(f"✅ [green]Batch processing complete![/green]")
    else:
        # Original mode
        click.secho(f"🚀 Batch Ingestion", fg="cyan", bold=True)
        click.echo(f"📊 Processing {len(files_to_process)} files...")
        
        for file_path in files_to_process:
            click.echo(f"Processing {file_path.name}...")
            # Process file logic here...
    
    click.echo(f"\n📊 Final Summary: {workflow.successes} succeeded, {workflow.failures} failed")


def register_ingestion_commands(cli_group: click.Group) -> None:
    """Register ingestion commands with the main CLI group."""
    cli_group.add_command(ingest)