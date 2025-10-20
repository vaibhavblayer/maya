"""
Hybrid Git+Database Mode Configuration System

This module provides configuration management for the optional database layer,
including automatic mode switching, performance monitoring, and graceful
degradation between Git-only and hybrid modes.

Key Features:
1. Automatic database activation based on repository size and performance
2. Configurable performance thresholds and optimization settings
3. Graceful fallback to Git-only mode when database is unavailable
4. Real-time performance monitoring and mode recommendations
5. User-friendly configuration interface and validation
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Any, Optional, Union
from enum import Enum
from pathlib import Path
from datetime import datetime, timedelta
import json
import yaml
from .database_abstraction_design import DatabaseBackend, SyncMode, DatabaseConfig


class OperationMode(Enum):
    """Available operation modes for Maya storage."""
    GIT_ONLY = "git_only"              # Pure Git storage, no database
    HYBRID_READ = "hybrid_read"        # Database for reads, Git for writes
    HYBRID_FULL = "hybrid_full"        # Database for reads/writes, Git sync
    DATABASE_PREFERRED = "database_preferred"  # Database primary, Git backup


class AutoSwitchTrigger(Enum):
    """Triggers for automatic mode switching."""
    REPOSITORY_SIZE = "repository_size"
    PROBLEM_COUNT = "problem_count"
    SEARCH_PERFORMANCE = "search_performance"
    ANALYTICS_PERFORMANCE = "analytics_performance"
    MEMORY_USAGE = "memory_usage"
    USER_REQUEST = "user_request"


@dataclass
class PerformanceThresholds:
    """Performance thresholds for automatic mode switching."""
    # Repository size thresholds
    auto_enable_problem_count: int = 1000
    auto_enable_repository_size_mb: int = 100
    
    # Performance thresholds (milliseconds)
    search_response_time_threshold_ms: int = 2000
    analytics_response_time_threshold_ms: int = 5000
    sync_time_threshold_ms: int = 10000
    
    # Memory thresholds
    memory_usage_threshold_mb: int = 1000
    
    # Success rate thresholds
    git_operation_success_rate: float = 0.95
    search_success_rate: float = 0.98
    
    # Automatic downgrade thresholds
    database_error_rate_threshold: float = 0.05  # 5% error rate
    database_unavailable_duration_minutes: int = 5


@dataclass
class HybridModeConfig:
    """Complete configuration for hybrid Git+Database mode."""
    # Mode settings
    current_mode: OperationMode = OperationMode.GIT_ONLY
    auto_mode_switching: bool = True
    fallback_mode: OperationMode = OperationMode.GIT_ONLY
    
    # Database configuration
    database_config: DatabaseConfig = field(default_factory=DatabaseConfig)
    
    # Performance settings
    performance_thresholds: PerformanceThresholds = field(default_factory=PerformanceThresholds)
    
    # Monitoring settings
    performance_monitoring_enabled: bool = True
    performance_check_interval_seconds: int = 300  # 5 minutes
    metrics_retention_days: int = 30
    
    # Optimization settings
    auto_optimization_enabled: bool = True
    optimization_aggressiveness: str = "moderate"  # conservative, moderate, aggressive
    
    # Fallback settings
    graceful_degradation_enabled: bool = True
    max_fallback_duration_minutes: int = 60
    
    # Notification settings
    notify_mode_changes: bool = True
    notify_performance_issues: bool = True
    notification_channels: List[str] = field(default_factory=lambda: ["log"])
    
    # Advanced settings
    experimental_features_enabled: bool = False
    debug_mode: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'HybridModeConfig':
        """Create configuration from dictionary."""
        # Handle nested objects
        if 'database_config' in data and isinstance(data['database_config'], dict):
            data['database_config'] = DatabaseConfig(**data['database_config'])
        
        if 'performance_thresholds' in data and isinstance(data['performance_thresholds'], dict):
            data['performance_thresholds'] = PerformanceThresholds(**data['performance_thresholds'])
        
        return cls(**data)


class ConfigurationManager:
    """
    Manages hybrid mode configuration with validation and persistence.
    
    This class handles loading, saving, and validating configuration
    for the hybrid Git+Database mode system.
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path.home() / '.maya' / 'hybrid_config.yaml'
        self.config = HybridModeConfig()
        self._config_history = []
        self._validation_errors = []
    
    async def load_configuration(self) -> HybridModeConfig:
        """Load configuration from file."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    config_data = yaml.safe_load(f)
                
                self.config = HybridModeConfig.from_dict(config_data)
                await self._validate_configuration()
                
            except Exception as e:
                print(f"Error loading configuration: {e}")
                self.config = HybridModeConfig()  # Use defaults
        
        return self.config
    
    async def save_configuration(self) -> None:
        """Save configuration to file."""
        try:
            # Ensure directory exists
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save configuration
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config.to_dict(), f, default_flow_style=False)
            
            # Record in history
            self._config_history.append({
                'timestamp': datetime.now(),
                'config': self.config.to_dict(),
                'action': 'saved'
            })
            
        except Exception as e:
            print(f"Error saving configuration: {e}")
    
    async def update_configuration(self, updates: Dict[str, Any]) -> bool:
        """Update configuration with new values."""
        try:
            # Create updated config
            config_dict = self.config.to_dict()
            config_dict.update(updates)
            
            new_config = HybridModeConfig.from_dict(config_dict)
            
            # Validate new configuration
            old_config = self.config
            self.config = new_config
            
            if await self._validate_configuration():
                await self.save_configuration()
                return True
            else:
                # Revert on validation failure
                self.config = old_config
                return False
                
        except Exception as e:
            print(f"Error updating configuration: {e}")
            return False
    
    async def _validate_configuration(self) -> bool:
        """Validate current configuration."""
        self._validation_errors.clear()
        
        # Validate database configuration
        if self.config.database_config.enabled:
            if not self.config.database_config.connection_string:
                self._validation_errors.append("Database connection string required when database is enabled")
        
        # Validate performance thresholds
        thresholds = self.config.performance_thresholds
        if thresholds.auto_enable_problem_count <= 0:
            self._validation_errors.append("Problem count threshold must be positive")
        
        if thresholds.search_response_time_threshold_ms <= 0:
            self._validation_errors.append("Search response time threshold must be positive")
        
        # Validate mode compatibility
        if (self.config.current_mode in [OperationMode.HYBRID_READ, OperationMode.HYBRID_FULL, OperationMode.DATABASE_PREFERRED] 
            and not self.config.database_config.enabled):
            self._validation_errors.append("Database must be enabled for hybrid/database modes")
        
        return len(self._validation_errors) == 0
    
    def get_validation_errors(self) -> List[str]:
        """Get current validation errors."""
        return self._validation_errors.copy()


class ModeDecisionEngine:
    """
    Intelligent decision engine for automatic mode switching.
    
    This engine analyzes repository state, performance metrics, and user
    preferences to recommend optimal operation modes.
    """
    
    def __init__(self, config_manager: ConfigurationManager):
        self.config_manager = config_manager
        self.performance_history = []
        self.mode_change_history = []
        self.current_metrics = {}
    
    async def evaluate_optimal_mode(self, repository_stats: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate the optimal operation mode for current conditions."""
        config = self.config_manager.config
        
        # Collect current metrics
        current_metrics = await self._collect_performance_metrics(repository_stats)
        
        # Analyze each potential mode
        mode_scores = {}
        for mode in OperationMode:
            score = await self._calculate_mode_score(mode, current_metrics, config)
            mode_scores[mode] = score
        
        # Find optimal mode
        optimal_mode = max(mode_scores.keys(), key=lambda m: mode_scores[m]['total_score'])
        
        # Generate recommendation
        recommendation = {
            'current_mode': config.current_mode,
            'recommended_mode': optimal_mode,
            'confidence': mode_scores[optimal_mode]['confidence'],
            'reasons': mode_scores[optimal_mode]['reasons'],
            'mode_scores': {m.value: s['total_score'] for m, s in mode_scores.items()},
            'should_switch': optimal_mode != config.current_mode,
            'metrics': current_metrics,
            'timestamp': datetime.now()
        }
        
        return recommendation
    
    async def should_auto_switch_mode(self, repository_stats: Dict[str, Any]) -> Dict[str, Any]:
        """Determine if automatic mode switching should occur."""
        config = self.config_manager.config
        
        if not config.auto_mode_switching:
            return {'should_switch': False, 'reason': 'Auto-switching disabled'}
        
        recommendation = await self.evaluate_optimal_mode(repository_stats)
        
        if not recommendation['should_switch']:
            return {'should_switch': False, 'reason': 'Current mode is optimal'}
        
        # Check switching conditions
        switching_decision = await self._evaluate_switching_conditions(
            recommendation, repository_stats
        )
        
        return switching_decision
    
    async def _collect_performance_metrics(self, repository_stats: Dict[str, Any]) -> Dict[str, Any]:
        """Collect current performance metrics."""
        return {
            'problem_count': repository_stats.get('problem_count', 0),
            'repository_size_mb': repository_stats.get('repository_size_mb', 0),
            'search_avg_response_time_ms': repository_stats.get('search_avg_response_time_ms', 0),
            'analytics_avg_response_time_ms': repository_stats.get('analytics_avg_response_time_ms', 0),
            'memory_usage_mb': repository_stats.get('memory_usage_mb', 0),
            'git_operation_success_rate': repository_stats.get('git_operation_success_rate', 1.0),
            'database_available': repository_stats.get('database_available', False),
            'database_error_rate': repository_stats.get('database_error_rate', 0.0)
        }
    
    async def _calculate_mode_score(self, mode: OperationMode, metrics: Dict[str, Any], config: HybridModeConfig) -> Dict[str, Any]:
        """Calculate score for a specific operation mode."""
        score_components = {
            'performance': 0.0,
            'reliability': 0.0,
            'resource_efficiency': 0.0,
            'user_experience': 0.0
        }
        
        reasons = []
        
        # Performance scoring
        if mode == OperationMode.GIT_ONLY:
            # Git-only is reliable but may be slow for large repos
            if metrics['problem_count'] < config.performance_thresholds.auto_enable_problem_count:
                score_components['performance'] = 0.9
                reasons.append("Git-only optimal for small repositories")
            else:
                score_components['performance'] = 0.3
                reasons.append("Git-only may be slow for large repositories")
        
        elif mode in [OperationMode.HYBRID_READ, OperationMode.HYBRID_FULL]:
            # Hybrid modes offer good performance if database is available
            if metrics['database_available'] and metrics['database_error_rate'] < 0.05:
                score_components['performance'] = 0.8
                reasons.append("Hybrid mode provides good performance with database")
            else:
                score_components['performance'] = 0.2
                reasons.append("Hybrid mode requires stable database")
        
        # Reliability scoring
        git_reliability = metrics['git_operation_success_rate']
        db_reliability = 1.0 - metrics['database_error_rate'] if metrics['database_available'] else 0.0
        
        if mode == OperationMode.GIT_ONLY:
            score_components['reliability'] = git_reliability
        else:
            # Hybrid modes depend on both Git and database reliability
            score_components['reliability'] = min(git_reliability, db_reliability)
        
        # Resource efficiency scoring
        memory_usage = metrics['memory_usage_mb']
        memory_threshold = config.performance_thresholds.memory_usage_threshold_mb
        
        if mode == OperationMode.GIT_ONLY:
            score_components['resource_efficiency'] = 0.9  # Git-only is memory efficient
        else:
            # Database modes use more memory but may be more efficient for large operations
            if memory_usage < memory_threshold:
                score_components['resource_efficiency'] = 0.7
            else:
                score_components['resource_efficiency'] = 0.4
        
        # User experience scoring
        search_time = metrics['search_avg_response_time_ms']
        analytics_time = metrics['analytics_avg_response_time_ms']
        
        search_threshold = config.performance_thresholds.search_response_time_threshold_ms
        analytics_threshold = config.performance_thresholds.analytics_response_time_threshold_ms
        
        if mode == OperationMode.GIT_ONLY:
            # Score based on current performance
            search_score = max(0, 1 - (search_time / search_threshold))
            analytics_score = max(0, 1 - (analytics_time / analytics_threshold))
            score_components['user_experience'] = (search_score + analytics_score) / 2
        else:
            # Hybrid modes typically provide better user experience
            if metrics['database_available']:
                score_components['user_experience'] = 0.8
            else:
                score_components['user_experience'] = 0.3
        
        # Calculate total score
        weights = {
            'performance': 0.3,
            'reliability': 0.3,
            'resource_efficiency': 0.2,
            'user_experience': 0.2
        }
        
        total_score = sum(score_components[component] * weights[component] 
                         for component in score_components)
        
        # Calculate confidence based on data quality
        confidence = min(1.0, len([m for m in metrics.values() if m > 0]) / len(metrics))
        
        return {
            'total_score': total_score,
            'score_components': score_components,
            'confidence': confidence,
            'reasons': reasons
        }
    
    async def _evaluate_switching_conditions(self, recommendation: Dict[str, Any], repository_stats: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate conditions for mode switching."""
        config = self.config_manager.config
        
        # Check minimum confidence threshold
        if recommendation['confidence'] < 0.7:
            return {
                'should_switch': False,
                'reason': 'Insufficient confidence in recommendation',
                'confidence': recommendation['confidence']
            }
        
        # Check recent mode changes (avoid thrashing)
        recent_changes = [
            change for change in self.mode_change_history
            if change['timestamp'] > datetime.now() - timedelta(minutes=30)
        ]
        
        if len(recent_changes) >= 2:
            return {
                'should_switch': False,
                'reason': 'Too many recent mode changes, avoiding thrashing',
                'recent_changes': len(recent_changes)
            }
        
        # Check performance improvement threshold
        current_mode_score = recommendation['mode_scores'][config.current_mode.value]
        recommended_mode_score = recommendation['mode_scores'][recommendation['recommended_mode'].value]
        
        improvement_threshold = 0.2  # Require 20% improvement
        if (recommended_mode_score - current_mode_score) < improvement_threshold:
            return {
                'should_switch': False,
                'reason': 'Insufficient performance improvement expected',
                'improvement': recommended_mode_score - current_mode_score
            }
        
        # All conditions met
        return {
            'should_switch': True,
            'reason': 'All switching conditions satisfied',
            'recommendation': recommendation
        }


class ModeManager:
    """
    Manages operation mode transitions and monitoring.
    
    This class handles the actual switching between operation modes,
    monitoring mode performance, and managing fallback scenarios.
    """
    
    def __init__(self, config_manager: ConfigurationManager, decision_engine: ModeDecisionEngine):
        self.config_manager = config_manager
        self.decision_engine = decision_engine
        self.current_mode = OperationMode.GIT_ONLY
        self.mode_start_time = datetime.now()
        self.fallback_active = False
        self.performance_monitor = None
    
    async def initialize_mode_manager(self) -> None:
        """Initialize the mode manager with current configuration."""
        config = await self.config_manager.load_configuration()
        self.current_mode = config.current_mode
        self.mode_start_time = datetime.now()
        
        # Start performance monitoring if enabled
        if config.performance_monitoring_enabled:
            await self._start_performance_monitoring()
    
    async def switch_mode(self, target_mode: OperationMode, reason: str = "manual") -> Dict[str, Any]:
        """Switch to a different operation mode."""
        config = self.config_manager.config
        
        switch_result = {
            'success': False,
            'previous_mode': self.current_mode,
            'target_mode': target_mode,
            'reason': reason,
            'timestamp': datetime.now(),
            'errors': []
        }
        
        try:
            # Validate target mode
            if not await self._validate_mode_switch(target_mode):
                switch_result['errors'].append("Mode switch validation failed")
                return switch_result
            
            # Perform pre-switch operations
            await self._pre_switch_operations(target_mode)
            
            # Update configuration
            await self.config_manager.update_configuration({
                'current_mode': target_mode
            })
            
            # Update internal state
            previous_mode = self.current_mode
            self.current_mode = target_mode
            self.mode_start_time = datetime.now()
            self.fallback_active = False
            
            # Perform post-switch operations
            await self._post_switch_operations(previous_mode, target_mode)
            
            # Record mode change
            self.decision_engine.mode_change_history.append({
                'timestamp': datetime.now(),
                'previous_mode': previous_mode,
                'new_mode': target_mode,
                'reason': reason,
                'success': True
            })
            
            switch_result['success'] = True
            
            # Send notifications if enabled
            if config.notify_mode_changes:
                await self._notify_mode_change(switch_result)
            
        except Exception as e:
            switch_result['errors'].append(str(e))
            
            # Record failed mode change
            self.decision_engine.mode_change_history.append({
                'timestamp': datetime.now(),
                'previous_mode': self.current_mode,
                'target_mode': target_mode,
                'reason': reason,
                'success': False,
                'error': str(e)
            })
        
        return switch_result
    
    async def enable_fallback_mode(self, reason: str) -> Dict[str, Any]:
        """Enable fallback mode due to issues with current mode."""
        config = self.config_manager.config
        fallback_mode = config.fallback_mode
        
        if not config.graceful_degradation_enabled:
            return {
                'success': False,
                'reason': 'Graceful degradation disabled'
            }
        
        self.fallback_active = True
        
        fallback_result = await self.switch_mode(fallback_mode, f"fallback: {reason}")
        fallback_result['fallback_active'] = True
        
        return fallback_result
    
    async def get_mode_status(self) -> Dict[str, Any]:
        """Get current mode status and performance metrics."""
        config = self.config_manager.config
        
        mode_duration = datetime.now() - self.mode_start_time
        
        status = {
            'current_mode': self.current_mode.value,
            'mode_duration_seconds': mode_duration.total_seconds(),
            'fallback_active': self.fallback_active,
            'auto_switching_enabled': config.auto_mode_switching,
            'performance_monitoring_enabled': config.performance_monitoring_enabled,
            'database_enabled': config.database_config.enabled,
            'database_available': await self._check_database_availability(),
            'recent_mode_changes': len([
                change for change in self.decision_engine.mode_change_history
                if change['timestamp'] > datetime.now() - timedelta(hours=24)
            ])
        }
        
        return status
    
    async def _validate_mode_switch(self, target_mode: OperationMode) -> bool:
        """Validate that mode switch is possible."""
        config = self.config_manager.config
        
        # Check if database is required and available
        if target_mode in [OperationMode.HYBRID_READ, OperationMode.HYBRID_FULL, OperationMode.DATABASE_PREFERRED]:
            if not config.database_config.enabled:
                return False
            
            if not await self._check_database_availability():
                return False
        
        return True
    
    async def _pre_switch_operations(self, target_mode: OperationMode) -> None:
        """Perform operations before mode switch."""
        # Flush any pending operations
        # Prepare database connections if needed
        # Save current state
        pass
    
    async def _post_switch_operations(self, previous_mode: OperationMode, new_mode: OperationMode) -> None:
        """Perform operations after mode switch."""
        # Initialize new mode components
        # Clean up previous mode resources
        # Update monitoring configuration
        pass
    
    async def _check_database_availability(self) -> bool:
        """Check if database is available and responsive."""
        config = self.config_manager.config
        
        if not config.database_config.enabled:
            return False
        
        # Implementation would check actual database connectivity
        return True  # Placeholder
    
    async def _start_performance_monitoring(self) -> None:
        """Start performance monitoring for mode management."""
        # Implementation would start background monitoring
        pass
    
    async def _notify_mode_change(self, switch_result: Dict[str, Any]) -> None:
        """Send notifications about mode changes."""
        config = self.config_manager.config
        
        for channel in config.notification_channels:
            if channel == "log":
                print(f"Mode changed: {switch_result['previous_mode'].value} -> {switch_result['target_mode'].value}")
            # Additional notification channels could be implemented here