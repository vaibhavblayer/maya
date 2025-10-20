"""
Report generator for Maya analytics module.

This module provides report generation capabilities for analytics data,
creating formatted reports in various formats.
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class ReportGeneratorError(Exception):
    """Exception for report generator operations."""
    pass


class ReportGenerator:
    """
    Report generator for Maya analytics operations.
    
    Provides generation of formatted analytics reports in various
    formats including HTML, PDF, and JSON.
    """
    
    def __init__(self, template_dir: Optional[Path] = None):
        """
        Initialize report generator.
        
        Args:
            template_dir: Optional directory for report templates
        """
        self.template_dir = template_dir or Path(__file__).parent / "templates"
    
    def generate_summary_report(self, analytics_data: Dict[str, Any], 
                              format: str = 'html') -> str:
        """
        Generate a summary analytics report.
        
        Args:
            analytics_data: Analytics data to include in report
            format: Output format ('html', 'json', 'text')
            
        Returns:
            str: Generated report content
        """
        try:
            if format == 'html':
                return self._generate_html_summary(analytics_data)
            elif format == 'json':
                return self._generate_json_summary(analytics_data)
            elif format == 'text':
                return self._generate_text_summary(analytics_data)
            else:
                raise ReportGeneratorError(f"Unsupported format: {format}")
                
        except Exception as e:
            raise ReportGeneratorError(f"Failed to generate summary report: {e}")
    
    def generate_detailed_report(self, analytics_data: Dict[str, Any],
                               include_charts: bool = True,
                               format: str = 'html') -> str:
        """
        Generate a detailed analytics report.
        
        Args:
            analytics_data: Analytics data to include in report
            include_charts: Whether to include charts and visualizations
            format: Output format ('html', 'json')
            
        Returns:
            str: Generated report content
        """
        try:
            if format == 'html':
                return self._generate_html_detailed(analytics_data, include_charts)
            elif format == 'json':
                return self._generate_json_detailed(analytics_data)
            else:
                raise ReportGeneratorError(f"Unsupported format for detailed report: {format}")
                
        except Exception as e:
            raise ReportGeneratorError(f"Failed to generate detailed report: {e}")
    
    def generate_performance_report(self, metrics_data: List[Dict[str, Any]],
                                  format: str = 'html') -> str:
        """
        Generate a performance metrics report.
        
        Args:
            metrics_data: Performance metrics data
            format: Output format ('html', 'json', 'text')
            
        Returns:
            str: Generated report content
        """
        try:
            if format == 'html':
                return self._generate_html_performance(metrics_data)
            elif format == 'json':
                return json.dumps(metrics_data, indent=2, default=str)
            elif format == 'text':
                return self._generate_text_performance(metrics_data)
            else:
                raise ReportGeneratorError(f"Unsupported format: {format}")
                
        except Exception as e:
            raise ReportGeneratorError(f"Failed to generate performance report: {e}")
    
    def save_report(self, report_content: str, output_path: Path, 
                   format: str = 'html') -> None:
        """
        Save report content to file.
        
        Args:
            report_content: Report content to save
            output_path: Output file path
            format: Report format for proper file extension
        """
        try:
            # Ensure proper file extension
            if not output_path.suffix:
                if format == 'html':
                    output_path = output_path.with_suffix('.html')
                elif format == 'json':
                    output_path = output_path.with_suffix('.json')
                elif format == 'text':
                    output_path = output_path.with_suffix('.txt')
            
            # Create directory if needed
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write report
            output_path.write_text(report_content, encoding='utf-8')
            
            logger.info(f"Saved report to: {output_path}")
            
        except Exception as e:
            raise ReportGeneratorError(f"Failed to save report: {e}")
    
    def _generate_html_summary(self, analytics_data: Dict[str, Any]) -> str:
        """Generate HTML summary report."""
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Maya Analytics Summary Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        .section {{ margin: 20px 0; }}
        .metric {{ display: inline-block; margin: 10px; padding: 15px; 
                  background-color: #e8f4f8; border-radius: 5px; }}
        .metric-value {{ font-size: 24px; font-weight: bold; color: #2c5aa0; }}
        .metric-label {{ font-size: 14px; color: #666; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Maya Analytics Summary Report</h1>
        <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    </div>
    
    <div class="section">
        <h2>Problem Statistics</h2>
        {self._format_problem_stats_html(analytics_data.get('problem_statistics', {}))}
    </div>
    
    <div class="section">
        <h2>Subject Distribution</h2>
        {self._format_distribution_html(analytics_data.get('subject_distribution', {}))}
    </div>
    
    <div class="section">
        <h2>Difficulty Distribution</h2>
        {self._format_distribution_html(analytics_data.get('difficulty_distribution', {}))}
    </div>
    
    <div class="section">
        <h2>Repository Health</h2>
        {self._format_health_html(analytics_data.get('repository_health', {}))}
    </div>
</body>
</html>
"""
        return html_content
    
    def _generate_json_summary(self, analytics_data: Dict[str, Any]) -> str:
        """Generate JSON summary report."""
        report_data = {
            'report_type': 'summary',
            'generated_at': datetime.now().isoformat(),
            'analytics_data': analytics_data
        }
        return json.dumps(report_data, indent=2, default=str)
    
    def _generate_text_summary(self, analytics_data: Dict[str, Any]) -> str:
        """Generate text summary report."""
        lines = [
            "Maya Analytics Summary Report",
            "=" * 40,
            f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "Problem Statistics:",
            "-" * 20
        ]
        
        # Add problem statistics
        stats = analytics_data.get('problem_statistics', {})
        for key, value in stats.items():
            lines.append(f"  {key.replace('_', ' ').title()}: {value}")
        
        lines.extend(["", "Subject Distribution:", "-" * 20])
        
        # Add subject distribution
        subjects = analytics_data.get('subject_distribution', {})
        for subject, count in subjects.items():
            lines.append(f"  {subject.title()}: {count}")
        
        lines.extend(["", "Difficulty Distribution:", "-" * 20])
        
        # Add difficulty distribution
        difficulties = analytics_data.get('difficulty_distribution', {})
        for difficulty, count in difficulties.items():
            lines.append(f"  Level {difficulty}: {count}")
        
        return "\n".join(lines)
    
    def _generate_html_detailed(self, analytics_data: Dict[str, Any], 
                              include_charts: bool = True) -> str:
        """Generate detailed HTML report."""
        # This would be a more comprehensive HTML report
        # For now, return an enhanced version of the summary
        html_content = self._generate_html_summary(analytics_data)
        
        if include_charts:
            # Add placeholder for charts
            chart_section = """
    <div class="section">
        <h2>Charts and Visualizations</h2>
        <p><em>Charts would be generated here using a charting library like Chart.js</em></p>
    </div>
"""
            html_content = html_content.replace('</body>', chart_section + '</body>')
        
        return html_content
    
    def _generate_json_detailed(self, analytics_data: Dict[str, Any]) -> str:
        """Generate detailed JSON report."""
        report_data = {
            'report_type': 'detailed',
            'generated_at': datetime.now().isoformat(),
            'analytics_data': analytics_data,
            'metadata': {
                'version': '1.0',
                'generator': 'Maya Analytics Report Generator'
            }
        }
        return json.dumps(report_data, indent=2, default=str)
    
    def _generate_html_performance(self, metrics_data: List[Dict[str, Any]]) -> str:
        """Generate HTML performance report."""
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Maya Performance Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
        .slow {{ background-color: #ffebee; }}
        .fast {{ background-color: #e8f5e8; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>Maya Performance Report</h1>
        <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        <p>Total Operations: {len(metrics_data)}</p>
    </div>
    
    <table>
        <tr>
            <th>Operation</th>
            <th>Duration (s)</th>
            <th>Memory (MB)</th>
            <th>Success</th>
            <th>Timestamp</th>
        </tr>
        {self._format_metrics_table_html(metrics_data)}
    </table>
</body>
</html>
"""
        return html_content
    
    def _generate_text_performance(self, metrics_data: List[Dict[str, Any]]) -> str:
        """Generate text performance report."""
        lines = [
            "Maya Performance Report",
            "=" * 30,
            f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Total Operations: {len(metrics_data)}",
            "",
            "Recent Operations:",
            "-" * 20
        ]
        
        for metric in metrics_data[-10:]:  # Show last 10 operations
            duration = metric.get('duration', 0)
            operation = metric.get('operation', 'unknown')
            success = metric.get('success', False)
            
            lines.append(f"  {operation}: {duration:.2f}s ({'✓' if success else '✗'})")
        
        return "\n".join(lines)
    
    def _format_problem_stats_html(self, stats: Dict[str, Any]) -> str:
        """Format problem statistics as HTML."""
        html_parts = []
        for key, value in stats.items():
            html_parts.append(f"""
        <div class="metric">
            <div class="metric-value">{value}</div>
            <div class="metric-label">{key.replace('_', ' ').title()}</div>
        </div>
            """)
        return "".join(html_parts)
    
    def _format_distribution_html(self, distribution: Dict[str, Any]) -> str:
        """Format distribution data as HTML table."""
        if not distribution:
            return "<p>No data available</p>"
        
        rows = []
        for key, value in distribution.items():
            rows.append(f"<tr><td>{key}</td><td>{value}</td></tr>")
        
        return f"""
        <table>
            <tr><th>Category</th><th>Count</th></tr>
            {"".join(rows)}
        </table>
        """
    
    def _format_health_html(self, health: Dict[str, Any]) -> str:
        """Format repository health as HTML."""
        if not health:
            return "<p>No health data available</p>"
        
        html_parts = []
        for key, value in health.items():
            html_parts.append(f"""
        <div class="metric">
            <div class="metric-value">{value}</div>
            <div class="metric-label">{key.replace('_', ' ').title()}</div>
        </div>
            """)
        return "".join(html_parts)
    
    def _format_metrics_table_html(self, metrics_data: List[Dict[str, Any]]) -> str:
        """Format metrics data as HTML table rows."""
        rows = []
        for metric in metrics_data[-20:]:  # Show last 20 operations
            duration = metric.get('duration', 0)
            memory = metric.get('memory_usage', 0) / 1024 / 1024  # Convert to MB
            operation = metric.get('operation', 'unknown')
            success = metric.get('success', False)
            timestamp = metric.get('timestamp', '')
            
            # Add CSS class based on performance
            row_class = 'slow' if duration > 5 else 'fast' if duration < 1 else ''
            
            rows.append(f"""
        <tr class="{row_class}">
            <td>{operation}</td>
            <td>{duration:.2f}</td>
            <td>{memory:.1f}</td>
            <td>{'✓' if success else '✗'}</td>
            <td>{timestamp}</td>
        </tr>
            """)
        
        return "".join(rows)