"""Problem generation commands."""

from pathlib import Path
from typing import Optional
import click
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

# Removed SQLite dependency - using Git-based storage
from maya.core import repository, schemas
from maya.ai_tools import DerivedGenerator
from maya.ai_tools.derived import DerivedProblemError
from .status import get_status_tracker

console = Console()


@click.group()
@click.help_option("-h", "--help")
def generate() -> None:
    """Problem generation commands.
    
    Generate derived problem variants using AI models.
    Supports multiple question types and batch processing.
    
    Examples:
        maya generate derived phy_123 --to mcq_single    # Single variant
        maya generate batch phy_123 phy_456 --types mcq  # Multiple problems
        maya --chat-mode generate derived phy_123 --to integer  # With chat UI
    """


@generate.command("derived")
@click.argument("problem_id")
@click.option(
    "--to",
    "to_type",
    type=click.Choice([ft.value for ft in schemas.ProblemFormType], case_sensitive=False),
    required=True,
    help="Derived problem type to generate (mcq_single, mcq_multi, integer, subjective, etc.)",
)
@click.option(
    "--payload-file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help="JSON file containing the derived problem payload (default: use AI generation)",
)
@click.option(
    "--prompt-version",
    default=None,
    help="Identifier for the prompt template used (default: latest)",
)
@click.option(
    "--status",
    type=click.Choice([s.value for s in schemas.DerivedProblemStatus], case_sensitive=False),
    default=schemas.DerivedProblemStatus.DRAFT.value,
    show_default=True,
    help="Status of the generated problem",
)
@click.option(
    "--version",
    type=int,
    default=None,
    help="Override the version number (default: next available)",
)
@click.option("--pdf-path", default=None, help="Path to generated PDF (default: none)")
@click.option("--pdf-hash", default=None, help="PDF content hash (default: none)")
@click.option("--thumbnail-path", default=None, help="Path to preview image (default: none)")
@click.option("--review-notes", default=None, help="Human review feedback (default: none)")
@click.option("--use-llm/--no-llm",
    default=True,
    show_default=True,
    help="Generate using an LLM instead of providing a payload file",
)
@click.option("--model",
    default="gpt-5",
    show_default=True,
    help="OpenAI model to use when --use-llm is enabled",
)
@click.option(
    "--reset-engine",
    "reset_engine_flag",
    is_flag=True,
    default=False,
    show_default=True,
    help="Reload the database engine before generating the derived problem",
)
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def generate_derived(
    problem_id: str,
    to_type: str,
    payload_file: Optional[Path],
    prompt_version: Optional[str],
    status: str,
    version: Optional[int],
    pdf_path: Optional[str],
    pdf_hash: Optional[str],
    thumbnail_path: Optional[str],
    review_notes: Optional[str],
    use_llm: bool,
    model: str,
    reset_engine_flag: bool,
    chat_mode: bool,
) -> None:
    """Record or generate a derived problem for an existing canonical problem.
    
    DEPRECATED: Use 'maya local derive' instead.
    This command will be removed in a future version.
    """
    # Show deprecation warning
    click.secho("⚠️  DEPRECATED: 'maya generate derived' is deprecated.", fg="yellow")
    click.secho(f"   Use 'maya local derive {problem_id} --to-type {to_type}' instead.", fg="yellow")
    click.secho("   This command will be removed in a future version.", fg="yellow")
    click.echo()
    # Git-based storage doesn't require database initialization
    pass

    derived_type = schemas.ProblemFormType(to_type)
    status_enum = schemas.DerivedProblemStatus(status)
    tracker = get_status_tracker()

    if payload_file is None:
        if not use_llm:
            raise click.ClickException("Provide --payload-file or enable --use-llm.")
        
        if chat_mode:
            console.print(f"🤖 [bold cyan]Generating {derived_type.value} variant[/bold cyan]")
            console.print(f"📋 Problem ID: [blue]{problem_id}[/blue]")
            console.print(f"🧠 Model: [yellow]{model}[/yellow]")
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                task = progress.add_task("🔄 Generating with LLM...", total=None)
                
                try:
                    generator = DerivedGenerator(model=model)
                    result = generator.generate(
                        problem_id,
                        derived_type,
                        status=status_enum,
                        prompt_version=prompt_version,
                        review_notes=review_notes,
                    )
                    
                    progress.update(task, description="✅ Generation complete!")
                    
                    token_usage = result.usage
                    tracker.update_chat_activity(
                        model=model,
                        tokens_used=token_usage.get('total_tokens', 0),
                        operation=f"generate_{derived_type.value}",
                        file_path=problem_id
                    )
                    
                    console.print(f"✅ [green]Generated {derived_type.value} version {result.version}[/green]")
                    console.print(f"📊 Tokens: input={token_usage.get('input_tokens', 0)}, "
                                f"output={token_usage.get('output_tokens', 0)}, "
                                f"total={token_usage.get('total_tokens', 0)}")
                    
                except DerivedProblemError as exc:
                    progress.update(task, description="❌ Generation failed!")
                    console.print(f"❌ [red]Error: {exc}[/red]")
                    raise click.ClickException(str(exc)) from exc
        else:
            # Original mode
            generator = DerivedGenerator(model=model)
            try:
                result = generator.generate(
                    problem_id,
                    derived_type,
                    status=status_enum,
                    prompt_version=prompt_version,
                    review_notes=review_notes,
                )
                
                token_usage = result.usage
                tracker.update_chat_activity(
                    model=model,
                    tokens_used=token_usage.get('total_tokens', 0),
                    operation=f"generate_{derived_type.value}",
                    file_path=problem_id
                )
                
                click.secho(
                    f"Derived problem generated via LLM for {problem_id} type={derived_type.value} version={result.version}",
                    fg="green",
                )
                click.echo(
                    f"Token usage: input={token_usage.get('input_tokens', 0)}, "
                    f"output={token_usage.get('output_tokens', 0)}, total={token_usage.get('total_tokens', 0)}"
                )
            except DerivedProblemError as exc:
                raise click.ClickException(str(exc)) from exc
        return

    # Handle payload file mode
    try:
        import json
        payload_data = json.loads(payload_file.read_text())
    except json.JSONDecodeError as exc:
        raise click.ClickException(f"Invalid JSON in {payload_file}: {exc}") from exc

    payload = schemas.DerivedProblemPayload.model_validate(payload_data)

    repo = repository.ProblemRepository()
    if version is None:
        version = repo.next_derived_version(problem_id, derived_type)
    derived_record = schemas.DerivedProblemRecord(
        derived_type=derived_type,
        status=status_enum,
        version=version,
        prompt_version=prompt_version,
        payload=payload,
        pdf_path=pdf_path,
        pdf_hash=pdf_hash,
        thumbnail_path=thumbnail_path,
        review_notes=review_notes,
    )
    repo.add_derived_problem(problem_id, derived_record)

    if chat_mode:
        console.print(f"✅ [green]Derived problem recorded: {problem_id} → {derived_type.value} v{version}[/green]")
    else:
        click.secho(
            f"Derived problem recorded for {problem_id} type={derived_type.value} version={version}",
            fg="green",
        )


