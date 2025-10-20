"""
Git-to-Database Sync Architecture and Data Flow Design

This module defines the architecture for synchronizing Git repository data
to an optional database layer, ensuring the database remains a consistent
performance cache of Git data.

Key Design Principles:
1. Git is always the authoritative source of truth
2. Database sync is incremental and efficient
3. Sync failures never affect Git operations
4. Database can be rebuilt from Git at any time
5. Sync process is transparent to users
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, Set, Tuple
from pathlib import Path
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
import asyncio
import hashlib
import json


class SyncEventType(Enum):
    """Types of sync events that can trigger database updates."""
    GIT_COMMIT = "git_commit"
    FILE_MODIFIED = "file_modified"
    FILE_ADDED = "file_added"
    FILE_DELETED = "file_deleted"
    BRANCH_SWITCHED = "branch_switched"
    MANUAL_SYNC = "manual_sync"
    SCHEDULED_SYNC = "scheduled_sync"


class SyncStatus(Enum):
    """Status of sync operations."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class SyncEvent:
    """Represents a sync event that needs to be processed."""
    event_id: str
    event_type: SyncEventType
    timestamp: datetime
    git_commit_hash: str
    affected_files: List[Path]
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SyncResult:
    """Result of a sync operation."""
    sync_id: str
    status: SyncStatus
    started_at: datetime
    completed_at: Optional[datetime]
    events_processed: int
    problems_updated: int
    relationships_updated: int
    errors: List[str] = field(default_factory=list)
    performance_metrics: Dict[str, Any] = field(default_factory=dict)


class GitChangeDetector:
    """
    Detects changes in Git repository for incremental sync.
    
    This class monitors Git repository changes and identifies what needs
    to be synchronized to the database.
    """
    
    def __init__(self, git_repo_path: Path):
        self.git_repo_path = git_repo_path
        self._last_processed_commit = None
        self._file_watchers = {}
    
    async def get_changes_since_commit(self, commit_hash: str) -> List[SyncEvent]:
        """Get all changes since the specified commit."""
        changes = []
        
        # Get Git log since commit
        git_commits = await self._get_git_commits_since(commit_hash)
        
        for commit in git_commits:
            # Get files changed in this commit
            changed_files = await self._get_changed_files_in_commit(commit['hash'])
            
            # Filter for Maya-relevant files
            maya_files = self._filter_maya_files(changed_files)
            
            if maya_files:
                event = SyncEvent(
                    event_id=f"commit_{commit['hash'][:8]}",
                    event_type=SyncEventType.GIT_COMMIT,
                    timestamp=commit['timestamp'],
                    git_commit_hash=commit['hash'],
                    affected_files=maya_files,
                    metadata={
                        'commit_message': commit['message'],
                        'author': commit['author']
                    }
                )
                changes.append(event)
        
        return changes
    
    async def get_current_state_snapshot(self) -> Dict[str, Any]:
        """Get complete snapshot of current repository state."""
        snapshot = {
            'timestamp': datetime.now(),
            'git_commit_hash': await self._get_current_commit_hash(),
            'problems': {},
            'relationships': {},
            'file_hashes': {}
        }
        
        # Scan all problem directories
        for problem_type in ['canonical', 'derived', 'variants']:
            problem_dir = self.git_repo_path / problem_type
            if problem_dir.exists():
                async for problem_path in self._scan_problem_directory(problem_dir):
                    problem_data = await self._extract_problem_data(problem_path)
                    snapshot['problems'][problem_data['problem_id']] = problem_data
        
        return snapshot
    
    def _filter_maya_files(self, file_paths: List[Path]) -> List[Path]:
        """Filter file paths to only include Maya-relevant files."""
        maya_files = []
        
        for file_path in file_paths:
            # Include files in canonical/, derived/, variants/ directories
            if any(part in ['canonical', 'derived', 'variants'] for part in file_path.parts):
                maya_files.append(file_path)
            
            # Include .maya/ configuration files
            elif '.maya' in file_path.parts:
                maya_files.append(file_path)
        
        return maya_files
    
    async def _get_git_commits_since(self, commit_hash: str) -> List[Dict[str, Any]]:
        """Get Git commits since the specified commit."""
        # Implementation would use GitPython or subprocess to get commits
        # This is a placeholder for the actual implementation
        return []
    
    async def _get_changed_files_in_commit(self, commit_hash: str) -> List[Path]:
        """Get files changed in a specific commit."""
        # Implementation would use Git to get changed files
        return []
    
    async def _get_current_commit_hash(self) -> str:
        """Get current Git commit hash."""
        # Implementation would use Git to get current commit
        return ""
    
    async def _scan_problem_directory(self, directory: Path):
        """Async generator to scan problem directory."""
        # Implementation would recursively scan directory
        if False:  # Placeholder condition
            yield directory
    
    async def _extract_problem_data(self, problem_path: Path) -> Dict[str, Any]:
        """Extract problem data from directory."""
        return {'problem_id': problem_path.name}


