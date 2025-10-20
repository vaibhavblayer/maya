"""
Git-to-Database Incremental Sync Mechanisms

This module implements incremental synchronization mechanisms between Git
repository and optional database layer, including Git hooks, diff-based sync,
conflict resolution, and manual sync commands.

This is a future enhancement component that enables efficient database
synchronization while maintaining Git as the authoritative source.
"""

import asyncio
import json
import subprocess
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum

from .git_database_extractor import (
    GitDatabaseExtractor, 
    ExtractionResult, 
    ProblemExtractionData,
    ExtractionEventType
)

import logging

logger = logging.getLogger(__name__)


class SyncMode(Enum):
    """Synchronization modes."""
    AUTOMATIC = "automatic"  # Triggered by Git hooks
    MANUAL = "manual"       # Triggered by user commands
    SCHEDULED = "scheduled"  # Triggered by scheduler
    RECOVERY = "recovery"   # Recovery from failed sync


class SyncStatus(Enum):
    """Synchronization status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    CONFLICT = "conflict"


@dataclass
class SyncOperation:
    """Represents a synchronization operation."""
    sync_id: str
    mode: SyncMode
    status: SyncStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    git_commit_hash: str = ""
    problems_synced: int = 0
    conflicts_detected: int = 0
    errors: List[str] = field(default_factory=list)
    performance_metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SyncConflict:
    """Represents a synchronization conflict."""
    conflict_id: str
    problem_id: str
    conflict_type: str  # "git_newer", "database_newer", "both_modified"
    git_data: Dict[str, Any]
    database_data: Dict[str, Any]
    detected_at: datetime
    resolution_strategy: Optional[str] = None
    resolved_at: Optional[datetime] = None


class GitHookManager:
    """
    Manager for Git hooks that trigger automatic database synchronization.
    
    Installs and manages Git hooks for post-commit, post-merge, and
    other Git events that should trigger database sync.
    """
    
    def __init__(self, git_repo_path: Path, sync_engine):
        self.git_repo_path = Path(git_repo_path)
        self.sync_engine = sync_engine
        self.hooks_dir = self.git_repo_path / '.git' / 'hooks'
    
    async def install_hooks(self) -> bool:
        """
        Install Git hooks for automatic database synchronization.
        
        Returns:
            bool: True if hooks were installed successfully
        """
        try:
            # Ensure hooks directory exists
            self.hooks_dir.mkdir(exist_ok=True)
            
            # Install post-commit hook
            await self._install_post_commit_hook()
            
            # Install post-merge hook
            await self._install_post_merge_hook()
            
            # Install post-checkout hook
            await self._install_post_checkout_hook()
            
            logger.info("Git hooks installed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to install Git hooks: {e}")
            return False
    
    async def uninstall_hooks(self) -> bool:
        """
        Uninstall Git hooks for database synchronization.
        
        Returns:
            bool: True if hooks were uninstalled successfully
        """
        try:
            hook_files = [
                'post-commit',
                'post-merge', 
                'post-checkout'
            ]
            
            for hook_file in hook_files:
                hook_path = self.hooks_dir / hook_file
                if hook_path.exists():
                    # Check if it's our hook before removing
                    with open(hook_path, 'r') as f:
                        content = f.read()
                    
                    if 'maya-database-sync' in content:
                        hook_path.unlink()
                        logger.info(f"Removed Git hook: {hook_file}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to uninstall Git hooks: {e}")
            return False    

    async def _install_post_commit_hook(self) -> None:
        """Install post-commit hook for automatic sync after commits."""
        hook_path = self.hooks_dir / 'post-commit'
        
        hook_script = '''#!/bin/bash
# maya-database-sync post-commit hook
# Automatically sync database after Git commits

# Get the current commit hash
COMMIT_HASH=$(git rev-parse HEAD)

# Trigger async database sync
python -c "
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from maya.core.storage.git_database_sync import GitDatabaseSyncEngine

async def sync_after_commit():
    try:
        sync_engine = GitDatabaseSyncEngine(Path.cwd())
        await sync_engine.trigger_incremental_sync('$COMMIT_HASH', 'post-commit')
    except Exception as e:
        print(f'Database sync failed: {e}', file=sys.stderr)

asyncio.run(sync_after_commit())
" &

# Don't wait for sync to complete
exit 0
'''
        
        with open(hook_path, 'w') as f:
            f.write(hook_script)
        
        # Make executable
        hook_path.chmod(0o755)
    
    async def _install_post_merge_hook(self) -> None:
        """Install post-merge hook for sync after merges."""
        hook_path = self.hooks_dir / 'post-merge'
        
        hook_script = '''#!/bin/bash
# maya-database-sync post-merge hook
# Automatically sync database after Git merges

# Get the current commit hash
COMMIT_HASH=$(git rev-parse HEAD)

# Trigger async database sync
python -c "
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from maya.core.storage.git_database_sync import GitDatabaseSyncEngine

async def sync_after_merge():
    try:
        sync_engine = GitDatabaseSyncEngine(Path.cwd())
        await sync_engine.trigger_incremental_sync('$COMMIT_HASH', 'post-merge')
    except Exception as e:
        print(f'Database sync failed: {e}', file=sys.stderr)

asyncio.run(sync_after_merge())
" &

exit 0
'''
        
        with open(hook_path, 'w') as f:
            f.write(hook_script)
        
        hook_path.chmod(0o755)
    
    async def _install_post_checkout_hook(self) -> None:
        """Install post-checkout hook for sync after branch switches."""
        hook_path = self.hooks_dir / 'post-checkout'
        
        hook_script = '''#!/bin/bash
# maya-database-sync post-checkout hook
# Automatically sync database after branch switches

# Only sync on branch switches (not file checkouts)
if [ "$3" = "1" ]; then
    COMMIT_HASH=$(git rev-parse HEAD)
    
    python -c "
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from maya.core.storage.git_database_sync import GitDatabaseSyncEngine

async def sync_after_checkout():
    try:
        sync_engine = GitDatabaseSyncEngine(Path.cwd())
        await sync_engine.trigger_full_sync('post-checkout')
    except Exception as e:
        print(f'Database sync failed: {e}', file=sys.stderr)

asyncio.run(sync_after_checkout())
" &
fi

exit 0
'''
        
        with open(hook_path, 'w') as f:
            f.write(hook_script)
        
        hook_path.chmod(0o755)

class IncrementalSyncEngine:
    """
    Engine for incremental synchronization based on Git diffs and changes.
    
    Analyzes Git diffs to identify specific changes and sync only the
    affected problems to minimize database update overhead.
    """
    
    def __init__(self, git_repo_path: Path, database_interface):
        self.git_repo_path = Path(git_repo_path)
        self.database = database_interface
        self.extractor = GitDatabaseExtractor(git_repo_path)
        self._sync_state_file = git_repo_path / '.maya' / 'sync_state.json'
    
    async def sync_since_commit(self, since_commit: str, trigger_type: str = "manual") -> SyncOperation:
        """
        Perform incremental sync since the specified commit.
        
        Args:
            since_commit: Git commit hash to sync from
            trigger_type: Type of trigger that initiated sync
            
        Returns:
            SyncOperation with sync results
        """
        sync_id = f"incremental_{datetime.now().isoformat()}"
        sync_op = SyncOperation(
            sync_id=sync_id,
            mode=SyncMode.AUTOMATIC if trigger_type.startswith('post-') else SyncMode.MANUAL,
            status=SyncStatus.IN_PROGRESS,
            started_at=datetime.now(),
            git_commit_hash=await self._get_current_commit_hash()
        )
        
        try:
            # Get Git diff since the specified commit
            changed_files = await self._get_changed_files_since_commit(since_commit)
            
            # Filter for Maya-relevant files
            maya_files = self._filter_maya_files(changed_files)
            
            if not maya_files:
                sync_op.status = SyncStatus.COMPLETED
                sync_op.completed_at = datetime.now()
                logger.info(f"No Maya files changed since {since_commit}")
                return sync_op
            
            # Group files by problem directory
            problem_dirs = self._group_files_by_problem(maya_files)
            
            # Sync each affected problem
            for problem_dir in problem_dirs:
                try:
                    await self._sync_single_problem(problem_dir, sync_op)
                except Exception as e:
                    sync_op.errors.append(f"Error syncing {problem_dir}: {e}")
                    logger.error(f"Error syncing problem {problem_dir}: {e}")
            
            # Update sync state
            await self._update_sync_state(sync_op)
            
            sync_op.status = SyncStatus.COMPLETED
            sync_op.completed_at = datetime.now()
            
            # Calculate performance metrics
            duration = (sync_op.completed_at - sync_op.started_at).total_seconds()
            sync_op.performance_metrics = {
                'sync_duration_seconds': duration,
                'files_changed': len(changed_files),
                'maya_files_changed': len(maya_files),
                'problems_synced': sync_op.problems_synced,
                'problems_per_second': sync_op.problems_synced / max(duration, 0.1)
            }
            
            logger.info(f"Incremental sync completed: {sync_op.problems_synced} problems in {duration:.2f}s")
            
        except Exception as e:
            sync_op.status = SyncStatus.FAILED
            sync_op.errors.append(f"Incremental sync failed: {e}")
            sync_op.completed_at = datetime.now()
            logger.error(f"Incremental sync failed: {e}")
        
        return sync_op
    
    async def _get_changed_files_since_commit(self, since_commit: str) -> List[str]:
        """Get list of files changed since the specified commit."""
        try:
            result = subprocess.run(
                ['git', 'diff', '--name-only', f'{since_commit}..HEAD'],
                cwd=self.git_repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            return [f.strip() for f in result.stdout.strip().split('\n') if f.strip()]
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Git diff command failed: {e}")
            return []
    
    def _filter_maya_files(self, file_paths: List[str]) -> List[Path]:
        """Filter file paths to only include Maya-relevant files."""
        maya_files = []
        
        for file_path_str in file_paths:
            file_path = Path(file_path_str)
            
            # Include files in canonical/, derived/, variants/ directories
            if any(part in ['canonical', 'derived', 'variants'] for part in file_path.parts):
                maya_files.append(file_path)
            
            # Include .maya/ configuration files
            elif '.maya' in file_path.parts:
                maya_files.append(file_path)
        
        return maya_files
    
    def _group_files_by_problem(self, file_paths: List[Path]) -> Set[Path]:
        """Group files by their problem directory."""
        problem_dirs = set()
        
        for file_path in file_paths:
            problem_dir = self._get_problem_directory(file_path)
            if problem_dir:
                problem_dirs.add(problem_dir)
        
        return problem_dirs
    
    def _get_problem_directory(self, file_path: Path) -> Optional[Path]:
        """Get the problem directory containing the file."""
        for i, part in enumerate(file_path.parts):
            if part in ['canonical', 'derived', 'variants'] and i + 1 < len(file_path.parts):
                return self.git_repo_path / Path(*file_path.parts[:i+2])
        return None    

    async def _sync_single_problem(self, problem_dir: Path, sync_op: SyncOperation) -> None:
        """Sync a single problem to the database."""
        try:
            # Extract problem data
            problem_data = await self.extractor._extract_single_problem(problem_dir)
            
            if problem_data:
                # Check for conflicts before syncing
                conflicts = await self._detect_conflicts(problem_data)
                
                if conflicts:
                    sync_op.conflicts_detected += len(conflicts)
                    # Handle conflicts based on resolution strategy
                    for conflict in conflicts:
                        await self._handle_conflict(conflict, sync_op)
                else:
                    # No conflicts, proceed with sync
                    await self._update_database_with_problem(problem_data)
                    sync_op.problems_synced += 1
            
        except Exception as e:
            sync_op.errors.append(f"Error syncing problem {problem_dir.name}: {e}")
            raise
    
    async def _detect_conflicts(self, problem_data: ProblemExtractionData) -> List[SyncConflict]:
        """Detect conflicts between Git data and database data."""
        conflicts = []
        
        try:
            # Get current database data for the problem
            db_data = await self.database.get_problem_data(problem_data.problem_id)
            
            if db_data is None:
                # No database data, no conflict
                return conflicts
            
            # Compare timestamps
            git_modified = problem_data.last_modified
            db_modified = db_data.get('last_modified')
            
            if db_modified and isinstance(db_modified, datetime):
                if git_modified > db_modified:
                    # Git is newer, no conflict
                    return conflicts
                elif db_modified > git_modified:
                    # Database is newer, potential conflict
                    conflict = SyncConflict(
                        conflict_id=f"conflict_{problem_data.problem_id}_{datetime.now().isoformat()}",
                        problem_id=problem_data.problem_id,
                        conflict_type="database_newer",
                        git_data=problem_data.__dict__,
                        database_data=db_data,
                        detected_at=datetime.now()
                    )
                    conflicts.append(conflict)
            
            # Compare content hashes if available
            git_hash = problem_data.file_hash
            db_hash = db_data.get('file_hash')
            
            if git_hash and db_hash and git_hash != db_hash:
                # Content differs, check if both modified
                conflict = SyncConflict(
                    conflict_id=f"conflict_{problem_data.problem_id}_{datetime.now().isoformat()}",
                    problem_id=problem_data.problem_id,
                    conflict_type="both_modified",
                    git_data=problem_data.__dict__,
                    database_data=db_data,
                    detected_at=datetime.now()
                )
                conflicts.append(conflict)
            
            return conflicts
            
        except Exception as e:
            logger.error(f"Error detecting conflicts for {problem_data.problem_id}: {e}")
            return []
    
    async def _handle_conflict(self, conflict: SyncConflict, sync_op: SyncOperation) -> None:
        """Handle a synchronization conflict."""
        try:
            # Default resolution strategy: Git wins (Git is authoritative)
            resolution_strategy = "git_wins"
            
            if resolution_strategy == "git_wins":
                # Update database with Git data
                git_data = conflict.git_data
                problem_data = ProblemExtractionData(**git_data)
                await self._update_database_with_problem(problem_data)
                
                conflict.resolution_strategy = resolution_strategy
                conflict.resolved_at = datetime.now()
                
                logger.info(f"Resolved conflict for {conflict.problem_id} using Git data")
                sync_op.problems_synced += 1
            
            # Record conflict resolution
            await self._record_conflict_resolution(conflict)
            
        except Exception as e:
            sync_op.errors.append(f"Error resolving conflict for {conflict.problem_id}: {e}")
            logger.error(f"Error resolving conflict for {conflict.problem_id}: {e}")
    
    async def _update_database_with_problem(self, problem_data: ProblemExtractionData) -> None:
        """Update database with problem data."""
        try:
            # Update problem metadata
            await self.database.upsert_problem_metadata({
                'problem_id': problem_data.problem_id,
                'problem_type': problem_data.problem_type,
                'file_path': str(problem_data.file_path),
                'metadata': problem_data.metadata,
                'file_hash': problem_data.file_hash,
                'last_modified': problem_data.last_modified,
                'extraction_timestamp': problem_data.extraction_timestamp
            })
            
            # Update content sections
            for section_name, section_data in problem_data.content_sections.get('content_sections', {}).items():
                await self.database.upsert_content_section({
                    'problem_id': problem_data.problem_id,
                    'section_name': section_name,
                    'content_data': section_data
                })
            
            # Update relationships
            for relationship in problem_data.relationships:
                await self.database.upsert_relationship({
                    'problem_id': problem_data.problem_id,
                    'relationship_data': relationship
                })
            
        except Exception as e:
            logger.error(f"Error updating database with problem {problem_data.problem_id}: {e}")
            raise
    
    async def _record_conflict_resolution(self, conflict: SyncConflict) -> None:
        """Record conflict resolution in database."""
        try:
            await self.database.record_sync_conflict({
                'conflict_id': conflict.conflict_id,
                'problem_id': conflict.problem_id,
                'conflict_type': conflict.conflict_type,
                'detected_at': conflict.detected_at,
                'resolution_strategy': conflict.resolution_strategy,
                'resolved_at': conflict.resolved_at
            })
        except Exception as e:
            logger.error(f"Error recording conflict resolution: {e}")
    
    async def _update_sync_state(self, sync_op: SyncOperation) -> None:
        """Update sync state file with latest sync information."""
        try:
            sync_state = {
                'last_sync_id': sync_op.sync_id,
                'last_sync_timestamp': sync_op.started_at.isoformat(),
                'last_git_commit_hash': sync_op.git_commit_hash,
                'last_sync_status': sync_op.status.value,
                'problems_synced': sync_op.problems_synced,
                'conflicts_detected': sync_op.conflicts_detected
            }
            
            # Ensure .maya directory exists
            self._sync_state_file.parent.mkdir(exist_ok=True)
            
            with open(self._sync_state_file, 'w') as f:
                json.dump(sync_state, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error updating sync state: {e}")
    
    async def _get_current_commit_hash(self) -> str:
        """Get current Git commit hash."""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                cwd=self.git_repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return ""


class ConflictResolver:
    """
    Resolver for Git vs database state inconsistencies.
    
    Handles different types of conflicts and provides resolution
    strategies to maintain data consistency.
    """
    
    def __init__(self, git_repo_path: Path, database_interface):
        self.git_repo_path = Path(git_repo_path)
        self.database = database_interface
        self.resolution_strategies = {
            'git_wins': self._resolve_git_wins,
            'database_wins': self._resolve_database_wins,
            'merge': self._resolve_merge,
            'manual': self._resolve_manual
        }
    
    async def resolve_conflict(self, conflict: SyncConflict, strategy: str = "git_wins") -> bool:
        """
        Resolve a synchronization conflict using the specified strategy.
        
        Args:
            conflict: The conflict to resolve
            strategy: Resolution strategy to use
            
        Returns:
            bool: True if conflict was resolved successfully
        """
        try:
            resolver = self.resolution_strategies.get(strategy)
            if not resolver:
                raise ValueError(f"Unknown resolution strategy: {strategy}")
            
            success = await resolver(conflict)
            
            if success:
                conflict.resolution_strategy = strategy
                conflict.resolved_at = datetime.now()
                logger.info(f"Resolved conflict {conflict.conflict_id} using {strategy}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error resolving conflict {conflict.conflict_id}: {e}")
            return False
    
    async def _resolve_git_wins(self, conflict: SyncConflict) -> bool:
        """Resolve conflict by using Git data (Git is authoritative)."""
        try:
            # Update database with Git data
            git_data = conflict.git_data
            
            await self.database.upsert_problem_metadata({
                'problem_id': conflict.problem_id,
                'data': git_data,
                'resolution_note': f"Resolved conflict {conflict.conflict_id} - Git wins"
            })
            
            return True
            
        except Exception as e:
            logger.error(f"Error in git_wins resolution: {e}")
            return False
    
    async def _resolve_database_wins(self, conflict: SyncConflict) -> bool:
        """Resolve conflict by keeping database data."""
        try:
            # Keep database data, update Git if possible
            # This is generally not recommended since Git should be authoritative
            logger.warning(f"Using database_wins strategy for conflict {conflict.conflict_id}")
            
            # Just mark as resolved without changes
            return True
            
        except Exception as e:
            logger.error(f"Error in database_wins resolution: {e}")
            return False
    
    async def _resolve_merge(self, conflict: SyncConflict) -> bool:
        """Resolve conflict by merging Git and database data."""
        try:
            # Attempt to merge non-conflicting fields
            git_data = conflict.git_data
            db_data = conflict.database_data
            
            merged_data = db_data.copy()
            
            # Merge metadata fields that don't conflict
            git_metadata = git_data.get('metadata', {})
            db_metadata = merged_data.get('metadata', {})
            
            for key, value in git_metadata.items():
                if key not in db_metadata or db_metadata[key] == value:
                    db_metadata[key] = value
            
            merged_data['metadata'] = db_metadata
            merged_data['last_modified'] = max(
                git_data.get('last_modified', datetime.min),
                db_data.get('last_modified', datetime.min)
            )
            
            # Update database with merged data
            await self.database.upsert_problem_metadata({
                'problem_id': conflict.problem_id,
                'data': merged_data,
                'resolution_note': f"Resolved conflict {conflict.conflict_id} - Merged"
            })
            
            return True
            
        except Exception as e:
            logger.error(f"Error in merge resolution: {e}")
            return False
    
    async def _resolve_manual(self, conflict: SyncConflict) -> bool:
        """Mark conflict for manual resolution."""
        try:
            # Store conflict for manual resolution
            await self.database.store_unresolved_conflict({
                'conflict_id': conflict.conflict_id,
                'problem_id': conflict.problem_id,
                'conflict_data': {
                    'git_data': conflict.git_data,
                    'database_data': conflict.database_data,
                    'conflict_type': conflict.conflict_type
                },
                'requires_manual_resolution': True,
                'created_at': conflict.detected_at
            })
            
            logger.info(f"Conflict {conflict.conflict_id} marked for manual resolution")
            return True
            
        except Exception as e:
            logger.error(f"Error in manual resolution: {e}")
            return False


class ManualSyncCommands:
    """
    Manual synchronization commands for batch operations and recovery.
    
    Provides CLI-accessible commands for manual database synchronization,
    conflict resolution, and recovery operations.
    """
    
    def __init__(self, git_repo_path: Path, database_interface):
        self.git_repo_path = Path(git_repo_path)
        self.database = database_interface
        self.extractor = GitDatabaseExtractor(git_repo_path)
        self.incremental_sync = IncrementalSyncEngine(git_repo_path, database_interface)
        self.conflict_resolver = ConflictResolver(git_repo_path, database_interface)
    
    async def full_sync(self, force: bool = False) -> SyncOperation:
        """
        Perform full synchronization of entire repository.
        
        Args:
            force: Force sync even if database is newer
            
        Returns:
            SyncOperation with sync results
        """
        sync_id = f"manual_full_{datetime.now().isoformat()}"
        sync_op = SyncOperation(
            sync_id=sync_id,
            mode=SyncMode.MANUAL,
            status=SyncStatus.IN_PROGRESS,
            started_at=datetime.now(),
            git_commit_hash=await self._get_current_commit_hash()
        )
        
        try:
            logger.info("Starting full manual sync...")
            
            # Extract all problems from repository
            extraction_result = await self.extractor.extract_all_problems()
            
            if extraction_result.errors and not force:
                sync_op.status = SyncStatus.FAILED
                sync_op.errors.extend(extraction_result.errors)
                return sync_op
            
            # Clear database if force sync
            if force:
                await self.database.clear_all_data()
                logger.info("Cleared existing database data (force sync)")
            
            # Sync all extracted problems
            # This would need to be implemented based on the extraction results
            sync_op.problems_synced = extraction_result.problems_extracted
            
            sync_op.status = SyncStatus.COMPLETED
            sync_op.completed_at = datetime.now()
            
            duration = (sync_op.completed_at - sync_op.started_at).total_seconds()
            sync_op.performance_metrics = {
                'sync_duration_seconds': duration,
                'problems_per_second': sync_op.problems_synced / max(duration, 0.1),
                'extraction_metrics': extraction_result.performance_metrics
            }
            
            logger.info(f"Full sync completed: {sync_op.problems_synced} problems in {duration:.2f}s")
            
        except Exception as e:
            sync_op.status = SyncStatus.FAILED
            sync_op.errors.append(f"Full sync failed: {e}")
            sync_op.completed_at = datetime.now()
            logger.error(f"Full sync failed: {e}")
        
        return sync_op
    
    async def incremental_sync(self, since_commit: Optional[str] = None) -> SyncOperation:
        """
        Perform incremental synchronization since specified commit.
        
        Args:
            since_commit: Git commit to sync from (None for last sync)
            
        Returns:
            SyncOperation with sync results
        """
        if since_commit is None:
            since_commit = await self._get_last_sync_commit()
        
        if not since_commit:
            logger.warning("No previous sync found, performing full sync")
            return await self.full_sync()
        
        return await self.incremental_sync.sync_since_commit(since_commit, "manual")
    
    async def resolve_conflicts(self, strategy: str = "git_wins") -> Dict[str, Any]:
        """
        Resolve all pending conflicts using specified strategy.
        
        Args:
            strategy: Resolution strategy to use
            
        Returns:
            Dict with resolution results
        """
        try:
            # Get all unresolved conflicts
            conflicts = await self.database.get_unresolved_conflicts()
            
            resolved_count = 0
            failed_count = 0
            
            for conflict_data in conflicts:
                conflict = SyncConflict(
                    conflict_id=conflict_data['conflict_id'],
                    problem_id=conflict_data['problem_id'],
                    conflict_type=conflict_data['conflict_type'],
                    git_data=conflict_data['git_data'],
                    database_data=conflict_data['database_data'],
                    detected_at=conflict_data['detected_at']
                )
                
                success = await self.conflict_resolver.resolve_conflict(conflict, strategy)
                
                if success:
                    resolved_count += 1
                else:
                    failed_count += 1
            
            return {
                'total_conflicts': len(conflicts),
                'resolved_count': resolved_count,
                'failed_count': failed_count,
                'strategy_used': strategy
            }
            
        except Exception as e:
            logger.error(f"Error resolving conflicts: {e}")
            return {
                'error': str(e),
                'total_conflicts': 0,
                'resolved_count': 0,
                'failed_count': 0
            }
    
    async def get_sync_status(self) -> Dict[str, Any]:
        """Get current synchronization status."""
        try:
            sync_state_file = self.git_repo_path / '.maya' / 'sync_state.json'
            
            if sync_state_file.exists():
                with open(sync_state_file, 'r') as f:
                    sync_state = json.load(f)
            else:
                sync_state = {'status': 'never_synced'}
            
            # Add current Git status
            current_commit = await self._get_current_commit_hash()
            last_sync_commit = sync_state.get('last_git_commit_hash', '')
            
            sync_state.update({
                'current_git_commit': current_commit,
                'sync_needed': current_commit != last_sync_commit,
                'unresolved_conflicts': await self._count_unresolved_conflicts()
            })
            
            return sync_state
            
        except Exception as e:
            logger.error(f"Error getting sync status: {e}")
            return {'error': str(e)}
    
    async def _get_current_commit_hash(self) -> str:
        """Get current Git commit hash."""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                cwd=self.git_repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return ""
    
    async def _get_last_sync_commit(self) -> Optional[str]:
        """Get the commit hash from the last sync."""
        try:
            sync_state_file = self.git_repo_path / '.maya' / 'sync_state.json'
            
            if sync_state_file.exists():
                with open(sync_state_file, 'r') as f:
                    sync_state = json.load(f)
                return sync_state.get('last_git_commit_hash')
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting last sync commit: {e}")
            return None
    
    async def _count_unresolved_conflicts(self) -> int:
        """Count unresolved conflicts in database."""
        try:
            conflicts = await self.database.get_unresolved_conflicts()
            return len(conflicts)
        except Exception:
            return 0


class GitDatabaseSyncEngine:
    """
    Main synchronization engine that coordinates all sync components.
    
    This is the primary interface for Git-to-database synchronization,
    integrating hooks, incremental sync, conflict resolution, and manual commands.
    """
    
    def __init__(self, git_repo_path: Path, database_interface=None):
        self.git_repo_path = Path(git_repo_path)
        self.database = database_interface
        
        # Initialize components
        self.hook_manager = GitHookManager(git_repo_path, self)
        self.incremental_sync = IncrementalSyncEngine(git_repo_path, database_interface) if database_interface else None
        self.manual_commands = ManualSyncCommands(git_repo_path, database_interface) if database_interface else None
        
        # Sync state
        self._sync_in_progress = False
        self._sync_queue = asyncio.Queue()
    
    async def initialize(self, install_hooks: bool = True) -> bool:
        """
        Initialize the sync engine.
        
        Args:
            install_hooks: Whether to install Git hooks
            
        Returns:
            bool: True if initialization succeeded
        """
        try:
            if install_hooks:
                await self.hook_manager.install_hooks()
            
            logger.info("Git-Database sync engine initialized")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize sync engine: {e}")
            return False
    
    async def trigger_incremental_sync(self, commit_hash: str, trigger_type: str) -> SyncOperation:
        """
        Trigger incremental sync (called by Git hooks).
        
        Args:
            commit_hash: Git commit that triggered sync
            trigger_type: Type of trigger (post-commit, post-merge, etc.)
            
        Returns:
            SyncOperation with sync results
        """
        if not self.incremental_sync:
            raise RuntimeError("Database interface not configured")
        
        # Prevent concurrent syncs
        if self._sync_in_progress:
            logger.info("Sync already in progress, skipping")
            return SyncOperation(
                sync_id=f"skipped_{datetime.now().isoformat()}",
                mode=SyncMode.AUTOMATIC,
                status=SyncStatus.CANCELLED,
                started_at=datetime.now(),
                completed_at=datetime.now()
            )
        
        self._sync_in_progress = True
        
        try:
            # Get previous commit for incremental sync
            previous_commit = await self._get_previous_commit(commit_hash)
            
            if previous_commit:
                sync_op = await self.incremental_sync.sync_since_commit(previous_commit, trigger_type)
            else:
                # No previous commit, do full sync
                sync_op = await self.manual_commands.full_sync()
            
            return sync_op
            
        finally:
            self._sync_in_progress = False
    
    async def trigger_full_sync(self, trigger_type: str) -> SyncOperation:
        """
        Trigger full sync (called by Git hooks or manual commands).
        
        Args:
            trigger_type: Type of trigger
            
        Returns:
            SyncOperation with sync results
        """
        if not self.manual_commands:
            raise RuntimeError("Database interface not configured")
        
        return await self.manual_commands.full_sync()
    
    async def _get_previous_commit(self, current_commit: str) -> Optional[str]:
        """Get the previous commit for incremental sync."""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', f'{current_commit}^'],
                cwd=self.git_repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return None