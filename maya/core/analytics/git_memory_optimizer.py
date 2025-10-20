"""
Memory optimization utilities for Git-based operations with large datasets.

This module provides memory-efficient data structures, lazy loading mechanisms,
and memory management tools for handling large Git repositories with thousands
of problems.
"""

import gc
import weakref
from pathlib import Path
from typing import Dict, List, Any, Optional, Iterator, Union, Callable, TypeVar, Generic
from dataclasses import dataclass
from collections import OrderedDict
import threading
import psutil
import yaml
import json
from functools import wraps
import mmap
import contextlib

# Removed models import - using Git-native storage with schemas

T = TypeVar('T')


@dataclass
class MemoryStats:
    """Memory usage statistics."""
    current_mb: float
    peak_mb: float
    available_mb: float
    percent_used: float
    
    @classmethod
    def current(cls) -> 'MemoryStats':
        """Get current memory statistics."""
        process = psutil.Process()
        memory_info = process.memory_info()
        virtual_memory = psutil.virtual_memory()
        
        return cls(
            current_mb=memory_info.rss / 1024 / 1024,
            peak_mb=memory_info.peak_wss / 1024 / 1024 if hasattr(memory_info, 'peak_wss') else 0,
            available_mb=virtual_memory.available / 1024 / 1024,
            percent_used=virtual_memory.percent
        )


class LazyLoader(Generic[T]):
    """Lazy loading wrapper for expensive-to-load objects."""
    
    def __init__(self, loader_func: Callable[[], T], cache_result: bool = True):
        self._loader_func = loader_func
        self._cache_result = cache_result
        self._cached_value: Optional[T] = None
        self._loaded = False
        self._lock = threading.RLock()
    
    def __call__(self) -> T:
        """Load and return the object."""
        if not self._loaded or not self._cache_result:
            with self._lock:
                if not self._loaded or not self._cache_result:
                    self._cached_value = self._loader_func()
                    self._loaded = True
        
        return self._cached_value
    
    def is_loaded(self) -> bool:
        """Check if the object has been loaded."""
        return self._loaded
    
    def clear_cache(self) -> None:
        """Clear cached value to free memory."""
        with self._lock:
            self._cached_value = None
            self._loaded = False


class WeakValueCache(Generic[T]):
    """Cache that holds weak references to values, allowing garbage collection."""
    
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self._cache: OrderedDict[str, weakref.ReferenceType] = OrderedDict()
        self._lock = threading.RLock()
    
    def get(self, key: str) -> Optional[T]:
        """Get value from cache."""
        with self._lock:
            if key in self._cache:
                ref = self._cache.pop(key)  # Move to end
                value = ref()
                if value is not None:
                    self._cache[key] = ref
                    return value
                else:
                    # Object was garbage collected
                    del self._cache[key]
            return None
    
    def put(self, key: str, value: T) -> None:
        """Put value in cache with weak reference."""
        with self._lock:
            if key in self._cache:
                self._cache.pop(key)
            elif len(self._cache) >= self.max_size:
                # Remove oldest entry
                self._cache.popitem(last=False)
            
            # Create weak reference with callback to remove from cache
            def cleanup_callback(ref):
                with self._lock:
                    if key in self._cache and self._cache[key] is ref:
                        del self._cache[key]
            
            self._cache[key] = weakref.ref(value, cleanup_callback)
    
    def clear(self) -> None:
        """Clear all cached values."""
        with self._lock:
            self._cache.clear()
    
    def size(self) -> int:
        """Get current cache size (may include dead references)."""
        with self._lock:
            return len(self._cache)


class StreamingYAMLLoader:
    """Memory-efficient YAML loader for large files."""
    
    @staticmethod
    def load_chunked(file_path: Path, chunk_size: int = 8192) -> Iterator[Dict[str, Any]]:
        """Load YAML documents in chunks to reduce memory usage."""
        with open(file_path, 'r') as f:
            buffer = ""
            
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                
                buffer += chunk
                
                # Try to parse complete YAML documents
                while '---' in buffer:
                    doc_end = buffer.find('---', 1)
                    if doc_end == -1:
                        break
                    
                    doc_content = buffer[:doc_end].strip()
                    buffer = buffer[doc_end:]
                    
                    if doc_content:
                        try:
                            yield yaml.safe_load(doc_content)
                        except yaml.YAMLError:
                            continue
            
            # Process remaining buffer
            if buffer.strip():
                try:
                    yield yaml.safe_load(buffer)
                except yaml.YAMLError:
                    pass


