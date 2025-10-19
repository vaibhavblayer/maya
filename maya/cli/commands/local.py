"""Local directory-based database and workflow commands."""

import json
import sqlite3
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

import click
import yaml

logger = logging.getLogger(__name__)

from maya.core import schemas
from maya.core.git_integration import GitRepository, GitError, GitStatus, GitCommit, GitConflictError
from maya.core.git_problem_repository import GitProblemRepository


class LocalDatabase:
    """Local SQLite database for directory-level problem management."""
    
    def __init__(self, directory: Path):
        self.directory = directory
        self.maya_dir = directory / ".maya"
        self.db_path = self.maya_dir / "local.db"
        self.config_path = self.maya_dir / "config.yaml"
        
    def initialize(self) -> None:
        """Initialize local Maya directory and database."""
        self.maya_dir.mkdir(exist_ok=True)
        
        # Create local database
        conn = sqlite3.connect(self.db_path)
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS problems (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,  -- canonical, derived, variant
                parent_id TEXT,      -- for derived/variants
                status TEXT DEFAULT 'draft',  -- draft, reviewed, committed
                latex_path TEXT,
                metadata_path TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS problem_relations (
                parent_id TEXT,
                child_id TEXT,
                relation_type TEXT,  -- derived, variant
                PRIMARY KEY (parent_id, child_id)
            );
            
            CREATE TABLE IF NOT EXISTS sync_status (
                problem_id TEXT PRIMARY KEY,
                synced_at TIMESTAMP,
                main_db_version INTEGER
            );
        """)
        conn.close()
        
        # Create default config
        if not self.config_path.exists():
            config = {
                "project_name": self.directory.name,
                "default_subject": "physics",
                "latex_template": "default",
                "auto_generate_derived": False,
                "main_database_url": None
            }
            with open(self.config_path, 'w') as f:
                yaml.dump(config, f)
    
    def add_problem(self, problem_id: str, problem_type: str, parent_id: Optional[str] = None) -> None:
        """Add problem to local database."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT OR REPLACE INTO problems (id, type, parent_id, latex_path, metadata_path)
            VALUES (?, ?, ?, ?, ?)
        """, (
            problem_id, 
            problem_type, 
            parent_id,
            f"{problem_type}/{problem_id}/problem.tex",
            f"{problem_type}/{problem_id}/metadata.yaml"
        ))
        conn.commit()
        conn.close()
    
    def get_problems(self, problem_type: Optional[str] = None, status: Optional[str] = None) -> list[dict]:
        """Get problems from local database."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        query = "SELECT * FROM problems WHERE 1=1"
        params = []
        
        if problem_type:
            query += " AND type = ?"
            params.append(problem_type)
        
        if status:
            query += " AND status = ?"
            params.append(status)
            
        query += " ORDER BY created_at DESC"
        
        cursor = conn.execute(query, params)
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return results


@click.group()
def local():
    """Local directory-based problem management."""
    pass


@local.command()
@click.option("--directory", "-d", type=click.Path(file_okay=False), 
              default=".", help="Directory to initialize")
@click.option("--remote-url", "-r", help="Optional Git remote URL to add")
@click.option("--git-only", is_flag=True, help="Initialize Git-based storage only (no SQLite)")
def init(directory: str, remote_url: Optional[str], git_only: bool) -> None:
    """Initialize local Maya directory with Git repository."""
    dir_path = Path(directory).resolve()
    
    # Create directory if it doesn't exist
    dir_path.mkdir(parents=True, exist_ok=True)
    
    try:
        # Initialize Git repository
        git_repo = GitRepository(dir_path)
        
        if not git_repo.is_git_repository():
            click.echo(f"🔧 Initializing Git repository in {dir_path}")
            git_repo.init_repository()
        else:
            click.echo(f"📁 Using existing Git repository in {dir_path}")
        
        # Initialize Maya Git-based problem repository
        problem_repo = GitProblemRepository(git_repo)
        
        # Create Maya configuration
        maya_dir = dir_path / ".maya"
        maya_dir.mkdir(exist_ok=True)
        
        config_path = maya_dir / "config.yaml"
        if not config_path.exists():
            config = {
                "project_name": dir_path.name,
                "storage_type": "git",
                "default_subject": "physics",
                "latex_template": "default",
                "auto_generate_derived": False,
                "git_workflow": {
                    "default_branch": "main",
                    "draft_branch": "draft",
                    "auto_commit": False
                }
            }
            
            if remote_url:
                config["git_workflow"]["remote_url"] = remote_url
            
            with open(config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False)
        
        # Add remote if specified
        if remote_url:
            try:
                git_repo.add_remote("origin", remote_url)
                click.echo(f"🌐 Added remote: origin -> {remote_url}")
            except GitError as e:
                if "already exists" in str(e).lower():
                    click.echo(f"🌐 Remote 'origin' already exists")
                else:
                    click.echo(f"⚠️  Warning: Could not add remote: {e}")
        
        # Create initial commit if repository is empty
        status = git_repo.get_status()
        if not git_repo.get_history(limit=1):  # No commits yet
            # Add initial files
            git_repo.add_files([".maya/config.yaml"])
            
            # Create .gitignore
            gitignore_path = dir_path / ".gitignore"
            if not gitignore_path.exists():
                gitignore_content = """# Maya temporary files
*.tmp
*.log
.DS_Store

# LaTeX auxiliary files
*.aux
*.fdb_latexmk
*.fls
*.synctex.gz

# Python cache
__pycache__/
*.pyc
*.pyo
"""
                with open(gitignore_path, 'w') as f:
                    f.write(gitignore_content)
                git_repo.add_files([".gitignore"])
            
            # Create README
            readme_path = dir_path / "README.md"
            if not readme_path.exists():
                readme_content = f"""# {dir_path.name}

Maya problem repository initialized with Git-based storage.

## Directory Structure

- `canonical/` - Original problems
- `derived/` - Generated problem variations (MCQ, integer, etc.)
- `variants/` - Problem variants with different strategies
- `.maya/` - Maya configuration and templates

## Usage

```bash
# Check status
maya local status

# Ingest problems
maya local ingest --generate-latex

# Create derived problems
maya local derive <problem_id> --to-type mcq_single

# Create variants
maya local variant <problem_id> --strategy numerical

# Commit changes
maya local commit "Added new problems"

# Sync with remote
maya local sync
```
"""
                with open(readme_path, 'w') as f:
                    f.write(readme_content)
                git_repo.add_files(["README.md"])
            
            # Initial commit
            try:
                commit_hash = git_repo.commit("Initial Maya repository setup")
                click.echo(f"📝 Created initial commit: {commit_hash[:8]}")
            except GitError as e:
                click.echo(f"⚠️  Warning: Could not create initial commit: {e}")
        
        # Initialize legacy SQLite database if not git-only
        if not git_only:
            db = LocalDatabase(dir_path)
            db.initialize()
            click.echo(f"🗄️  Legacy SQLite database: {db.db_path}")
        
        # Success message
        click.echo(f"✅ Initialized Maya Git repository in {dir_path}")
        click.echo(f"📁 Directory structure: canonical/, derived/, variants/")
        click.echo(f"⚙️  Configuration: {config_path}")
        click.echo(f"🔧 Git repository: {git_repo.git_dir}")
        
        if remote_url:
            click.echo(f"🌐 Remote configured: {remote_url}")
        
        click.echo("\n🚀 Ready to start managing problems with Git!")
        click.echo()
        click.echo("💡 Quick start commands:")
        click.echo("   maya quick status           # See what to do next")
        click.echo("   maya quick add-problem -i   # Create your first problem")
        click.echo("   maya local ingest           # Import existing files")
        click.echo("   maya quick help             # See all quick commands")
        
    except GitError as e:
        click.echo(f"❌ Git initialization failed: {e}")
        raise click.Abort()
    except Exception as e:
        click.echo(f"❌ Initialization failed: {e}")
        raise click.Abort()


@local.command()
@click.option("--recursive", "-r", is_flag=True, help="Recursively scan subdirectories")
@click.option("--image-pattern", default="*.png,*.jpg,*.jpeg", help="Image file patterns")
@click.option("--tex-pattern", default="*.tex", help="LaTeX file patterns")
@click.option("--generate-latex", is_flag=True, help="Generate LaTeX templates")
@click.option("--auto-commit", is_flag=True, help="Automatically commit ingested problems")
@click.option("--subject", default="physics", help="Default subject for ingested problems")
def ingest(recursive: bool, image_pattern: str, tex_pattern: str, generate_latex: bool, 
           auto_commit: bool, subject: str) -> None:
    """Ingest problems from current directory into Git-based storage."""
    current_dir = Path.cwd()
    
    # Check if Maya is initialized
    maya_dir = current_dir / ".maya"
    if not maya_dir.exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Initialize Git repository and problem repository
    try:
        git_repo = GitRepository(current_dir)
        if not git_repo.is_git_repository():
            click.echo("❌ Not a Git repository. Run 'maya local init' to initialize Git storage.")
            return
        
        problem_repo = GitProblemRepository(git_repo)
        
    except GitError as e:
        click.echo(f"❌ Git repository error: {e}")
        return
    
    # Scan for images and tex files
    patterns = image_pattern.split(",") + tex_pattern.split(",")
    found_files = []
    
    if recursive:
        for pattern in patterns:
            found_files.extend(current_dir.rglob(pattern.strip()))
    else:
        for pattern in patterns:
            found_files.extend(current_dir.glob(pattern.strip()))
    
    # Filter out files already in Maya directories
    filtered_files = []
    for file_path in found_files:
        if any(part in [".maya", "canonical", "derived", "variants"] for part in file_path.parts):
            continue
        filtered_files.append(file_path)
    
    click.echo(f"🔍 Found {len(filtered_files)} files to process")
    
    if not filtered_files:
        click.echo("ℹ️  No new files to ingest")
        return
    
    # Process files and create problem entries
    problems_created = 0
    files_to_commit = []
    
    for file_path in filtered_files:
        try:
            # Generate problem ID from file
            relative_path = file_path.relative_to(current_dir)
            problem_id = f"local_{relative_path.stem}_{hash(str(relative_path)) % 10000:04d}"
            
            click.echo(f"📄 Processing: {relative_path} -> {problem_id}")
            
            # Create problem record for Git storage
            from maya.core.schemas import (
                ProblemRecord, OriginalProblemForm, ProblemMetadata, 
                ProblemFormType, Subject
            )
            
            # Read file content if it's a text file
            problem_text = ""
            if file_path.suffix.lower() == '.tex':
                try:
                    problem_text = file_path.read_text(encoding='utf-8')
                except UnicodeDecodeError:
                    problem_text = f"% LaTeX file: {file_path.name}\n% Content could not be read as UTF-8"
            else:
                problem_text = f"% Source file: {file_path.name}\n% Image-based problem - content to be transcribed"
            
            # Create problem record
            problem_record = ProblemRecord(
                problem_id=problem_id,
                original_form=OriginalProblemForm(
                    type=ProblemFormType.SUBJECTIVE,  # Default type
                    problem_text=problem_text,
                    source_file=str(relative_path),
                    created_by="local_ingest",
                    created_at=datetime.utcnow()
                ),
                metadata=ProblemMetadata(
                    subject=Subject(subject.upper()) if subject.upper() in [s.value for s in Subject] else Subject.PHYSICS,
                    chapter="Ingested",
                    topics=["local_ingest"],
                    difficulty=2,
                    tags=["ingested", file_path.suffix[1:] if file_path.suffix else "unknown"]
                ),
                concepts_used=[],
                version=1
            )
            
            # Create canonical problem in Git repository
            problem_dir = problem_repo.create_canonical_problem(problem_record)
            
            # Copy source file to assets directory if it's an image
            if file_path.suffix.lower() in ['.png', '.jpg', '.jpeg', '.gif', '.svg']:
                assets_dir = problem_dir / "assets"
                assets_dir.mkdir(exist_ok=True)
                
                import shutil
                dest_file = assets_dir / file_path.name
                shutil.copy2(file_path, dest_file)
                click.echo(f"  📎 Copied asset: {dest_file.relative_to(current_dir)}")
            
            # Track files for Git commit
            files_to_commit.extend([
                f"canonical/{problem_id}/metadata.yaml",
                f"canonical/{problem_id}/problem.tex"
            ])
            
            if (problem_dir / "assets").exists() and list((problem_dir / "assets").iterdir()):
                files_to_commit.append(f"canonical/{problem_id}/assets/")
            
            problems_created += 1
            click.echo(f"  ✅ Created: canonical/{problem_id}/")
            
        except Exception as e:
            click.echo(f"  ❌ Error processing {file_path}: {e}")
            continue
    
    click.echo(f"\n✅ Created {problems_created} canonical problems")
    
    # Auto-commit if requested
    if auto_commit and problems_created > 0:
        try:
            # Add files to Git
            git_repo.add_files(files_to_commit)
            
            # Create commit
            commit_message = f"Ingest {problems_created} problems from local files"
            commit_hash = git_repo.commit(commit_message)
            
            click.echo(f"📝 Auto-committed changes: {commit_hash[:8]}")
            click.echo(f"💬 Commit message: {commit_message}")
            
        except GitError as e:
            click.echo(f"⚠️  Could not auto-commit: {e}")
            click.echo("   You can manually commit with: maya local commit")
    
    elif problems_created > 0:
        click.echo("💡 Run 'maya local commit' to save changes to Git")
        
    # Show status
    try:
        status = git_repo.get_status()
        if not status.is_clean:
            click.echo(f"📊 Git status: {len(status.untracked)} untracked, {len(status.modified)} modified files")
    except GitError:
        pass


@local.command()
@click.argument("problem_id")
@click.option("--to-type", type=click.Choice(["mcq_single", "mcq_multi", "integer_type", "subjective_type"]),
              required=True, help="Type of derived problem to generate")
@click.option("--generate-latex", is_flag=True, help="Generate LaTeX template")
@click.option("--auto-commit", is_flag=True, help="Automatically commit the derived problem")
@click.option("--use-llm", is_flag=True, help="Use LLM to generate derived problem content")
@click.option("--model", default="gpt-4", help="LLM model to use for generation")
def derive(problem_id: str, to_type: str, generate_latex: bool, auto_commit: bool, 
           use_llm: bool, model: str) -> None:
    """Generate derived problem from canonical problem using Git storage."""
    current_dir = Path.cwd()
    
    # Check if Maya is initialized
    maya_dir = current_dir / ".maya"
    if not maya_dir.exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Initialize Git repository and problem repository
    try:
        git_repo = GitRepository(current_dir)
        if not git_repo.is_git_repository():
            click.echo("❌ Not a Git repository. Run 'maya local init' to initialize Git storage.")
            return
        
        problem_repo = GitProblemRepository(git_repo)
        
    except GitError as e:
        click.echo(f"❌ Git repository error: {e}")
        return
    
    # Check if canonical problem exists in Git storage
    try:
        canonical_problem = problem_repo.get_canonical_problem(problem_id)
        click.echo(f"📄 Found canonical problem: {problem_id}")
        
    except Exception as e:
        click.echo(f"❌ Canonical problem {problem_id} not found in Git storage: {e}")
        return
    
    # Map to ProblemFormType
    from maya.core.schemas import ProblemFormType, DerivedProblemRecord, DerivedProblemStatus, DerivedProblemPayload
    
    type_mapping = {
        "mcq_single": ProblemFormType.MCQ_SINGLE,
        "mcq_multi": ProblemFormType.MCQ_MULTI,
        "integer_type": ProblemFormType.INTEGER,
        "subjective_type": ProblemFormType.SUBJECTIVE
    }
    
    if to_type not in type_mapping:
        click.echo(f"❌ Unknown derived type: {to_type}")
        return
    
    derived_type = type_mapping[to_type]
    
    # Generate derived problem content
    if use_llm:
        click.echo(f"🤖 Generating {to_type} variant using {model}...")
        
        try:
            # Use the existing DerivedGenerator from the generation commands
            from maya.ai_tools import DerivedGenerator
            from maya.core.db import configure_engine, init_db as _init_db
            
            # Initialize database for LLM generation
            configure_engine()
            _init_db()
            
            generator = DerivedGenerator(model=model)
            result = generator.generate(problem_id, derived_type)
            
            # Create derived problem record from LLM result
            derived_record = DerivedProblemRecord(
                derived_type=derived_type,
                status=DerivedProblemStatus.DRAFT,
                version=result.version,
                prompt_version=result.prompt_version,
                payload=result.payload,
                review_notes=None
            )
            
            click.echo(f"✅ Generated content using {model}")
            
        except Exception as e:
            click.echo(f"❌ LLM generation failed: {e}")
            click.echo("   Falling back to template generation...")
            use_llm = False
    
    if not use_llm:
        # Create basic derived problem record with template
        derived_record = DerivedProblemRecord(
            derived_type=derived_type,
            status=DerivedProblemStatus.DRAFT,
            version=1,
            prompt_version="template_v1",
            payload=DerivedProblemPayload(
                stem=f"% Derived {to_type} problem from {problem_id}\n% Content to be added",
                solution="% Solution to be added",
                metadata={"generation_method": "template"}
            ),
            review_notes="Generated from template - needs content"
        )
    
    # Create derived problem in Git repository
    try:
        problem_dir = problem_repo.create_derived_problem(problem_id, derived_record)
        
        derived_id = f"{problem_id}_{to_type}"
        click.echo(f"✅ Created derived problem: {derived_id}")
        click.echo(f"📁 Directory: {problem_dir.relative_to(current_dir)}")
        
        # List created files
        created_files = []
        for file_path in problem_dir.rglob("*"):
            if file_path.is_file():
                created_files.append(str(file_path.relative_to(current_dir)))
                click.echo(f"  📄 {file_path.relative_to(current_dir)}")
        
        # Auto-commit if requested
        if auto_commit:
            try:
                # Add files to Git
                git_repo.add_files(created_files)
                
                # Create commit
                commit_message = f"Create derived problem {derived_id} ({to_type})"
                commit_hash = git_repo.commit(commit_message)
                
                click.echo(f"📝 Auto-committed: {commit_hash[:8]}")
                click.echo(f"💬 Commit message: {commit_message}")
                
            except GitError as e:
                click.echo(f"⚠️  Could not auto-commit: {e}")
                click.echo("   You can manually commit with: maya local commit")
        else:
            click.echo("💡 Run 'maya local commit' to save changes to Git")
        
        # Show next steps
        click.echo()
        click.echo("🔧 Next steps:")
        click.echo(f"   1. Edit the LaTeX content: {problem_dir / 'problem.tex'}")
        click.echo(f"   2. Update metadata if needed: {problem_dir / 'metadata.yaml'}")
        if use_llm:
            click.echo("   3. Review the AI-generated content")
        else:
            click.echo("   3. Add actual problem content (currently just template)")
        click.echo("   4. Commit your changes: maya local commit")
        
    except Exception as e:
        click.echo(f"❌ Failed to create derived problem: {e}")
        return


@local.command()
@click.argument("problem_id")
@click.option("--count", "-c", default=3, help="Number of variants to generate")
@click.option("--strategy", default="numerical", 
              type=click.Choice(["numerical", "contextual", "conceptual"]),
              help="Variant generation strategy")
@click.option("--generate-latex", is_flag=True, help="Generate LaTeX templates")
@click.option("--auto-commit", is_flag=True, help="Automatically commit the variant problems")
@click.option("--use-llm", is_flag=True, help="Use LLM to generate variant content")
@click.option("--model", default="gpt-4", help="LLM model to use for generation")
def variant(problem_id: str, count: int, strategy: str, generate_latex: bool, 
            auto_commit: bool, use_llm: bool, model: str) -> None:
    """Generate variants from canonical or derived problem using Git storage."""
    current_dir = Path.cwd()
    
    # Check if Maya is initialized
    maya_dir = current_dir / ".maya"
    if not maya_dir.exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Initialize Git repository and problem repository
    try:
        git_repo = GitRepository(current_dir)
        if not git_repo.is_git_repository():
            click.echo("❌ Not a Git repository. Run 'maya local init' to initialize Git storage.")
            return
        
        problem_repo = GitProblemRepository(git_repo)
        
    except GitError as e:
        click.echo(f"❌ Git repository error: {e}")
        return
    
    # Check if parent problem exists (try canonical first, then derived)
    parent_problem = None
    parent_type = None
    
    try:
        parent_problem = problem_repo.get_canonical_problem(problem_id)
        parent_type = "canonical"
        click.echo(f"📄 Found canonical problem: {problem_id}")
        
    except Exception:
        # Try to find as derived problem
        try:
            # Check if it's a derived problem by looking in derived directory
            derived_dir = current_dir / "derived"
            if derived_dir.exists():
                for problem_dir in derived_dir.iterdir():
                    if problem_dir.is_dir() and problem_dir.name == problem_id:
                        parent_type = "derived"
                        click.echo(f"📄 Found derived problem: {problem_id}")
                        break
            
            if not parent_type:
                click.echo(f"❌ Problem {problem_id} not found in Git storage")
                return
                
        except Exception as e:
            click.echo(f"❌ Problem {problem_id} not found: {e}")
            return
    
    # Map strategy to VariantStrategy enum
    from maya.core.git_schemas import VariantStrategy
    
    strategy_mapping = {
        "numerical": VariantStrategy.NUMERICAL,
        "contextual": VariantStrategy.CONTEXTUAL,
        "conceptual": VariantStrategy.CONCEPTUAL
    }
    
    variant_strategy = strategy_mapping[strategy]
    
    click.echo(f"🔄 Generating {count} variants using {strategy} strategy...")
    
    created_variants = []
    created_files = []
    
    for i in range(1, count + 1):
        try:
            # Prepare variant data
            variant_data = {
                "generation_method": "llm" if use_llm else "template",
                "strategy": strategy,
                "variant_number": i,
                "model": model if use_llm else None,
                "prompt_version": "v1.0"
            }
            
            # Generate content using LLM if requested
            if use_llm:
                click.echo(f"🤖 Generating variant {i}/{count} using {model}...")
                
                try:
                    # Use AI tools for variant generation
                    from maya.ai_tools.variants import VariantGenerator
                    from maya.core.db import configure_engine, init_db as _init_db
                    
                    # Initialize database for LLM generation
                    configure_engine()
                    _init_db()
                    
                    generator = VariantGenerator(model=model)
                    variant_content = generator.generate_variant(
                        problem_id, strategy, variant_number=i
                    )
                    
                    variant_data.update({
                        "problem_text": variant_content.get("problem_text", ""),
                        "solution": variant_content.get("solution", ""),
                        "generation_model": model
                    })
                    
                    click.echo(f"  ✅ Generated content for variant {i}")
                    
                except Exception as e:
                    click.echo(f"  ⚠️  LLM generation failed for variant {i}: {e}")
                    click.echo("     Falling back to template generation...")
                    
                    variant_data.update({
                        "problem_text": f"% Variant {i} of {problem_id} using {strategy} strategy\n% Content to be added",
                        "solution": "% Solution to be added"
                    })
            else:
                # Template-based generation
                variant_data.update({
                    "problem_text": f"% Variant {i} of {problem_id} using {strategy} strategy\n% Content to be added",
                    "solution": "% Solution to be added"
                })
            
            # Create variant problem in Git repository
            problem_dir = problem_repo.create_variant_problem(
                problem_id, variant_strategy, variant_data
            )
            
            variant_id = f"{problem_id}_var_{i:03d}"
            created_variants.append(variant_id)
            
            click.echo(f"  ✅ Created variant: {variant_id}")
            click.echo(f"     📁 Directory: {problem_dir.relative_to(current_dir)}")
            
            # Collect files for commit
            for file_path in problem_dir.rglob("*"):
                if file_path.is_file():
                    created_files.append(str(file_path.relative_to(current_dir)))
            
        except Exception as e:
            click.echo(f"  ❌ Failed to create variant {i}: {e}")
            continue
    
    if created_variants:
        click.echo(f"\n✅ Created {len(created_variants)} variants for {problem_id}")
        click.echo(f"📁 Variants: {', '.join(created_variants)}")
        
        # Auto-commit if requested
        if auto_commit:
            try:
                # Add files to Git
                git_repo.add_files(created_files)
                
                # Create commit
                commit_message = f"Create {len(created_variants)} variants for {problem_id} ({strategy} strategy)"
                commit_hash = git_repo.commit(commit_message)
                
                click.echo(f"📝 Auto-committed: {commit_hash[:8]}")
                click.echo(f"💬 Commit message: {commit_message}")
                
            except GitError as e:
                click.echo(f"⚠️  Could not auto-commit: {e}")
                click.echo("   You can manually commit with: maya local commit")
        else:
            click.echo("💡 Run 'maya local commit' to save changes to Git")
        
        # Show next steps
        click.echo()
        click.echo("🔧 Next steps:")
        click.echo("   1. Review and edit the variant content in each directory")
        click.echo("   2. Update LaTeX files with actual problem variations")
        if use_llm:
            click.echo("   3. Verify AI-generated content is appropriate")
        else:
            click.echo("   3. Replace template content with actual problems")
        click.echo("   4. Commit your changes: maya local commit")
        
    else:
        click.echo("❌ No variants were created successfully")


@local.command()
@click.option("--remote", "-r", default="origin", help="Remote name to sync with")
@click.option("--branch", "-b", help="Branch to sync (default: current branch)")
@click.option("--push", is_flag=True, help="Push local changes to remote")
@click.option("--pull", is_flag=True, help="Pull remote changes to local")
@click.option("--dry-run", is_flag=True, help="Show what would be synced without doing it")
@click.option("--force", is_flag=True, help="Force sync even if conflicts exist")
def sync(remote: str, branch: Optional[str], push: bool, pull: bool, dry_run: bool, force: bool) -> None:
    """Sync with Git remote repository."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git repository
    git_repo = GitRepository(current_dir)
    if not git_repo.is_git_repository():
        click.echo("❌ Not a Git repository. Use 'maya local init --git-only' to enable Git.")
        return
    
    try:
        # Get current status
        status = git_repo.get_status()
        remotes = git_repo.get_remotes()
        current_branch = status.current_branch
        
        # Use current branch if not specified
        if not branch:
            branch = current_branch
        
        # Check if remote exists
        if remote not in remotes:
            click.echo(f"❌ Remote '{remote}' not found.")
            if remotes:
                click.echo("Available remotes:")
                for name, url in remotes.items():
                    click.echo(f"  {name}: {url}")
            else:
                click.echo("No remotes configured. Add one with:")
                click.echo("  git remote add origin <url>")
            return
        
        click.echo(f"🔄 Syncing with {remote}/{branch}")
        click.echo(f"📍 Current branch: {current_branch}")
        click.echo(f"🌐 Remote URL: {remotes[remote]}")
        
        # Check for uncommitted changes
        if not status.is_clean and not force:
            click.echo("⚠️  You have uncommitted changes:")
            if status.modified:
                click.echo(f"  Modified: {len(status.modified)} files")
            if status.untracked:
                click.echo(f"  Untracked: {len(status.untracked)} files")
            
            if not click.confirm("Continue with sync? (uncommitted changes will remain local)"):
                return
        
        # Determine sync direction
        if not push and not pull:
            # Auto-determine based on ahead/behind status
            if status.ahead > 0 and status.behind > 0:
                click.echo(f"📊 Branch is {status.ahead} ahead and {status.behind} behind")
                click.echo("Both push and pull needed for full sync")
                push = pull = True
            elif status.ahead > 0:
                click.echo(f"📊 Branch is {status.ahead} ahead - will push")
                push = True
            elif status.behind > 0:
                click.echo(f"📊 Branch is {status.behind} behind - will pull")
                pull = True
            else:
                click.echo("✅ Already up to date with remote")
                return
        
        # Dry run mode
        if dry_run:
            click.echo("🔍 Dry run - would perform:")
            if pull:
                click.echo(f"  📥 Pull from {remote}/{branch}")
            if push:
                click.echo(f"  📤 Push to {remote}/{branch}")
            
            # Show what would be synced
            if push and status.ahead > 0:
                try:
                    local_commits = git_repo.get_history(limit=status.ahead)
                    click.echo("  Local commits to push:")
                    for commit in local_commits:
                        click.echo(f"    📝 {commit.hash[:8]} - {commit.message}")
                except GitError:
                    pass
            
            return
        
        # Perform sync operations
        sync_success = True
        
        # Pull first if needed
        if pull:
            try:
                click.echo(f"📥 Pulling from {remote}/{branch}...")
                git_repo.pull(remote, branch)
                click.echo("✅ Pull completed successfully")
                
                # Update status after pull
                status = git_repo.get_status()
                
            except GitError as e:
                if "merge conflict" in str(e).lower() or "conflict" in str(e).lower():
                    click.echo(f"⚠️  Merge conflicts detected during pull:")
                    click.echo(f"   {e}")
                    click.echo()
                    click.echo("🔧 To resolve conflicts:")
                    click.echo("   1. Edit conflicted files to resolve conflicts")
                    click.echo("   2. Run 'git add <resolved-files>'")
                    click.echo("   3. Run 'maya local commit -m \"Resolve merge conflicts\"'")
                    click.echo("   4. Run 'maya local sync --push' to complete sync")
                    return
                else:
                    click.echo(f"❌ Pull failed: {e}")
                    sync_success = False
        
        # Push if needed and pull was successful
        if push and sync_success:
            try:
                click.echo(f"📤 Pushing to {remote}/{branch}...")
                git_repo.push(remote, branch)
                click.echo("✅ Push completed successfully")
                
            except GitError as e:
                if "rejected" in str(e).lower() and not force:
                    click.echo(f"❌ Push rejected - remote has newer commits")
                    click.echo("   Run 'maya local sync --pull' first, then try again")
                    sync_success = False
                elif force:
                    click.echo(f"⚠️  Force pushing (this may overwrite remote changes)")
                    try:
                        git_repo.push(remote, f"{branch} --force")
                        click.echo("✅ Force push completed")
                    except GitError as force_error:
                        click.echo(f"❌ Force push failed: {force_error}")
                        sync_success = False
                else:
                    click.echo(f"❌ Push failed: {e}")
                    sync_success = False
        
        # Final status
        if sync_success:
            final_status = git_repo.get_status()
            click.echo()
            click.echo("🎉 Sync completed successfully!")
            click.echo(f"📊 Final status: {final_status.ahead} ahead, {final_status.behind} behind")
            
            # Maya-specific sync summary
            _show_sync_summary(git_repo)
        else:
            click.echo()
            click.echo("❌ Sync completed with errors")
            click.echo("   Check the messages above and resolve any issues")
    
    except GitError as e:
        click.echo(f"❌ Sync failed: {e}")
        raise click.Abort()


def _show_sync_summary(git_repo: GitRepository) -> None:
    """Show Maya-specific sync summary."""
    try:
        # Get recent commits to show what was synced
        recent_commits = git_repo.get_history(limit=5)
        
        if recent_commits:
            click.echo()
            click.echo("📋 Recent activity:")
            
            problem_changes = {}
            for commit in recent_commits:
                commit_date = commit.timestamp.strftime("%Y-%m-%d %H:%M")
                click.echo(f"  📝 {commit.hash[:8]} - {commit.message} ({commit_date})")
                
                # Count problem-related changes
                if commit.files_changed:
                    problem_files = [f for f in commit.files_changed 
                                   if any(f.startswith(d) for d in ['canonical/', 'derived/', 'variants/'])]
                    
                    if problem_files:
                        # Extract problem IDs
                        problem_ids = _extract_problem_ids_from_files(problem_files)
                        for problem_id in problem_ids:
                            problem_changes[problem_id] = problem_changes.get(problem_id, 0) + 1
            
            if problem_changes:
                click.echo()
                click.echo("🔢 Problems affected in recent commits:")
                for problem_id, change_count in sorted(problem_changes.items()):
                    click.echo(f"  📄 {problem_id}: {change_count} commits")
    
    except GitError:
        pass  # Don't fail sync summary if we can't get history


@local.command()
@click.option("--message", "-m", help="Commit message")
@click.option("--all", "-a", is_flag=True, help="Commit all changes (git add -A)")
@click.option("--files", "-f", multiple=True, help="Specific files to commit")
@click.option("--problem-id", "-p", help="Commit specific problem by ID")
@click.option("--dry-run", is_flag=True, help="Show what would be committed")
def commit(message: Optional[str], all: bool, files: tuple, problem_id: Optional[str], dry_run: bool) -> None:
    """Commit changes with Maya-specific enhancements."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git repository
    git_repo = GitRepository(current_dir)
    if not git_repo.is_git_repository():
        click.echo("❌ Not a Git repository. Use 'maya local init --git-only' to enable Git.")
        return
    
    try:
        # Determine what to commit
        files_to_commit = []
        
        if problem_id:
            # Commit specific problem
            files_to_commit = _get_problem_files(current_dir, problem_id)
            if not files_to_commit:
                click.echo(f"❌ Problem {problem_id} not found or has no files")
                return
            
            if not message:
                message = f"Update problem {problem_id}"
        
        elif files:
            # Commit specific files
            files_to_commit = list(files)
            if not message:
                message = f"Update {len(files)} files"
        
        elif all:
            # Commit all changes
            files_to_commit = ["."]
            if not message:
                message = "Update Maya problems"
        
        else:
            # Interactive mode - show status and ask what to commit
            status = git_repo.get_status()
            
            if status.is_clean:
                click.echo("✅ Working directory is clean - nothing to commit")
                return
            
            click.echo("📋 Changes to commit:")
            
            all_changed_files = []
            if status.modified:
                click.echo("  Modified files:")
                for file_path in status.modified:
                    click.echo(f"    📝 {file_path}")
                    all_changed_files.append(str(file_path))
            
            if status.untracked:
                click.echo("  New files:")
                for file_path in status.untracked:
                    click.echo(f"    ➕ {file_path}")
                    all_changed_files.append(str(file_path))
            
            if status.deleted:
                click.echo("  Deleted files:")
                for file_path in status.deleted:
                    click.echo(f"    🗑️  {file_path}")
                    all_changed_files.append(str(file_path))
            
            if not click.confirm("\nCommit all these changes?"):
                return
            
            files_to_commit = ["."]
            if not message:
                message = click.prompt("Commit message", default="Update Maya problems")
        
        # Dry run mode
        if dry_run:
            click.echo("🔍 Dry run - would commit:")
            if files_to_commit == ["."]:
                status = git_repo.get_status()
                all_files = status.modified + status.untracked + status.deleted
                for file_path in all_files:
                    click.echo(f"  📄 {file_path}")
            else:
                for file_path in files_to_commit:
                    click.echo(f"  📄 {file_path}")
            click.echo(f"📝 Message: {message}")
            return
        
        # Add files to staging
        if files_to_commit == ["."]:
            git_repo.add_files(["."])
        else:
            # Validate files exist
            valid_files = []
            for file_path in files_to_commit:
                full_path = current_dir / file_path
                if full_path.exists():
                    valid_files.append(file_path)
                else:
                    click.echo(f"⚠️  File not found: {file_path}")
            
            if not valid_files:
                click.echo("❌ No valid files to commit")
                return
            
            git_repo.add_files(valid_files)
        
        # Create commit
        commit_hash = git_repo.commit(message)
        
        # Maya-specific enhancements
        _update_problem_status_after_commit(current_dir, git_repo)
        
        click.echo(f"✅ Committed changes: {commit_hash[:8]}")
        click.echo(f"📝 Message: {message}")
        
        # Show what was committed
        try:
            recent_commit = git_repo.get_history(limit=1)[0]
            if recent_commit.files_changed:
                problem_files = [f for f in recent_commit.files_changed 
                               if any(f.startswith(d) for d in ['canonical/', 'derived/', 'variants/'])]
                if problem_files:
                    click.echo(f"📄 Problem files: {len(problem_files)} files")
                    for file_path in problem_files[:5]:
                        click.echo(f"    {file_path}")
                    if len(problem_files) > 5:
                        click.echo(f"    ... and {len(problem_files) - 5} more")
        except (GitError, IndexError):
            pass
        
    except GitError as e:
        click.echo(f"❌ Commit failed: {e}")
        raise click.Abort()


def _get_problem_files(current_dir: Path, problem_id: str) -> List[str]:
    """Get all files associated with a specific problem."""
    files = []
    
    # Check canonical problems
    canonical_dir = current_dir / "canonical" / problem_id
    if canonical_dir.exists():
        for file_path in canonical_dir.rglob("*"):
            if file_path.is_file():
                files.append(str(file_path.relative_to(current_dir)))
    
    # Check derived problems
    derived_dir = current_dir / "derived"
    if derived_dir.exists():
        for problem_dir in derived_dir.iterdir():
            if problem_dir.is_dir() and problem_dir.name.startswith(f"{problem_id}_"):
                for file_path in problem_dir.rglob("*"):
                    if file_path.is_file():
                        files.append(str(file_path.relative_to(current_dir)))
    
    # Check variant problems
    variants_dir = current_dir / "variants"
    if variants_dir.exists():
        for problem_dir in variants_dir.iterdir():
            if problem_dir.is_dir() and problem_dir.name.startswith(f"{problem_id}_var_"):
                for file_path in problem_dir.rglob("*"):
                    if file_path.is_file():
                        files.append(str(file_path.relative_to(current_dir)))
    
    return files


def _update_problem_status_after_commit(current_dir: Path, git_repo: GitRepository) -> None:
    """Update problem status after successful commit (Maya-specific enhancement)."""
    try:
        # Create or update commit log for Maya tracking
        maya_dir = current_dir / ".maya"
        commit_log_file = maya_dir / "commit_log.jsonl"
        
        # Get the latest commit
        recent_commits = git_repo.get_history(limit=1)
        if not recent_commits:
            return
        
        commit = recent_commits[0]
        
        # Log commit information
        commit_entry = {
            "commit_hash": commit.hash,
            "message": commit.message,
            "author": commit.author,
            "timestamp": commit.timestamp.isoformat(),
            "files_changed": commit.files_changed,
            "problems_affected": _extract_problem_ids_from_files(commit.files_changed)
        }
        
        with open(commit_log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(commit_entry) + '\n')
        
    except Exception as e:
        # Don't fail the commit if logging fails
        click.echo(f"⚠️  Warning: Could not update Maya commit log: {e}")


def _extract_problem_ids_from_files(files: List[str]) -> List[str]:
    """Extract problem IDs from list of changed files."""
    problem_ids = set()
    
    for file_path in files:
        # Extract problem ID from file paths like:
        # canonical/problem_123/metadata.yaml -> problem_123
        # derived/problem_123_mcq_single/problem.tex -> problem_123
        # variants/problem_123_var_001/solution.tex -> problem_123
        
        parts = file_path.split('/')
        if len(parts) >= 2 and parts[0] in ['canonical', 'derived', 'variants']:
            problem_dir = parts[1]
            
            if parts[0] == 'canonical':
                problem_ids.add(problem_dir)
            elif parts[0] == 'derived' and '_' in problem_dir:
                # Extract parent ID from derived problem
                parent_id = problem_dir.split('_')[0]
                problem_ids.add(parent_id)
            elif parts[0] == 'variants' and '_var_' in problem_dir:
                # Extract parent ID from variant problem
                parent_id = problem_dir.split('_var_')[0]
                problem_ids.add(parent_id)
    
    return list(problem_ids)


@local.command()
def status() -> None:
    """Show status of local problems and Git repository."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git-based repository
    git_repo = GitRepository(current_dir)
    is_git_repo = git_repo.is_git_repository()
    
    if is_git_repo:
        try:
            # Git-based status
            _show_git_status(git_repo)
        except GitError as e:
            click.echo(f"⚠️  Git status error: {e}")
            click.echo()
    
    # Maya problem status (works for both Git and SQLite)
    _show_maya_status(current_dir, is_git_repo)


def _show_git_status(git_repo: GitRepository) -> None:
    """Show Git repository status."""
    try:
        status = git_repo.get_status()
        remotes = git_repo.get_remotes()
        
        click.echo("🔧 Git Repository Status")
        click.echo("=" * 50)
        click.echo(f"Current Branch: {status.current_branch}")
        
        if remotes:
            click.echo("Remotes:")
            for name, url in remotes.items():
                click.echo(f"  {name}: {url}")
        else:
            click.echo("Remotes: None configured")
        
        # Show ahead/behind status
        if status.ahead > 0 or status.behind > 0:
            ahead_behind = []
            if status.ahead > 0:
                ahead_behind.append(f"{status.ahead} ahead")
            if status.behind > 0:
                ahead_behind.append(f"{status.behind} behind")
            click.echo(f"Sync Status: {', '.join(ahead_behind)}")
        else:
            click.echo("Sync Status: Up to date")
        
        # Show working directory status
        if status.is_clean:
            click.echo("Working Directory: Clean ✅")
        else:
            click.echo("Working Directory: Has changes")
            
            if status.modified:
                click.echo(f"  Modified: {len(status.modified)} files")
                for file_path in status.modified[:5]:  # Show first 5
                    click.echo(f"    📝 {file_path}")
                if len(status.modified) > 5:
                    click.echo(f"    ... and {len(status.modified) - 5} more")
            
            if status.added:
                click.echo(f"  Staged: {len(status.added)} files")
                for file_path in status.added[:5]:
                    click.echo(f"    ➕ {file_path}")
                if len(status.added) > 5:
                    click.echo(f"    ... and {len(status.added) - 5} more")
            
            if status.untracked:
                click.echo(f"  Untracked: {len(status.untracked)} files")
                for file_path in status.untracked[:5]:
                    click.echo(f"    ❓ {file_path}")
                if len(status.untracked) > 5:
                    click.echo(f"    ... and {len(status.untracked) - 5} more")
            
            if status.deleted:
                click.echo(f"  Deleted: {len(status.deleted)} files")
                for file_path in status.deleted[:5]:
                    click.echo(f"    🗑️  {file_path}")
                if len(status.deleted) > 5:
                    click.echo(f"    ... and {len(status.deleted) - 5} more")
        
        click.echo()
        
    except GitError as e:
        click.echo(f"⚠️  Could not get Git status: {e}")
        click.echo()


def _show_maya_status(current_dir: Path, is_git_repo: bool) -> None:
    """Show Maya problem status with Git-first approach and developer guidance."""
    click.echo("📊 Maya Problem Status")
    click.echo("=" * 50)
    
    if is_git_repo:
        # Git-based problem counting (preferred)
        try:
            git_repo = GitRepository(current_dir)
            problem_repo = GitProblemRepository(git_repo)
            
            # Count problems by scanning directories
            canonical_dir = current_dir / "canonical"
            derived_dir = current_dir / "derived"
            variants_dir = current_dir / "variants"
            
            canonical_count = len([d for d in canonical_dir.iterdir() if d.is_dir()]) if canonical_dir.exists() else 0
            derived_count = len([d for d in derived_dir.iterdir() if d.is_dir()]) if derived_dir.exists() else 0
            variants_count = len([d for d in variants_dir.iterdir() if d.is_dir()]) if variants_dir.exists() else 0
            
            click.echo(f"📦 Storage Type: Git-based")
            click.echo(f"📄 Canonical Problems: {canonical_count}")
            click.echo(f"🔄 Derived Problems:   {derived_count}")
            click.echo(f"🎯 Variant Problems:   {variants_count}")
            click.echo(f"📊 Total Problems:     {canonical_count + derived_count + variants_count}")
            
            # Show Git repository status
            try:
                git_status = git_repo.get_status()
                if not git_status.is_clean:
                    click.echo()
                    click.echo("🔄 Git Status:")
                    if git_status.untracked:
                        click.echo(f"  ➕ Untracked files: {len(git_status.untracked)}")
                    if git_status.modified:
                        click.echo(f"  📝 Modified files: {len(git_status.modified)}")
                    if git_status.added:
                        click.echo(f"  ✅ Staged files: {len(git_status.added)}")
                    
                    # Show Maya-specific changes
                    all_changes = git_status.untracked + git_status.modified + git_status.added
                    maya_changes = [f for f in all_changes if any(str(f).startswith(d) for d in ['canonical/', 'derived/', 'variants/', '.maya/'])]
                    if maya_changes:
                        click.echo(f"  📋 Maya files changed: {len(maya_changes)}")
                        for change in maya_changes[:3]:
                            click.echo(f"     📄 {change}")
                        if len(maya_changes) > 3:
                            click.echo(f"     ... and {len(maya_changes) - 3} more")
                else:
                    click.echo()
                    click.echo("✅ Git Status: Clean (all changes committed)")
                
                # Show branch info
                current_branch = git_status.current_branch
                if current_branch:
                    click.echo(f"🌿 Current Branch: {current_branch}")
                    if git_status.ahead > 0:
                        click.echo(f"   📤 {git_status.ahead} commits ahead of remote")
                    if git_status.behind > 0:
                        click.echo(f"   📥 {git_status.behind} commits behind remote")
                        
            except GitError:
                pass
            
            # Show recent problems from Git history
            try:
                recent_commits = git_repo.get_history(limit=5)
                if recent_commits:
                    click.echo()
                    click.echo("🕒 Recent Activity:")
                    for commit in recent_commits:
                        commit_date = commit.timestamp.strftime("%Y-%m-%d %H:%M")
                        
                        # Determine commit type and icon
                        if any(keyword in commit.message.lower() for keyword in ["ingest", "import"]):
                            icon = "📥"
                        elif any(keyword in commit.message.lower() for keyword in ["derive", "variant"]):
                            icon = "🔄"
                        elif "merge" in commit.message.lower():
                            icon = "🔀"
                        else:
                            icon = "📝"
                        
                        click.echo(f"  {icon} {commit.hash[:8]} - {commit.message}")
                        click.echo(f"     👤 {commit.author} • 📅 {commit_date}")
                        
                        if commit.files_changed:
                            problem_files = [f for f in commit.files_changed if any(f.startswith(d) for d in ['canonical/', 'derived/', 'variants/'])]
                            if problem_files:
                                affected_problems = _extract_problem_ids_from_files(problem_files)
                                if affected_problems:
                                    click.echo(f"     🎯 Problems: {', '.join(affected_problems[:3])}")
                                    if len(affected_problems) > 3:
                                        click.echo(f"        ... and {len(affected_problems) - 3} more")
                else:
                    click.echo()
                    click.echo("ℹ️  No commits yet. Run 'maya local commit' after making changes.")
                    
            except GitError:
                pass  # No commits yet or other Git error
            
        except Exception as e:
            click.echo(f"⚠️  Could not read Git-based problems: {e}")
            
            # Check if SQLite database exists as fallback
            sqlite_db_path = current_dir / ".maya" / "local.db"
            if sqlite_db_path.exists():
                click.echo("📂 Falling back to SQLite status...")
                _show_sqlite_status(current_dir)
            else:
                click.echo("❌ No problem data found. Run 'maya local ingest' to add problems.")
    else:
        # SQLite-based status (legacy)
        sqlite_db_path = current_dir / ".maya" / "local.db"
        if sqlite_db_path.exists():
            click.echo("⚠️  Using legacy SQLite storage.")
            click.echo("💡 Consider migrating to Git with 'maya local init --git-only'")
            _show_sqlite_status(current_dir)
        else:
            click.echo("❌ No Maya repository found. Run 'maya local init' to initialize.")


def _show_sqlite_status(current_dir: Path) -> None:
    """Show SQLite-based problem status."""
    try:
        db = LocalDatabase(current_dir)
        
        # Get counts by type and status
        canonical = db.get_problems(problem_type="canonical")
        derived = db.get_problems(problem_type="derived")
        variants = db.get_problems(problem_type="variant")
        
        click.echo(f"Storage Type: SQLite-based")
        click.echo(f"Canonical Problems: {len(canonical)}")
        click.echo(f"Derived Problems:   {len(derived)}")
        click.echo(f"Variant Problems:   {len(variants)}")
        click.echo(f"Total Problems:     {len(canonical) + len(derived) + len(variants)}")
        
        # Show recent problems
        all_problems = canonical + derived + variants
        recent = sorted(all_problems, key=lambda x: x["created_at"], reverse=True)[:5]
        
        if recent:
            click.echo()
            click.echo("🕒 Recent Problems:")
            for problem in recent:
                status_icon = "✅" if problem["status"] == "committed" else "📝"
                click.echo(f"  {status_icon} {problem['id']} ({problem['type']}) - {problem['status']}")
    
    except Exception as e:
        click.echo(f"⚠️  Could not read SQLite database: {e}")


def _generate_latex_template(source_file: Path, problem_id: str) -> str:
    """Generate LaTeX template for a problem."""
    return f"""% Problem: {problem_id}
% Source: {source_file}

\\documentclass{{article}}
\\usepackage{{amsmath, amssymb, graphicx}}

\\begin{{document}}

\\section*{{Problem {problem_id}}}

% TODO: Add problem statement here
% If source is an image: \\includegraphics{{{source_file}}}

\\textbf{{Problem Statement:}}

% Write your problem statement here

\\textbf{{Solution:}}

% Write your solution here

\\textbf{{Answer:}}

% Write your final answer here

\\end{{document}}
"""


def _generate_derived_latex_template(parent_id: str, derived_type: str, derived_id: str) -> str:
    """Generate LaTeX template for derived problem."""
    if derived_type == "mcq_single":
        return f"""% Derived Problem: {derived_id}
% Parent: {parent_id}
% Type: Multiple Choice (Single Answer)

\\documentclass{{article}}
\\usepackage{{amsmath, amssymb}}

\\begin{{document}}

\\section*{{Problem {derived_id}}}

\\textbf{{Question:}}

% Write your multiple choice question here

\\textbf{{Options:}}
\\begin{{enumerate}}
    \\item[A)] % Option A
    \\item[B)] % Option B  
    \\item[C)] % Option C
    \\item[D)] % Option D
