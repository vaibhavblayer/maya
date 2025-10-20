"""
Analytics cache manager for Maya analytics module.

This module provides caching capabilities specifically for analytics data,
improving performance for expensive analytics computations.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import json
import hashlib

# Import the base cache manager from storage module
from ..storage.cache_manager import CacheManager as BaseCacheManager, CacheError

logger = logging.getLogger(__name__)


class AnalyticsCacheManagerError(Exception):
    """Exception for analytics cache manager operations."""
    pass


class AnalyticsCacheManager:
    """
    Analytics-specific cache manager for Maya analytics operations.
    
    Provides specialized caching for analytics computations with
    analytics-specific cache keys and invalidation strategies.
    """
    
    def __init__(self, cache_dir: Path, default_ttl: int = 3600):
        """
        Initialize analytics cache manager.
        
        Args:
            cache_dir: Directory for cache storage
            default_ttl: Default time-to-live in seconds (1 hour default)
        """
        self.cache_dir = Path(cache_dir)
        self.base_cache = BaseCacheManager(self.cache_dir, default_ttl)
        
        # Analytics-specific TTL settings
        self.analytics_ttl = {
            'problem_statistics': 1800,  # 30 minutes
            'subject_distribution': 3600,  # 1 hour
            'difficulty_distribution': 3600,  # 1 hour
            'temporal_analysis': 900,  # 15 minutes
            'collaboration_metrics': 1800,  # 30 minutes
            'repository_health': 600,  # 10 minutes
        }
    
    def get_analytics_data(self, analytics_type: str, parameters: Optional[Dict[str, Any]] = None) -> Optional[Any]:
        """
        Get cached analytics data.
        
        Args:
            analytics_type: Type of analytics (e.g., 'problem_statistics')
            parameters: Optional parameters that affect the analytics
            
        Returns:
            Optional[Any]: Cached analytics data or None if not found/expired
        """
        try:
            cache_key = self._generate_analytics_cache_key(analytics_type, parameters)
            return self.base_cache.get(cache_key)
            
        except Exception as e:
            logger.warning(f"Failed to get analytics cache for {analytics_type}: {e}")
            return None
    
    def set_analytics_data(self, analytics_type: str, data: Any, 
                          parameters: Optional[Dict[str, Any]] = None) -> None:
        """
        Cache analytics data.
        
        Args:
            analytics_type: Type of analytics
            data: Analytics data to cache
            parameters: Optional parameters that affect the analytics
        """
        try:
            cache_key = self._generate_analytics_cache_key(analytics_type, parameters)
            ttl = self.analytics_ttl.get(analytics_type, self.base_cache.default_ttl)
            
            self.base_cache.set(cache_key, data, ttl=ttl)
            logger.debug(f"Cached analytics data: {analytics_type}")
            
        except Exception as e:
            logger.warning(f"Failed to cache analytics data for {analytics_type}: {e}")
    
    def invalidate_analytics_cache(self, analytics_type: Optional[str] = None) -> int:
        """
        Invalidate analytics cache entries.
        
        Args:
            analytics_type: Optional specific analytics type to invalidate
            
        Returns:
            int: Number of cache entries invalidated
        """
        try:
            if analytics_type:
                # Invalidate specific analytics type
                pattern = f"analytics_{analytics_type}"
                return self.base_cache.clear(pattern=pattern)
            else:
                # Invalidate all analytics cache
                return self.base_cache.clear(pattern="analytics_")
                
        except Exception as e:
            logger.warning(f"Failed to invalidate analytics cache: {e}")
            return 0
    
    def get_cache_statistics(self) -> Dict[str, Any]:
        """
        Get analytics cache statistics.
        
        Returns:
            Dict: Cache statistics
        """
        try:
            base_stats = self.base_cache.get_stats()
            
            # Count analytics-specific entries
            analytics_entries = 0
            for cache_file in self.cache_dir.glob("*.cache"):
                try:
                    # Check if it's an analytics cache file
                    key = self.base_cache._decode_cache_filename(cache_file.name)
                    if key.startswith("analytics_"):
                        analytics_entries += 1
                except Exception:
                    pass
            
            return {
                **base_stats,
                'analytics_entries': analytics_entries,
                'analytics_ttl_settings': self.analytics_ttl
            }
            
        except Exception as e:
            logger.warning(f"Failed to get cache statistics: {e}")
            return {}
    
    def precompute_common_analytics(self, force_refresh: bool = False) -> Dict[str, bool]:
        """
        Precompute and cache common analytics to improve performance.
        
        Args:
            force_refresh: Whether to force refresh even if cached
            
        Returns:
            Dict: Results of precomputation attempts
        """
        results = {}
        
        common_analytics = [
            'problem_statistics',
            'subject_distribution', 
            'difficulty_distribution',
            'repository_health'
        ]
        
        for analytics_type in common_analytics:
            try:
                # Check if already cached and not forcing refresh
                if not force_refresh and self.get_analytics_data(analytics_type) is not None:
                    results[analytics_type] = True
                    continue
                
                # This would trigger computation and caching
                # For now, just mark as attempted
                results[analytics_type] = False
                logger.info(f"Would precompute analytics: {analytics_type}")
                
            except Exception as e:
                logger.warning(f"Failed to precompute {analytics_type}: {e}")
                results[analytics_type] = False
        
        return results
    
    def cleanup_expired_analytics(self) -> int:
        """
        Clean up expired analytics cache entries.
        
        Returns:
            int: Number of expired entries cleaned up
        """
        try:
            return self.base_cache.cleanup_expired()
            
        except Exception as e:
            logger.warning(f"Failed to cleanup expired analytics cache: {e}")
            return 0
    
    def _generate_analytics_cache_key(self, analytics_type: str, 
                                    parameters: Optional[Dict[str, Any]] = None) -> str:
        """
        Generate a cache key for analytics data.
        
        Args:
            analytics_type: Type of analytics
            parameters: Optional parameters that affect the result
            
        Returns:
            str: Cache key
        """
        key_parts = ['analytics', analytics_type]
        
        if parameters:
            # Sort parameters for consistent key generation
            sorted_params = sorted(parameters.items())
            params_str = json.dumps(sorted_params, sort_keys=True)
            params_hash = hashlib.md5(params_str.encode()).hexdigest()[:8]
            key_parts.append(params_hash)
        
        return '_'.join(key_parts)
    
    def get_analytics_cache_info(self, analytics_type: str, 
                                parameters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Get information about a specific analytics cache entry.
        
        Args:
            analytics_type: Type of analytics
            parameters: Optional parameters
            
        Returns:
            Dict: Cache entry information
        """
        try:
            cache_key = self._generate_analytics_cache_key(analytics_type, parameters)
            
            # Check if entry exists
            data = self.base_cache.get(cache_key)
            exists = data is not None
            
            info = {
                'analytics_type': analytics_type,
                'cache_key': cache_key,
                'exists': exists,
                'ttl': self.analytics_ttl.get(analytics_type, self.base_cache.default_ttl)
            }
            
            if exists:
                info['data_size'] = len(str(data)) if data else 0
            
            return info
            
        except Exception as e:
            logger.warning(f"Failed to get cache info for {analytics_type}: {e}")
            return {
                'analytics_type': analytics_type,
                'exists': False,
                'error': str(e)
            }