class MemoryMappedFile:
    """Memory-mapped file access for large files."""
    
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self._file = None
        self._mmap = None
    
    def __enter__(self):
        self._file = open(self.file_path, 'rb')
        self._mmap = mmap.mmap(self._file.fileno(), 0, access=mmap.ACCESS_READ)
        return self._mmap
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._mmap:
            self._mmap.close()
        if self._file:
            self._file.close()


class BatchProcessor(Generic[T]):
    """Process large datasets in memory-efficient batches."""
    
    def __init__(self, batch_size: int = 100, memory_limit_mb: float = 500.0):
        self.batch_size = batch_size
        self.memory_limit_mb = memory_limit_mb
    
    def process_items(self, 
                     items: Iterator[T], 
                     processor_func: Callable[[List[T]], Any],
                     progress_callback: Optional[Callable[[int], None]] = None) -> Iterator[Any]:
        """Process items in batches with memory monitoring."""
        batch = []
        processed_count = 0
        
        for item in items:
            batch.append(item)
            
            if len(batch) >= self.batch_size or self._memory_usage_high():
                # Process current batch
                result = processor_func(batch)
                yield result
                
                # Clear batch and force garbage collection
                batch.clear()
                gc.collect()
                
                processed_count += len(batch)
                if progress_callback:
                    progress_callback(processed_count)
        
        # Process remaining items
        if batch:
            result = processor_func(batch)
            yield result
    
    def _memory_usage_high(self) -> bool:
        """Check if memory usage is above limit."""
        stats = MemoryStats.current()
        return stats.current_mb > self.memory_limit_mb