\\end{{enumerate}}

\\textbf{{Correct Answer:}} % A, B, C, or D

\\textbf{{Solution:}}

% Write your solution here

\\end{{document}}
"""
    elif derived_type == "integer_type":
        return f"""% Derived Problem: {derived_id}
% Parent: {parent_id}
% Type: Integer Answer

\\documentclass{{article}}
\\usepackage{{amsmath, amssymb}}

\\begin{{document}}

\\section*{{Problem {derived_id}}}

\\textbf{{Question:}}

% Write your integer-type question here

\\textbf{{Answer:}} % Integer value

\\textbf{{Units:}} % Units if applicable

\\textbf{{Solution:}}

% Write your solution here

\\end{{document}}
"""
    else:
        return f"""% Derived Problem: {derived_id}
% Parent: {parent_id}
% Type: {derived_type}

\\documentclass{{article}}
\\usepackage{{amsmath, amssymb}}

\\begin{{document}}

\\section*{{Problem {derived_id}}}

\\textbf{{Question:}}

% Write your question here

\\textbf{{Solution:}}

% Write your solution here

\\end{{document}}
"""


@local.command()
@click.argument("branch_name", required=False)
@click.option("--list", "-l", is_flag=True, help="List all branches")
@click.option("--create", "-c", is_flag=True, help="Create new branch")
@click.option("--delete", "-d", help="Delete branch")
@click.option("--checkout", is_flag=True, help="Checkout/switch to branch")
@click.option("--merge", "-m", help="Merge specified branch into current branch")
@click.option("--workflow", type=click.Choice(["draft", "review", "main"]), 
              help="Create workflow-specific branch")
def branch(branch_name: Optional[str], list: bool, create: bool, delete: Optional[str], 
           checkout: bool, merge: Optional[str], workflow: Optional[str]) -> None:
    """Manage Git branches for Maya workflow management."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git repository
    git_repo = GitRepository(current_dir)
    if not git_repo.is_git_repository():
        click.echo("❌ Not a Git repository. Use 'maya local init --git-only' to enable Git.")
        return
    
    try:
        # List branches
        if list or (not branch_name and not delete and not merge and not workflow):
            _list_branches(git_repo)
            return
        
        # Delete branch
        if delete:
            _delete_branch(git_repo, delete)
            return
        
        # Merge branch
        if merge:
            _merge_branch(git_repo, merge)
            return
        
        # Create workflow branch
        if workflow:
            branch_name = _create_workflow_branch(git_repo, workflow)
            if branch_name:
                click.echo(f"✅ Created and switched to workflow branch: {branch_name}")
            return
        
        # Create and/or checkout branch
        if branch_name:
            if create:
                _create_branch(git_repo, branch_name, checkout)
            elif checkout:
                _checkout_branch(git_repo, branch_name)
            else:
                # Default behavior: create if doesn't exist, checkout if exists
                branches = git_repo.get_branches()
                if branch_name in branches:
                    _checkout_branch(git_repo, branch_name)
                else:
                    _create_branch(git_repo, branch_name, checkout=True)
        else:
            click.echo("❌ Branch name required when not using --list")
            
    except GitError as e:
        click.echo(f"❌ Branch operation failed: {e}")
        raise click.Abort()


