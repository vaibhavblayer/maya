"""
Git-based caching system for frequently accessed problems.

This module provides caching mechanisms to improve performance when working
with Git repositories containing large numbers of problems.
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, asdict
from functools import wraps
import threading
from collections import OrderedDict

# Removed models import - using Git-native storage with schemas


@dataclass
class CacheEntry:
    """Represents a cached entry with metadata."""
    data: Any
    timestamp: float
    access_count: int
    file_hash: Optional[str] = None
    
    def is_expired(self, ttl: float) -> bool:
        """Check if cache entry has expired."""
        return time.time() - self.timestamp > ttl
    
    def is_stale(self, current_hash: str) -> bool:
        """Check if cache entry is stale based on file hash."""
        return self.file_hash != current_hash if self.file_hash else False


class LRUCache:
    """Thread-safe LRU cache implementation."""
    
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.lock = threading.RLock()
    
    def get(self, key: str) -> Optional[CacheEntry]:
        """Get item from cache and move to end (most recently used)."""
        with self.lock:
            if key in self.cache:
                entry = self.cache.pop(key)
                entry.access_count += 1
                self.cache[key] = entry
                return entry
            return None
    
    def put(self, key: str, entry: CacheEntry) -> None:
        """Add item to cache, removing oldest if at capacity."""
        with self.lock:
            if key in self.cache:
                self.cache.pop(key)
            elif len(self.cache) >= self.max_size:
                # Remove least recently used item
                self.cache.popitem(last=False)
            
            self.cache[key] = entry
    
    def remove(self, key: str) -> bool:
        """Remove item from cache."""
        with self.lock:
            return self.cache.pop(key, None) is not None
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self.lock:
            self.cache.clear()
    
    def size(self) -> int:
        """Get current cache size."""
        with self.lock:
            return len(self.cache)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self.lock:
            total_access = sum(entry.access_count for entry in self.cache.values())
            return {
                'size': len(self.cache),
                'max_size': self.max_size,
                'total_accesses': total_access,
                'entries': list(self.cache.keys())
            }


class GitProblemCache:
    """Caching system for Git-based problem storage."""
    
    def __init__(self, 
                 cache_dir: Optional[Path] = None,
                 memory_cache_size: int = 1000,
                 default_ttl: float = 3600.0):  # 1 hour default TTL
        self.cache_dir = cache_dir or Path.home() / '.maya' / 'cache'
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.memory_cache = LRUCache(memory_cache_size)
        self.default_ttl = default_ttl
        
        # Cache statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'disk_reads': 0,
            'disk_writes': 0
        }
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Get hash of file content for cache invalidation."""
        if not file_path.exists():
            return ""
        
        hasher = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
        return hasher.hexdigest()
    
    def _get_cache_key(self, problem_id: str, cache_type: str = "problem") -> str:
        """Generate cache key for problem."""
        return f"{cache_type}:{problem_id}"
    
    def _get_disk_cache_path(self, cache_key: str) -> Path:
        """Get path for disk cache file."""
        safe_key = cache_key.replace(':', '_').replace('/', '_')
        return self.cache_dir / f"{safe_key}.json"
    
    def _load_from_disk(self, cache_key: str) -> Optional[CacheEntry]:
        """Load cache entry from disk."""
        cache_path = self._get_disk_cache_path(cache_key)
        if not cache_path.exists():
            return None
        
        try:
            with open(cache_path, 'r') as f:
                data = json.load(f)
            
            self.stats['disk_reads'] += 1
            return CacheEntry(
                data=data['data'],
                timestamp=data['timestamp'],
                access_count=data['access_count'],
                file_hash=data.get('file_hash')
            )
        except (json.JSONDecodeError, KeyError, IOError):
            # Remove corrupted cache file
            cache_path.unlink(missing_ok=True)
            return None
    
    def _save_to_disk(self, cache_key: str, entry: CacheEntry) -> None:
        """Save cache entry to disk."""
        cache_path = self._get_disk_cache_path(cache_key)
        
        try:
            with open(cache_path, 'w') as f:
                json.dump({
                    'data': entry.data,
                    'timestamp': entry.timestamp,
                    'access_count': entry.access_count,
                    'file_hash': entry.file_hash
                }, f, indent=2)
            
            self.stats['disk_writes'] += 1
        except IOError:
            pass  # Fail silently for disk cache
    
    def get_problem(self, 
                   problem_id: str, 
                   problem_path: Path,
                   ttl: Optional[float] = None) -> Optional[Dict[str, Any]]:
        """Get cached problem data."""
        cache_key = self._get_cache_key(problem_id)
        ttl = ttl or self.default_ttl
        
        # Check memory cache first
        entry = self.memory_cache.get(cache_key)
        if entry:
            current_hash = self._get_file_hash(problem_path / 'metadata.yaml')
            if not entry.is_expired(ttl) and not entry.is_stale(current_hash):
                self.stats['hits'] += 1
                return entry.data
            else:
                # Remove stale entry
                self.memory_cache.remove(cache_key)
        
        # Check disk cache
        entry = self._load_from_disk(cache_key)
        if entry:
            current_hash = self._get_file_hash(problem_path / 'metadata.yaml')
            if not entry.is_expired(ttl) and not entry.is_stale(current_hash):
                # Move to memory cache
                self.memory_cache.put(cache_key, entry)
                self.stats['hits'] += 1
                return entry.data
        
        self.stats['misses'] += 1
        return None
    
    def cache_problem(self, 
                     problem_id: str, 
                     problem_data: Dict[str, Any],
                     problem_path: Path) -> None:
        """Cache problem data."""
        cache_key = self._get_cache_key(problem_id)
        file_hash = self._get_file_hash(problem_path / 'metadata.yaml')
        
        entry = CacheEntry(
            data=problem_data,
            timestamp=time.time(),
            access_count=1,
            file_hash=file_hash
        )
        
        # Store in memory cache
        self.memory_cache.put(cache_key, entry)
        
        # Store in disk cache
        self._save_to_disk(cache_key, entry)
    
    def invalidate_problem(self, problem_id: str) -> None:
        """Invalidate cached problem data."""
        cache_key = self._get_cache_key(problem_id)
        
        # Remove from memory cache
        self.memory_cache.remove(cache_key)
        
        # Remove from disk cache
        cache_path = self._get_disk_cache_path(cache_key)
        cache_path.unlink(missing_ok=True)
    
    def clear_cache(self) -> None:
        """Clear all cached data."""
        self.memory_cache.clear()
        
        # Clear disk cache
        for cache_file in self.cache_dir.glob('*.json'):
            cache_file.unlink(missing_ok=True)
        
        # Reset statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'disk_reads': 0,
            'disk_writes': 0
        }
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics."""
        memory_stats = self.memory_cache.get_stats()
        
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'memory_cache': memory_stats,
            'disk_cache_files': len(list(self.cache_dir.glob('*.json'))),
            'hit_rate_percent': round(hit_rate, 2),
            'total_requests': total_requests,
            **self.stats
        }


def cached_problem_operation(cache: GitProblemCache, ttl: Optional[float] = None):
    """Decorator for caching problem operations."""
    def decorator(func):
        @wraps(func)
        def wrapper(self, problem_id: str, *args, **kwargs):
            # Try to get from cache first
            if hasattr(self, 'repo_path'):
                problem_path = self.repo_path / 'canonical' / problem_id
                cached_data = cache.get_problem(problem_id, problem_path, ttl)
                if cached_data:
                    return cached_data
            
            # Execute original function
            result = func(self, problem_id, *args, **kwargs)
            
            # Cache the result
            if result and hasattr(self, 'repo_path'):
                problem_path = self.repo_path / 'canonical' / problem_id
                cache.cache_problem(problem_id, result, problem_path)
            
            return result
        return wrapper
    return decorator


# Global cache instance
_global_cache: Optional[GitProblemCache] = None


def get_global_cache() -> GitProblemCache:
    """Get or create global cache instance."""
    global _global_cache
    if _global_cache is None:
        _global_cache = GitProblemCache()
    return _global_cache


def configure_cache(cache_dir: Optional[Path] = None,
                   memory_cache_size: int = 1000,
                   default_ttl: float = 3600.0) -> GitProblemCache:
    """Configure global cache settings."""
    global _global_cache
    _global_cache = GitProblemCache(
        cache_dir=cache_dir,
        memory_cache_size=memory_cache_size,
        default_ttl=default_ttl
    )
    return _global_cache