class OptimizedProblemLoader:
    """Memory-optimized problem loader for large repositories."""
    
    def __init__(self, 
                 repo_path: Path,
                 cache_size: int = 500,
                 lazy_load_content: bool = True):
        self.repo_path = repo_path
        self.lazy_load_content = lazy_load_content
        
        # Use weak reference cache to allow garbage collection
        self._problem_cache = WeakValueCache[Dict[str, Any]](cache_size)
        self._metadata_cache = WeakValueCache[Dict[str, Any]](cache_size)
        
        # Index for fast lookups without loading full content
        self._problem_index: Optional[Dict[str, Dict[str, Any]]] = None
        self._index_lock = threading.RLock()
    
    def _build_problem_index(self) -> Dict[str, Dict[str, Any]]:
        """Build lightweight index of all problems."""
        index = {}
        
        # Index canonical problems
        canonical_dir = self.repo_path / 'canonical'
        if canonical_dir.exists():
            for problem_dir in canonical_dir.iterdir():
                if problem_dir.is_dir():
                    metadata_path = problem_dir / 'metadata.yaml'
                    if metadata_path.exists():
                        try:
                            # Load only essential metadata
                            with open(metadata_path, 'r') as f:
                                metadata = yaml.safe_load(f)
                            
                            index[problem_dir.name] = {
                                'type': 'canonical',
                                'path': problem_dir,
                                'subject': metadata.get('subject'),
                                'difficulty': metadata.get('difficulty'),
                                'status': metadata.get('status'),
                                'has_solution': (problem_dir / 'solution.tex').exists(),
                                'file_size': sum(f.stat().st_size for f in problem_dir.rglob('*') if f.is_file())
                            }
                        except (yaml.YAMLError, IOError):
                            continue
        
        # Index derived problems
        derived_dir = self.repo_path / 'derived'
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir():
                    metadata_path = problem_dir / 'metadata.yaml'
                    parent_path = problem_dir / 'parent.yaml'
                    if metadata_path.exists() and parent_path.exists():
                        try:
                            with open(metadata_path, 'r') as f:
                                metadata = yaml.safe_load(f)
                            with open(parent_path, 'r') as f:
                                parent_info = yaml.safe_load(f)
                            
                            index[problem_dir.name] = {
                                'type': 'derived',
                                'path': problem_dir,
                                'parent_id': parent_info.get('parent_id'),
                                'derived_type': metadata.get('derived_type'),
                                'status': metadata.get('status'),
                                'file_size': sum(f.stat().st_size for f in problem_dir.rglob('*') if f.is_file())
                            }
                        except (yaml.YAMLError, IOError):
                            continue
        
        # Index variant problems
        variants_dir = self.repo_path / 'variants'
        if variants_dir.exists():
            for problem_dir in variants_dir.iterdir():
                if problem_dir.is_dir():
                    metadata_path = problem_dir / 'metadata.yaml'
                    parent_path = problem_dir / 'parent.yaml'
                    if metadata_path.exists() and parent_path.exists():
                        try:
                            with open(metadata_path, 'r') as f:
                                metadata = yaml.safe_load(f)
                            with open(parent_path, 'r') as f:
                                parent_info = yaml.safe_load(f)
                            
                            index[problem_dir.name] = {
                                'type': 'variant',
                                'path': problem_dir,
                                'parent_id': parent_info.get('parent_id'),
                                'variant_strategy': metadata.get('variant_strategy'),
                                'status': metadata.get('status'),
                                'file_size': sum(f.stat().st_size for f in problem_dir.rglob('*') if f.is_file())
                            }
                        except (yaml.YAMLError, IOError):
                            continue
        
        return index
    
    def get_problem_index(self) -> Dict[str, Dict[str, Any]]:
        """Get or build problem index."""
        if self._problem_index is None:
            with self._index_lock:
                if self._problem_index is None:
                    self._problem_index = self._build_problem_index()
        
        return self._problem_index
    
    def list_problems(self, 
                     problem_type: Optional[str] = None,
                     subject: Optional[str] = None,
                     status: Optional[str] = None) -> List[str]:
        """List problems matching criteria without loading full content."""
        index = self.get_problem_index()
        
        matching_problems = []
        for problem_id, info in index.items():
            if problem_type and info.get('type') != problem_type:
                continue
            if subject and info.get('subject') != subject:
                continue
            if status and info.get('status') != status:
                continue
            
            matching_problems.append(problem_id)
        
        return matching_problems
    
    def get_problem_metadata(self, problem_id: str) -> Optional[Dict[str, Any]]:
        """Get problem metadata with caching."""
        # Check cache first
        cached_metadata = self._metadata_cache.get(problem_id)
        if cached_metadata:
            return cached_metadata
        
        # Get from index
        index = self.get_problem_index()
        if problem_id not in index:
            return None
        
        problem_info = index[problem_id]
        metadata_path = problem_info['path'] / 'metadata.yaml'
        
        try:
            with open(metadata_path, 'r') as f:
                metadata = yaml.safe_load(f)
            
            # Cache the metadata
            self._metadata_cache.put(problem_id, metadata)
            return metadata
        
        except (yaml.YAMLError, IOError):
            return None
    
    def get_problem_content(self, problem_id: str, include_latex: bool = True) -> Optional[Dict[str, Any]]:
        """Get full problem content with lazy loading."""
        # Check cache first
        cached_problem = self._problem_cache.get(problem_id)
        if cached_problem:
            return cached_problem
        
        # Get from index
        index = self.get_problem_index()
        if problem_id not in index:
            return None
        
        problem_info = index[problem_id]
        problem_path = problem_info['path']
        
        # Load metadata
        metadata = self.get_problem_metadata(problem_id)
        if not metadata:
            return None
        
        problem_data = {
            'metadata': metadata,
            'problem_id': problem_id,
            'type': problem_info['type'],
            'path': str(problem_path)
        }
        
        # Lazy load LaTeX content
        if include_latex and self.lazy_load_content:
            problem_data['latex_content'] = LazyLoader(
                lambda: self._load_latex_content(problem_path)
            )
        elif include_latex:
            problem_data['latex_content'] = self._load_latex_content(problem_path)
        
        # Load parent information for derived/variant problems
        if problem_info['type'] in ['derived', 'variant']:
            parent_path = problem_path / 'parent.yaml'
            if parent_path.exists():
                try:
                    with open(parent_path, 'r') as f:
                        problem_data['parent_info'] = yaml.safe_load(f)
                except (yaml.YAMLError, IOError):
                    pass
        
        # Cache the problem
        self._problem_cache.put(problem_id, problem_data)
        return problem_data
    
    def _load_latex_content(self, problem_path: Path) -> Dict[str, str]:
        """Load LaTeX content files."""
        content = {}
        
        # Load problem.tex
        problem_tex = problem_path / 'problem.tex'
        if problem_tex.exists():
            content['problem'] = problem_tex.read_text(encoding='utf-8')
        
        # Load solution.tex if exists
        solution_tex = problem_path / 'solution.tex'
        if solution_tex.exists():
            content['solution'] = solution_tex.read_text(encoding='utf-8')
        
        return content
    
    def get_memory_usage(self) -> Dict[str, Any]:
        """Get memory usage statistics."""
        stats = MemoryStats.current()
        
        return {
            'current_memory_mb': stats.current_mb,
            'problem_cache_size': self._problem_cache.size(),
            'metadata_cache_size': self._metadata_cache.size(),
            'index_loaded': self._problem_index is not None,
            'index_size': len(self._problem_index) if self._problem_index else 0
        }
    
    def clear_caches(self) -> None:
        """Clear all caches to free memory."""
        self._problem_cache.clear()
        self._metadata_cache.clear()
        
        with self._index_lock:
            self._problem_index = None
        
        # Force garbage collection
        gc.collect()