def _list_branches(git_repo: GitRepository) -> None:
    """List all branches with Maya workflow information."""
    try:
        branches = git_repo.get_branches()
        current_branch = git_repo.get_status().current_branch
        
        click.echo("🌿 Git Branches")
        click.echo("=" * 40)
        
        # Categorize branches by Maya workflow
        workflow_branches = {
            "main": [],
            "draft": [],
            "review": [],
            "feature": [],
            "other": []
        }
        
        for branch in branches:
            if branch in ["main", "master"]:
                workflow_branches["main"].append(branch)
            elif "draft" in branch.lower():
                workflow_branches["draft"].append(branch)
            elif "review" in branch.lower():
                workflow_branches["review"].append(branch)
            elif any(prefix in branch for prefix in ["feature/", "feat/"]):
                workflow_branches["feature"].append(branch)
            else:
                workflow_branches["other"].append(branch)
        
        # Display branches by category
        for category, branch_list in workflow_branches.items():
            if branch_list:
                category_name = category.title()
                click.echo(f"\n{category_name} Branches:")
                
                for branch in sorted(branch_list):
                    current_marker = "* " if branch == current_branch else "  "
                    
                    # Get branch info
                    try:
                        # Get last commit on branch
                        commits = git_repo.get_history(branch=branch, limit=1)
                        if commits:
                            last_commit = commits[0]
                            commit_date = last_commit.timestamp.strftime("%Y-%m-%d")
                            commit_msg = last_commit.message[:50] + "..." if len(last_commit.message) > 50 else last_commit.message
                            click.echo(f"{current_marker}{branch} - {commit_msg} ({commit_date})")
                        else:
                            click.echo(f"{current_marker}{branch}")
                    except GitError:
                        click.echo(f"{current_marker}{branch}")
        
        # Show workflow suggestions
        click.echo(f"\n📋 Current branch: {current_branch}")
        
        if current_branch in ["main", "master"]:
            click.echo("💡 Suggestions:")
            click.echo("   maya local branch --workflow draft    # Start working on problems")
            click.echo("   maya local branch feature/new-topic   # Create feature branch")
        elif "draft" in current_branch.lower():
            click.echo("💡 Suggestions:")
            click.echo("   maya local branch --workflow review   # Move to review")
            click.echo("   maya local commit -m 'Draft problems' # Commit your work")
        elif "review" in current_branch.lower():
            click.echo("💡 Suggestions:")
            click.echo("   maya local branch --merge main        # Merge to main when ready")
            click.echo("   maya local branch main --checkout     # Switch back to main")
        
    except GitError as e:
        click.echo(f"❌ Could not list branches: {e}")


