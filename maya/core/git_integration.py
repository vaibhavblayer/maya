"""
Git integration utilities for Maya's Git-based local workflow.

This module provides Git repository management, status tracking, and basic
operations needed for Maya's Git-native storage system.
"""

import subprocess
from pathlib import Path
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import logging

from .git_lfs import GitLFS, GitLFSError
from .git_sparse import GitSparse, GitSparseError
from .git_search import GitSearchIndex, SearchResult, GitSearchError
from .git_performance import GitPerformanceOptimizer, PerformanceMetrics, GitPerformanceError

logger = logging.getLogger(__name__)


@dataclass
class GitCommit:
    """Represents a Git commit with relevant metadata."""
    hash: str
    author: str
    email: str
    timestamp: datetime
    message: str
    files_changed: List[str]


@dataclass
class GitStatus:
    """Represents the current Git repository status."""
    modified: List[Path]
    added: List[Path]
    deleted: List[Path]
    untracked: List[Path]
    current_branch: str
    is_clean: bool
    ahead: int = 0
    behind: int = 0


class GitError(Exception):
    """Base exception for Git operations."""
    pass


class GitNetworkError(GitError):
    """Exception for Git network-related operations."""
    pass


class GitPermissionError(GitError):
    """Exception for Git permission-related operations."""
    pass


class GitConflictError(GitError):
    """Exception for Git merge conflicts."""
    pass


