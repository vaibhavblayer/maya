"""
Performance metrics and monitoring for Git-based operations.

This module provides comprehensive performance monitoring, metrics collection,
and analysis tools for Git-based problem management operations.
"""

import time
import psutil
import threading
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field, asdict
from functools import wraps
from collections import defaultdict, deque
import json
import statistics
from datetime import datetime, timedelta


@dataclass
class OperationMetric:
    """Represents metrics for a single operation."""
    operation_name: str
    start_time: float
    end_time: float
    duration: float
    memory_before: float
    memory_after: float
    memory_peak: float
    cpu_percent: float
    success: bool
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def memory_delta(self) -> float:
        """Memory change during operation (MB)."""
        return self.memory_after - self.memory_before
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return asdict(self)


@dataclass
class AggregatedMetrics:
    """Aggregated metrics for multiple operations."""
    operation_name: str
    count: int
    total_duration: float
    avg_duration: float
    min_duration: float
    max_duration: float
    median_duration: float
    p95_duration: float
    success_rate: float
    avg_memory_delta: float
    avg_cpu_percent: float
    
    @classmethod
    def from_metrics(cls, operation_name: str, metrics: List[OperationMetric]) -> 'AggregatedMetrics':
        """Create aggregated metrics from list of individual metrics."""
        if not metrics:
            return cls(
                operation_name=operation_name,
                count=0, total_duration=0, avg_duration=0,
                min_duration=0, max_duration=0, median_duration=0,
                p95_duration=0, success_rate=0, avg_memory_delta=0,
                avg_cpu_percent=0
            )
        
        durations = [m.duration for m in metrics]
        successful = [m for m in metrics if m.success]
        
        return cls(
            operation_name=operation_name,
            count=len(metrics),
            total_duration=sum(durations),
            avg_duration=statistics.mean(durations),
            min_duration=min(durations),
            max_duration=max(durations),
            median_duration=statistics.median(durations),
            p95_duration=statistics.quantiles(durations, n=20)[18] if len(durations) > 1 else durations[0],
            success_rate=(len(successful) / len(metrics)) * 100,
            avg_memory_delta=statistics.mean([m.memory_delta for m in metrics]),
            avg_cpu_percent=statistics.mean([m.cpu_percent for m in metrics])
        )