class DataExtractor:
    """
    Extracts structured data from Git files for database storage.
    
    This class handles parsing YAML metadata, LaTeX content, and
    relationship information from Git repository files.
    """
    
    def __init__(self):
        self._yaml_parser = None
        self._latex_parser = None
        self._content_cache = {}
    
    async def extract_problem_metadata(self, problem_path: Path) -> Dict[str, Any]:
        """Extract problem metadata from YAML files."""
        metadata_file = problem_path / 'metadata.yaml'
        parent_file = problem_path / 'parent.yaml'
        
        metadata = {}
        
        # Extract main metadata
        if metadata_file.exists():
            metadata.update(await self._parse_yaml_file(metadata_file))
        
        # Extract parent relationship metadata
        if parent_file.exists():
            parent_data = await self._parse_yaml_file(parent_file)
            metadata['parent_relationship'] = parent_data
        
        # Add computed fields
        metadata['problem_id'] = problem_path.name
        metadata['problem_type'] = self._determine_problem_type(problem_path)
        metadata['file_path'] = str(problem_path)
        metadata['last_modified'] = datetime.fromtimestamp(problem_path.stat().st_mtime)
        
        return metadata
    
    async def extract_latex_content(self, problem_path: Path) -> Dict[str, Any]:
        """Extract and analyze LaTeX content."""
        content_data = {
            'problem_id': problem_path.name,
            'content_sections': {}
        }
        
        # Extract problem LaTeX
        problem_tex = problem_path / 'problem.tex'
        if problem_tex.exists():
            latex_content = await self._read_file(problem_tex)
            content_data['content_sections']['problem'] = {
                'raw_latex': latex_content,
                'parsed_text': await self._parse_latex_to_text(latex_content),
                'math_expressions': await self._extract_math_expressions(latex_content),
                'word_count': len(latex_content.split()),
                'complexity_score': await self._calculate_complexity_score(latex_content)
            }
        
        # Extract solution LaTeX
        solution_tex = problem_path / 'solution.tex'
        if solution_tex.exists():
            latex_content = await self._read_file(solution_tex)
            content_data['content_sections']['solution'] = {
                'raw_latex': latex_content,
                'parsed_text': await self._parse_latex_to_text(latex_content),
                'math_expressions': await self._extract_math_expressions(latex_content),
                'word_count': len(latex_content.split()),
                'complexity_score': await self._calculate_complexity_score(latex_content)
            }
        
        return content_data
    
    async def extract_relationships(self, problem_path: Path) -> List[Dict[str, Any]]:
        """Extract problem relationships from directory structure and metadata."""
        relationships = []
        
        problem_id = problem_path.name
        problem_type = self._determine_problem_type(problem_path)
        
        # Extract parent relationship
        if problem_type in ['derived', 'variant']:
            parent_file = problem_path / 'parent.yaml'
            if parent_file.exists():
                parent_data = await self._parse_yaml_file(parent_file)
                relationships.append({
                    'parent_id': parent_data.get('parent_id'),
                    'child_id': problem_id,
                    'relationship_type': problem_type,
                    'metadata': parent_data
                })
        
        # Extract child relationships (for canonical problems)
        if problem_type == 'canonical':
            children = await self._find_child_problems(problem_id)
            for child_id, child_type in children:
                relationships.append({
                    'parent_id': problem_id,
                    'child_id': child_id,
                    'relationship_type': child_type,
                    'metadata': {}
                })
        
        return relationships
    
    def _determine_problem_type(self, problem_path: Path) -> str:
        """Determine problem type from path."""
        if 'canonical' in problem_path.parts:
            return 'canonical'
        elif 'derived' in problem_path.parts:
            return 'derived'
        elif 'variants' in problem_path.parts:
            return 'variant'
        else:
            return 'unknown'
    
    async def _parse_yaml_file(self, yaml_file: Path) -> Dict[str, Any]:
        """Parse YAML file and return data."""
        # Implementation would use PyYAML
        return {}
    
    async def _read_file(self, file_path: Path) -> str:
        """Read file content."""
        # Implementation would read file asynchronously
        return ""
    
    async def _parse_latex_to_text(self, latex_content: str) -> str:
        """Parse LaTeX to plain text for search indexing."""
        # Implementation would use LaTeX parser
        return latex_content
    
    async def _extract_math_expressions(self, latex_content: str) -> List[str]:
        """Extract mathematical expressions from LaTeX."""
        # Implementation would parse LaTeX math
        return []
    
    async def _calculate_complexity_score(self, latex_content: str) -> float:
        """Calculate complexity score for LaTeX content."""
        # Implementation would analyze LaTeX complexity
        return 0.0
    
    async def _find_child_problems(self, parent_id: str) -> List[Tuple[str, str]]:
        """Find child problems for a parent."""
        # Implementation would scan derived/ and variants/ directories
        return []


