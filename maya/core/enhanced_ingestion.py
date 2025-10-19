"""
Enhanced Ingestion Workflow with Resumable Processing and Chat Mode Visibility.

This module provides:
1. Resumable processing with state persistence
2. Chat mode with real-time LLM response visibility
3. Progress tracking and recovery
4. Comprehensive error handling
"""

import os
import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.panel import Panel
from rich.syntax import Syntax

from maya.core.db import session_scope
from maya.core.latex_pipeline import EnhancedLaTeXPipeline, LLMProcessor
from maya.core.llm_service import get_llm_service, LLMResponse
from maya.core import schemas, models


class ProcessingState(str, Enum):
    """Processing states for resumable workflow."""
    PENDING = "pending"
    INDEXING = "indexing"
    EXTRACTING = "extracting"
    GENERATING = "generating"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class FileProcessingRecord:
    """Record of file processing state."""
    file_path: str
    file_hash: str
    state: ProcessingState
    created_at: datetime
    updated_at: datetime
    problem_id: Optional[str] = None
    error_message: Optional[str] = None
    processing_time: float = 0.0
    llm_calls: int = 0
    tokens_used: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        data = asdict(self)
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FileProcessingRecord':
        """Create from dictionary."""
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        data['state'] = ProcessingState(data['state'])
        return cls(**data)