def memory_efficient_operation(memory_limit_mb: float = 500.0):
    """Decorator to ensure operations stay within memory limits."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Check memory before operation
            initial_stats = MemoryStats.current()
            
            if initial_stats.current_mb > memory_limit_mb:
                # Force garbage collection
                gc.collect()
                
                # Check again
                stats_after_gc = MemoryStats.current()
                if stats_after_gc.current_mb > memory_limit_mb:
                    raise MemoryError(f"Memory usage ({stats_after_gc.current_mb:.1f} MB) exceeds limit ({memory_limit_mb} MB)")
            
            try:
                result = func(*args, **kwargs)
                
                # Check memory after operation
                final_stats = MemoryStats.current()
                if final_stats.current_mb > memory_limit_mb * 1.2:  # 20% buffer
                    gc.collect()
                
                return result
            
            except MemoryError:
                # Force cleanup on memory error
                gc.collect()
                raise
        
        return wrapper
    return decorator


@contextlib.contextmanager
def memory_monitor(operation_name: str, memory_limit_mb: float = 1000.0):
    """Context manager for monitoring memory usage during operations."""
    initial_stats = MemoryStats.current()
    print(f"Starting {operation_name} - Initial memory: {initial_stats.current_mb:.1f} MB")
    
    try:
        yield
    finally:
        final_stats = MemoryStats.current()
        memory_delta = final_stats.current_mb - initial_stats.current_mb
        
        print(f"Completed {operation_name} - Final memory: {final_stats.current_mb:.1f} MB (Δ{memory_delta:+.1f} MB)")
        
        if final_stats.current_mb > memory_limit_mb:
            print(f"Warning: Memory usage ({final_stats.current_mb:.1f} MB) exceeds limit ({memory_limit_mb} MB)")
            gc.collect()
            after_gc_stats = MemoryStats.current()
            print(f"After garbage collection: {after_gc_stats.current_mb:.1f} MB")


class MemoryOptimizedGitRepository:
    """Git repository wrapper with memory optimizations for large datasets."""
    
    def __init__(self, repo_path: Path, optimization_config: Optional[Dict[str, Any]] = None):
        self.repo_path = repo_path
        self.config = optimization_config or {}
        
        # Initialize optimized problem loader
        self.problem_loader = OptimizedProblemLoader(
            repo_path,
            cache_size=self.config.get('cache_size', 500),
            lazy_load_content=self.config.get('lazy_load_content', True)
        )
        
        # Memory monitoring
        self.memory_limit_mb = self.config.get('memory_limit_mb', 1000.0)
    
    @memory_efficient_operation(memory_limit_mb=500.0)
    def list_problems(self, **filters) -> List[str]:
        """List problems with memory optimization."""
        return self.problem_loader.list_problems(**filters)
    
    @memory_efficient_operation(memory_limit_mb=100.0)
    def get_problem(self, problem_id: str, include_content: bool = True) -> Optional[Dict[str, Any]]:
        """Get problem with memory optimization."""
        return self.problem_loader.get_problem_content(problem_id, include_content)
    
    def batch_process_problems(self, 
                             problem_ids: List[str],
                             processor_func: Callable[[List[Dict[str, Any]]], Any],
                             batch_size: int = 50) -> Iterator[Any]:
        """Process problems in memory-efficient batches."""
        batch_processor = BatchProcessor[str](
            batch_size=batch_size,
            memory_limit_mb=self.memory_limit_mb
        )
        
        def load_problem_batch(ids: List[str]) -> List[Dict[str, Any]]:
            problems = []
            for problem_id in ids:
                problem = self.get_problem(problem_id)
                if problem:
                    problems.append(problem)
            return problems
        
        return batch_processor.process_items(
            iter(problem_ids),
            lambda batch: processor_func(load_problem_batch(batch))
        )
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get comprehensive memory statistics."""
        system_stats = MemoryStats.current()
        loader_stats = self.problem_loader.get_memory_usage()
        
        return {
            'system_memory': {
                'current_mb': system_stats.current_mb,
                'available_mb': system_stats.available_mb,
                'percent_used': system_stats.percent_used
            },
            'loader_memory': loader_stats,
            'memory_limit_mb': self.memory_limit_mb
        }
    
    def optimize_memory(self) -> Dict[str, Any]:
        """Perform memory optimization operations."""
        initial_stats = MemoryStats.current()
        
        # Clear caches
        self.problem_loader.clear_caches()
        
        # Force garbage collection
        gc.collect()
        
        final_stats = MemoryStats.current()
        memory_freed = initial_stats.current_mb - final_stats.current_mb
        
        return {
            'initial_memory_mb': initial_stats.current_mb,
            'final_memory_mb': final_stats.current_mb,
            'memory_freed_mb': memory_freed,
            'optimization_successful': memory_freed > 0
        }