class GitRepository:
    """
    Git repository management class for Maya's Git-based workflow.
    
    Provides basic Git operations including init, add, commit, status,
    and remote operations with proper error handling.
    """
    
    def __init__(self, path: Path):
        """
        Initialize GitRepository instance.
        
        Args:
            path: Path to the Git repository directory
        """
        self.path = Path(path).resolve()
        self.git_dir = self.path / ".git"
        self.lfs = GitLFS(self.path)
        self.sparse = GitSparse(self.path)
        self.search_index = GitSearchIndex(self.path)
        self.performance = GitPerformanceOptimizer(self.path)
    
    def _run_git_command(self, args: List[str], check_output: bool = False) -> Optional[str]:
        """
        Run a Git command with proper error handling.
        
        Args:
            args: Git command arguments
            check_output: Whether to return command output
            
        Returns:
            Command output if check_output=True, None otherwise
            
        Raises:
            GitError: For various Git operation failures
        """
        cmd = ["git"] + args
        
        try:
            if check_output:
                result = subprocess.run(
                    cmd,
                    cwd=self.path,
                    capture_output=True,
                    text=True,
                    check=True
                )
                return result.stdout.strip()
            else:
                subprocess.run(
                    cmd,
                    cwd=self.path,
                    check=True,
                    capture_output=True
                )
                return None
                
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if isinstance(e.stderr, bytes) else str(e.stderr)
            
            # Use friendly error messages
            try:
                from maya.cli.git_utils.git_friendly_errors import error_translator
                friendly_error = error_translator.translate_error(error_msg)
                base_message = friendly_error["friendly_message"]
            except ImportError:
                base_message = f"Git command failed: {error_msg}"
            
            # Classify errors for better handling
            if "Permission denied" in error_msg or "access denied" in error_msg.lower():
                raise GitPermissionError(base_message)
            elif "merge conflict" in error_msg.lower() or "conflict" in error_msg.lower():
                raise GitConflictError(base_message)
            elif any(net_err in error_msg.lower() for net_err in ["network", "connection", "timeout", "resolve"]):
                raise GitNetworkError(base_message)
            else:
                raise GitError(base_message)
        
        except FileNotFoundError:
            raise GitError("Git is not installed or not found in PATH")
    
    def is_git_repository(self) -> bool:
        """Check if the current directory is a Git repository."""
        return self.git_dir.exists() and self.git_dir.is_dir()
    
    def init_repository(self, enable_lfs: bool = True) -> None:
        """
        Initialize a new Git repository.
        
        Args:
            enable_lfs: Whether to enable Git LFS for binary files
        
        Raises:
            GitError: If repository initialization fails
        """
        logger.info(f"Initializing Git repository at {self.path}")
        
        # Create directory if it doesn't exist
        self.path.mkdir(parents=True, exist_ok=True)
        
        # Initialize Git repository
        self._run_git_command(["init"])
        
        # Set up initial configuration
        try:
            # Try to get global user config, set defaults if not available
            try:
                self._run_git_command(["config", "user.name"], check_output=True)
            except GitError:
                self._run_git_command(["config", "user.name", "Maya User"])
                
            try:
                self._run_git_command(["config", "user.email"], check_output=True)
            except GitError:
                self._run_git_command(["config", "user.email", "maya@example.com"])
                
        except GitError as e:
            logger.warning(f"Could not set Git user configuration: {e}")
        
        # Set up Git LFS if requested and available
        if enable_lfs:
            try:
                self.lfs.auto_setup_for_maya()
                logger.info("Git LFS configured for Maya repository")
            except GitLFSError as e:
                logger.warning(f"Could not set up Git LFS: {e}")
        
        # Apply performance optimizations after repository is initialized
        try:
            self.performance._apply_git_config_optimizations()
            logger.info("Git performance optimizations applied")
        except Exception as e:
            logger.warning(f"Could not apply performance optimizations: {e}")
    
    def add_files(self, patterns: List[str], auto_lfs: bool = True, use_batch: bool = True) -> None:
        """
        Add files to Git staging area with automatic LFS handling and performance optimization.
        
        Args:
            patterns: List of file patterns to add
            auto_lfs: Whether to automatically set up LFS for binary files
            use_batch: Whether to use batch operations for better performance
            
        Raises:
            GitError: If add operation fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Adding files to Git: {patterns}")
        
        # If LFS is available and auto_lfs is enabled, check for binary files
        if auto_lfs and self.lfs.is_lfs_available():
            self._auto_setup_lfs_for_files(patterns)
        
        # Use batch operations for better performance
        if use_batch and len(patterns) > 1:
            try:
                self.performance.batch_add_files(patterns)
            except GitPerformanceError as e:
                # Fall back to individual adds
                logger.warning(f"Batch add failed, falling back to individual adds: {e}")
                for pattern in patterns:
                    self._run_git_command(["add", pattern])
        else:
            for pattern in patterns:
                self._run_git_command(["add", pattern])
    
    def _auto_setup_lfs_for_files(self, patterns: List[str]) -> None:
        """
        Automatically set up LFS tracking for binary files in the given patterns.
        
        Args:
            patterns: File patterns to check for binary files
        """
        import glob
        
        for pattern in patterns:
            # Expand pattern to actual files
            if '*' in pattern or '?' in pattern:
                files = glob.glob(str(self.path / pattern), recursive=True)
            else:
                files = [str(self.path / pattern)]
            
            for file_str in files:
                file_path = Path(file_str)
                if file_path.is_file() and self.lfs.should_use_lfs(file_path):
                    # Get relative path from repo root
                    try:
                        rel_path = file_path.relative_to(self.path)
                        # Create a pattern for this file type in this directory
                        pattern_for_lfs = f"{rel_path.parent}/*{rel_path.suffix}"
                        
                        # Only track if not already tracked
                        if not self.lfs.is_file_tracked_by_lfs(file_path):
                            try:
                                self.lfs.track_pattern(pattern_for_lfs)
                                logger.info(f"Auto-configured LFS for pattern: {pattern_for_lfs}")
                            except GitLFSError as e:
                                logger.warning(f"Could not auto-configure LFS for {pattern_for_lfs}: {e}")
                    except ValueError:
                        # File is not under repo path
                        continue
    
    def commit(self, message: str, author: Optional[str] = None) -> str:
        """
        Create a Git commit.
        
        Args:
            message: Commit message
            author: Optional author override
            
        Returns:
            Commit hash
            
        Raises:
            GitError: If commit operation fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Creating Git commit: {message}")
        
        cmd = ["commit", "-m", message]
        if author:
            cmd.extend(["--author", author])
        
        self._run_git_command(cmd)
        
        # Get the commit hash
        return self._run_git_command(["rev-parse", "HEAD"], check_output=True)
    
    def get_status(self) -> GitStatus:
        """
        Get current Git repository status.
        
        Returns:
            GitStatus object with current repository state
            
        Raises:
            GitError: If status operation fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        # Get porcelain status
        status_output = self._run_git_command(["status", "--porcelain"], check_output=True)
        
        # Get current branch
        try:
            current_branch = self._run_git_command(["branch", "--show-current"], check_output=True)
        except GitError:
            current_branch = "main"  # Default for new repositories
        
        # Parse status output
        modified = []
        added = []
        deleted = []
        untracked = []
        
        if status_output:
            for line in status_output.split('\n'):
                if len(line) < 3:
                    continue
                    
                status_code = line[:2]
                file_path = Path(line[3:])
                
                if status_code[0] == 'M' or status_code[1] == 'M':
                    modified.append(file_path)
                elif status_code[0] == 'A':
                    added.append(file_path)
                elif status_code[0] == 'D' or status_code[1] == 'D':
                    deleted.append(file_path)
                elif status_code == '??':
                    untracked.append(file_path)
        
        is_clean = len(modified) == 0 and len(added) == 0 and len(deleted) == 0 and len(untracked) == 0
        
        # Get ahead/behind info if there's a remote
        ahead, behind = 0, 0
        try:
            ahead_behind = self._run_git_command(
                ["rev-list", "--left-right", "--count", f"{current_branch}...origin/{current_branch}"],
                check_output=True
            )
            if ahead_behind:
                parts = ahead_behind.split('\t')
                if len(parts) == 2:
                    ahead, behind = int(parts[0]), int(parts[1])
        except GitError:
            # No remote or branch doesn't exist on remote
            pass
        
        return GitStatus(
            modified=modified,
            added=added,
            deleted=deleted,
            untracked=untracked,
            current_branch=current_branch,
            is_clean=is_clean,
            ahead=ahead,
            behind=behind
        )
    
    def get_history(self, path: Optional[str] = None, limit: int = 50, branch: Optional[str] = None) -> List[GitCommit]:
        """
        Get Git commit history.
        
        Args:
            path: Optional path to get history for specific file/directory
            limit: Maximum number of commits to return
            branch: Optional branch to get history from
            
        Returns:
            List of GitCommit objects
            
        Raises:
            GitError: If history operation fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        cmd = ["log", f"--max-count={limit}", "--pretty=format:%H|%an|%ae|%at|%s", "--name-only"]
        if branch:
            cmd.append(branch)
        if path:
            cmd.append(path)
        
        try:
            log_output = self._run_git_command(cmd, check_output=True)
        except GitError:
            # No commits yet
            return []
        
        if not log_output:
            return []
        
        commits = []
        commit_blocks = log_output.split('\n\n')
        
        for block in commit_blocks:
            lines = block.strip().split('\n')
            if not lines or not lines[0]:
                continue
                
            # Parse commit info
            commit_info = lines[0].split('|')
            if len(commit_info) < 5:
                continue
                
            hash_val, author, email, timestamp_str, message = commit_info
            timestamp = datetime.fromtimestamp(int(timestamp_str))
            
            # Parse changed files
            files_changed = []
            if len(lines) > 1:
                files_changed = [f for f in lines[1:] if f.strip()]
            
            commits.append(GitCommit(
                hash=hash_val,
                author=author,
                email=email,
                timestamp=timestamp,
                message=message,
                files_changed=files_changed
            ))
        
        return commits
    
    def create_branch(self, name: str, checkout: bool = False) -> None:
        """
        Create a new Git branch.
        
        Args:
            name: Branch name
            checkout: Whether to checkout the new branch
            
        Raises:
            GitError: If branch creation fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Creating Git branch: {name}")
        
        cmd = ["branch", name]
        self._run_git_command(cmd)
        
        if checkout:
            self.checkout_branch(name)
    
    def checkout_branch(self, name: str) -> None:
        """
        Checkout a Git branch.
        
        Args:
            name: Branch name to checkout
            
        Raises:
            GitError: If checkout fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Checking out Git branch: {name}")
        self._run_git_command(["checkout", name])
    
    def merge_branch(self, branch: str, message: Optional[str] = None) -> None:
        """
        Merge a branch into current branch.
        
        Args:
            branch: Branch name to merge
            message: Optional merge commit message
            
        Raises:
            GitConflictError: If merge conflicts occur
            GitError: If merge operation fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Merging Git branch: {branch}")
        
        cmd = ["merge", branch]
        if message:
            cmd.extend(["-m", message])
        
        self._run_git_command(cmd)
    
    def push(self, remote: str = "origin", branch: Optional[str] = None) -> None:
        """
        Push changes to remote repository.
        
        Args:
            remote: Remote name (default: origin)
            branch: Branch to push (default: current branch)
            
        Raises:
            GitNetworkError: If network operation fails
            GitError: If push operation fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Pushing to remote: {remote}")
        
        cmd = ["push", remote]
        if branch:
            cmd.append(branch)
        
        self._run_git_command(cmd)
    
    def pull(self, remote: str = "origin", branch: Optional[str] = None) -> None:
        """
        Pull changes from remote repository.
        
        Args:
            remote: Remote name (default: origin)
            branch: Branch to pull (default: current branch)
            
        Raises:
            GitNetworkError: If network operation fails
            GitConflictError: If merge conflicts occur
            GitError: If pull operation fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Pulling from remote: {remote}")
        
        cmd = ["pull", remote]
        if branch:
            cmd.append(branch)
        
        self._run_git_command(cmd)
    
    def add_remote(self, name: str, url: str) -> None:
        """
        Add a remote repository.
        
        Args:
            name: Remote name
            url: Remote URL
            
        Raises:
            GitError: If remote addition fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Adding remote: {name} -> {url}")
        self._run_git_command(["remote", "add", name, url])
    
    def get_remotes(self) -> Dict[str, str]:
        """
        Get list of configured remotes.
        
        Returns:
            Dictionary mapping remote names to URLs
            
        Raises:
            GitError: If remote listing fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        try:
            output = self._run_git_command(["remote", "-v"], check_output=True)
        except GitError:
            return {}
        
        remotes = {}
        if output:
            for line in output.split('\n'):
                parts = line.split('\t')
                if len(parts) >= 2 and '(fetch)' in parts[1]:
                    url = parts[1].replace('(fetch)', '').strip()
                    remotes[parts[0]] = url
        
        return remotes
    
    def has_uncommitted_changes(self) -> bool:
        """
        Check if repository has uncommitted changes.
        
        Returns:
            True if there are uncommitted changes
        """
        if not self.is_git_repository():
            return False
        
        status = self.get_status()
        return not status.is_clean
    
    def get_current_branch(self) -> str:
        """
        Get current branch name.
        
        Returns:
            Current branch name
            
        Raises:
            GitError: If branch detection fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        try:
            return self._run_git_command(["branch", "--show-current"], check_output=True)
        except GitError:
            return "main"  # Default for new repositories
    
    def get_branches(self) -> List[str]:
        """
        Get list of all branches.
        
        Returns:
            List of branch names
            
        Raises:
            GitError: If branch listing fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        try:
            output = self._run_git_command(["branch"], check_output=True)
        except GitError:
            return []
        
        branches = []
        if output:
            for line in output.split('\n'):
                branch = line.strip()
                if branch:
                    # Remove current branch marker (*)
                    if branch.startswith('* '):
                        branch = branch[2:]
                    branches.append(branch)
        
        return branches
    
    def delete_branch(self, name: str, force: bool = False) -> None:
        """
        Delete a Git branch.
        
        Args:
            name: Branch name to delete
            force: Force deletion even if not merged
            
        Raises:
            GitError: If branch deletion fails
        """
        if not self.is_git_repository():
            raise GitError("Not a Git repository")
        
        logger.info(f"Deleting Git branch: {name}")
        
        cmd = ["branch", "-D" if force else "-d", name]
        self._run_git_command(cmd)
    
    def get_lfs_status(self) -> Dict[str, Any]:
        """
        Get Git LFS status information.
        
        Returns:
            Dictionary with LFS status information
        """
        return self.lfs.get_lfs_status()
    
    def setup_lfs_for_maya(self) -> None:
        """
        Set up Git LFS with Maya-specific configuration.
        
        Raises:
            GitLFSError: If LFS setup fails
        """
        self.lfs.auto_setup_for_maya()
    
    def migrate_files_to_lfs(self, patterns: List[str]) -> None:
        """
        Migrate existing files to Git LFS.
        
        Args:
            patterns: File patterns to migrate to LFS
            
        Raises:
            GitLFSError: If migration fails
        """
        self.lfs.migrate_to_lfs(patterns)
    
    def pull_lfs_files(self, patterns: Optional[List[str]] = None) -> None:
        """
        Pull LFS files from remote.
        
        Args:
            patterns: Optional patterns to pull (default: all)
            
        Raises:
            GitLFSError: If LFS pull fails
        """
        self.lfs.pull_lfs_files(patterns)
    
    def push_lfs_files(self, remote: str = "origin") -> None:
        """
        Push LFS files to remote.
        
        Args:
            remote: Remote to push LFS files to
            
        Raises:
            GitLFSError: If LFS push fails
        """
        self.lfs.push_lfs_files(remote)
    
    def enable_sparse_checkout(self, cone_mode: bool = True) -> None:
        """
        Enable sparse checkout for the repository.
        
        Args:
            cone_mode: Whether to use cone mode for better performance
            
        Raises:
            GitSparseError: If enabling sparse checkout fails
        """
        self.sparse.enable_sparse_checkout(cone_mode)
    
    def disable_sparse_checkout(self) -> None:
        """
        Disable sparse checkout and checkout all files.
        
        Raises:
            GitSparseError: If disabling sparse checkout fails
        """
        self.sparse.disable_sparse_checkout()
    
    def set_sparse_patterns(self, patterns: List[str], cone_mode: bool = True) -> None:
        """
        Set sparse checkout patterns.
        
        Args:
            patterns: List of patterns to include/exclude
            cone_mode: Whether to use cone mode patterns
            
        Raises:
            GitSparseError: If setting patterns fails
        """
        self.sparse.set_sparse_patterns(patterns, cone_mode)
    
    def get_sparse_status(self) -> Dict[str, Any]:
        """
        Get sparse checkout status information.
        
        Returns:
            Dictionary with sparse checkout status
        """
        return self.sparse.get_sparse_status()
    
    def setup_maya_sparse_checkout(self, include_derived: bool = False, include_variants: bool = False) -> None:
        """
        Set up sparse checkout optimized for Maya repositories.
        
        Args:
            include_derived: Whether to include derived problems
            include_variants: Whether to include variant problems
            
        Raises:
            GitSparseError: If setup fails
        """
        self.sparse.setup_maya_sparse_checkout(include_derived, include_variants)
    
    def checkout_specific_problems(self, problem_ids: List[str], problem_types: Optional[List[str]] = None) -> None:
        """
        Checkout only specific problems and their related files.
        
        Args:
            problem_ids: List of problem IDs to checkout
            problem_types: Optional list of problem types
            
        Raises:
            GitSparseError: If checkout fails
        """
        self.sparse.checkout_specific_problems(problem_ids, problem_types)
    
    def optimize_sparse_for_workflow(self, workflow_type: str) -> None:
        """
        Optimize sparse checkout for specific Maya workflows.
        
        Args:
            workflow_type: Type of workflow ('content-creation', 'review', 'development')
            
        Raises:
            GitSparseError: If optimization fails
        """
        self.sparse.optimize_for_workflow(workflow_type)
    
    def rebuild_search_index(self, max_workers: int = 4) -> Dict[str, int]:
        """
        Rebuild the search index for fast problem search.
        
        Args:
            max_workers: Maximum number of worker threads
            
        Returns:
            Dictionary with indexing statistics
            
        Raises:
            GitSearchError: If index rebuild fails
        """
        return self.search_index.rebuild_index(max_workers)
    
    def update_search_index(self, problem_dirs: Optional[List[Path]] = None) -> Dict[str, int]:
        """
        Update the search index for changed files.
        
        Args:
            problem_dirs: Optional list of specific directories to update
            
        Returns:
            Dictionary with update statistics
            
        Raises:
            GitSearchError: If index update fails
        """
        return self.search_index.update_index(problem_dirs)
    
    def search_problems(self, query: str, filters: Optional[Dict[str, Any]] = None, limit: int = 50) -> List[SearchResult]:
        """
        Search for problems using full-text search.
        
        Args:
            query: Search query string
            filters: Optional filters (subject, chapter, tags, difficulty, problem_type)
            limit: Maximum number of results
            
        Returns:
            List of search results sorted by relevance
            
        Raises:
            GitSearchError: If search fails
        """
        return self.search_index.search(query, filters, limit)
    
    def get_search_index_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the search index.
        
        Returns:
            Dictionary with index statistics
        """
        return self.search_index.get_index_stats()
    
    def clear_search_index(self) -> None:
        """
        Clear the search index.
        
        Raises:
            GitSearchError: If clearing index fails
        """
        self.search_index.clear_index()
    
    def optimize_repository_performance(self) -> Dict[str, Any]:
        """
        Run comprehensive repository performance optimization.
        
        Returns:
            Dictionary with optimization results
            
        Raises:
            GitPerformanceError: If optimization fails
        """
        return self.performance.optimize_repository()
    
    def get_performance_metrics(self, operation_filter: Optional[str] = None) -> List[PerformanceMetrics]:
        """
        Get Git operation performance metrics.
        
        Args:
            operation_filter: Optional operation name filter
            
        Returns:
            List of performance metrics
        """
        return self.performance.get_performance_metrics(operation_filter)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """
        Get summary of Git operation performance.
        
        Returns:
            Dictionary with performance summary
        """
        return self.performance.get_performance_summary()
    
    def clear_performance_cache(self) -> None:
        """Clear the performance optimization cache."""
        self.performance.clear_cache()
    
    def configure_performance(self, batch_size: Optional[int] = None, 
                            cache_ttl_minutes: Optional[int] = None,
                            max_cache_size: Optional[int] = None) -> None:
        """
        Configure performance optimization settings.
        
        Args:
            batch_size: Batch size for batch operations
            cache_ttl_minutes: Cache TTL in minutes
            max_cache_size: Maximum cache size
        """
        if batch_size is not None:
            self.performance.configure_batch_size(batch_size)
        
        if cache_ttl_minutes is not None:
            self.performance.configure_cache_ttl(cache_ttl_minutes)
        
        if max_cache_size is not None:
            self.performance.configure_max_cache_size(max_cache_size)
    
    def get_repository_size_info(self) -> Dict[str, int]:
        """
        Get repository size information for performance monitoring.
        
        Returns:
            Dictionary with size information in bytes
        """
        return self.performance.get_repository_size_info()
    
    def get_cached_branches(self) -> List[str]:
        """
        Get list of branches with performance caching.
        
        Returns:
            List of branch names
        """
        return self.performance.get_cached_branch_list()
    
    def get_cached_remotes(self) -> Dict[str, str]:
        """
        Get list of remotes with performance caching.
        
        Returns:
            Dictionary mapping remote names to URLs
        """
        return self.performance.get_cached_remote_list()
    
    @property
    def repo_path(self) -> Path:
        """Get the repository path."""
        return self.path