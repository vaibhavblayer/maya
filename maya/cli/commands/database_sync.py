"""
Database synchronization commands for Maya CLI.

This module provides CLI commands for managing the optional database
synchronization layer that works with Git-native storage.

This is a future enhancement feature that enables performance optimization
through optional database caching while maintaining Git as authoritative.
"""

import asyncio
import click
from pathlib import Path
from typing import Optional

from maya.core.storage.git_database_extractor import GitDatabaseExtractor
from maya.core.storage.git_database_sync import GitDatabaseSyncEngine


@click.group()
def database_sync():
    """Database synchronization commands (future enhancement)."""
    pass


@database_sync.command()
@click.option('--repo-path', '-r', type=click.Path(exists=True), default='.',
              help='Path to Git repository (default: current directory)')
@click.option('--problem-id', '-p', help='Extract specific problem by ID')
@click.option('--output-format', '-f', type=click.Choice(['json', 'yaml']), default='json',
              help='Output format for extracted data')
def extract(repo_path: str, problem_id: Optional[str], output_format: str):
    """
    Extract problem data from Git repository for database insertion.

    This command demonstrates the extraction engine that parses YAML metadata,
    LaTeX content, and relationships from Git repository structure.
    """
    async def run_extraction():
        repo_path_obj = Path(repo_path).resolve()

        if not repo_path_obj.exists():
            click.echo(
                f"Error: Repository path does not exist: {repo_path_obj}")
            return

        click.echo(f"Extracting data from repository: {repo_path_obj}")

        extractor = GitDatabaseExtractor(repo_path_obj)

        if problem_id:
            # Extract single problem
            click.echo(f"Extracting problem: {problem_id}")

            problem_data = await extractor.extract_single_problem(problem_id)

            if problem_data is None:
                click.echo(f"Problem not found: {problem_id}")
                return

            # Display extracted data
            click.echo("\n=== Extracted Problem Data ===")
            click.echo(f"Problem ID: {problem_data.problem_id}")
            click.echo(f"Problem Type: {problem_data.problem_type}")
            click.echo(f"File Path: {problem_data.file_path}")
            click.echo(f"Last Modified: {problem_data.last_modified}")
            click.echo(f"File Hash: {problem_data.file_hash}")

            # Display metadata
            if problem_data.metadata:
                click.echo("\n--- Metadata ---")
                for key, value in problem_data.metadata.items():
                    if key not in ['file_path', 'file_size', 'last_modified']:
                        click.echo(f"  {key}: {value}")

            # Display content summary
            if problem_data.content_sections:
                click.echo("\n--- Content Summary ---")
                content_sections = problem_data.content_sections.get(
                    'content_sections', {})
                for section_name, section_data in content_sections.items():
                    click.echo(f"  {section_name}:")
                    click.echo(
                        f"    Word count: {section_data.get('word_count', 0)}")
                    click.echo(
                        f"    Math expressions: {len(section_data.get('math_expressions', []))}")
                    click.echo(
                        f"    Complexity score: {section_data.get('complexity_score', 0)}")

            # Display relationships
            if problem_data.relationships:
                click.echo("\n--- Relationships ---")
                for rel in problem_data.relationships:
                    click.echo(
                        f"  {rel.get('relationship_type', 'unknown')}: {rel.get('parent_id', '')} -> {rel.get('child_id', '')}")

        else:
            # Extract all problems
            click.echo("Extracting all problems...")

            extraction_result = await extractor.extract_all_problems()

            click.echo("\n=== Extraction Results ===")
            click.echo(
                f"Problems extracted: {extraction_result.problems_extracted}")
            click.echo(
                f"Relationships extracted: {extraction_result.relationships_extracted}")
            click.echo(
                f"Content sections extracted: {extraction_result.content_sections_extracted}")

            if extraction_result.performance_metrics:
                click.echo("\n--- Performance Metrics ---")
                for key, value in extraction_result.performance_metrics.items():
                    if isinstance(value, float):
                        click.echo(f"  {key}: {value:.2f}")
                    else:
                        click.echo(f"  {key}: {value}")

            if extraction_result.errors:
                click.echo("\n--- Errors ---")
                for error in extraction_result.errors:
                    click.echo(f"  ❌ {error}")

            if extraction_result.warnings:
                click.echo("\n--- Warnings ---")
                for warning in extraction_result.warnings:
                    click.echo(f"  ⚠️  {warning}")

    # Run the async extraction
    asyncio.run(run_extraction())


@database_sync.command()
@click.option('--repo-path', '-r', type=click.Path(exists=True), default='.',
              help='Path to Git repository (default: current directory)')
@click.option('--install-hooks/--no-install-hooks', default=True,
              help='Install Git hooks for automatic sync')