def _create_branch(git_repo: GitRepository, branch_name: str, checkout: bool = False) -> None:
    """Create a new branch."""
    try:
        git_repo.create_branch(branch_name)
        click.echo(f"✅ Created branch: {branch_name}")
        
        if checkout:
            git_repo.checkout_branch(branch_name)
            click.echo(f"🔄 Switched to branch: {branch_name}")
            
    except GitError as e:
        if "already exists" in str(e).lower():
            click.echo(f"⚠️  Branch '{branch_name}' already exists")
            if checkout:
                _checkout_branch(git_repo, branch_name)
        else:
            raise


def _checkout_branch(git_repo: GitRepository, branch_name: str) -> None:
    """Checkout/switch to a branch."""
    try:
        # Check for uncommitted changes
        status = git_repo.get_status()
        if not status.is_clean:
            click.echo("⚠️  You have uncommitted changes:")
            if status.modified:
                click.echo(f"  Modified: {len(status.modified)} files")
            if status.untracked:
                click.echo(f"  Untracked: {len(status.untracked)} files")
            
            if not click.confirm("Switch branch anyway? (changes will remain in working directory)"):
                return
        
        git_repo.checkout_branch(branch_name)
        click.echo(f"🔄 Switched to branch: {branch_name}")
        
        # Show Maya-specific branch info
        _show_branch_info(git_repo, branch_name)
        
    except GitError as e:
        click.echo(f"❌ Could not checkout branch: {e}")


def _delete_branch(git_repo: GitRepository, branch_name: str) -> None:
    """Delete a branch."""
    try:
        current_branch = git_repo.get_status().current_branch
        
        if branch_name == current_branch:
            click.echo(f"❌ Cannot delete current branch '{branch_name}'")
            click.echo("   Switch to another branch first")
            return
        
        if branch_name in ["main", "master"]:
            click.echo(f"❌ Cannot delete main branch '{branch_name}'")
            return
        
        # Confirm deletion
        if not click.confirm(f"Delete branch '{branch_name}'? This cannot be undone."):
            return
        
        git_repo.delete_branch(branch_name)
        click.echo(f"✅ Deleted branch: {branch_name}")
        
    except GitError as e:
        click.echo(f"❌ Could not delete branch: {e}")


def _merge_branch(git_repo: GitRepository, source_branch: str) -> None:
    """Merge a branch into current branch."""
    try:
        current_branch = git_repo.get_status().current_branch
        
        if source_branch == current_branch:
            click.echo(f"❌ Cannot merge branch into itself")
            return
        
        # Check if source branch exists
        branches = git_repo.get_branches()
        if source_branch not in branches:
            click.echo(f"❌ Branch '{source_branch}' does not exist")
            return
        
        # Check for uncommitted changes
        status = git_repo.get_status()
        if not status.is_clean:
            click.echo("❌ You have uncommitted changes. Commit or stash them first.")
            return
        
        click.echo(f"🔄 Merging '{source_branch}' into '{current_branch}'...")
        
        # Perform merge
        git_repo.merge_branch(source_branch)
        click.echo(f"✅ Successfully merged '{source_branch}' into '{current_branch}'")
        
        # Maya-specific post-merge actions
        _post_merge_actions(git_repo, source_branch, current_branch)
        
    except GitError as e:
        if "conflict" in str(e).lower():
            click.echo(f"⚠️  Merge conflicts detected:")
            click.echo(f"   {e}")
            click.echo()
            click.echo("🔧 To resolve conflicts:")
            click.echo("   1. Edit conflicted files to resolve conflicts")
            click.echo("   2. Run 'git add <resolved-files>'")
            click.echo("   3. Run 'maya local commit -m \"Resolve merge conflicts\"'")
        else:
            click.echo(f"❌ Merge failed: {e}")


def _create_workflow_branch(git_repo: GitRepository, workflow: str) -> Optional[str]:
    """Create workflow-specific branch."""
    try:
        current_branch = git_repo.get_status().current_branch
        timestamp = click.get_current_context().obj.get('timestamp', 
                   __import__('datetime').datetime.now().strftime("%Y%m%d"))
        
        if workflow == "draft":
            branch_name = f"draft/{timestamp}"
            description = "for working on draft problems"
        elif workflow == "review":
            branch_name = f"review/{timestamp}"
            description = "for reviewing problems before main"
        elif workflow == "main":
            # Switch to main branch
            main_branch = "main" if "main" in git_repo.get_branches() else "master"
            git_repo.checkout_branch(main_branch)
            click.echo(f"🔄 Switched to main branch: {main_branch}")
            return main_branch
        else:
            click.echo(f"❌ Unknown workflow: {workflow}")
            return None
        
        # Create and checkout workflow branch
        git_repo.create_branch(branch_name)
        git_repo.checkout_branch(branch_name)
        
        click.echo(f"✅ Created workflow branch '{branch_name}' {description}")
        
        # Show workflow guidance
        _show_workflow_guidance(workflow)
        
        return branch_name
        
    except GitError as e:
        click.echo(f"❌ Could not create workflow branch: {e}")
        return None


def _show_branch_info(git_repo: GitRepository, branch_name: str) -> None:
    """Show Maya-specific information about a branch."""
    try:
        # Get recent commits on this branch
        commits = git_repo.get_history(branch=branch_name, limit=3)
        
        if commits:
            click.echo(f"📋 Recent commits on '{branch_name}':")
            for commit in commits:
                commit_date = commit.timestamp.strftime("%Y-%m-%d %H:%M")
                click.echo(f"  📝 {commit.hash[:8]} - {commit.message} ({commit_date})")
                
                # Show Maya problem files if any
                if commit.files_changed:
                    problem_files = [f for f in commit.files_changed 
                                   if any(f.startswith(d) for d in ['canonical/', 'derived/', 'variants/'])]
                    if problem_files:
                        click.echo(f"     Problems: {', '.join(_extract_problem_ids_from_files(problem_files))}")
        
        # Show branch-specific guidance
        if "draft" in branch_name.lower():
            click.echo("💡 Draft branch - perfect for:")
            click.echo("   • Creating new problems")
            click.echo("   • Experimenting with variants")
            click.echo("   • Making incremental commits")
        elif "review" in branch_name.lower():
            click.echo("💡 Review branch - ready for:")
            click.echo("   • Final problem validation")
            click.echo("   • Peer review process")
            click.echo("   • Merging to main when approved")
        elif branch_name in ["main", "master"]:
            click.echo("💡 Main branch - contains:")
            click.echo("   • Approved, production-ready problems")
            click.echo("   • Stable problem database")
            click.echo("   • Ready for deployment/sharing")
        
    except GitError:
        pass  # Don't fail if we can't get branch info


def _show_workflow_guidance(workflow: str) -> None:
    """Show workflow-specific guidance."""
    if workflow == "draft":
        click.echo()
        click.echo("📝 Draft Workflow:")
        click.echo("   1. maya local ingest --generate-latex    # Add new problems")
        click.echo("   2. maya local derive <id> --to-type mcq  # Create variations")
        click.echo("   3. maya local commit -m 'Draft work'     # Save progress")
        click.echo("   4. maya local branch --workflow review   # Move to review")
        
    elif workflow == "review":
        click.echo()
        click.echo("🔍 Review Workflow:")
        click.echo("   1. maya local status                     # Check what's ready")
        click.echo("   2. maya local diff                       # Review changes")
        click.echo("   3. maya local commit -m 'Ready for main' # Final commit")
        click.echo("   4. maya local branch --merge main        # Merge when approved")


def _post_merge_actions(git_repo: GitRepository, source_branch: str, target_branch: str) -> None:
    """Perform Maya-specific actions after successful merge."""
    try:
        # Update Maya commit log
        current_dir = Path(git_repo.repo_path)
        maya_dir = current_dir / ".maya"
        
        # Log merge information
        merge_log_file = maya_dir / "merge_log.jsonl"
        merge_entry = {
            "source_branch": source_branch,
            "target_branch": target_branch,
            "timestamp": __import__('datetime').datetime.now().isoformat(),
            "merge_commit": git_repo.get_history(limit=1)[0].hash if git_repo.get_history(limit=1) else None
        }
        
        with open(merge_log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(merge_entry) + '\n')
        
        # Show merge summary
        click.echo()
        click.echo("📊 Merge Summary:")
        
        # Count problems affected
        recent_commit = git_repo.get_history(limit=1)[0] if git_repo.get_history(limit=1) else None
        if recent_commit and recent_commit.files_changed:
            problem_files = [f for f in recent_commit.files_changed 
                           if any(f.startswith(d) for d in ['canonical/', 'derived/', 'variants/'])]
            if problem_files:
                problem_ids = _extract_problem_ids_from_files(problem_files)
                click.echo(f"   Problems merged: {len(problem_ids)}")
                click.echo(f"   Files changed: {len(problem_files)}")
        
        # Workflow-specific guidance
        if target_branch in ["main", "master"]:
            click.echo("🎉 Problems are now in main branch!")
            click.echo("   Consider: maya local sync --push  # Share with team")
        
    except Exception as e:
        # Don't fail merge if logging fails
        click.echo(f"⚠️  Warning: Could not log merge information: {e}")