class SyncEngine:
    """
    Main synchronization engine that coordinates Git-to-database sync.
    
    This engine processes sync events, extracts data, and updates the database
    while maintaining consistency and handling errors gracefully.
    """
    
    def __init__(self, git_repo_path: Path, database_interface, config):
        self.git_repo_path = git_repo_path
        self.database = database_interface
        self.config = config
        
        self.change_detector = GitChangeDetector(git_repo_path)
        self.data_extractor = DataExtractor()
        
        self._sync_queue = asyncio.Queue()
        self._sync_in_progress = False
        self._sync_workers = []
        self._performance_metrics = {}
    
    async def start_sync_engine(self) -> None:
        """Start the sync engine with background workers."""
        # Start sync worker tasks
        for i in range(self.config.sync_worker_count):
            worker = asyncio.create_task(self._sync_worker(f"worker_{i}"))
            self._sync_workers.append(worker)
        
        # Start periodic sync if configured
        if self.config.sync_mode == "batch_sync":
            asyncio.create_task(self._periodic_sync_scheduler())
    
    async def stop_sync_engine(self) -> None:
        """Stop the sync engine and cleanup workers."""
        # Cancel all workers
        for worker in self._sync_workers:
            worker.cancel()
        
        # Wait for workers to finish
        await asyncio.gather(*self._sync_workers, return_exceptions=True)
        self._sync_workers.clear()
    
    async def trigger_sync(self, sync_type: str = "incremental") -> SyncResult:
        """Manually trigger a sync operation."""
        sync_id = f"manual_{datetime.now().isoformat()}"
        
        if sync_type == "full":
            return await self._perform_full_sync(sync_id)
        else:
            return await self._perform_incremental_sync(sync_id)
    
    async def _perform_incremental_sync(self, sync_id: str) -> SyncResult:
        """Perform incremental sync based on Git changes."""
        result = SyncResult(
            sync_id=sync_id,
            status=SyncStatus.IN_PROGRESS,
            started_at=datetime.now(),
            completed_at=None,
            events_processed=0,
            problems_updated=0,
            relationships_updated=0
        )
        
        try:
            # Get last processed commit from database
            last_commit = await self.database.get_last_processed_commit()
            
            # Get changes since last commit
            changes = await self.change_detector.get_changes_since_commit(last_commit)
            
            # Process each change event
            for event in changes:
                await self._process_sync_event(event, result)
            
            # Update sync completion
            result.status = SyncStatus.COMPLETED
            result.completed_at = datetime.now()
            
            # Record performance metrics
            sync_duration = (result.completed_at - result.started_at).total_seconds()
            result.performance_metrics = {
                'sync_duration_seconds': sync_duration,
                'events_per_second': result.events_processed / max(sync_duration, 0.1),
                'problems_per_second': result.problems_updated / max(sync_duration, 0.1)
            }
            
        except Exception as e:
            result.status = SyncStatus.FAILED
            result.errors.append(str(e))
            result.completed_at = datetime.now()
        
        # Record sync result in database
        await self.database.record_sync_result(result)
        
        return result
    
    async def _perform_full_sync(self, sync_id: str) -> SyncResult:
        """Perform full sync of entire repository."""
        result = SyncResult(
            sync_id=sync_id,
            status=SyncStatus.IN_PROGRESS,
            started_at=datetime.now(),
            completed_at=None,
            events_processed=0,
            problems_updated=0,
            relationships_updated=0
        )
        
        try:
            # Clear existing database data
            await self.database.clear_all_data()
            
            # Get complete repository snapshot
            snapshot = await self.change_detector.get_current_state_snapshot()
            
            # Process all problems
            for problem_id, problem_data in snapshot['problems'].items():
                await self._sync_problem_to_database(problem_data, result)
            
            # Process all relationships
            for relationship in snapshot['relationships'].values():
                await self._sync_relationship_to_database(relationship, result)
            
            result.status = SyncStatus.COMPLETED
            result.completed_at = datetime.now()
            
        except Exception as e:
            result.status = SyncStatus.FAILED
            result.errors.append(str(e))
            result.completed_at = datetime.now()
        
        await self.database.record_sync_result(result)
        return result
    
    async def _process_sync_event(self, event: SyncEvent, result: SyncResult) -> None:
        """Process a single sync event."""
        try:
            for file_path in event.affected_files:
                if self._is_problem_directory(file_path):
                    problem_path = self._get_problem_directory(file_path)
                    
                    # Extract problem data
                    metadata = await self.data_extractor.extract_problem_metadata(problem_path)
                    content = await self.data_extractor.extract_latex_content(problem_path)
                    relationships = await self.data_extractor.extract_relationships(problem_path)
                    
                    # Sync to database
                    await self._sync_problem_to_database({
                        'metadata': metadata,
                        'content': content,
                        'relationships': relationships
                    }, result)
            
            result.events_processed += 1
            
        except Exception as e:
            result.errors.append(f"Error processing event {event.event_id}: {e}")
    
    async def _sync_problem_to_database(self, problem_data: Dict[str, Any], result: SyncResult) -> None:
        """Sync a single problem to the database."""
        try:
            # Update problem metadata table
            await self.database.upsert_problem_metadata(problem_data['metadata'])
            
            # Update LaTeX content table
            if 'content' in problem_data:
                await self.database.upsert_latex_content(problem_data['content'])
            
            # Update relationships table
            if 'relationships' in problem_data:
                for relationship in problem_data['relationships']:
                    await self.database.upsert_relationship(relationship)
                result.relationships_updated += len(problem_data['relationships'])
            
            result.problems_updated += 1
            
        except Exception as e:
            result.errors.append(f"Error syncing problem {problem_data.get('problem_id', 'unknown')}: {e}")
    
    async def _sync_relationship_to_database(self, relationship: Dict[str, Any], result: SyncResult) -> None:
        """Sync a single relationship to the database."""
        try:
            await self.database.upsert_relationship(relationship)
            result.relationships_updated += 1
        except Exception as e:
            result.errors.append(f"Error syncing relationship: {e}")
    
    async def _sync_worker(self, worker_name: str) -> None:
        """Background worker for processing sync queue."""
        while True:
            try:
                # Get sync event from queue
                event = await self._sync_queue.get()
                
                # Process the event
                result = SyncResult(
                    sync_id=f"{worker_name}_{datetime.now().isoformat()}",
                    status=SyncStatus.IN_PROGRESS,
                    started_at=datetime.now(),
                    completed_at=None,
                    events_processed=0,
                    problems_updated=0,
                    relationships_updated=0
                )
                
                await self._process_sync_event(event, result)
                
                # Mark task as done
                self._sync_queue.task_done()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                # Log error and continue
                print(f"Sync worker {worker_name} error: {e}")
    
    async def _periodic_sync_scheduler(self) -> None:
        """Scheduler for periodic batch sync."""
        while True:
            try:
                await asyncio.sleep(self.config.sync_interval_seconds)
                
                # Trigger incremental sync
                await self.trigger_sync("incremental")
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Periodic sync error: {e}")
    
    def _is_problem_directory(self, file_path: Path) -> bool:
        """Check if file path is within a problem directory."""
        return any(part in ['canonical', 'derived', 'variants'] for part in file_path.parts)
    
    def _get_problem_directory(self, file_path: Path) -> Path:
        """Get the problem directory containing the file."""
        # Find the problem directory in the path
        for i, part in enumerate(file_path.parts):
            if part in ['canonical', 'derived', 'variants'] and i + 1 < len(file_path.parts):
                return Path(*file_path.parts[:i+2])
        return file_path.parent