def init_sync(repo_path: str, install_hooks: bool):
    """
    Initialize database synchronization for a Git repository.

    This command sets up the synchronization infrastructure including
    Git hooks for automatic database updates.
    """
    async def run_init():
        repo_path_obj = Path(repo_path).resolve()

        if not repo_path_obj.exists():
            click.echo(
                f"Error: Repository path does not exist: {repo_path_obj}")
            return

        # Check if it's a Git repository
        git_dir = repo_path_obj / '.git'
        if not git_dir.exists():
            click.echo(f"Error: Not a Git repository: {repo_path_obj}")
            click.echo("Initialize a Git repository first with: git init")
            return

        click.echo(
            f"Initializing database sync for repository: {repo_path_obj}")

        # Initialize sync engine without database interface (demonstration mode)
        sync_engine = GitDatabaseSyncEngine(
            repo_path_obj, database_interface=None)

        success = await sync_engine.initialize(install_hooks=install_hooks)

        if success:
            click.echo("✅ Database sync initialization successful!")

            if install_hooks:
                click.echo("\n📋 Git hooks installed:")
                hooks_dir = repo_path_obj / '.git' / 'hooks'
                for hook_file in ['post-commit', 'post-merge', 'post-checkout']:
                    hook_path = hooks_dir / hook_file
                    if hook_path.exists():
                        click.echo(f"  ✓ {hook_file}")
                    else:
                        click.echo(f"  ❌ {hook_file} (failed to install)")

                click.echo(
                    "\n💡 Note: Hooks are configured but require database interface for actual sync.")
                click.echo(
                    "    This is a demonstration of the future enhancement capability.")
            else:
                click.echo(
                    "Git hooks not installed (--no-install-hooks specified)")
        else:
            click.echo("❌ Database sync initialization failed!")

    # Run the async initialization
    asyncio.run(run_init())


@database_sync.command()
@click.option('--repo-path', '-r', type=click.Path(exists=True), default='.',
              help='Path to Git repository (default: current directory)')
def status(repo_path: str):
    """
    Show database synchronization status.

    Displays current sync state, Git status, and any pending operations.
    """
    repo_path_obj = Path(repo_path).resolve()

    if not repo_path_obj.exists():
        click.echo(f"Error: Repository path does not exist: {repo_path_obj}")
        return

    click.echo(f"Database sync status for: {repo_path_obj}")

    # Check Git repository
    git_dir = repo_path_obj / '.git'
    if not git_dir.exists():
        click.echo("❌ Not a Git repository")
        return

    click.echo("✅ Git repository detected")

    # Check for Maya structure
    maya_dir = repo_path_obj / '.maya'
    if maya_dir.exists():
        click.echo("✅ Maya configuration directory found")
    else:
        click.echo("⚠️  Maya configuration directory not found")

    # Check for Git hooks
    hooks_dir = git_dir / 'hooks'
    hook_files = ['post-commit', 'post-merge', 'post-checkout']
    installed_hooks = []

    for hook_file in hook_files:
        hook_path = hooks_dir / hook_file
        if hook_path.exists():
            # Check if it's our hook
            try:
                with open(hook_path, 'r') as f:
                    content = f.read()
                if 'maya-database-sync' in content:
                    installed_hooks.append(hook_file)
            except Exception:
                pass

    if installed_hooks:
        click.echo(
            f"✅ Maya sync hooks installed: {', '.join(installed_hooks)}")
    else:
        click.echo("⚠️  No Maya sync hooks found")

    # Check sync state file
    sync_state_file = maya_dir / 'sync_state.json' if maya_dir.exists() else None
    if sync_state_file and sync_state_file.exists():
        click.echo("✅ Sync state file found")
        try:
            import json
            with open(sync_state_file, 'r') as f:
                sync_state = json.load(f)

            click.echo("\n--- Last Sync Information ---")
            click.echo(f"  Sync ID: {sync_state.get('last_sync_id', 'N/A')}")
            click.echo(
                f"  Timestamp: {sync_state.get('last_sync_timestamp', 'N/A')}")
            click.echo(
                f"  Status: {sync_state.get('last_sync_status', 'N/A')}")
            click.echo(
                f"  Problems synced: {sync_state.get('problems_synced', 0)}")
            click.echo(
                f"  Conflicts detected: {sync_state.get('conflicts_detected', 0)}")

        except Exception as e:
            click.echo(f"⚠️  Error reading sync state: {e}")
    else:
        click.echo("ℹ️  No sync state file (never synced)")

    # Database interface status
    click.echo("\n--- Database Interface ---")
    click.echo("⚠️  Database interface not configured (future enhancement)")
    click.echo("   This feature requires database backend implementation")

    click.echo(
        "\n💡 This is a demonstration of the future database sync capability.")
    click.echo(
        "   The extraction engine is fully functional for testing purposes.")


if __name__ == '__main__':
    database_sync()