@local.command()
@click.argument("source_branch")
@click.option("--message", "-m", help="Custom merge commit message")
@click.option("--no-ff", is_flag=True, help="Create merge commit even for fast-forward")
@click.option("--squash", is_flag=True, help="Squash commits from source branch")
@click.option("--dry-run", is_flag=True, help="Show what would be merged without doing it")
@click.option("--abort", is_flag=True, help="Abort current merge in progress")
@click.option("--continue", "continue_merge", is_flag=True, help="Continue merge after resolving conflicts")
def merge(source_branch: str, message: Optional[str], no_ff: bool, squash: bool, 
          dry_run: bool, abort: bool, continue_merge: bool) -> None:
    """Merge branch with Maya-specific conflict resolution."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git repository
    git_repo = GitRepository(current_dir)
    if not git_repo.is_git_repository():
        click.echo("❌ Not a Git repository. Use 'maya local init --git-only' to enable Git.")
        return
    
    try:
        # Handle merge abort
        if abort:
            _abort_merge(git_repo)
            return
        
        # Handle merge continue
        if continue_merge:
            _continue_merge(git_repo)
            return
        
        # Get current status
        status = git_repo.get_status()
        current_branch = status.current_branch
        
        # Check if merge is already in progress
        merge_head_file = current_dir / ".git" / "MERGE_HEAD"
        if merge_head_file.exists():
            click.echo("⚠️  Merge already in progress!")
            click.echo("   Use --continue to continue after resolving conflicts")
            click.echo("   Use --abort to abort the current merge")
            return
        
        # Validate source branch
        if source_branch == current_branch:
            click.echo(f"❌ Cannot merge branch '{source_branch}' into itself")
            return
        
        branches = git_repo.get_branches()
        if source_branch not in branches:
            click.echo(f"❌ Branch '{source_branch}' does not exist")
            click.echo("Available branches:")
            for branch in branches:
                marker = "* " if branch == current_branch else "  "
                click.echo(f"{marker}{branch}")
            return
        
        # Check for uncommitted changes
        if not status.is_clean:
            click.echo("❌ You have uncommitted changes:")
            _show_uncommitted_changes(status)
            click.echo("   Commit or stash changes before merging")
            return
        
        # Show merge preview
        click.echo(f"🔄 Merging '{source_branch}' into '{current_branch}'")
        
        # Get merge preview information
        merge_info = _get_merge_preview(git_repo, source_branch, current_branch)
        
        if dry_run:
            _show_merge_preview(merge_info, dry_run=True)
            return
        
        # Show what will be merged
        _show_merge_preview(merge_info)
        
        if not click.confirm(f"Proceed with merge?"):
            click.echo("❌ Merge cancelled")
            return
        
        # Perform the merge
        try:
            merge_cmd_args = []
            
            if no_ff:
                merge_cmd_args.append("--no-ff")
            if squash:
                merge_cmd_args.append("--squash")
            if message:
                merge_cmd_args.extend(["-m", message])
            
            # Execute merge
            git_repo._run_git_command(["merge"] + merge_cmd_args + [source_branch])
            
            click.echo(f"✅ Successfully merged '{source_branch}' into '{current_branch}'")
            
            # Maya-specific post-merge actions
            _post_merge_actions(git_repo, source_branch, current_branch)
            
        except GitConflictError as e:
            click.echo(f"⚠️  Merge conflicts detected!")
            _handle_merge_conflicts(git_repo, source_branch, current_branch)
            
        except GitError as e:
            click.echo(f"❌ Merge failed: {e}")
            raise click.Abort()
            
    except GitError as e:
        click.echo(f"❌ Merge operation failed: {e}")
        raise click.Abort()


def _abort_merge(git_repo: GitRepository) -> None:
    """Abort current merge in progress."""
    try:
        git_repo._run_git_command(["merge", "--abort"])
        click.echo("✅ Merge aborted successfully")
        click.echo("   Repository restored to pre-merge state")
    except GitError as e:
        click.echo(f"❌ Could not abort merge: {e}")


def _continue_merge(git_repo: GitRepository) -> None:
    """Continue merge after resolving conflicts."""
    try:
        # Check if there are still conflicts
        status = git_repo.get_status()
        
        # Look for conflict markers in files
        conflicted_files = _find_conflicted_files(git_repo)
        
        if conflicted_files:
            click.echo("❌ There are still unresolved conflicts:")
            for file_path in conflicted_files:
                click.echo(f"   📄 {file_path}")
            click.echo()
            click.echo("🔧 Resolve conflicts and run 'git add <file>' for each resolved file")
            return
        
        # Check if all conflicts are staged
        if not status.added and not status.modified:
            click.echo("❌ No resolved conflicts staged")
            click.echo("   After resolving conflicts, run 'git add <resolved-files>'")
            return
        
        # Continue the merge
        git_repo._run_git_command(["commit", "--no-edit"])
        click.echo("✅ Merge completed successfully")
        
        # Show merge summary
        recent_commit = git_repo.get_history(limit=1)[0] if git_repo.get_history(limit=1) else None
        if recent_commit:
            click.echo(f"📝 Merge commit: {recent_commit.hash[:8]} - {recent_commit.message}")
        
    except GitError as e:
        click.echo(f"❌ Could not continue merge: {e}")


def _get_merge_preview(git_repo: GitRepository, source_branch: str, target_branch: str) -> Dict[str, Any]:
    """Get information about what will be merged."""
    try:
        # Get commits that will be merged
        merge_base_cmd = ["merge-base", target_branch, source_branch]
        merge_base = git_repo._run_git_command(merge_base_cmd, check_output=True)
        
        # Get commits from merge base to source branch
        commits_to_merge = git_repo.get_history(path=f"{merge_base}..{source_branch}")
        
        # Get files that will be affected
        diff_cmd = ["diff", "--name-only", f"{target_branch}...{source_branch}"]
        files_changed = git_repo._run_git_command(diff_cmd, check_output=True)
        changed_files = files_changed.split('\n') if files_changed else []
        
        # Categorize Maya files
        maya_files = {
            "canonical": [],
            "derived": [],
            "variants": [],
            "config": [],
            "other": []
        }
        
        for file_path in changed_files:
            if file_path.startswith("canonical/"):
                maya_files["canonical"].append(file_path)
            elif file_path.startswith("derived/"):
                maya_files["derived"].append(file_path)
            elif file_path.startswith("variants/"):
                maya_files["variants"].append(file_path)
            elif file_path.startswith(".maya/"):
                maya_files["config"].append(file_path)
            else:
                maya_files["other"].append(file_path)
        
        return {
            "commits": commits_to_merge,
            "files_changed": changed_files,
            "maya_files": maya_files,
            "merge_base": merge_base
        }
        
    except GitError:
        return {
            "commits": [],
            "files_changed": [],
            "maya_files": {"canonical": [], "derived": [], "variants": [], "config": [], "other": []},
            "merge_base": None
        }


def _show_merge_preview(merge_info: Dict[str, Any], dry_run: bool = False) -> None:
    """Show what will be merged."""
    commits = merge_info["commits"]
    maya_files = merge_info["maya_files"]
    
    if dry_run:
        click.echo("🔍 Dry run - would merge:")
    else:
        click.echo("📋 Merge preview:")
    
    # Show commits
    if commits:
        click.echo(f"   📝 {len(commits)} commits to merge:")
        for commit in commits[:5]:  # Show first 5
            commit_date = commit.timestamp.strftime("%Y-%m-%d")
            click.echo(f"      {commit.hash[:8]} - {commit.message} ({commit_date})")
        if len(commits) > 5:
            click.echo(f"      ... and {len(commits) - 5} more commits")
    else:
        click.echo("   📝 No new commits (fast-forward merge)")
    
    # Show Maya-specific file changes
    total_maya_files = sum(len(files) for files in maya_files.values() if files)
    if total_maya_files > 0:
        click.echo(f"   📄 {total_maya_files} Maya files affected:")
        
        for category, files in maya_files.items():
            if files:
                category_name = category.title()
                click.echo(f"      {category_name}: {len(files)} files")
                
                # Show specific problem IDs for problem files
                if category in ["canonical", "derived", "variants"]:
                    problem_ids = _extract_problem_ids_from_files(files)
                    if problem_ids:
                        click.echo(f"         Problems: {', '.join(problem_ids[:5])}")
                        if len(problem_ids) > 5:
                            click.echo(f"         ... and {len(problem_ids) - 5} more")


def _show_uncommitted_changes(status: GitStatus) -> None:
    """Show uncommitted changes in a formatted way."""
    if status.modified:
        click.echo(f"   Modified: {len(status.modified)} files")
        for file_path in status.modified[:3]:
            click.echo(f"      📝 {file_path}")
        if len(status.modified) > 3:
            click.echo(f"      ... and {len(status.modified) - 3} more")
    
    if status.untracked:
        click.echo(f"   Untracked: {len(status.untracked)} files")
        for file_path in status.untracked[:3]:
            click.echo(f"      ❓ {file_path}")
        if len(status.untracked) > 3:
            click.echo(f"      ... and {len(status.untracked) - 3} more")


def _handle_merge_conflicts(git_repo: GitRepository, source_branch: str, target_branch: str) -> None:
    """Handle merge conflicts with Maya-specific guidance."""
    click.echo()
    click.echo("🔧 Merge Conflict Resolution Guide")
    click.echo("=" * 40)
    
    # Find conflicted files
    conflicted_files = _find_conflicted_files(git_repo)
    
    if conflicted_files:
        click.echo("📄 Files with conflicts:")
        
        maya_conflicts = []
        other_conflicts = []
        
        for file_path in conflicted_files:
            if any(file_path.startswith(d) for d in ["canonical/", "derived/", "variants/"]):
                maya_conflicts.append(file_path)
            else:
                other_conflicts.append(file_path)
        
        # Show Maya-specific conflicts first
        if maya_conflicts:
            click.echo("   Maya Problem Files:")
            for file_path in maya_conflicts:
                click.echo(f"      📝 {file_path}")
                
                # Provide specific guidance for LaTeX files
                if file_path.endswith(".tex"):
                    click.echo("         💡 LaTeX conflict - check mathematical expressions carefully")
                elif file_path.endswith("metadata.yaml"):
                    click.echo("         💡 Metadata conflict - verify problem IDs and relationships")
        
        if other_conflicts:
            click.echo("   Other Files:")
            for file_path in other_conflicts:
                click.echo(f"      📄 {file_path}")
    
    click.echo()
    click.echo("🔧 Resolution Steps:")
    click.echo("   1. Edit each conflicted file to resolve conflicts")
    click.echo("   2. Look for conflict markers: <<<<<<<, =======, >>>>>>>")
    click.echo("   3. Choose the correct content or merge both versions")
    click.echo("   4. Remove all conflict markers")
    click.echo("   5. Test LaTeX files if applicable")
    click.echo("   6. Run 'git add <resolved-file>' for each resolved file")
    click.echo("   7. Run 'maya local merge --continue' to complete merge")
    click.echo()
    click.echo("🚫 To abort merge: maya local merge --abort")
    
    # Maya-specific conflict resolution tips
    click.echo()
    click.echo("💡 Maya-Specific Tips:")
    click.echo("   • LaTeX conflicts: Preserve mathematical notation carefully")
    click.echo("   • Metadata conflicts: Ensure problem IDs remain unique")
    click.echo("   • Directory conflicts: Maintain canonical/derived/variants structure")
    click.echo("   • Template conflicts: Keep LaTeX document structure intact")


def _find_conflicted_files(git_repo: GitRepository) -> List[str]:
    """Find files with merge conflicts."""
    try:
        # Get files with conflicts using git status
        status_output = git_repo._run_git_command(["status", "--porcelain"], check_output=True)
        
        conflicted_files = []
        if status_output:
            for line in status_output.split('\n'):
                if len(line) >= 3 and line[:2] in ['UU', 'AA', 'DD']:
                    # UU = both modified, AA = both added, DD = both deleted
                    conflicted_files.append(line[3:])
        
        return conflicted_files
        
    except GitError:
        return []


@local.command()
@click.argument("ref1", required=False)
@click.argument("ref2", required=False)
@click.option("--problem-id", "-p", help="Show diff for specific problem")
@click.option("--file-type", type=click.Choice(["tex", "yaml", "all"]), default="all",
              help="Filter by file type")
@click.option("--staged", is_flag=True, help="Show staged changes")
@click.option("--cached", is_flag=True, help="Show cached/staged changes (alias for --staged)")
@click.option("--name-only", is_flag=True, help="Show only file names")
@click.option("--stat", is_flag=True, help="Show diffstat summary")
@click.option("--word-diff", is_flag=True, help="Show word-level differences")
@click.option("--color", type=click.Choice(["always", "never", "auto"]), default="auto",
              help="Colorize output")
def diff(ref1: Optional[str], ref2: Optional[str], problem_id: Optional[str], 
         file_type: str, staged: bool, cached: bool, name_only: bool, 
         stat: bool, word_diff: bool, color: str) -> None:
    """Show differences between commits, branches, or working directory."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git repository
    git_repo = GitRepository(current_dir)
    if not git_repo.is_git_repository():
        click.echo("❌ Not a Git repository. Use 'maya local init --git-only' to enable Git.")
        return
    
    try:
        # Handle different diff scenarios
        if staged or cached:
            _show_staged_diff(git_repo, problem_id, file_type, name_only, stat, word_diff, color)
        elif ref1 and ref2:
            _show_commit_diff(git_repo, ref1, ref2, problem_id, file_type, name_only, stat, word_diff, color)
        elif ref1:
            _show_ref_diff(git_repo, ref1, problem_id, file_type, name_only, stat, word_diff, color)
        else:
            _show_working_diff(git_repo, problem_id, file_type, name_only, stat, word_diff, color)
            
    except GitError as e:
        click.echo(f"❌ Diff operation failed: {e}")
        raise click.Abort()


def _show_working_diff(git_repo: GitRepository, problem_id: Optional[str], file_type: str,
                      name_only: bool, stat: bool, word_diff: bool, color: str) -> None:
    """Show diff between working directory and last commit."""
    click.echo("📋 Working Directory Changes")
    click.echo("=" * 40)
    
    # Get current status first
    status = git_repo.get_status()
    
    if status.is_clean:
        click.echo("✅ No changes in working directory")
        return
    
    # Build diff command
    diff_cmd = ["diff"]
    _add_diff_options(diff_cmd, name_only, stat, word_diff, color)
    
    # Add file filters
    file_patterns = _get_file_patterns(problem_id, file_type)
    if file_patterns:
        diff_cmd.append("--")
        diff_cmd.extend(file_patterns)
    
    try:
        diff_output = git_repo._run_git_command(diff_cmd, check_output=True)
        
        if not diff_output:
            click.echo("📄 No matching changes found")
            return
        
        # Show Maya-specific diff summary
        _show_maya_diff_summary(git_repo, status.modified + status.untracked, "working directory")
        
        click.echo()
        click.echo("📝 Detailed Changes:")
        click.echo("-" * 40)
        
        # Process and display diff output
        _display_diff_output(diff_output, name_only, stat)
        
    except GitError:
        click.echo("📄 No changes to show")


def _show_staged_diff(git_repo: GitRepository, problem_id: Optional[str], file_type: str,
                     name_only: bool, stat: bool, word_diff: bool, color: str) -> None:
    """Show diff of staged changes."""
    click.echo("📋 Staged Changes")
    click.echo("=" * 40)
    
    # Build diff command for staged changes
    diff_cmd = ["diff", "--cached"]
    _add_diff_options(diff_cmd, name_only, stat, word_diff, color)
    
    # Add file filters
    file_patterns = _get_file_patterns(problem_id, file_type)
    if file_patterns:
        diff_cmd.append("--")
        diff_cmd.extend(file_patterns)
    
    try:
        diff_output = git_repo._run_git_command(diff_cmd, check_output=True)
        
        if not diff_output:
            click.echo("📄 No staged changes")
            return
        
        # Get staged files for summary
        status = git_repo.get_status()
        _show_maya_diff_summary(git_repo, status.added, "staged")
        
        click.echo()
        click.echo("📝 Staged Changes:")
        click.echo("-" * 40)
        
        _display_diff_output(diff_output, name_only, stat)
        
    except GitError:
        click.echo("📄 No staged changes to show")