class PerformanceMonitor:
    """Performance monitoring and metrics collection system."""
    
    def __init__(self, 
                 max_metrics_per_operation: int = 1000,
                 enable_memory_tracking: bool = True,
                 enable_cpu_tracking: bool = True):
        self.max_metrics_per_operation = max_metrics_per_operation
        self.enable_memory_tracking = enable_memory_tracking
        self.enable_cpu_tracking = enable_cpu_tracking
        
        # Storage for metrics
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_metrics_per_operation))
        self.active_operations: Dict[str, Dict[str, Any]] = {}
        
        # Thread safety
        self.lock = threading.RLock()
        
        # System monitoring
        self.process = psutil.Process()
        
        # Performance thresholds
        self.thresholds = {
            'slow_operation_seconds': 5.0,
            'high_memory_mb': 100.0,
            'high_cpu_percent': 80.0
        }
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in MB."""
        if not self.enable_memory_tracking:
            return 0.0
        return self.process.memory_info().rss / 1024 / 1024
    
    def _get_cpu_percent(self) -> float:
        """Get current CPU usage percentage."""
        if not self.enable_cpu_tracking:
            return 0.0
        return self.process.cpu_percent()
    
    def start_operation(self, operation_name: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Start monitoring an operation."""
        operation_id = f"{operation_name}_{int(time.time() * 1000000)}"
        
        with self.lock:
            self.active_operations[operation_id] = {
                'operation_name': operation_name,
                'start_time': time.time(),
                'memory_before': self._get_memory_usage(),
                'memory_peak': self._get_memory_usage(),
                'metadata': metadata or {}
            }
        
        return operation_id
    
    def update_operation_peak_memory(self, operation_id: str) -> None:
        """Update peak memory usage for an active operation."""
        if not self.enable_memory_tracking:
            return
        
        with self.lock:
            if operation_id in self.active_operations:
                current_memory = self._get_memory_usage()
                if current_memory > self.active_operations[operation_id]['memory_peak']:
                    self.active_operations[operation_id]['memory_peak'] = current_memory
    
    def end_operation(self, operation_id: str, success: bool = True, error_message: Optional[str] = None) -> OperationMetric:
        """End monitoring an operation and record metrics."""
        end_time = time.time()
        memory_after = self._get_memory_usage()
        cpu_percent = self._get_cpu_percent()
        
        with self.lock:
            if operation_id not in self.active_operations:
                raise ValueError(f"Operation {operation_id} not found in active operations")
            
            op_data = self.active_operations.pop(operation_id)
            
            metric = OperationMetric(
                operation_name=op_data['operation_name'],
                start_time=op_data['start_time'],
                end_time=end_time,
                duration=end_time - op_data['start_time'],
                memory_before=op_data['memory_before'],
                memory_after=memory_after,
                memory_peak=op_data['memory_peak'],
                cpu_percent=cpu_percent,
                success=success,
                error_message=error_message,
                metadata=op_data['metadata']
            )
            
            # Store metric
            self.metrics[op_data['operation_name']].append(metric)
            
            return metric
    
    def get_operation_metrics(self, operation_name: str) -> List[OperationMetric]:
        """Get all metrics for a specific operation."""
        with self.lock:
            return list(self.metrics[operation_name])
    
    def get_aggregated_metrics(self, operation_name: str) -> AggregatedMetrics:
        """Get aggregated metrics for a specific operation."""
        metrics = self.get_operation_metrics(operation_name)
        return AggregatedMetrics.from_metrics(operation_name, metrics)
    
    def get_all_aggregated_metrics(self) -> Dict[str, AggregatedMetrics]:
        """Get aggregated metrics for all operations."""
        with self.lock:
            return {
                op_name: self.get_aggregated_metrics(op_name)
                for op_name in self.metrics.keys()
            }
    
    def get_slow_operations(self, threshold_seconds: Optional[float] = None) -> List[OperationMetric]:
        """Get operations that exceeded the slow operation threshold."""
        threshold = threshold_seconds or self.thresholds['slow_operation_seconds']
        slow_ops = []
        
        with self.lock:
            for metrics_deque in self.metrics.values():
                for metric in metrics_deque:
                    if metric.duration > threshold:
                        slow_ops.append(metric)
        
        return sorted(slow_ops, key=lambda x: x.duration, reverse=True)
    
    def get_high_memory_operations(self, threshold_mb: Optional[float] = None) -> List[OperationMetric]:
        """Get operations that used high memory."""
        threshold = threshold_mb or self.thresholds['high_memory_mb']
        high_memory_ops = []
        
        with self.lock:
            for metrics_deque in self.metrics.values():
                for metric in metrics_deque:
                    if abs(metric.memory_delta) > threshold:
                        high_memory_ops.append(metric)
        
        return sorted(high_memory_ops, key=lambda x: abs(x.memory_delta), reverse=True)
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get current system performance statistics."""
        return {
            'memory_usage_mb': self._get_memory_usage(),
            'cpu_percent': self._get_cpu_percent(),
            'active_operations': len(self.active_operations),
            'total_operations_tracked': sum(len(deque_) for deque_ in self.metrics.values()),
            'disk_usage': {
                'total_gb': psutil.disk_usage('/').total / 1024**3,
                'used_gb': psutil.disk_usage('/').used / 1024**3,
                'free_gb': psutil.disk_usage('/').free / 1024**3
            }
        }
    
    def export_metrics(self, output_path: Path, operation_name: Optional[str] = None) -> None:
        """Export metrics to JSON file."""
        with self.lock:
            if operation_name:
                metrics_data = {
                    'operation_name': operation_name,
                    'metrics': [m.to_dict() for m in self.metrics[operation_name]],
                    'aggregated': asdict(self.get_aggregated_metrics(operation_name))
                }
            else:
                metrics_data = {
                    'all_operations': {
                        op_name: [m.to_dict() for m in metrics_deque]
                        for op_name, metrics_deque in self.metrics.items()
                    },
                    'aggregated': {
                        op_name: asdict(agg_metrics)
                        for op_name, agg_metrics in self.get_all_aggregated_metrics().items()
                    },
                    'system_stats': self.get_system_stats(),
                    'export_timestamp': datetime.now().isoformat()
                }
        
        with open(output_path, 'w') as f:
            json.dump(metrics_data, f, indent=2, default=str)
    
    def clear_metrics(self, operation_name: Optional[str] = None) -> None:
        """Clear stored metrics."""
        with self.lock:
            if operation_name:
                self.metrics[operation_name].clear()
            else:
                self.metrics.clear()
    
    def set_thresholds(self, **thresholds) -> None:
        """Update performance thresholds."""
        self.thresholds.update(thresholds)


def monitor_performance(monitor: PerformanceMonitor, 
                       operation_name: Optional[str] = None,
                       metadata: Optional[Dict[str, Any]] = None):
    """Decorator for monitoring function performance."""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            
            operation_id = monitor.start_operation(op_name, metadata)
            
            try:
                # Update peak memory during execution
                monitor.update_operation_peak_memory(operation_id)
                result = func(*args, **kwargs)
                monitor.end_operation(operation_id, success=True)
                return result
            except Exception as e:
                monitor.end_operation(operation_id, success=False, error_message=str(e))
                raise
        
        return wrapper
    return decorator


class GitOperationProfiler:
    """Specialized profiler for Git operations."""
    
    def __init__(self, monitor: PerformanceMonitor):
        self.monitor = monitor
        self.git_operation_counts = defaultdict(int)
    
    def profile_git_command(self, command: str, repo_path: Path):
        """Profile a Git command execution."""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                self.git_operation_counts[command] += 1
                
                metadata = {
                    'git_command': command,
                    'repo_path': str(repo_path),
                    'execution_count': self.git_operation_counts[command]
                }
                
                operation_id = self.monitor.start_operation(f"git_{command}", metadata)
                
                try:
                    result = func(*args, **kwargs)
                    self.monitor.end_operation(operation_id, success=True)
                    return result
                except Exception as e:
                    self.monitor.end_operation(operation_id, success=False, error_message=str(e))
                    raise
            
            return wrapper
        return decorator
    
    def get_git_operation_summary(self) -> Dict[str, Any]:
        """Get summary of Git operation performance."""
        git_metrics = {}
        for op_name in self.monitor.metrics.keys():
            if op_name.startswith('git_'):
                git_metrics[op_name] = self.monitor.get_aggregated_metrics(op_name)
        
        return {
            'operation_counts': dict(self.git_operation_counts),
            'performance_metrics': {k: asdict(v) for k, v in git_metrics.items()},
            'total_git_operations': sum(self.git_operation_counts.values())
        }


# Global monitor instance
_global_monitor: Optional[PerformanceMonitor] = None


def get_global_monitor() -> PerformanceMonitor:
    """Get or create global performance monitor."""
    global _global_monitor
    if _global_monitor is None:
        _global_monitor = PerformanceMonitor()
    return _global_monitor


def configure_monitoring(max_metrics_per_operation: int = 1000,
                        enable_memory_tracking: bool = True,
                        enable_cpu_tracking: bool = True) -> PerformanceMonitor:
    """Configure global performance monitoring."""
    global _global_monitor
    _global_monitor = PerformanceMonitor(
        max_metrics_per_operation=max_metrics_per_operation,
        enable_memory_tracking=enable_memory_tracking,
        enable_cpu_tracking=enable_cpu_tracking
    )
    return _global_monitor