class ChatModeReporter:
    """Real-time chat mode reporter for LLM operations."""
    
    def __init__(self, console: Console, enabled: bool = True):
        self.console = console
        self.enabled = enabled
        self.llm_call_count = 0
        self.total_tokens = 0
    
    def report_llm_call(self, prompt_name: str, model: str, reasoning_effort: str = None):
        """Report LLM call start."""
        if not self.enabled:
            return
        
        self.llm_call_count += 1
        effort_text = f" (reasoning: {reasoning_effort})" if reasoning_effort else ""
        
        self.console.print(f"🧠 [cyan]LLM Call #{self.llm_call_count}[/cyan]: {prompt_name} → {model}{effort_text}")
    
    def report_llm_response(self, response: LLMResponse, show_content: bool = False):
        """Report LLM response with optional content visibility."""
        if not self.enabled:
            return
        
        if response.success:
            tokens = response.usage.get('total_tokens', 0) if response.usage else 0
            self.total_tokens += tokens
            
            reasoning_tokens = response.reasoning_tokens
            reasoning_text = f" (reasoning: {reasoning_tokens})" if reasoning_tokens else ""
            
            self.console.print(f"✅ [green]Response received[/green]: {tokens} tokens{reasoning_text}")
            
            if show_content and response.content:
                # Show first 200 chars of response
                preview = response.content[:200] + "..." if len(response.content) > 200 else response.content
                
                if response.parsed_data:
                    self.console.print("📊 [blue]Parsed JSON data available[/blue]")
                
                # Show content in a panel
                content_panel = Panel(
                    preview,
                    title="LLM Response Preview",
                    border_style="blue",
                    expand=False
                )
                self.console.print(content_panel)
        else:
            self.console.print(f"❌ [red]LLM call failed[/red]: {response.error_message}")
    
    def report_agentic_step(self, step_name: str, description: str):
        """Report agentic workflow step."""
        if not self.enabled:
            return
        
        self.console.print(f"🤖 [magenta]Agentic Step[/magenta]: {step_name}")
        self.console.print(f"   {description}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current statistics."""
        return {
            "llm_calls": self.llm_call_count,
            "total_tokens": self.total_tokens
        }


class EnhancedIngestionWorkflow:
    """Enhanced ingestion workflow with resumable processing."""
    
    def __init__(self, chat_mode: bool = False):
        self.chat_mode = chat_mode
        self.console = Console() if chat_mode else None
        self.reporter = ChatModeReporter(self.console, chat_mode) if chat_mode else None
        
        # Initialize pipeline with chat mode integration
        self.pipeline = EnhancedLaTeXPipeline()
        if chat_mode:
            self._setup_chat_mode_pipeline()
        
        # Processing state
        self.state_file = Path(".maya_processing_state.json")
        self.processing_records: Dict[str, FileProcessingRecord] = {}
        
        # Statistics
        self.successes = 0
        self.failures = 0
        self.skipped = 0
    
    def _setup_chat_mode_pipeline(self):
        """Setup pipeline for chat mode with LLM visibility."""
        # Create LLM processor with chat mode hooks
        processor = LLMProcessor(model="gpt-5-mini", use_agentic=True)
        
        # Monkey patch LLM service to report calls
        original_call_llm = processor.llm_service.call_llm
        
        def chat_aware_call_llm(*args, **kwargs):
            prompt_name = args[0] if args else "unknown"
            task_type = args[1] if len(args) > 1 else "unknown"
            
            # Report call start
            model = processor.llm_service.get_model_for_task(task_type)
            reasoning_effort = processor.llm_service.config.reasoning_effort.get(task_type, "medium")
            
            if self.reporter:
                self.reporter.report_llm_call(prompt_name, model, reasoning_effort)
            
            # Make the call
            response = original_call_llm(*args, **kwargs)
            
            # Report response
            if self.reporter:
                self.reporter.report_llm_response(response, show_content=True)
            
            return response
        
        processor.llm_service.call_llm = chat_aware_call_llm
        self.pipeline.llm_processor = processor
    
    def _load_processing_state(self) -> None:
        """Load processing state from disk."""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
                
                self.processing_records = {
                    path: FileProcessingRecord.from_dict(record_data)
                    for path, record_data in data.items()
                }
                
                if self.chat_mode:
                    self.console.print(f"📋 [yellow]Loaded {len(self.processing_records)} processing records[/yellow]")
                    
            except Exception as e:
                if self.chat_mode:
                    self.console.print(f"⚠️  [yellow]Could not load processing state: {e}[/yellow]")
                self.processing_records = {}
    
    def _save_processing_state(self) -> None:
        """Save processing state to disk."""
        try:
            data = {
                path: record.to_dict()
                for path, record in self.processing_records.items()
            }
            
            with open(self.state_file, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            if self.chat_mode:
                self.console.print(f"⚠️  [yellow]Could not save processing state: {e}[/yellow]")
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Get file hash for change detection."""
        import hashlib
        
        with open(file_path, 'rb') as f:
            content = f.read()
        
        return hashlib.md5(content).hexdigest()
    
    def _update_processing_record(
        self, 
        file_path: Path, 
        state: ProcessingState,
        problem_id: Optional[str] = None,
        error_message: Optional[str] = None,
        processing_time: float = 0.0
    ) -> None:
        """Update processing record."""
        file_str = str(file_path)
        now = datetime.now()
        
        if file_str in self.processing_records:
            record = self.processing_records[file_str]
            record.state = state
            record.updated_at = now
            if problem_id:
                record.problem_id = problem_id
            if error_message:
                record.error_message = error_message
            record.processing_time += processing_time
        else:
            file_hash = self._get_file_hash(file_path)
            record = FileProcessingRecord(
                file_path=file_str,
                file_hash=file_hash,
                state=state,
                created_at=now,
                updated_at=now,
                problem_id=problem_id,
                error_message=error_message,
                processing_time=processing_time
            )
            self.processing_records[file_str] = record
        
        # Add LLM stats if available
        if self.reporter:
            stats = self.reporter.get_stats()
            record.llm_calls = stats["llm_calls"]
            record.tokens_used = stats["total_tokens"]
        
        self._save_processing_state()
    
    def _should_process_file(self, file_path: Path, resume: bool) -> bool:
        """Determine if file should be processed."""
        file_str = str(file_path)
        
        if not resume:
            return True
        
        if file_str not in self.processing_records:
            return True
        
        record = self.processing_records[file_str]
        
        # Check if file changed
        current_hash = self._get_file_hash(file_path)
        if record.file_hash != current_hash:
            if self.chat_mode:
                self.console.print(f"🔄 [yellow]File changed, reprocessing: {file_path.name}[/yellow]")
            return True
        
        # Skip if already completed
        if record.state == ProcessingState.COMPLETED:
            if self.chat_mode:
                self.console.print(f"⏭️  [blue]Skipping completed: {file_path.name}[/blue]")
            self.skipped += 1
            return False
        
        # Retry failed files
        if record.state == ProcessingState.FAILED:
            if self.chat_mode:
                self.console.print(f"🔄 [yellow]Retrying failed: {file_path.name}[/yellow]")
            return True
        
        return True
    
    def ingest_tex_directory(
        self,
        directory_path: Path,
        recursive: bool = False,
        resume: bool = False,
        **kwargs
    ) -> Dict[str, int]:
        """Ingest all LaTeX files in directory with resumable processing."""
        
        if resume:
            self._load_processing_state()
        
        # Find all LaTeX files
        pattern = "**/*.tex" if recursive else "*.tex"
        tex_files = list(directory_path.glob(pattern))
        
        if self.chat_mode:
            self.console.print(f"📊 [cyan]Found {len(tex_files)} LaTeX files[/cyan]")
            
            if resume and self.processing_records:
                completed = sum(1 for r in self.processing_records.values() if r.state == ProcessingState.COMPLETED)
                failed = sum(1 for r in self.processing_records.values() if r.state == ProcessingState.FAILED)
                self.console.print(f"📋 [yellow]Previous session: {completed} completed, {failed} failed[/yellow]")
        
        results = {"processed": 0, "failed": 0, "skipped": 0}
        
        if self.chat_mode:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=self.console
            ) as progress:
                
                task = progress.add_task("Processing LaTeX files...", total=len(tex_files))
                
                for i, tex_file in enumerate(tex_files):
                    progress.update(task, description=f"Processing {tex_file.name}...")
                    
                    if not self._should_process_file(tex_file, resume):
                        results["skipped"] += 1
                        progress.update(task, advance=1)
                        continue
                    
                    # Process file with full visibility
                    result = self._process_single_file(tex_file, **kwargs)
                    
                    if result:
                        results["processed"] += 1
                        self.successes += 1
                    else:
                        results["failed"] += 1
                        self.failures += 1
                    
                    progress.update(task, advance=1)
        else:
            # Non-chat mode processing
            for tex_file in tex_files:
                if not self._should_process_file(tex_file, resume):
                    results["skipped"] += 1
                    continue
                
                result = self._process_single_file(tex_file, **kwargs)
                
                if result:
                    results["processed"] += 1
                    self.successes += 1
                else:
                    results["failed"] += 1
                    self.failures += 1
        
        return results
    
    def _process_single_file(self, tex_file: Path, **kwargs) -> Optional[str]:
        """Process a single LaTeX file with full state tracking."""
        start_time = time.time()
        
        try:
            # Update state to processing
            self._update_processing_record(tex_file, ProcessingState.EXTRACTING)
            
            if self.chat_mode:
                self.console.print(f"\n📄 [bold cyan]Processing: {tex_file.name}[/bold cyan]")
                self.console.print(f"📁 Path: [blue]{tex_file}[/blue]")
            
            # Process with enhanced pipeline
            result = self.pipeline.process_latex_file(tex_file)
            
            canonical = result["canonical"]
            derived = result["derived"]
            
            if self.chat_mode:
                self.console.print(f"✅ [green]Extraction complete[/green]")
                self.console.print(f"   Subject: {canonical.subject.value}")
                self.console.print(f"   Chapter: {canonical.chapter}")
                self.console.print(f"   Topics: {canonical.topics[:2]}...")
                self.console.print(f"   Derived formats: {len(derived)}")
            
            # Generate problem ID
            problem_id = f"prob_{int(time.time())}_{tex_file.stem}"
            
            # Save to database (simplified for demo)
            processing_time = time.time() - start_time
            
            # Update state to completed
            self._update_processing_record(
                tex_file, 
                ProcessingState.COMPLETED,
                problem_id=problem_id,
                processing_time=processing_time
            )
            
            if self.chat_mode:
                self.console.print(f"✅ [green]Completed: {problem_id}[/green]")
                self.console.print(f"⏱️  Processing time: {processing_time:.1f}s")
                
                if self.reporter:
                    stats = self.reporter.get_stats()
                    self.console.print(f"📊 LLM calls: {stats['llm_calls']}, Tokens: {stats['total_tokens']}")
            
            return problem_id
            
        except Exception as e:
            processing_time = time.time() - start_time
            
            # Update state to failed
            self._update_processing_record(
                tex_file,
                ProcessingState.FAILED,
                error_message=str(e),
                processing_time=processing_time
            )
            
            if self.chat_mode:
                self.console.print(f"❌ [red]Failed: {e}[/red]")
            
            return None
    
    def ingest_tex_file(self, tex_path: Path, **kwargs) -> Optional[str]:
        """Ingest a single LaTeX file."""
        return self._process_single_file(tex_path, **kwargs)
    
    def get_processing_summary(self) -> Dict[str, Any]:
        """Get comprehensive processing summary."""
        if not self.processing_records:
            return {"total": 0, "by_state": {}}
        
        by_state = {}
        total_time = 0
        total_tokens = 0
        total_calls = 0
        
        for record in self.processing_records.values():
            state = record.state.value
            by_state[state] = by_state.get(state, 0) + 1
            total_time += record.processing_time
            total_tokens += record.tokens_used
            total_calls += record.llm_calls
        
        return {
            "total": len(self.processing_records),
            "by_state": by_state,
            "total_processing_time": total_time,
            "total_tokens_used": total_tokens,
            "total_llm_calls": total_calls,
            "average_time_per_file": total_time / len(self.processing_records) if self.processing_records else 0
        }
    
    def cleanup_state(self) -> None:
        """Clean up processing state file."""
        if self.state_file.exists():
            self.state_file.unlink()
            if self.chat_mode:
                self.console.print("🧹 [yellow]Processing state cleaned up[/yellow]")