def _show_ref_diff(git_repo: GitRepository, ref: str, problem_id: Optional[str], file_type: str,
                  name_only: bool, stat: bool, word_diff: bool, color: str) -> None:
    """Show diff between working directory and a reference (commit/branch)."""
    click.echo(f"📋 Changes since {ref}")
    click.echo("=" * 40)
    
    # Build diff command
    diff_cmd = ["diff", ref]
    _add_diff_options(diff_cmd, name_only, stat, word_diff, color)
    
    # Add file filters
    file_patterns = _get_file_patterns(problem_id, file_type)
    if file_patterns:
        diff_cmd.append("--")
        diff_cmd.extend(file_patterns)
    
    try:
        diff_output = git_repo._run_git_command(diff_cmd, check_output=True)
        
        if not diff_output:
            click.echo(f"📄 No changes since {ref}")
            return
        
        # Get changed files for summary
        files_cmd = ["diff", "--name-only", ref]
        if file_patterns:
            files_cmd.append("--")
            files_cmd.extend(file_patterns)
        
        changed_files_output = git_repo._run_git_command(files_cmd, check_output=True)
        changed_files = changed_files_output.split('\n') if changed_files_output else []
        
        _show_maya_diff_summary(git_repo, changed_files, f"since {ref}")
        
        click.echo()
        click.echo(f"📝 Changes since {ref}:")
        click.echo("-" * 40)
        
        _display_diff_output(diff_output, name_only, stat)
        
    except GitError as e:
        click.echo(f"❌ Could not show diff with {ref}: {e}")


def _show_commit_diff(git_repo: GitRepository, ref1: str, ref2: str, problem_id: Optional[str], 
                     file_type: str, name_only: bool, stat: bool, word_diff: bool, color: str) -> None:
    """Show diff between two commits/branches."""
    click.echo(f"📋 Changes between {ref1} and {ref2}")
    click.echo("=" * 40)
    
    # Build diff command
    diff_cmd = ["diff", f"{ref1}..{ref2}"]
    _add_diff_options(diff_cmd, name_only, stat, word_diff, color)
    
    # Add file filters
    file_patterns = _get_file_patterns(problem_id, file_type)
    if file_patterns:
        diff_cmd.append("--")
        diff_cmd.extend(file_patterns)
    
    try:
        diff_output = git_repo._run_git_command(diff_cmd, check_output=True)
        
        if not diff_output:
            click.echo(f"📄 No differences between {ref1} and {ref2}")
            return
        
        # Get changed files for summary
        files_cmd = ["diff", "--name-only", f"{ref1}..{ref2}"]
        if file_patterns:
            files_cmd.append("--")
            files_cmd.extend(file_patterns)
        
        changed_files_output = git_repo._run_git_command(files_cmd, check_output=True)
        changed_files = changed_files_output.split('\n') if changed_files_output else []
        
        _show_maya_diff_summary(git_repo, changed_files, f"between {ref1} and {ref2}")
        
        click.echo()
        click.echo(f"📝 Differences between {ref1} and {ref2}:")
        click.echo("-" * 40)
        
        _display_diff_output(diff_output, name_only, stat)
        
    except GitError as e:
        click.echo(f"❌ Could not show diff between {ref1} and {ref2}: {e}")


def _add_diff_options(cmd: List[str], name_only: bool, stat: bool, word_diff: bool, color: str) -> None:
    """Add common diff options to command."""
    if name_only:
        cmd.append("--name-only")
    elif stat:
        cmd.append("--stat")
    
    if word_diff:
        cmd.append("--word-diff")
    
    if color != "auto":
        cmd.append(f"--color={color}")


def _get_file_patterns(problem_id: Optional[str], file_type: str) -> List[str]:
    """Get file patterns for filtering diff output."""
    patterns = []
    
    if problem_id:
        # Filter by specific problem
        patterns.extend([
            f"canonical/{problem_id}/*",
            f"derived/{problem_id}_*/*",
            f"variants/{problem_id}_var_*/*"
        ])
    else:
        # Filter by Maya directories
        if file_type == "all":
            patterns.extend(["canonical/", "derived/", "variants/", ".maya/"])
        elif file_type == "tex":
            patterns.extend(["canonical/**/*.tex", "derived/**/*.tex", "variants/**/*.tex"])
        elif file_type == "yaml":
            patterns.extend(["canonical/**/*.yaml", "derived/**/*.yaml", "variants/**/*.yaml", ".maya/**/*.yaml"])
    
    return patterns


def _show_maya_diff_summary(git_repo: GitRepository, changed_files: List[str], context: str) -> None:
    """Show Maya-specific summary of changed files."""
    if not changed_files:
        return
    
    # Categorize Maya files
    maya_files = {
        "canonical": [],
        "derived": [],
        "variants": [],
        "config": [],
        "other": []
    }
    
    for file_path in changed_files:
        if isinstance(file_path, Path):
            file_path = str(file_path)
        
        if file_path.startswith("canonical/"):
            maya_files["canonical"].append(file_path)
        elif file_path.startswith("derived/"):
            maya_files["derived"].append(file_path)
        elif file_path.startswith("variants/"):
            maya_files["variants"].append(file_path)
        elif file_path.startswith(".maya/"):
            maya_files["config"].append(file_path)
        else:
            maya_files["other"].append(file_path)
    
    # Show summary
    total_maya_files = sum(len(files) for category, files in maya_files.items() if category != "other")
    
    if total_maya_files > 0:
        click.echo(f"📊 Maya files changed {context}:")
        
        for category, files in maya_files.items():
            if files and category != "other":
                category_name = category.title()
                click.echo(f"   {category_name}: {len(files)} files")
                
                # Show affected problems
                if category in ["canonical", "derived", "variants"]:
                    problem_ids = _extract_problem_ids_from_files(files)
                    if problem_ids:
                        click.echo(f"      Problems: {', '.join(problem_ids[:5])}")
                        if len(problem_ids) > 5:
                            click.echo(f"      ... and {len(problem_ids) - 5} more")
                
                # Show file types
                tex_files = [f for f in files if f.endswith('.tex')]
                yaml_files = [f for f in files if f.endswith('.yaml')]
                
                if tex_files:
                    click.echo(f"      LaTeX files: {len(tex_files)}")
                if yaml_files:
                    click.echo(f"      Metadata files: {len(yaml_files)}")
        
        if maya_files["other"]:
            click.echo(f"   Other: {len(maya_files['other'])} files")


def _display_diff_output(diff_output: str, name_only: bool, stat: bool) -> None:
    """Display diff output with appropriate formatting."""
    if not diff_output:
        return
    
    if name_only:
        # Just show file names
        for line in diff_output.split('\n'):
            if line.strip():
                click.echo(f"   📄 {line}")
    elif stat:
        # Show stat summary
        click.echo(diff_output)
    else:
        # Show full diff with syntax highlighting hints
        lines = diff_output.split('\n')
        
        for line in lines:
            if line.startswith('+++') or line.startswith('---'):
                # File headers
                click.echo(click.style(line, fg='cyan'))
            elif line.startswith('@@'):
                # Hunk headers
                click.echo(click.style(line, fg='magenta'))
            elif line.startswith('+'):
                # Added lines
                click.echo(click.style(line, fg='green'))
            elif line.startswith('-'):
                # Removed lines
                click.echo(click.style(line, fg='red'))
            elif line.startswith('diff --git'):
                # Git diff headers
                click.echo(click.style(line, fg='yellow'))
            else:
                # Context lines
                click.echo(line)
    
    # Show helpful tips for Maya files
    if any(pattern in diff_output for pattern in ['.tex', '.yaml', 'canonical/', 'derived/', 'variants/']):
        click.echo()
        click.echo("💡 Maya Diff Tips:")
        if '.tex' in diff_output:
            click.echo("   • LaTeX changes: Check mathematical expressions carefully")
            click.echo("   • Use --word-diff for better LaTeX comparison")
        if '.yaml' in diff_output:
            click.echo("   • Metadata changes: Verify problem IDs and relationships")
        if any(d in diff_output for d in ['canonical/', 'derived/', 'variants/']):
            click.echo("   • Problem structure: Ensure directory organization is maintained")


@local.command()
@click.option("--problem-id", "-p", help="Show history for specific problem")
@click.option("--limit", "-n", default=20, help="Number of commits to show")
@click.option("--oneline", is_flag=True, help="Show compact one-line format")
@click.option("--graph", is_flag=True, help="Show commit graph")
@click.option("--author", help="Filter by author")
@click.option("--since", help="Show commits since date (e.g., '2 weeks ago')")
@click.option("--until", help="Show commits until date")
@click.option("--grep", help="Filter commits by message pattern")
@click.option("--file-type", type=click.Choice(["tex", "yaml", "all"]), default="all",
              help="Filter by file type")
