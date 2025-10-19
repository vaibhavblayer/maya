"""
Git performance optimization for Maya's Git-based workflow.

This module provides performance optimizations for Git operations including
caching, batch operations, and configuration tuning for large repositories.
"""

import subprocess
import time
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
import json
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import wraps, lru_cache

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetrics:
    """Performance metrics for Git operations."""
    operation: str
    duration: float
    files_processed: int
    bytes_processed: int
    timestamp: datetime
    success: bool
    error_message: Optional[str] = None


@dataclass
class CacheEntry:
    """Cache entry for Git operation results."""
    key: str
    value: Any
    timestamp: datetime
    ttl: timedelta
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired."""
        return datetime.now() > self.timestamp + self.ttl


class GitPerformanceError(Exception):
    """Base exception for Git performance operations."""
    pass


class GitPerformanceOptimizer:
    """
    Performance optimizer for Git operations in Maya repositories.
    
    Provides caching, batch operations, and configuration optimizations
    to improve Git performance with large repositories.
    """
    
    def __init__(self, repo_path: Path):
        """
        Initialize performance optimizer.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path).resolve()
        self.git_dir = self.repo_path / ".git"
        
        # Performance cache
        self._cache: Dict[str, CacheEntry] = {}
        self._cache_lock = threading.RLock()
        
        # Performance metrics
        self._metrics: List[PerformanceMetrics] = []
        self._metrics_lock = threading.RLock()
        
        # Configuration
        self._batch_size = 100
        self._cache_ttl = timedelta(minutes=5)
        self._max_cache_size = 1000
        
        # Note: Git config optimizations will be applied when repository is initialized
    
    def _apply_git_config_optimizations(self) -> None:
        """Apply Git configuration optimizations for performance."""
        optimizations = [
            # Core optimizations
            ("core.preloadindex", "true"),
            ("core.fscache", "true"),
            ("core.untrackedCache", "true"),
            
            # Index optimizations
            ("index.threads", "0"),  # Use all available cores
            ("index.version", "4"),   # Use index version 4 for better performance
            
            # Pack optimizations
            ("pack.threads", "0"),    # Use all available cores for packing
            ("pack.windowMemory", "256m"),
            
            # Status optimizations
            ("status.submoduleSummary", "false"),
            ("status.showUntrackedFiles", "normal"),
            
            # Diff optimizations
            ("diff.algorithm", "histogram"),
            
            # Fetch optimizations
            ("fetch.parallel", "0"),  # Use parallel fetching
            
            # GC optimizations
            ("gc.auto", "6700"),
            ("gc.autoPackLimit", "50"),
        ]
        
        for key, value in optimizations:
            try:
                self._run_git_command(["config", key, value])
                logger.debug(f"Applied Git config: {key} = {value}")
            except Exception as e:
                logger.warning(f"Could not apply Git config {key}: {e}")
    
    def _run_git_command(self, args: List[str], check_output: bool = False, timeout: Optional[int] = None) -> Optional[str]:
        """
        Run a Git command with performance monitoring.
        
        Args:
            args: Git command arguments
            check_output: Whether to return command output
            timeout: Optional timeout in seconds
            
        Returns:
            Command output if check_output=True, None otherwise
        """
        cmd = ["git"] + args
        start_time = time.time()
        
        try:
            if check_output:
                result = subprocess.run(
                    cmd,
                    cwd=self.repo_path,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=timeout
                )
                output = result.stdout.strip()
            else:
                subprocess.run(
                    cmd,
                    cwd=self.repo_path,
                    check=True,
                    capture_output=True,
                    timeout=timeout
                )
                output = None
            
            # Record performance metrics
            duration = time.time() - start_time
            self._record_metric(
                operation=" ".join(args),
                duration=duration,
                files_processed=0,  # Could be enhanced to count files
                bytes_processed=0,  # Could be enhanced to count bytes
                success=True
            )
            
            return output
            
        except subprocess.CalledProcessError as e:
            duration = time.time() - start_time
            error_msg = e.stderr.decode() if isinstance(e.stderr, bytes) else str(e.stderr)
            
            self._record_metric(
                operation=" ".join(args),
                duration=duration,
                files_processed=0,
                bytes_processed=0,
                success=False,
                error_message=error_msg
            )
            
            raise GitPerformanceError(f"Git command failed: {error_msg}")
        
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            self._record_metric(
                operation=" ".join(args),
                duration=duration,
                files_processed=0,
                bytes_processed=0,
                success=False,
                error_message="Command timed out"
            )
            
            raise GitPerformanceError(f"Git command timed out after {timeout} seconds")
    
    def _record_metric(self, operation: str, duration: float, files_processed: int, 
                      bytes_processed: int, success: bool, error_message: Optional[str] = None) -> None:
        """Record performance metrics."""
        with self._metrics_lock:
            metric = PerformanceMetrics(
                operation=operation,
                duration=duration,
                files_processed=files_processed,
                bytes_processed=bytes_processed,
                timestamp=datetime.now(),
                success=success,
                error_message=error_message
            )
            
            self._metrics.append(metric)
            
            # Keep only recent metrics (last 1000)
            if len(self._metrics) > 1000:
                self._metrics = self._metrics[-1000:]
    
    def cached_operation(self, ttl: Optional[timedelta] = None):
        """
        Decorator for caching Git operation results.
        
        Args:
            ttl: Time to live for cache entries
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Generate cache key
                cache_key = self._generate_cache_key(func.__name__, args, kwargs)
                
                # Check cache
                cached_result = self._get_cached_result(cache_key)
                if cached_result is not None:
                    return cached_result
                
                # Execute function
                result = func(*args, **kwargs)
                
                # Cache result
                self._cache_result(cache_key, result, ttl or self._cache_ttl)
                
                return result
            
            return wrapper
        return decorator
    
    def _generate_cache_key(self, func_name: str, args: tuple, kwargs: dict) -> str:
        """Generate a cache key for function call."""
        key_data = {
            "function": func_name,
            "args": str(args),
            "kwargs": str(sorted(kwargs.items()))
        }
        
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def _get_cached_result(self, key: str) -> Any:
        """Get cached result if available and not expired."""
        with self._cache_lock:
            if key in self._cache:
                entry = self._cache[key]
                if not entry.is_expired():
                    return entry.value
                else:
                    # Remove expired entry
                    del self._cache[key]
        
        return None
    
    def _cache_result(self, key: str, value: Any, ttl: timedelta) -> None:
        """Cache a result with TTL."""
        with self._cache_lock:
            # Implement LRU eviction if cache is full
            if len(self._cache) >= self._max_cache_size:
                # Remove oldest entries
                sorted_entries = sorted(
                    self._cache.items(),
                    key=lambda x: x[1].timestamp
                )
                
                # Remove oldest 10% of entries
                to_remove = len(sorted_entries) // 10
                for old_key, _ in sorted_entries[:to_remove]:
                    del self._cache[old_key]
            
            self._cache[key] = CacheEntry(
                key=key,
                value=value,
                timestamp=datetime.now(),
                ttl=ttl
            )
    
    def clear_cache(self) -> None:
        """Clear the performance cache."""
        with self._cache_lock:
            self._cache.clear()
        
        logger.info("Performance cache cleared")
    
    def batch_add_files(self, file_patterns: List[str], batch_size: Optional[int] = None) -> None:
        """
        Add files to Git in batches for better performance.
        
        Args:
            file_patterns: List of file patterns to add
            batch_size: Optional batch size (default: configured batch size)
        """
        batch_size = batch_size or self._batch_size
        
        # Process in batches
        for i in range(0, len(file_patterns), batch_size):
            batch = file_patterns[i:i + batch_size]
            
            try:
                self._run_git_command(["add"] + batch)
                logger.debug(f"Added batch of {len(batch)} files")
            except GitPerformanceError as e:
                logger.error(f"Error adding batch {i//batch_size + 1}: {e}")
                raise
    
    def parallel_status_check(self, paths: List[Path], max_workers: int = 4) -> Dict[str, str]:
        """
        Check Git status for multiple paths in parallel.
        
        Args:
            paths: List of paths to check
            max_workers: Maximum number of worker threads
            
        Returns:
            Dictionary mapping paths to their Git status
        """
        results = {}
        
        def check_path_status(path: Path) -> Tuple[str, str]:
            try:
                # Get status for specific path
                output = self._run_git_command(
                    ["status", "--porcelain", str(path.relative_to(self.repo_path))],
                    check_output=True
                )
                
                if output:
                    status_code = output[:2]
                    return str(path), status_code
                else:
                    return str(path), "clean"
                    
            except Exception as e:
                logger.warning(f"Could not check status for {path}: {e}")
                return str(path), "error"
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_path = {
                executor.submit(check_path_status, path): path
                for path in paths
            }
            
            for future in as_completed(future_to_path):
                path_str, status = future.result()
                results[path_str] = status
        
        return results
    
    def get_cached_branch_list(self) -> List[str]:
        """Get list of branches with caching."""
        cache_key = "branch_list"
        
        # Check cache first
        cached_result = self._get_cached_result(cache_key)
        if cached_result is not None:
            return cached_result
        
        try:
            output = self._run_git_command(["branch", "-a"], check_output=True)
            
            branches = []
            if output:
                for line in output.split('\n'):
                    branch = line.strip()
                    if branch and not branch.startswith('*'):
                        # Clean up remote branch names
                        if branch.startswith('remotes/'):
                            branch = branch[8:]  # Remove 'remotes/' prefix
                        branches.append(branch)
            
            # Cache the result
            self._cache_result(cache_key, branches, self._cache_ttl)
            return branches
            
        except GitPerformanceError:
            return []
    
    def get_cached_remote_list(self) -> Dict[str, str]:
        """Get list of remotes with caching."""
        cache_key = "remote_list"
        
        # Check cache first
        cached_result = self._get_cached_result(cache_key)
        if cached_result is not None:
            return cached_result
        
        try:
            output = self._run_git_command(["remote", "-v"], check_output=True)
            
            remotes = {}
            if output:
                for line in output.split('\n'):
                    parts = line.split('\t')
                    if len(parts) >= 2 and '(fetch)' in parts[1]:
                        url = parts[1].replace('(fetch)', '').strip()
                        remotes[parts[0]] = url
            
            # Cache the result
            self._cache_result(cache_key, remotes, self._cache_ttl)
            return remotes
            
        except GitPerformanceError:
            return {}
    
    def optimize_repository(self) -> Dict[str, Any]:
        """
        Run comprehensive repository optimization.
        
        Returns:
            Dictionary with optimization results
        """
        logger.info("Starting repository optimization")
        
        results = {
            "gc_performed": False,
            "repack_performed": False,
            "prune_performed": False,
            "config_optimized": False,
            "errors": []
        }
        
        try:
            # Run garbage collection
            self._run_git_command(["gc", "--aggressive", "--prune=now"], timeout=300)
            results["gc_performed"] = True
            logger.info("Git garbage collection completed")
            
        except Exception as e:
            error_msg = f"GC failed: {e}"
            results["errors"].append(error_msg)
            logger.error(error_msg)
        
        try:
            # Repack repository
            self._run_git_command(["repack", "-a", "-d", "-f", "--depth=50", "--window=50"], timeout=300)
            results["repack_performed"] = True
            logger.info("Repository repack completed")
            
        except Exception as e:
            error_msg = f"Repack failed: {e}"
            results["errors"].append(error_msg)
            logger.error(error_msg)
        
        try:
            # Prune unreachable objects
            self._run_git_command(["prune"], timeout=60)
            results["prune_performed"] = True
            logger.info("Repository prune completed")
            
        except Exception as e:
            error_msg = f"Prune failed: {e}"
            results["errors"].append(error_msg)
            logger.error(error_msg)
        
        try:
            # Reapply configuration optimizations
            self._apply_git_config_optimizations()
            results["config_optimized"] = True
            logger.info("Git configuration optimized")
            
        except Exception as e:
            error_msg = f"Config optimization failed: {e}"
            results["errors"].append(error_msg)
            logger.error(error_msg)
        
        logger.info("Repository optimization completed")
        return results
    
    def get_performance_metrics(self, operation_filter: Optional[str] = None, 
                              time_range: Optional[Tuple[datetime, datetime]] = None) -> List[PerformanceMetrics]:
        """
        Get performance metrics with optional filtering.
        
        Args:
            operation_filter: Optional operation name filter
            time_range: Optional time range (start, end)
            
        Returns:
            List of performance metrics
        """
        with self._metrics_lock:
            metrics = self._metrics.copy()
        
        # Apply filters
        if operation_filter:
            metrics = [m for m in metrics if operation_filter in m.operation]
        
        if time_range:
            start_time, end_time = time_range
            metrics = [m for m in metrics if start_time <= m.timestamp <= end_time]
        
        return metrics
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """
        Get summary of performance metrics.
        
        Returns:
            Dictionary with performance summary
        """
        with self._metrics_lock:
            metrics = self._metrics.copy()
        
        if not metrics:
            return {
                "total_operations": 0,
                "successful_operations": 0,
                "failed_operations": 0,
                "average_duration": 0,
                "slowest_operation": None,
                "fastest_operation": None,
                "cache_hit_rate": 0
            }
        
        successful = [m for m in metrics if m.success]
        failed = [m for m in metrics if not m.success]
        
        durations = [m.duration for m in metrics]
        slowest = max(metrics, key=lambda m: m.duration)
        fastest = min(metrics, key=lambda m: m.duration)
        
        # Calculate cache hit rate (approximate)
        with self._cache_lock:
            cache_entries = len(self._cache)
        
        return {
            "total_operations": len(metrics),
            "successful_operations": len(successful),
            "failed_operations": len(failed),
            "average_duration": sum(durations) / len(durations),
            "slowest_operation": {
                "operation": slowest.operation,
                "duration": slowest.duration,
                "timestamp": slowest.timestamp.isoformat()
            },
            "fastest_operation": {
                "operation": fastest.operation,
                "duration": fastest.duration,
                "timestamp": fastest.timestamp.isoformat()
            },
            "cache_entries": cache_entries,
            "success_rate": len(successful) / len(metrics) * 100
        }
    
    def configure_batch_size(self, batch_size: int) -> None:
        """Configure batch size for batch operations."""
        self._batch_size = max(1, batch_size)
        logger.info(f"Batch size configured to {self._batch_size}")
    
    def configure_cache_ttl(self, ttl_minutes: int) -> None:
        """Configure cache TTL in minutes."""
        self._cache_ttl = timedelta(minutes=max(1, ttl_minutes))
        logger.info(f"Cache TTL configured to {ttl_minutes} minutes")
    
    def configure_max_cache_size(self, max_size: int) -> None:
        """Configure maximum cache size."""
        self._max_cache_size = max(100, max_size)
        logger.info(f"Maximum cache size configured to {max_size}")
    
    def get_repository_size_info(self) -> Dict[str, int]:
        """
        Get repository size information.
        
        Returns:
            Dictionary with size information in bytes
        """
        try:
            # Get object count and size
            output = self._run_git_command(["count-objects", "-v"], check_output=True)
            
            info = {
                "objects_count": 0,
                "objects_size": 0,
                "pack_count": 0,
                "pack_size": 0,
                "garbage_count": 0,
                "garbage_size": 0
            }
            
            if output:
                for line in output.split('\n'):
                    if line.startswith('count '):
                        info["objects_count"] = int(line.split()[1])
                    elif line.startswith('size '):
                        info["objects_size"] = int(line.split()[1]) * 1024  # Convert KB to bytes
                    elif line.startswith('in-pack '):
                        info["pack_count"] = int(line.split()[1])
                    elif line.startswith('size-pack '):
                        info["pack_size"] = int(line.split()[1]) * 1024  # Convert KB to bytes
                    elif line.startswith('garbage '):
                        info["garbage_count"] = int(line.split()[1])
                    elif line.startswith('size-garbage '):
                        info["garbage_size"] = int(line.split()[1]) * 1024  # Convert KB to bytes
            
            return info
            
        except Exception as e:
            logger.error(f"Could not get repository size info: {e}")
            return {
                "objects_count": 0,
                "objects_size": 0,
                "pack_count": 0,
                "pack_size": 0,
                "garbage_count": 0,
                "garbage_size": 0
            }