@generate.command("batch")
@click.argument("problem_ids", nargs=-1, required=True)
@click.option(
    "--types",
    multiple=True,
    type=click.Choice([ft.value for ft in schemas.ProblemFormType], case_sensitive=False),
    default=["mcq_single", "integer"],
    show_default=True,
    help="Problem types to generate (repeat for multiple)",
)
@click.option("--model", default="gpt-5", show_default=True, help="Model to use for generation")
@click.option("--chat-mode", is_flag=True, default=False, show_default=True, help="Enable chat-style progress reporting")
@click.help_option("-h", "--help")
def generate_batch(
    problem_ids: tuple[str, ...],
    types: tuple[str, ...],
    model: str,
    chat_mode: bool,
) -> None:
    """Generate multiple derived problems in batch."""
    # Git-based storage doesn't require database initialization
    pass
    
    if not types:
        types = ("mcq_single", "integer")  # Default types
    
    tracker = get_status_tracker()
    generator = DerivedGenerator(model=model)
    
    total_tasks = len(problem_ids) * len(types)
    
    if chat_mode:
        console.print(f"🚀 [bold cyan]Batch Generation Starting[/bold cyan]")
        console.print(f"📊 {len(problem_ids)} problems × {len(types)} types = {total_tasks} tasks")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("Generating problems...", total=total_tasks)
            current = 0
            
            for problem_id in problem_ids:
                for type_str in types:
                    current += 1
                    derived_type = schemas.ProblemFormType(type_str)
                    
                    progress.update(task, description=f"🔄 {problem_id} → {type_str}")
                    tracker.update_pipeline_status("batch_generate", current, total_tasks, 
                                                 f"{problem_id}:{type_str}")
                    
                    try:
                        result = generator.generate(problem_id, derived_type)
                        
                        token_usage = result.usage
                        tracker.update_chat_activity(
                            model=model,
                            tokens_used=token_usage.get('total_tokens', 0),
                            operation=f"batch_generate_{type_str}",
                            file_path=problem_id
                        )
                        
                        console.print(f"✅ [green]{problem_id} → {type_str} v{result.version}[/green]")
                        
                    except Exception as e:
                        console.print(f"❌ [red]{problem_id} → {type_str}: {e}[/red]")
                    
                    progress.update(task, advance=1)
            
            console.print(f"✅ [green]Batch generation complete![/green]")
    else:
        # Original mode
        click.echo(f"🚀 Batch Generation: {total_tasks} tasks")
        
        for problem_id in problem_ids:
            for type_str in types:
                derived_type = schemas.ProblemFormType(type_str)
                try:
                    result = generator.generate(problem_id, derived_type)
                    click.secho(f"✅ {problem_id} → {type_str} v{result.version}", fg="green")
                except Exception as e:
                    click.secho(f"❌ {problem_id} → {type_str}: {e}", fg="red")


def register_generation_commands(cli_group: click.Group) -> None:
    """Register generation commands with the main CLI group."""
    cli_group.add_command(generate)