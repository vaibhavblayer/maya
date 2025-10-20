"""
Metrics collector for Maya analytics module.

This module provides metrics collection capabilities for performance
monitoring and system analysis.
"""

import logging
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import psutil
import threading

logger = logging.getLogger(__name__)


@dataclass
class PerformanceMetric:
    """Performance metric data structure."""
    timestamp: datetime
    operation: str
    duration: float
    memory_usage: float
    cpu_usage: float
    success: bool
    error_message: Optional[str] = None


class MetricsCollectorError(Exception):
    """Exception for metrics collector operations."""
    pass


class MetricsCollector:
    """
    Metrics collector for Maya analytics operations.
    
    Provides collection and analysis of performance metrics,
    system resource usage, and operation statistics.
    """
    
    def __init__(self, storage_path: Optional[Path] = None):
        """
        Initialize metrics collector.
        
        Args:
            storage_path: Optional path for metrics storage
        """
        self.storage_path = storage_path or Path(".maya/metrics")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.metrics: List[PerformanceMetric] = []
        self.active_operations: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        
        # Performance thresholds
        self.slow_operation_threshold = 5.0  # seconds
        self.high_memory_threshold = 500 * 1024 * 1024  # 500MB
    
    def start_operation(self, operation_name: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Start tracking an operation.
        
        Args:
            operation_name: Name of the operation
            context: Optional context data
            
        Returns:
            str: Operation ID for tracking
        """
        operation_id = f"{operation_name}_{int(time.time() * 1000)}"
        
        with self._lock:
            self.active_operations[operation_id] = {
                'name': operation_name,
                'start_time': time.time(),
                'start_memory': self._get_memory_usage(),
                'start_cpu': self._get_cpu_usage(),
                'context': context or {}
            }
        
        logger.debug(f"Started tracking operation: {operation_id}")
        return operation_id
    
    def end_operation(self, operation_id: str, success: bool = True, 
                     error_message: Optional[str] = None) -> PerformanceMetric:
        """
        End tracking an operation and record metrics.
        
        Args:
            operation_id: Operation ID from start_operation
            success: Whether the operation succeeded
            error_message: Optional error message if failed
            
        Returns:
            PerformanceMetric: Recorded metric
        """
        with self._lock:
            if operation_id not in self.active_operations:
                raise MetricsCollectorError(f"Operation not found: {operation_id}")
            
            operation_data = self.active_operations.pop(operation_id)
        
        # Calculate metrics
        end_time = time.time()
        duration = end_time - operation_data['start_time']
        memory_usage = self._get_memory_usage()
        cpu_usage = self._get_cpu_usage()
        
        metric = PerformanceMetric(
            timestamp=datetime.now(),
            operation=operation_data['name'],
            duration=duration,
            memory_usage=memory_usage,
            cpu_usage=cpu_usage,
            success=success,
            error_message=error_message
        )
        
        self.metrics.append(metric)
        
        # Log performance warnings
        if duration > self.slow_operation_threshold:
            logger.warning(f"Slow operation detected: {operation_data['name']} took {duration:.2f}s")
        
        if memory_usage > self.high_memory_threshold:
            logger.warning(f"High memory usage: {operation_data['name']} used {memory_usage / 1024 / 1024:.1f}MB")
        
        logger.debug(f"Recorded metric for operation: {operation_id}")
        return metric
    
    def record_custom_metric(self, operation: str, value: float, 
                           unit: str = "count", context: Optional[Dict[str, Any]] = None) -> None:
        """
        Record a custom metric value.
        
        Args:
            operation: Operation or metric name
            value: Metric value
            unit: Unit of measurement
            context: Optional context data
        """
        metric = PerformanceMetric(
            timestamp=datetime.now(),
            operation=f"{operation}_{unit}",
            duration=value,
            memory_usage=self._get_memory_usage(),
            cpu_usage=self._get_cpu_usage(),
            success=True
        )
        
        self.metrics.append(metric)
        logger.debug(f"Recorded custom metric: {operation} = {value} {unit}")
    
    def get_metrics_summary(self, hours: int = 24) -> Dict[str, Any]:
        """
        Get summary of metrics for the specified time period.
        
        Args:
            hours: Number of hours to analyze
            
        Returns:
            Dict: Metrics summary
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_metrics = [m for m in self.metrics if m.timestamp >= cutoff_time]
        
        if not recent_metrics:
            return {
                'total_operations': 0,
                'time_period_hours': hours,
                'summary': {}
            }
        
        # Group metrics by operation
        operations = {}
        for metric in recent_metrics:
            op_name = metric.operation
            if op_name not in operations:
                operations[op_name] = {
                    'count': 0,
                    'total_duration': 0,
                    'avg_duration': 0,
                    'max_duration': 0,
                    'min_duration': float('inf'),
                    'success_count': 0,
                    'error_count': 0,
                    'avg_memory': 0,
                    'max_memory': 0
                }
            
            op_stats = operations[op_name]
            op_stats['count'] += 1
            op_stats['total_duration'] += metric.duration
            op_stats['max_duration'] = max(op_stats['max_duration'], metric.duration)
            op_stats['min_duration'] = min(op_stats['min_duration'], metric.duration)
            op_stats['max_memory'] = max(op_stats['max_memory'], metric.memory_usage)
            
            if metric.success:
                op_stats['success_count'] += 1
            else:
                op_stats['error_count'] += 1
        
        # Calculate averages
        for op_stats in operations.values():
            if op_stats['count'] > 0:
                op_stats['avg_duration'] = op_stats['total_duration'] / op_stats['count']
                op_stats['success_rate'] = op_stats['success_count'] / op_stats['count']
            
            if op_stats['min_duration'] == float('inf'):
                op_stats['min_duration'] = 0
        
        return {
            'total_operations': len(recent_metrics),
            'time_period_hours': hours,
            'operations': operations,
            'system_stats': self._get_system_stats()
        }
    
    def get_performance_trends(self, operation: str, hours: int = 168) -> Dict[str, Any]:
        """
        Get performance trends for a specific operation.
        
        Args:
            operation: Operation name to analyze
            hours: Number of hours to analyze (default: 1 week)
            
        Returns:
            Dict: Performance trend data
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        operation_metrics = [
            m for m in self.metrics 
            if m.operation == operation and m.timestamp >= cutoff_time
        ]
        
        if not operation_metrics:
            return {'operation': operation, 'no_data': True}
        
        # Sort by timestamp
        operation_metrics.sort(key=lambda x: x.timestamp)
        
        # Calculate trends
        durations = [m.duration for m in operation_metrics]
        memory_usage = [m.memory_usage for m in operation_metrics]
        
        return {
            'operation': operation,
            'sample_count': len(operation_metrics),
            'time_period_hours': hours,
            'duration_trend': {
                'min': min(durations),
                'max': max(durations),
                'avg': sum(durations) / len(durations),
                'recent_avg': sum(durations[-10:]) / min(10, len(durations))
            },
            'memory_trend': {
                'min': min(memory_usage),
                'max': max(memory_usage),
                'avg': sum(memory_usage) / len(memory_usage)
            },
            'success_rate': sum(1 for m in operation_metrics if m.success) / len(operation_metrics)
        }
    
    def export_metrics(self, output_path: Path, format: str = 'json') -> None:
        """
        Export metrics to file.
        
        Args:
            output_path: Output file path
            format: Export format ('json', 'csv')
        """
        try:
            if format == 'json':
                import json
                metrics_data = [asdict(metric) for metric in self.metrics]
                # Convert datetime to string for JSON serialization
                for metric_data in metrics_data:
                    metric_data['timestamp'] = metric_data['timestamp'].isoformat()
                
                with open(output_path, 'w') as f:
                    json.dump(metrics_data, f, indent=2)
            
            elif format == 'csv':
                import csv
                with open(output_path, 'w', newline='') as f:
                    if self.metrics:
                        fieldnames = ['timestamp', 'operation', 'duration', 'memory_usage', 
                                    'cpu_usage', 'success', 'error_message']
                        writer = csv.DictWriter(f, fieldnames=fieldnames)
                        writer.writeheader()
                        
                        for metric in self.metrics:
                            row = asdict(metric)
                            row['timestamp'] = row['timestamp'].isoformat()
                            writer.writerow(row)
            
            else:
                raise MetricsCollectorError(f"Unsupported export format: {format}")
            
            logger.info(f"Exported {len(self.metrics)} metrics to {output_path}")
            
        except Exception as e:
            raise MetricsCollectorError(f"Failed to export metrics: {e}")
    
    def clear_old_metrics(self, days: int = 30) -> int:
        """
        Clear metrics older than specified days.
        
        Args:
            days: Number of days to keep
            
        Returns:
            int: Number of metrics cleared
        """
        cutoff_time = datetime.now() - timedelta(days=days)
        
        with self._lock:
            old_count = len(self.metrics)
            self.metrics = [m for m in self.metrics if m.timestamp >= cutoff_time]
            cleared_count = old_count - len(self.metrics)
        
        if cleared_count > 0:
            logger.info(f"Cleared {cleared_count} old metrics (older than {days} days)")
        
        return cleared_count
    
    def _get_memory_usage(self) -> float:
        """Get current memory usage in bytes."""
        try:
            process = psutil.Process()
            return process.memory_info().rss
        except Exception:
            return 0.0
    
    def _get_cpu_usage(self) -> float:
        """Get current CPU usage percentage."""
        try:
            return psutil.cpu_percent(interval=None)
        except Exception:
            return 0.0
    
    def _get_system_stats(self) -> Dict[str, Any]:
        """Get current system statistics."""
        try:
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                'memory_total': memory.total,
                'memory_available': memory.available,
                'memory_percent': memory.percent,
                'disk_total': disk.total,
                'disk_free': disk.free,
                'disk_percent': (disk.used / disk.total) * 100,
                'cpu_count': psutil.cpu_count(),
                'load_average': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
            }
        except Exception as e:
            logger.warning(f"Failed to get system stats: {e}")
            return {}