class SyncMonitor:
    """
    Monitors sync operations and provides performance metrics.
    
    This class tracks sync performance, detects issues, and provides
    insights for optimization.
    """
    
    def __init__(self):
        self.sync_history = []
        self.performance_metrics = {}
        self.alert_thresholds = {
            'max_sync_duration_seconds': 300,  # 5 minutes
            'max_error_rate': 0.05,            # 5% error rate
            'min_success_rate': 0.95           # 95% success rate
        }
    
    async def record_sync_metrics(self, result: SyncResult) -> None:
        """Record metrics from a sync operation."""
        self.sync_history.append(result)
        
        # Keep only recent history
        if len(self.sync_history) > 1000:
            self.sync_history = self.sync_history[-1000:]
        
        # Update performance metrics
        await self._update_performance_metrics()
        
        # Check for alerts
        await self._check_alert_conditions(result)
    
    async def get_sync_statistics(self, time_window_hours: int = 24) -> Dict[str, Any]:
        """Get sync statistics for the specified time window."""
        cutoff_time = datetime.now() - timedelta(hours=time_window_hours)
        recent_syncs = [s for s in self.sync_history if s.started_at >= cutoff_time]
        
        if not recent_syncs:
            return {'message': 'No sync operations in time window'}
        
        total_syncs = len(recent_syncs)
        successful_syncs = len([s for s in recent_syncs if s.status == SyncStatus.COMPLETED])
        failed_syncs = len([s for s in recent_syncs if s.status == SyncStatus.FAILED])
        
        avg_duration = sum(
            (s.completed_at - s.started_at).total_seconds() 
            for s in recent_syncs if s.completed_at
        ) / max(total_syncs, 1)
        
        return {
            'time_window_hours': time_window_hours,
            'total_syncs': total_syncs,
            'successful_syncs': successful_syncs,
            'failed_syncs': failed_syncs,
            'success_rate': successful_syncs / max(total_syncs, 1),
            'average_duration_seconds': avg_duration,
            'total_problems_synced': sum(s.problems_updated for s in recent_syncs),
            'total_relationships_synced': sum(s.relationships_updated for s in recent_syncs)
        }
    
    async def _update_performance_metrics(self) -> None:
        """Update overall performance metrics."""
        if not self.sync_history:
            return
        
        recent_syncs = self.sync_history[-100:]  # Last 100 syncs
        
        self.performance_metrics = {
            'average_sync_duration': sum(
                (s.completed_at - s.started_at).total_seconds() 
                for s in recent_syncs if s.completed_at
            ) / len(recent_syncs),
            'success_rate': len([s for s in recent_syncs if s.status == SyncStatus.COMPLETED]) / len(recent_syncs),
            'average_problems_per_sync': sum(s.problems_updated for s in recent_syncs) / len(recent_syncs),
            'last_sync_time': max(s.started_at for s in recent_syncs)
        }
    
    async def _check_alert_conditions(self, result: SyncResult) -> None:
        """Check if sync result triggers any alerts."""
        alerts = []
        
        # Check sync duration
        if result.completed_at and result.started_at:
            duration = (result.completed_at - result.started_at).total_seconds()
            if duration > self.alert_thresholds['max_sync_duration_seconds']:
                alerts.append(f"Sync duration {duration}s exceeds threshold")
        
        # Check error rate
        if result.errors:
            error_rate = len(result.errors) / max(result.events_processed, 1)
            if error_rate > self.alert_thresholds['max_error_rate']:
                alerts.append(f"Error rate {error_rate:.2%} exceeds threshold")
        
        # Check overall success rate
        recent_success_rate = self.performance_metrics.get('success_rate', 1.0)
        if recent_success_rate < self.alert_thresholds['min_success_rate']:
            alerts.append(f"Success rate {recent_success_rate:.2%} below threshold")
        
        # Handle alerts (log, notify, etc.)
        for alert in alerts:
            await self._handle_alert(alert, result)
    
    async def _handle_alert(self, alert_message: str, result: SyncResult) -> None:
        """Handle a sync alert."""
        # Implementation would log alerts, send notifications, etc.
        print(f"SYNC ALERT: {alert_message} (Sync ID: {result.sync_id})")


# Data Flow Architecture Summary

class SyncDataFlow:
    """
    Documents the complete data flow for Git-to-database synchronization.
    """
    
    DATA_FLOW_STAGES = [
        "1. Git Change Detection",
        "2. File Change Analysis", 
        "3. Data Extraction",
        "4. Data Transformation",
        "5. Database Update",
        "6. Consistency Verification",
        "7. Performance Monitoring"
    ]
    
    SYNC_TRIGGERS = [
        "Git commit hooks",
        "File system watchers",
        "Periodic batch sync",
        "Manual sync commands",
        "API-triggered sync"
    ]
    
    ERROR_HANDLING = [
        "Graceful degradation on database failure",
        "Retry logic for transient errors",
        "Dead letter queue for failed events",
        "Automatic recovery mechanisms",
        "Alert system for persistent issues"
    ]
    
    PERFORMANCE_OPTIMIZATIONS = [
        "Incremental sync based on Git diffs",
        "Parallel processing of sync events",
        "Batch database operations",
        "Content-based change detection",
        "Lazy loading of large content"
    ]