@click.option("--branch", "-b", help="Show history for specific branch")
@click.option("--merge-commits", is_flag=True, help="Include merge commits")
@click.option("--no-merges", is_flag=True, help="Exclude merge commits")
def log(problem_id: Optional[str], limit: int, oneline: bool, graph: bool, 
        author: Optional[str], since: Optional[str], until: Optional[str], 
        grep: Optional[str], file_type: str, branch: Optional[str], 
        merge_commits: bool, no_merges: bool) -> None:
    """Show commit history with Maya-specific problem tracking."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git repository
    git_repo = GitRepository(current_dir)
    if not git_repo.is_git_repository():
        click.echo("❌ Not a Git repository. Use 'maya local init --git-only' to enable Git.")
        return
    
    try:
        # Build log command
        log_cmd = ["log", f"--max-count={limit}"]
        
        # Add formatting options
        if oneline:
            log_cmd.append("--oneline")
        else:
            log_cmd.append("--pretty=format:%H|%an|%ae|%at|%s")
        
        if graph:
            log_cmd.append("--graph")
        
        # Add filtering options
        if author:
            log_cmd.extend(["--author", author])
        
        if since:
            log_cmd.extend(["--since", since])
        
        if until:
            log_cmd.extend(["--until", until])
        
        if grep:
            log_cmd.extend(["--grep", grep])
        
        if merge_commits and no_merges:
            click.echo("❌ Cannot use both --merge-commits and --no-merges")
            return
        elif no_merges:
            log_cmd.append("--no-merges")
        elif not merge_commits:
            # Default behavior - show merges but mark them
            pass
        
        # Add branch filter
        if branch:
            log_cmd.append(branch)
        
        # Add file filters
        file_patterns = _get_log_file_patterns(problem_id, file_type)
        if file_patterns:
            log_cmd.append("--")
            log_cmd.extend(file_patterns)
        
        # Show header
        current_branch = git_repo.get_status().current_branch
        display_branch = branch or current_branch
        
        if problem_id:
            click.echo(f"📋 History for problem '{problem_id}' on branch '{display_branch}'")
        else:
            click.echo(f"📋 Maya Repository History on branch '{display_branch}'")
        
        click.echo("=" * 60)
        
        # Execute log command
        if oneline:
            _show_oneline_log(git_repo, log_cmd)
        else:
            _show_detailed_log(git_repo, log_cmd, problem_id, file_type)
            
    except GitError as e:
        click.echo(f"❌ Log operation failed: {e}")
        raise click.Abort()


def _get_log_file_patterns(problem_id: Optional[str], file_type: str) -> List[str]:
    """Get file patterns for filtering log output."""
    patterns = []
    
    if problem_id:
        # Filter by specific problem
        patterns.extend([
            f"canonical/{problem_id}/",
            f"derived/{problem_id}_*/",
            f"variants/{problem_id}_var_*/"
        ])
    else:
        # Filter by Maya directories and file types
        if file_type == "all":
            patterns.extend(["canonical/", "derived/", "variants/", ".maya/"])
        elif file_type == "tex":
            patterns.extend(["canonical/**/*.tex", "derived/**/*.tex", "variants/**/*.tex"])
        elif file_type == "yaml":
            patterns.extend([
                "canonical/**/*.yaml", 
                "derived/**/*.yaml", 
                "variants/**/*.yaml", 
                ".maya/**/*.yaml"
            ])
    
    return patterns


def _show_oneline_log(git_repo: GitRepository, log_cmd: List[str]) -> None:
    """Show compact one-line log format."""
    try:
        log_output = git_repo._run_git_command(log_cmd, check_output=True)
        
        if not log_output:
            click.echo("📄 No commits found matching criteria")
            return
        
        lines = log_output.split('\n')
        
        for line in lines:
            if line.strip():
                # Parse oneline format: hash message
                parts = line.split(' ', 1)
                if len(parts) >= 2:
                    commit_hash = parts[0]
                    message = parts[1]
                    
                    # Color code different types of commits
                    if "merge" in message.lower():
                        click.echo(f"🔀 {click.style(commit_hash[:8], fg='magenta')} {message}")
                    elif any(keyword in message.lower() for keyword in ["problem", "canonical", "derived", "variant"]):
                        click.echo(f"📝 {click.style(commit_hash[:8], fg='green')} {message}")
                    else:
                        click.echo(f"📄 {click.style(commit_hash[:8], fg='yellow')} {message}")
                else:
                    click.echo(line)
        
    except GitError:
        click.echo("📄 No commits to show")


def _show_detailed_log(git_repo: GitRepository, log_cmd: List[str], problem_id: Optional[str], file_type: str) -> None:
    """Show detailed log format with Maya-specific information."""
    try:
        # Get commits using our existing method for better parsing
        if problem_id:
            # Get history for specific problem files
            file_patterns = _get_log_file_patterns(problem_id, file_type)
            commits = []
            for pattern in file_patterns:
                pattern_commits = git_repo.get_history(path=pattern, limit=50)
                commits.extend(pattern_commits)
            
            # Remove duplicates and sort by timestamp
            seen_hashes = set()
            unique_commits = []
            for commit in commits:
                if commit.hash not in seen_hashes:
                    unique_commits.append(commit)
                    seen_hashes.add(commit.hash)
            
            commits = sorted(unique_commits, key=lambda c: c.timestamp, reverse=True)
        else:
            # Get general history
            commits = git_repo.get_history(limit=int(log_cmd[1].split('=')[1]))
        
        if not commits:
            click.echo("📄 No commits found matching criteria")
            return
        
        # Display commits with Maya-specific enhancements
        for i, commit in enumerate(commits):
            if i > 0:
                click.echo()  # Separator between commits
            
            _display_commit_details(commit, problem_id, file_type)
        
        # Show summary
        click.echo()
        click.echo("=" * 60)
        click.echo(f"📊 Showing {len(commits)} commits")
        
        if problem_id:
            click.echo(f"🎯 Filtered for problem: {problem_id}")
        
        if file_type != "all":
            click.echo(f"📄 Filtered for file type: {file_type}")
        
    except GitError:
        click.echo("📄 No commits to show")


def _display_commit_details(commit: GitCommit, problem_id: Optional[str], file_type: str) -> None:
    """Display detailed information about a single commit."""
    # Commit header
    commit_date = commit.timestamp.strftime("%Y-%m-%d %H:%M:%S")
    
    # Determine commit type for icon
    if "merge" in commit.message.lower():
        icon = "🔀"
        color = "magenta"
    elif any(keyword in commit.message.lower() for keyword in ["problem", "canonical", "derived", "variant"]):
        icon = "📝"
        color = "green"
    else:
        icon = "📄"
        color = "yellow"
    
    click.echo(f"{icon} {click.style(commit.hash[:8], fg=color)} - {commit.message}")
    click.echo(f"   👤 {commit.author} <{commit.email}>")
    click.echo(f"   📅 {commit_date}")
    
    # Show Maya-specific file information
    if commit.files_changed:
        maya_files = _categorize_maya_files(commit.files_changed)
        
        # Filter files if specific problem requested
        if problem_id:
            maya_files = _filter_files_by_problem(maya_files, problem_id)
        
        # Filter by file type
        if file_type != "all":
            maya_files = _filter_files_by_type(maya_files, file_type)
        
        total_files = sum(len(files) for files in maya_files.values())
        
        if total_files > 0:
            click.echo(f"   📁 Files changed: {total_files}")
            
            for category, files in maya_files.items():
                if files:
                    category_name = category.title()
                    click.echo(f"      {category_name}: {len(files)} files")
                    
                    # Show specific files (limited)
                    for file_path in files[:3]:
                        file_icon = "📝" if file_path.endswith('.tex') else "⚙️" if file_path.endswith('.yaml') else "📄"
                        click.echo(f"         {file_icon} {file_path}")
                    
                    if len(files) > 3:
                        click.echo(f"         ... and {len(files) - 3} more")
            
            # Show affected problems
            if not problem_id:  # Only show if not already filtering by problem
                all_files = []
                for files in maya_files.values():
                    all_files.extend(files)
                
                problem_ids = _extract_problem_ids_from_files(all_files)
                if problem_ids:
                    click.echo(f"   🎯 Problems affected: {', '.join(problem_ids[:5])}")
                    if len(problem_ids) > 5:
                        click.echo(f"      ... and {len(problem_ids) - 5} more")


def _categorize_maya_files(files: List[str]) -> Dict[str, List[str]]:
    """Categorize files by Maya directory structure."""
    categories = {
        "canonical": [],
        "derived": [],
        "variants": [],
        "config": [],
        "other": []
    }
    
    for file_path in files:
        if file_path.startswith("canonical/"):
            categories["canonical"].append(file_path)
        elif file_path.startswith("derived/"):
            categories["derived"].append(file_path)
        elif file_path.startswith("variants/"):
            categories["variants"].append(file_path)
        elif file_path.startswith(".maya/"):
            categories["config"].append(file_path)
        else:
            categories["other"].append(file_path)
    
    return categories


def _filter_files_by_problem(maya_files: Dict[str, List[str]], problem_id: str) -> Dict[str, List[str]]:
    """Filter files to only include those related to a specific problem."""
    filtered = {category: [] for category in maya_files.keys()}
    
    for category, files in maya_files.items():
        for file_path in files:
            if _file_belongs_to_problem(file_path, problem_id):
                filtered[category].append(file_path)
    
    return filtered


def _filter_files_by_type(maya_files: Dict[str, List[str]], file_type: str) -> Dict[str, List[str]]:
    """Filter files by file type."""
    filtered = {category: [] for category in maya_files.keys()}
    
    for category, files in maya_files.items():
        for file_path in files:
            if file_type == "tex" and file_path.endswith('.tex'):
                filtered[category].append(file_path)
            elif file_type == "yaml" and file_path.endswith('.yaml'):
                filtered[category].append(file_path)
            elif file_type == "all":
                filtered[category].append(file_path)
    
    return filtered


def _file_belongs_to_problem(file_path: str, problem_id: str) -> bool:
    """Check if a file belongs to a specific problem."""
    # Check canonical problems
    if file_path.startswith(f"canonical/{problem_id}/"):
        return True
    
    # Check derived problems
    if file_path.startswith("derived/") and f"/{problem_id}_" in file_path:
        return True
    
    # Check variant problems
    if file_path.startswith("variants/") and f"/{problem_id}_var_" in file_path:
        return True
    
    return False


@local.command()
@click.option("--limit", "-n", default=10, help="Number of commits to show")
@click.option("--oneline", is_flag=True, help="Show compact one-line format")
@click.option("--problem-id", "-p", help="Show history for specific problem")
@click.option("--branch", "-b", help="Show history for specific branch")
@click.option("--file-type", type=click.Choice(["all", "tex", "yaml"]), default="all",
              help="Filter by file type")
@click.option("--author", "-a", help="Filter by author")
@click.option("--since", help="Show commits since date (YYYY-MM-DD)")
@click.option("--grep", help="Filter commits by message content")
def log(limit: int, oneline: bool, problem_id: Optional[str], branch: Optional[str], 
        file_type: str, author: Optional[str], since: Optional[str], grep: Optional[str]) -> None:
    """Show Git commit history with Maya-specific problem information."""
    current_dir = Path.cwd()
    
    if not (current_dir / ".maya").exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if this is a Git repository
    git_repo = GitRepository(current_dir)
    if not git_repo.is_git_repository():
        click.echo("❌ Not a Git repository. Use 'maya local init --git-only' to enable Git.")
        return
    
    try:
        # Get commit history
        commits = git_repo.get_history(limit=limit * 2, branch=branch)  # Get more to allow for filtering
        
        if not commits:
            click.echo("📝 No commits found")
            if branch:
                click.echo(f"   Branch: {branch}")
            return
        
        # Apply filters
        filtered_commits = _filter_commits(commits, author, since, grep, problem_id, file_type)
        
        # Limit after filtering
        filtered_commits = filtered_commits[:limit]
        
        if not filtered_commits:
            click.echo("📝 No commits match the specified filters")
            return
        
        # Show header
        current_branch = git_repo.get_status().current_branch
        display_branch = branch if branch else current_branch
        
        click.echo(f"📋 Git History - {display_branch}")
        click.echo("=" * 50)
        
        if problem_id:
            click.echo(f"🎯 Filtered by problem: {problem_id}")
        if author:
            click.echo(f"👤 Filtered by author: {author}")
        if since:
            click.echo(f"📅 Since: {since}")
        if grep:
            click.echo(f"🔍 Message contains: {grep}")
        if file_type != "all":
            click.echo(f"📄 File type: {file_type}")
        
        if any([problem_id, author, since, grep, file_type != "all"]):
            click.echo()
        
        # Display commits
        for i, commit in enumerate(filtered_commits):
            if oneline:
                _show_commit_oneline(commit, problem_id, file_type)
            else:
                _show_commit_detailed(commit, problem_id, file_type)
                
                # Add separator between commits (except last one)
                if i < len(filtered_commits) - 1:
                    click.echo()
        
        # Show summary
        if len(filtered_commits) == limit and len(commits) > limit:
            click.echo()
            click.echo(f"📊 Showing {len(filtered_commits)} of {len(commits)} commits")
            click.echo("   Use --limit to see more commits")
        
        # Show Maya-specific statistics
        _show_log_statistics(filtered_commits)
        
    except GitError as e:
        click.echo(f"❌ Could not get commit history: {e}")
        raise click.Abort()


def _filter_commits(commits: List[GitCommit], author: Optional[str], since: Optional[str], 
                   grep: Optional[str], problem_id: Optional[str], file_type: str) -> List[GitCommit]:
    """Filter commits based on specified criteria."""
    filtered = commits
    
    # Filter by author
    if author:
        filtered = [c for c in filtered if author.lower() in c.author.lower() or author.lower() in c.email.lower()]
    
    # Filter by date
    if since:
        try:
            since_date = datetime.strptime(since, "%Y-%m-%d")
            filtered = [c for c in filtered if c.timestamp >= since_date]
        except ValueError:
            click.echo(f"⚠️  Invalid date format: {since}. Use YYYY-MM-DD")
    
    # Filter by message content
    if grep:
        filtered = [c for c in filtered if grep.lower() in c.message.lower()]
    
    # Filter by problem ID or file type
    if problem_id or file_type != "all":
        maya_filtered = []
        for commit in filtered:
            if commit.files_changed:
                maya_files = _categorize_maya_files(commit.files_changed)
                
                # Filter by problem ID
                if problem_id:
                    maya_files = _filter_files_by_problem(maya_files, problem_id)
                
                # Filter by file type
                if file_type != "all":
                    maya_files = _filter_files_by_type(maya_files, file_type)
                
                # Include commit if it has relevant files
                total_files = sum(len(files) for files in maya_files.values())
                if total_files > 0:
                    maya_filtered.append(commit)
            elif not problem_id and file_type == "all":
                # Include commits with no file changes if not filtering by problem/type
                maya_filtered.append(commit)
        
        filtered = maya_filtered
    
    return filtered


def _show_commit_oneline(commit: GitCommit, problem_id: Optional[str], file_type: str) -> None:
    """Show commit in compact one-line format."""
    commit_date = commit.timestamp.strftime("%m-%d")
    
    # Determine commit type for icon
    if "merge" in commit.message.lower():
        icon = "🔀"
        color = "magenta"
    elif any(keyword in commit.message.lower() for keyword in ["problem", "canonical", "derived", "variant"]):
        icon = "📝"
        color = "green"
    else:
        icon = "📄"
        color = "yellow"
    
    # Truncate message for one-line display
    message = commit.message[:60] + "..." if len(commit.message) > 60 else commit.message
    
    # Show affected problems if not filtering by specific problem
    problem_info = ""
    if not problem_id and commit.files_changed:
        all_files = commit.files_changed
        problem_ids = _extract_problem_ids_from_files(all_files)
        if problem_ids:
            problem_info = f" ({', '.join(problem_ids[:2])}{'...' if len(problem_ids) > 2 else ''})"
    
    click.echo(f"{icon} {click.style(commit.hash[:8], fg=color)} {commit_date} {message}{problem_info}")


def _show_commit_detailed(commit: GitCommit, problem_id: Optional[str], file_type: str) -> None:
    """Show commit in detailed format with Maya-specific information."""
    # Commit header
    commit_date = commit.timestamp.strftime("%Y-%m-%d %H:%M:%S")
    
    # Determine commit type for icon
    if "merge" in commit.message.lower():
        icon = "🔀"
        color = "magenta"
    elif any(keyword in commit.message.lower() for keyword in ["problem", "canonical", "derived", "variant"]):
        icon = "📝"
        color = "green"
    else:
        icon = "📄"
        color = "yellow"
    
    click.echo(f"{icon} {click.style(commit.hash[:8], fg=color)} - {commit.message}")
    click.echo(f"   👤 {commit.author} <{commit.email}>")
    click.echo(f"   📅 {commit_date}")
    
    # Show Maya-specific file information
    if commit.files_changed:
        maya_files = _categorize_maya_files(commit.files_changed)
        
        # Filter files if specific problem requested
        if problem_id:
            maya_files = _filter_files_by_problem(maya_files, problem_id)
        
        # Filter by file type
        if file_type != "all":
            maya_files = _filter_files_by_type(maya_files, file_type)
        
        total_files = sum(len(files) for files in maya_files.values())
        
        if total_files > 0:
            click.echo(f"   📁 Files changed: {total_files}")
            
            for category, files in maya_files.items():
                if files:
                    category_name = category.title()
                    click.echo(f"      {category_name}: {len(files)} files")
                    
                    # Show specific files (limited)
                    for file_path in files[:3]:
                        file_icon = "📝" if file_path.endswith('.tex') else "⚙️" if file_path.endswith('.yaml') else "📄"
                        click.echo(f"         {file_icon} {file_path}")
                    
                    if len(files) > 3:
                        click.echo(f"         ... and {len(files) - 3} more")
            
            # Show affected problems
            if not problem_id:  # Only show if not already filtering by problem
                all_files = []
                for files in maya_files.values():
                    all_files.extend(files)
                
                problem_ids = _extract_problem_ids_from_files(all_files)
                if problem_ids:
                    click.echo(f"   🎯 Problems affected: {', '.join(problem_ids[:5])}")
                    if len(problem_ids) > 5:
                        click.echo(f"      ... and {len(problem_ids) - 5} more")


def _show_log_statistics(commits: List[GitCommit]) -> None:
    """Show Maya-specific statistics for the commit log."""
    if not commits:
        return
    
    click.echo()
    click.echo("📊 Statistics:")
    
    # Count commits by type
    merge_commits = sum(1 for c in commits if "merge" in c.message.lower())
    problem_commits = sum(1 for c in commits if any(keyword in c.message.lower() 
                         for keyword in ["problem", "canonical", "derived", "variant"]))
    
    click.echo(f"   Total commits: {len(commits)}")
    if merge_commits > 0:
        click.echo(f"   Merge commits: {merge_commits}")
    if problem_commits > 0:
        click.echo(f"   Problem-related: {problem_commits}")
    
    # Count unique authors
    authors = set(c.author for c in commits)
    if len(authors) > 1:
        click.echo(f"   Contributors: {len(authors)}")
    
    # Count affected problems
    all_files = []
    for commit in commits:
        if commit.files_changed:
            all_files.extend(commit.files_changed)
    
    if all_files:
        problem_ids = set(_extract_problem_ids_from_files(all_files))
        if problem_ids:
            click.echo(f"   Problems touched: {len(problem_ids)}")
    
    # Time range
    if len(commits) > 1:
        oldest = min(commits, key=lambda c: c.timestamp)
        newest = max(commits, key=lambda c: c.timestamp)
        days_span = (newest.timestamp - oldest.timestamp).days
        if days_span > 0:
            click.echo(f"   Time span: {days_span} days")


def register_local_commands(cli: click.Group) -> None:
    """Register local directory management commands."""
    cli.add_command(local)


def _generate_variant_latex_template(parent_id: str, variant_id: str, strategy: str) -> str:
    """Generate LaTeX template for variant problem."""
    return f"""% Variant Problem: {variant_id}
% Parent: {parent_id}
% Strategy: {strategy}

\\documentclass{{article}}
\\usepackage{{amsmath, amssymb}}

\\begin{{document}}

\\section*{{Problem {variant_id}}}

% This is a {strategy} variant of {parent_id}
% 
% Strategy Guidelines:
% - numerical: Change numerical values while keeping the same concept
% - contextual: Change the context/scenario while keeping the same physics
% - conceptual: Change the underlying concept while maintaining difficulty

\\textbf{{Question:}}

% Write your variant question here
% Base it on the parent problem but apply the {strategy} strategy

\\textbf{{Solution:}}

% Write your solution here

\\textbf{{Answer:}}

% Write your final answer here

