"""
Performance monitor for Maya analytics module.

This module provides performance monitoring capabilities,
tracking system performance and operation efficiency.
"""

import logging
import time
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass
from collections import deque

logger = logging.getLogger(__name__)


@dataclass
class PerformanceAlert:
    """Performance alert data structure."""
    timestamp: datetime
    alert_type: str
    message: str
    severity: str
    metric_value: float
    threshold: float


class PerformanceMonitorError(Exception):
    """Exception for performance monitor operations."""
    pass


class PerformanceMonitor:
    """
    Performance monitor for Maya analytics operations.
    
    Provides real-time performance monitoring, alerting,
    and performance trend analysis.
    """
    
    def __init__(self, alert_callback: Optional[Callable] = None):
        """
        Initialize performance monitor.
        
        Args:
            alert_callback: Optional callback function for alerts
        """
        self.alert_callback = alert_callback
        self.is_monitoring = False
        self.monitor_thread = None
        
        # Performance thresholds
        self.thresholds = {
            'operation_duration': 10.0,  # seconds
            'memory_usage': 1024 * 1024 * 1024,  # 1GB
            'cpu_usage': 80.0,  # percentage
            'disk_usage': 90.0,  # percentage
            'error_rate': 0.1  # 10%
        }
        
        # Recent performance data
        self.recent_operations = deque(maxlen=1000)
        self.recent_alerts = deque(maxlen=100)
        self.performance_history = deque(maxlen=10000)
        
        # Monitoring intervals
        self.monitor_interval = 30  # seconds
        self.alert_cooldown = 300  # 5 minutes between similar alerts
        self.last_alerts = {}
        
        self._lock = threading.Lock()
    
    def start_monitoring(self) -> None:
        """Start performance monitoring in background thread."""
        if self.is_monitoring:
            logger.warning("Performance monitoring is already running")
            return
        
        self.is_monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        logger.info("Started performance monitoring")
    
    def stop_monitoring(self) -> None:
        """Stop performance monitoring."""
        self.is_monitoring = False
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        
        logger.info("Stopped performance monitoring")
    
    def record_operation(self, operation: str, duration: float, 
                        memory_usage: float, success: bool) -> None:
        """
        Record an operation for performance monitoring.
        
        Args:
            operation: Operation name
            duration: Operation duration in seconds
            memory_usage: Memory usage in bytes
            success: Whether operation succeeded
        """
        with self._lock:
            operation_data = {
                'timestamp': datetime.now(),
                'operation': operation,
                'duration': duration,
                'memory_usage': memory_usage,
                'success': success
            }
            
            self.recent_operations.append(operation_data)
            self.performance_history.append(operation_data)
        
        # Check for performance issues
        self._check_operation_performance(operation_data)
    
    def set_threshold(self, metric: str, value: float) -> None:
        """
        Set performance threshold for a metric.
        
        Args:
            metric: Metric name
            value: Threshold value
        """
        if metric in self.thresholds:
            old_value = self.thresholds[metric]
            self.thresholds[metric] = value
            logger.info(f"Updated threshold for {metric}: {old_value} -> {value}")
        else:
            logger.warning(f"Unknown metric for threshold: {metric}")
    
    def get_performance_summary(self, hours: int = 24) -> Dict[str, Any]:
        """
        Get performance summary for the specified time period.
        
        Args:
            hours: Number of hours to analyze
            
        Returns:
            Dict: Performance summary
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        with self._lock:
            recent_ops = [
                op for op in self.performance_history 
                if op['timestamp'] >= cutoff_time
            ]
            recent_alerts = [
                alert for alert in self.recent_alerts
                if alert.timestamp >= cutoff_time
            ]
        
        if not recent_ops:
            return {
                'time_period_hours': hours,
                'no_data': True
            }
        
        # Calculate statistics
        durations = [op['duration'] for op in recent_ops]
        memory_usage = [op['memory_usage'] for op in recent_ops]
        success_count = sum(1 for op in recent_ops if op['success'])
        
        # Group by operation type
        operations_by_type = {}
        for op in recent_ops:
            op_type = op['operation']
            if op_type not in operations_by_type:
                operations_by_type[op_type] = {
                    'count': 0,
                    'total_duration': 0,
                    'success_count': 0,
                    'avg_duration': 0,
                    'max_duration': 0
                }
            
            op_stats = operations_by_type[op_type]
            op_stats['count'] += 1
            op_stats['total_duration'] += op['duration']
            op_stats['max_duration'] = max(op_stats['max_duration'], op['duration'])
            
            if op['success']:
                op_stats['success_count'] += 1
        
        # Calculate averages
        for op_stats in operations_by_type.values():
            if op_stats['count'] > 0:
                op_stats['avg_duration'] = op_stats['total_duration'] / op_stats['count']
                op_stats['success_rate'] = op_stats['success_count'] / op_stats['count']
        
        return {
            'time_period_hours': hours,
            'total_operations': len(recent_ops),
            'success_rate': success_count / len(recent_ops) if recent_ops else 0,
            'avg_duration': sum(durations) / len(durations) if durations else 0,
            'max_duration': max(durations) if durations else 0,
            'avg_memory_usage': sum(memory_usage) / len(memory_usage) if memory_usage else 0,
            'max_memory_usage': max(memory_usage) if memory_usage else 0,
            'alert_count': len(recent_alerts),
            'operations_by_type': operations_by_type,
            'recent_alerts': [
                {
                    'timestamp': alert.timestamp.isoformat(),
                    'type': alert.alert_type,
                    'message': alert.message,
                    'severity': alert.severity
                }
                for alert in recent_alerts
            ]
        }
    
    def get_performance_trends(self, operation: str, hours: int = 168) -> Dict[str, Any]:
        """
        Get performance trends for a specific operation.
        
        Args:
            operation: Operation name
            hours: Number of hours to analyze (default: 1 week)
            
        Returns:
            Dict: Performance trend data
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        with self._lock:
            operation_data = [
                op for op in self.performance_history
                if op['operation'] == operation and op['timestamp'] >= cutoff_time
            ]
        
        if not operation_data:
            return {'operation': operation, 'no_data': True}
        
        # Sort by timestamp
        operation_data.sort(key=lambda x: x['timestamp'])
        
        # Calculate trends over time
        durations = [op['duration'] for op in operation_data]
        memory_usage = [op['memory_usage'] for op in operation_data]
        
        # Simple trend calculation (comparing first half vs second half)
        mid_point = len(durations) // 2
        if mid_point > 0:
            early_avg_duration = sum(durations[:mid_point]) / mid_point
            recent_avg_duration = sum(durations[mid_point:]) / (len(durations) - mid_point)
            duration_trend = 'improving' if recent_avg_duration < early_avg_duration else 'degrading'
        else:
            duration_trend = 'stable'
        
        return {
            'operation': operation,
            'sample_count': len(operation_data),
            'time_period_hours': hours,
            'duration_stats': {
                'min': min(durations),
                'max': max(durations),
                'avg': sum(durations) / len(durations),
                'trend': duration_trend
            },
            'memory_stats': {
                'min': min(memory_usage),
                'max': max(memory_usage),
                'avg': sum(memory_usage) / len(memory_usage)
            },
            'success_rate': sum(1 for op in operation_data if op['success']) / len(operation_data)
        }
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """
        Get currently active performance alerts.
        
        Returns:
            List[Dict]: Active alerts
        """
        with self._lock:
            # Return recent alerts (last hour)
            cutoff_time = datetime.now() - timedelta(hours=1)
            active_alerts = [
                {
                    'timestamp': alert.timestamp.isoformat(),
                    'type': alert.alert_type,
                    'message': alert.message,
                    'severity': alert.severity,
                    'metric_value': alert.metric_value,
                    'threshold': alert.threshold
                }
                for alert in self.recent_alerts
                if alert.timestamp >= cutoff_time
            ]
        
        return active_alerts
    
    def _monitor_loop(self) -> None:
        """Main monitoring loop running in background thread."""
        while self.is_monitoring:
            try:
                self._check_system_performance()
                time.sleep(self.monitor_interval)
            except Exception as e:
                logger.error(f"Error in performance monitoring loop: {e}")
                time.sleep(self.monitor_interval)
    
    def _check_operation_performance(self, operation_data: Dict[str, Any]) -> None:
        """Check if an operation exceeds performance thresholds."""
        # Check duration threshold
        if operation_data['duration'] > self.thresholds['operation_duration']:
            self._create_alert(
                'slow_operation',
                f"Slow operation detected: {operation_data['operation']} took {operation_data['duration']:.2f}s",
                'warning',
                operation_data['duration'],
                self.thresholds['operation_duration']
            )
        
        # Check memory threshold
        if operation_data['memory_usage'] > self.thresholds['memory_usage']:
            memory_mb = operation_data['memory_usage'] / 1024 / 1024
            threshold_mb = self.thresholds['memory_usage'] / 1024 / 1024
            self._create_alert(
                'high_memory',
                f"High memory usage: {operation_data['operation']} used {memory_mb:.1f}MB",
                'warning',
                memory_mb,
                threshold_mb
            )
    
    def _check_system_performance(self) -> None:
        """Check overall system performance."""
        try:
            import psutil
            
            # Check CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            if cpu_percent > self.thresholds['cpu_usage']:
                self._create_alert(
                    'high_cpu',
                    f"High CPU usage: {cpu_percent:.1f}%",
                    'warning',
                    cpu_percent,
                    self.thresholds['cpu_usage']
                )
            
            # Check disk usage
            disk_usage = psutil.disk_usage('/')
            disk_percent = (disk_usage.used / disk_usage.total) * 100
            if disk_percent > self.thresholds['disk_usage']:
                self._create_alert(
                    'high_disk',
                    f"High disk usage: {disk_percent:.1f}%",
                    'critical',
                    disk_percent,
                    self.thresholds['disk_usage']
                )
            
        except ImportError:
            # psutil not available, skip system monitoring
            pass
        except Exception as e:
            logger.warning(f"Failed to check system performance: {e}")
    
    def _create_alert(self, alert_type: str, message: str, severity: str,
                     metric_value: float, threshold: float) -> None:
        """Create and process a performance alert."""
        # Check alert cooldown
        now = datetime.now()
        last_alert_time = self.last_alerts.get(alert_type)
        
        if last_alert_time and (now - last_alert_time).total_seconds() < self.alert_cooldown:
            return  # Skip duplicate alert within cooldown period
        
        alert = PerformanceAlert(
            timestamp=now,
            alert_type=alert_type,
            message=message,
            severity=severity,
            metric_value=metric_value,
            threshold=threshold
        )
        
        with self._lock:
            self.recent_alerts.append(alert)
        
        self.last_alerts[alert_type] = now
        
        # Call alert callback if provided
        if self.alert_callback:
            try:
                self.alert_callback(alert)
            except Exception as e:
                logger.error(f"Alert callback failed: {e}")
        
        logger.warning(f"Performance alert: {message}")
    
    def __enter__(self):
        """Context manager entry."""
        self.start_monitoring()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop_monitoring()