"""
Cache management utilities for Maya storage operations.

This module provides caching capabilities for frequently accessed data,
improving performance for large repositories.
"""

import json
import pickle
import logging
from pathlib import Path
from typing import Any, Optional, Dict, Union
from datetime import datetime, timedelta
import hashlib

logger = logging.getLogger(__name__)


class CacheError(Exception):
    """Base exception for cache operations."""
    pass


class CacheManager:
    """
    Cache manager for storing and retrieving frequently accessed data.
    
    Provides both memory and disk-based caching with TTL support
    and automatic cache invalidation.
    """
    
    def __init__(self, cache_dir: Path, default_ttl: int = 3600):
        """
        Initialize CacheManager.
        
        Args:
            cache_dir: Directory for disk-based cache storage
            default_ttl: Default time-to-live in seconds
        """
        self.cache_dir = Path(cache_dir).resolve()
        self.default_ttl = default_ttl
        self._memory_cache: Dict[str, Dict[str, Any]] = {}
        
        # Ensure cache directory exists
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def get(self, key: str, use_memory: bool = True) -> Optional[Any]:
        """
        Get a value from cache.
        
        Args:
            key: Cache key
            use_memory: Whether to check memory cache first
            
        Returns:
            Optional[Any]: Cached value or None if not found/expired
        """
        try:
            # Check memory cache first if enabled
            if use_memory and key in self._memory_cache:
                entry = self._memory_cache[key]
                if not self._is_expired(entry['expires_at']):
                    logger.debug(f"Cache hit (memory): {key}")
                    return entry['value']
                else:
                    # Remove expired entry
                    del self._memory_cache[key]
            
            # Check disk cache
            cache_file = self._get_cache_file_path(key)
            if cache_file.exists():
                try:
                    with open(cache_file, 'rb') as f:
                        entry = pickle.load(f)
                    
                    if not self._is_expired(entry['expires_at']):
                        # Update memory cache if enabled
                        if use_memory:
                            self._memory_cache[key] = entry
                        
                        logger.debug(f"Cache hit (disk): {key}")
                        return entry['value']
                    else:
                        # Remove expired file
                        cache_file.unlink()
                
                except (pickle.PickleError, EOFError, OSError) as e:
                    logger.warning(f"Failed to load cache entry {key}: {e}")
                    # Remove corrupted cache file
                    try:
                        cache_file.unlink()
                    except OSError:
                        pass
            
            logger.debug(f"Cache miss: {key}")
            return None
            
        except Exception as e:
            logger.warning(f"Cache get error for key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None, use_memory: bool = True) -> None:
        """
        Set a value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (uses default if None)
            use_memory: Whether to store in memory cache
        """
        try:
            ttl = ttl or self.default_ttl
            expires_at = datetime.now() + timedelta(seconds=ttl)
            
            entry = {
                'value': value,
                'expires_at': expires_at,
                'created_at': datetime.now()
            }
            
            # Store in memory cache if enabled
            if use_memory:
                self._memory_cache[key] = entry
            
            # Store in disk cache
            cache_file = self._get_cache_file_path(key)
            try:
                with open(cache_file, 'wb') as f:
                    pickle.dump(entry, f)
                
                logger.debug(f"Cache set: {key} (TTL: {ttl}s)")
                
            except (pickle.PickleError, OSError) as e:
                logger.warning(f"Failed to save cache entry {key}: {e}")
                
        except Exception as e:
            logger.warning(f"Cache set error for key {key}: {e}")
    
    def delete(self, key: str) -> bool:
        """
        Delete a cache entry.
        
        Args:
            key: Cache key to delete
            
        Returns:
            bool: True if entry was deleted, False if not found
        """
        try:
            deleted = False
            
            # Remove from memory cache
            if key in self._memory_cache:
                del self._memory_cache[key]
                deleted = True
            
            # Remove from disk cache
            cache_file = self._get_cache_file_path(key)
            if cache_file.exists():
                cache_file.unlink()
                deleted = True
            
            if deleted:
                logger.debug(f"Cache deleted: {key}")
            
            return deleted
            
        except Exception as e:
            logger.warning(f"Cache delete error for key {key}: {e}")
            return False
    
    def clear(self, pattern: Optional[str] = None) -> int:
        """
        Clear cache entries, optionally matching a pattern.
        
        Args:
            pattern: Optional pattern to match keys (simple string matching)
            
        Returns:
            int: Number of entries cleared
        """
        try:
            cleared_count = 0
            
            # Clear memory cache
            if pattern:
                keys_to_delete = [k for k in self._memory_cache.keys() if pattern in k]
                for key in keys_to_delete:
                    del self._memory_cache[key]
                    cleared_count += 1
            else:
                cleared_count += len(self._memory_cache)
                self._memory_cache.clear()
            
            # Clear disk cache
            for cache_file in self.cache_dir.glob("*.cache"):
                if pattern:
                    # Decode key from filename
                    key = self._decode_cache_filename(cache_file.name)
                    if pattern not in key:
                        continue
                
                try:
                    cache_file.unlink()
                    cleared_count += 1
                except OSError:
                    pass
            
            logger.info(f"Cleared {cleared_count} cache entries")
            return cleared_count
            
        except Exception as e:
            logger.warning(f"Cache clear error: {e}")
            return 0
    
    def cleanup_expired(self) -> int:
        """
        Remove expired cache entries.
        
        Returns:
            int: Number of expired entries removed
        """
        try:
            removed_count = 0
            
            # Clean memory cache
            expired_keys = []
            for key, entry in self._memory_cache.items():
                if self._is_expired(entry['expires_at']):
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self._memory_cache[key]
                removed_count += 1
            
            # Clean disk cache
            for cache_file in self.cache_dir.glob("*.cache"):
                try:
                    with open(cache_file, 'rb') as f:
                        entry = pickle.load(f)
                    
                    if self._is_expired(entry['expires_at']):
                        cache_file.unlink()
                        removed_count += 1
                        
                except (pickle.PickleError, EOFError, OSError):
                    # Remove corrupted files
                    try:
                        cache_file.unlink()
                        removed_count += 1
                    except OSError:
                        pass
            
            if removed_count > 0:
                logger.info(f"Cleaned up {removed_count} expired cache entries")
            
            return removed_count
            
        except Exception as e:
            logger.warning(f"Cache cleanup error: {e}")
            return 0
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dict: Cache statistics including size, hit rate, etc.
        """
        try:
            memory_size = len(self._memory_cache)
            
            disk_files = list(self.cache_dir.glob("*.cache"))
            disk_size = len(disk_files)
            
            total_disk_bytes = sum(f.stat().st_size for f in disk_files if f.exists())
            
            return {
                'memory_entries': memory_size,
                'disk_entries': disk_size,
                'total_entries': memory_size + disk_size,
                'disk_size_bytes': total_disk_bytes,
                'cache_directory': str(self.cache_dir)
            }
            
        except Exception as e:
            logger.warning(f"Cache stats error: {e}")
            return {}
    
    def _get_cache_file_path(self, key: str) -> Path:
        """Get the cache file path for a key."""
        # Create a safe filename from the key
        key_hash = hashlib.md5(key.encode()).hexdigest()
        return self.cache_dir / f"{key_hash}.cache"
    
    def _decode_cache_filename(self, filename: str) -> str:
        """Decode a cache filename back to the original key (best effort)."""
        # This is a simplified approach - in practice, you might want to store
        # the original key in the cache entry or use a mapping file
        return filename.replace('.cache', '')
    
    def _is_expired(self, expires_at: datetime) -> bool:
        """Check if a cache entry is expired."""
        return datetime.now() > expires_at