\\end{{document}}
"""

def _get_problem_files(directory: Path, problem_id: str) -> List[str]:
    """Get all files associated with a specific problem."""
    files = []
    
    # Check canonical directory
    canonical_dir = directory / "canonical" / problem_id
    if canonical_dir.exists():
        for file_path in canonical_dir.rglob("*"):
            if file_path.is_file():
                files.append(str(file_path.relative_to(directory)))
    
    # Check derived directory
    derived_dir = directory / "derived"
    if derived_dir.exists():
        for problem_dir in derived_dir.iterdir():
            if problem_dir.is_dir() and problem_dir.name.startswith(f"{problem_id}_"):
                for file_path in problem_dir.rglob("*"):
                    if file_path.is_file():
                        files.append(str(file_path.relative_to(directory)))
    
    # Check variants directory
    variants_dir = directory / "variants"
    if variants_dir.exists():
        for problem_dir in variants_dir.iterdir():
            if problem_dir.is_dir() and problem_dir.name.startswith(f"{problem_id}_var_"):
                for file_path in problem_dir.rglob("*"):
                    if file_path.is_file():
                        files.append(str(file_path.relative_to(directory)))
    
    return files


def _update_problem_status_after_commit(directory: Path, git_repo: GitRepository) -> None:
    """Update problem status in metadata files after commit."""
    try:
        # Get the latest commit
        recent_commits = git_repo.get_history(limit=1)
        if not recent_commits:
            return
        
        commit = recent_commits[0]
        if not commit.files_changed:
            return
        
        # Find problem metadata files that were committed
        metadata_files = [f for f in commit.files_changed if f.endswith('metadata.yaml')]
        
        for metadata_file in metadata_files:
            try:
                full_path = directory / metadata_file
                if not full_path.exists():
                    continue
                
                # Read current metadata
                with open(full_path, 'r') as f:
                    import yaml
                    metadata = yaml.safe_load(f)
                
                # Update status to 'committed' if it was 'draft'
                if metadata.get('status') == 'draft':
                    metadata['status'] = 'committed'
                    metadata['committed_at'] = datetime.utcnow().isoformat()
                    
                    # Write back
                    with open(full_path, 'w') as f:
                        yaml.dump(metadata, f, default_flow_style=False)
            
            except Exception as e:
                logger.warning(f"Could not update status for {metadata_file}: {e}")
                continue
    
    except Exception as e:
        logger.warning(f"Could not update problem status after commit: {e}")


def _extract_problem_ids_from_files(file_paths: List[str]) -> List[str]:
    """Extract problem IDs from file paths."""
    problem_ids = set()
    
    for file_path in file_paths:
        parts = Path(file_path).parts
        
        # Look for canonical problems
        if len(parts) >= 2 and parts[0] == "canonical":
            problem_ids.add(parts[1])
        
        # Look for derived problems
        elif len(parts) >= 2 and parts[0] == "derived":
            # Extract parent ID from derived problem name (format: parent_id_type)
            derived_name = parts[1]
            if "_" in derived_name:
                # Find the parent ID (everything before the last underscore that's a type)
                parts_split = derived_name.split("_")
                if len(parts_split) >= 2:
                    # Common derived types
                    derived_types = ["mcq", "single", "multi", "integer", "subjective", "type"]
                    if parts_split[-1] in derived_types or parts_split[-2:] == ["mcq", "single"]:
                        parent_id = "_".join(parts_split[:-1])
                        if parts_split[-2:] == ["mcq", "single"]:
                            parent_id = "_".join(parts_split[:-2])
                        problem_ids.add(parent_id)
                    else:
                        problem_ids.add(derived_name)
        
        # Look for variant problems
        elif len(parts) >= 2 and parts[0] == "variants":
            # Extract parent ID from variant name (format: parent_id_var_number)
            variant_name = parts[1]
            if "_var_" in variant_name:
                parent_id = variant_name.split("_var_")[0]
                problem_ids.add(parent_id)
    
    return sorted(list(problem_ids))


def _categorize_maya_files(file_paths: List[str]) -> Dict[str, List[str]]:
    """Categorize Maya files by type."""
    categories = {
        "canonical": [],
        "derived": [],
        "variants": [],
        "config": [],
        "other": []
    }
    
    for file_path in file_paths:
        parts = Path(file_path).parts
        
        if len(parts) >= 1:
            if parts[0] == "canonical":
                categories["canonical"].append(file_path)
            elif parts[0] == "derived":
                categories["derived"].append(file_path)
            elif parts[0] == "variants":
                categories["variants"].append(file_path)
            elif parts[0] == ".maya":
                categories["config"].append(file_path)
            else:
                categories["other"].append(file_path)
        else:
            categories["other"].append(file_path)
    
    return categories


def _filter_files_by_problem(maya_files: Dict[str, List[str]], problem_id: str) -> Dict[str, List[str]]:
    """Filter Maya files by specific problem ID."""
    filtered = {}
    
    for category, files in maya_files.items():
        filtered_files = []
        for file_path in files:
            if problem_id in file_path:
                filtered_files.append(file_path)
        filtered[category] = filtered_files
    
    return filtered


def _filter_files_by_type(maya_files: Dict[str, List[str]], file_type: str) -> Dict[str, List[str]]:
    """Filter Maya files by file type."""
    filtered = {}
    
    for category, files in maya_files.items():
        filtered_files = []
        for file_path in files:
            if file_type == "tex" and file_path.endswith('.tex'):
                filtered_files.append(file_path)
            elif file_type == "yaml" and file_path.endswith('.yaml'):
                filtered_files.append(file_path)
            elif file_type == "assets" and "/assets/" in file_path:
                filtered_files.append(file_path)
        filtered[category] = filtered_files
    
    return filtered
def _validate_git_tracked_files(git_repo: GitRepository, current_dir: Path) -> Dict[str, Any]:
    """Validate that Maya files are properly tracked in Git."""
    validation_results = {
        "tracked_problems": 0,
        "untracked_problems": 0,
        "missing_metadata": [],
        "missing_latex": [],
        "orphaned_files": [],
        "recommendations": []
    }
    
    try:
        # Get Git status
        status = git_repo.get_status()
        all_files = set()
        
        # Collect all files in the repository
        for root, dirs, files in current_dir.rglob("*"):
            if root.is_file():
                continue
            for file in files:
                file_path = root / file
                if file_path.is_file():
                    all_files.add(str(file_path.relative_to(current_dir)))
        
        # Check Maya directories
        maya_dirs = ["canonical", "derived", "variants"]
        
        for maya_dir in maya_dirs:
            dir_path = current_dir / maya_dir
            if not dir_path.exists():
                continue
            
            for problem_dir in dir_path.iterdir():
                if not problem_dir.is_dir():
                    continue
                
                problem_id = problem_dir.name
                
                # Check for required files
                metadata_file = problem_dir / "metadata.yaml"
                latex_file = problem_dir / "problem.tex"
                
                if metadata_file.exists():
                    metadata_rel = str(metadata_file.relative_to(current_dir))
                    if metadata_rel in [str(f) for f in status.untracked]:
                        validation_results["untracked_problems"] += 1
                    else:
                        validation_results["tracked_problems"] += 1
                else:
                    validation_results["missing_metadata"].append(f"{maya_dir}/{problem_id}")
                
                if not latex_file.exists():
                    validation_results["missing_latex"].append(f"{maya_dir}/{problem_id}")
        
        # Generate recommendations
        if validation_results["untracked_problems"] > 0:
            validation_results["recommendations"].append(
                f"Run 'maya local commit' to track {validation_results['untracked_problems']} untracked problems"
            )
        
        if validation_results["missing_metadata"]:
            validation_results["recommendations"].append(
                f"Add missing metadata.yaml files for {len(validation_results['missing_metadata'])} problems"
            )
        
        if validation_results["missing_latex"]:
            validation_results["recommendations"].append(
                f"Add missing problem.tex files for {len(validation_results['missing_latex'])} problems"
            )
        
        return validation_results
        
    except Exception as e:
        logger.warning(f"Could not validate Git-tracked files: {e}")
        return validation_results


def _ensure_git_compatibility() -> bool:
    """Ensure all local commands work with Git-tracked files."""
    current_dir = Path.cwd()
    
    # Check if Maya is initialized
    maya_dir = current_dir / ".maya"
    if not maya_dir.exists():
        return False
    
    # Check if Git repository exists
    try:
        git_repo = GitRepository(current_dir)
        if not git_repo.is_git_repository():
            return False
        
        # Validate Git-tracked files
        validation = _validate_git_tracked_files(git_repo, current_dir)
        
        # Return True if basic structure is valid
        return (validation["tracked_problems"] > 0 or 
                validation["untracked_problems"] > 0 or
                len(validation["missing_metadata"]) == 0)
        
    except Exception:
        return False


@local.command()
@click.option("--fix", is_flag=True, help="Attempt to fix Git compatibility issues")
@click.option("--verbose", "-v", is_flag=True, help="Show detailed validation information")
def validate(fix: bool, verbose: bool) -> None:
    """Validate that all Maya files work properly with Git tracking."""
    current_dir = Path.cwd()
    
    # Check if Maya is initialized
    maya_dir = current_dir / ".maya"
    if not maya_dir.exists():
        click.echo("❌ Maya not initialized. Run 'maya local init' first.")
        return
    
    # Check if Git repository exists
    try:
        git_repo = GitRepository(current_dir)
        if not git_repo.is_git_repository():
            click.echo("❌ Not a Git repository. Run 'maya local init' to initialize Git storage.")
            return
    except GitError as e:
        click.echo(f"❌ Git repository error: {e}")
        return
    
    click.echo("🔍 Validating Git compatibility...")
    click.echo("=" * 50)
    
    # Run validation
    validation = _validate_git_tracked_files(git_repo, current_dir)
    
    # Show results
    click.echo(f"📊 Validation Results:")
    click.echo(f"  ✅ Tracked problems: {validation['tracked_problems']}")
    click.echo(f"  ⏳ Untracked problems: {validation['untracked_problems']}")
    
    if validation["missing_metadata"]:
        click.echo(f"  ❌ Missing metadata files: {len(validation['missing_metadata'])}")
        if verbose:
            for problem in validation["missing_metadata"][:5]:
                click.echo(f"     📄 {problem}/metadata.yaml")
            if len(validation["missing_metadata"]) > 5:
                click.echo(f"     ... and {len(validation['missing_metadata']) - 5} more")
    
    if validation["missing_latex"]:
        click.echo(f"  ❌ Missing LaTeX files: {len(validation['missing_latex'])}")
        if verbose:
            for problem in validation["missing_latex"][:5]:
                click.echo(f"     📄 {problem}/problem.tex")
            if len(validation["missing_latex"]) > 5:
                click.echo(f"     ... and {len(validation['missing_latex']) - 5} more")
    
    # Show recommendations
    if validation["recommendations"]:
        click.echo()
        click.echo("💡 Recommendations:")
        for i, rec in enumerate(validation["recommendations"], 1):
            click.echo(f"  {i}. {rec}")
    
    # Attempt fixes if requested
    if fix:
        click.echo()
        click.echo("🔧 Attempting to fix issues...")
        
        fixes_applied = 0
        
        # Fix missing metadata files
        for problem_path in validation["missing_metadata"]:
            try:
                problem_dir = current_dir / problem_path
                metadata_file = problem_dir / "metadata.yaml"
                
                # Create basic metadata
                problem_id = problem_dir.name
                metadata = {
                    "problem_id": problem_id,
                    "type": problem_path.split("/")[0].rstrip("s"),  # canonical -> canonical, etc.
                    "status": "draft",
                    "created_at": datetime.utcnow().isoformat(),
                    "created_by": "validation_fix"
                }
                
                with open(metadata_file, 'w') as f:
                    yaml.dump(metadata, f, default_flow_style=False)
                
                click.echo(f"  ✅ Created metadata for {problem_path}")
                fixes_applied += 1
                
            except Exception as e:
                click.echo(f"  ❌ Could not fix {problem_path}: {e}")
        
        # Fix missing LaTeX files
        for problem_path in validation["missing_latex"]:
            try:
                problem_dir = current_dir / problem_path
                latex_file = problem_dir / "problem.tex"
                
                # Create basic LaTeX template
                problem_id = problem_dir.name
                latex_content = f"""% Problem: {problem_id}
% Created by validation fix

\\documentclass{{article}}
\\usepackage{{amsmath, amssymb}}

\\begin{{document}}

\\section*{{Problem {problem_id}}}

% Problem content to be added

\\end{{document}}
"""
                
                with open(latex_file, 'w') as f:
                    f.write(latex_content)
                
                click.echo(f"  ✅ Created LaTeX template for {problem_path}")
                fixes_applied += 1
                
            except Exception as e:
                click.echo(f"  ❌ Could not fix {problem_path}: {e}")
        
        if fixes_applied > 0:
            click.echo(f"\n🎉 Applied {fixes_applied} fixes!")
            click.echo("💡 Run 'maya local commit' to save the fixes to Git")
        else:
            click.echo("\n✅ No fixes were needed or possible")
    
    # Final status
    total_issues = (len(validation["missing_metadata"]) + 
                   len(validation["missing_latex"]) + 
                   validation["untracked_problems"])
    
    if total_issues == 0:
        click.echo("\n🎉 All Maya files are properly Git-compatible!")
    else:
        click.echo(f"\n⚠️  Found {total_issues} issues that may affect Git compatibility")
        if not fix:
            click.echo("💡 Run with --fix to automatically resolve issues")


@local.command()
@click.option("--platform", "-p", 
              type=click.Choice(["github-pages", "gitlab-pages", "static"]),
              default="static", help="Deployment platform")
@click.option("--output", "-o", type=click.Path(), 
              help="Output directory for generated site")
@click.option("--config", "-c", type=click.Path(exists=True),
              help="Custom site configuration file")
@click.option("--theme", default="default", help="Site theme to use")
@click.option("--enable-api", is_flag=True, default=True, help="Enable JSON API endpoints")
@click.option("--enable-search", is_flag=True, default=True, help="Enable search functionality")
@click.option("--show-solutions", is_flag=True, help="Show solutions in public site")
@click.option("--docs-only", is_flag=True, help="Generate documentation site only")
def deploy(platform: str, output: Optional[str], config: Optional[str], 
           theme: str, enable_api: bool, enable_search: bool, 
           show_solutions: bool, docs_only: bool) -> None:
    """Deploy Maya repository to web platforms."""
    from maya.core.web_deployment import WebDeploymentManager
    
    directory = Path.cwd()
    
    # Check if this is a Maya Git repository
    if not (directory / ".maya").exists():
        click.echo("❌ Not a Maya directory. Run 'maya local init' first.")
        return
    
    if not (directory / ".git").exists():
        click.echo("❌ Not a Git repository. Run 'maya local init' first.")
        return
    
    try:
        # Load custom configuration if provided
        site_config = None
        if config:
            with open(config, 'r') as f:
                site_config = yaml.safe_load(f)
        else:
            # Create default configuration
            site_config = {
                "site_title": f"Maya Repository - {directory.name}",
                "description": "Mathematical problem repository powered by Maya",
                "theme": theme,
                "enable_api": enable_api,
                "enable_search": enable_search,
                "show_solutions": show_solutions
            }
        
        # Set output path
        if output:
            output_path = Path(output)
        else:
            if platform == "gitlab-pages":
                output_path = directory / "public"
            else:
                output_path = directory / "_site"
        
        click.echo(f"🚀 Deploying Maya repository to {platform}...")
        click.echo(f"📁 Output directory: {output_path}")
        
        # Initialize deployment manager
        deployment_manager = WebDeploymentManager(directory)
        
        if docs_only:
            # Generate documentation site
            deployment_manager.create_documentation_site(output_path)
            click.echo("📚 Documentation site generated successfully!")
        else:
            # Full deployment
            deployment_manager.deploy(platform, output_path, site_config)
            click.echo("✅ Deployment completed successfully!")
        
        # Platform-specific instructions
        if platform == "github-pages":
            click.echo("\n📋 Next steps for GitHub Pages:")
            click.echo("1. Commit the generated workflow: git add .github/workflows/deploy.yml")
            click.echo("2. Push to GitHub: git push origin main")
            click.echo("3. Enable Pages in repository settings")
            click.echo("4. Your site will be available at: https://username.github.io/repository-name")
        
        elif platform == "gitlab-pages":
            click.echo("\n📋 Next steps for GitLab Pages:")
            click.echo("1. Commit the CI configuration: git add .gitlab-ci.yml")
            click.echo("2. Push to GitLab: git push origin main")
            click.echo("3. Check the CI/CD pipeline in GitLab")
            click.echo("4. Your site will be available at: https://username.gitlab.io/repository-name")
        
        elif platform == "static":
            click.echo(f"\n📋 Static site generated at: {output_path}")
            click.echo("You can serve it with any web server or upload to hosting platform")
            click.echo(f"To preview locally: python -m http.server 8000 --directory {output_path}")
        
        # Show site statistics
        problems_count = len(list((directory / "canonical").glob("*/")))
        derived_count = len(list((directory / "derived").glob("*/")))
        variants_count = len(list((directory / "variants").glob("*/")))
        
        click.echo(f"\n📊 Site includes:")
        click.echo(f"   • {problems_count} canonical problems")
        click.echo(f"   • {derived_count} derived problems")
        click.echo(f"   • {variants_count} variant problems")
        
        if enable_api:
            click.echo(f"   • JSON API endpoints at /api/")
        if enable_search:
            click.echo(f"   • Client-side search functionality")
    
    except Exception as e:
        click.echo(f"❌ Deployment failed: {e}")
        logger.error(f"Deployment error: {e}", exc_info=True)

@local.command()
@click.option("--host", "-h", default="localhost", help="Host to bind the server to")
@click.option("--port", "-p", default=5000, type=int, help="Port to bind the server to")
@click.option("--debug", is_flag=True, help="Run in debug mode")
@click.option("--cors", is_flag=True, default=True, help="Enable CORS for web applications")
def serve(host: str, port: int, debug: bool, cors: bool) -> None:
    """Start REST API server for Maya repository."""
    from maya.core.rest_api import run_api_server
    
    directory = Path.cwd()
    
    # Check if this is a Maya Git repository
    if not (directory / ".maya").exists():
        click.echo("❌ Not a Maya directory. Run 'maya local init' first.")
        return
    
    if not (directory / ".git").exists():
        click.echo("❌ Not a Git repository. Run 'maya local init' first.")
        return
    
    try:
        click.echo(f"🚀 Starting Maya REST API server...")
        click.echo(f"📁 Repository: {directory}")
        click.echo(f"🌐 Server: http://{host}:{port}")
        click.echo(f"📋 API endpoints:")
        click.echo(f"   • GET /api/health - Health check")
        click.echo(f"   • GET /api/info - Repository information")
        click.echo(f"   • GET /api/problems - List all problems")
        click.echo(f"   • GET /api/problems/<id> - Get specific problem")
        click.echo(f"   • GET /api/search?q=<query> - Search problems")
        click.echo(f"   • GET /api/subjects - List subjects")
        click.echo(f"   • GET /api/tags - List tags")
        click.echo(f"   • GET /api/stats - Repository statistics")
        click.echo(f"\n💡 Press Ctrl+C to stop the server")
        
        run_api_server(directory, host, port, debug)
    
    except KeyboardInterrupt:
        click.echo("\n👋 Server stopped")
    except Exception as e:
        click.echo(f"❌ Server failed to start: {e}")
        logger.error(f"API server error: {e}", exc_info=True)