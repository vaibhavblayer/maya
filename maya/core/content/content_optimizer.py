"""
Content optimizer for Maya content module.

This module provides optimization capabilities for problem content,
including LaTeX optimization, asset management, and performance improvements.
"""

import logging
import re
from typing import Dict, Any, List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class ContentOptimizerError(Exception):
    """Exception for content optimizer operations."""
    pass


class ContentOptimizer:
    """
    Content optimizer for Maya content operations.
    
    Provides optimization for LaTeX content, assets, and overall
    problem performance.
    """
    
    def __init__(self):
        """Initialize content optimizer."""
        pass
    
    def optimize_latex_content(self, latex_content: str) -> str:
        """
        Optimize LaTeX content for better performance and compatibility.
        
        Args:
            latex_content: LaTeX content to optimize
            
        Returns:
            str: Optimized LaTeX content
        """
        try:
            optimized = latex_content
            
            # Remove excessive whitespace
            optimized = self._normalize_whitespace(optimized)
            
            # Optimize package usage
            optimized = self._optimize_packages(optimized)
            
            # Optimize mathematical expressions
            optimized = self._optimize_math(optimized)
            
            # Remove redundant commands
            optimized = self._remove_redundant_commands(optimized)
            
            return optimized
            
        except Exception as e:
            logger.warning(f"LaTeX content optimization failed: {e}")
            return latex_content
    
    def optimize_problem_structure(self, problem_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Optimize problem data structure for better performance.
        
        Args:
            problem_data: Problem data to optimize
            
        Returns:
            Dict: Optimized problem data
        """
        try:
            optimized = problem_data.copy()
            
            # Optimize LaTeX content
            if 'latex_content' in optimized:
                optimized['latex_content'] = self.optimize_latex_content(optimized['latex_content'])
            
            if 'solution_latex' in optimized:
                optimized['solution_latex'] = self.optimize_latex_content(optimized['solution_latex'])
            
            # Optimize metadata
            optimized = self._optimize_metadata(optimized)
            
            # Optimize tags and topics
            optimized = self._optimize_tags_and_topics(optimized)
            
            return optimized
            
        except Exception as e:
            logger.warning(f"Problem structure optimization failed: {e}")
            return problem_data
    
    def estimate_compilation_time(self, latex_content: str) -> float:
        """
        Estimate LaTeX compilation time based on content complexity.
        
        Args:
            latex_content: LaTeX content to analyze
            
        Returns:
            float: Estimated compilation time in seconds
        """
        try:
            base_time = 1.0  # Base compilation time
            
            # Factor in content length
            length_factor = len(latex_content) / 1000.0 * 0.1
            
            # Factor in mathematical complexity
            math_complexity = self._calculate_math_complexity(latex_content)
            
            # Factor in package usage
            package_complexity = self._calculate_package_complexity(latex_content)
            
            # Factor in graphics/figures
            graphics_complexity = self._calculate_graphics_complexity(latex_content)
            
            estimated_time = base_time + length_factor + math_complexity + package_complexity + graphics_complexity
            
            return max(0.5, estimated_time)  # Minimum 0.5 seconds
            
        except Exception as e:
            logger.warning(f"Compilation time estimation failed: {e}")
            return 2.0  # Default estimate
    
    def suggest_optimizations(self, latex_content: str) -> List[Dict[str, str]]:
        """
        Suggest optimizations for LaTeX content.
        
        Args:
            latex_content: LaTeX content to analyze
            
        Returns:
            List[Dict]: List of optimization suggestions
        """
        suggestions = []
        
        try:
            # Check for excessive packages
            packages = self._extract_packages(latex_content)
            if len(packages) > 20:
                suggestions.append({
                    'type': 'packages',
                    'message': f"Consider reducing package count ({len(packages)} packages found)",
                    'severity': 'warning'
                })
            
            # Check for complex mathematical expressions
            math_blocks = re.findall(r'\\begin\{(?:equation|align|gather)\}.*?\\end\{(?:equation|align|gather)\}', 
                                   latex_content, re.DOTALL)
            if len(math_blocks) > 10:
                suggestions.append({
                    'type': 'math',
                    'message': f"Many mathematical blocks found ({len(math_blocks)}), consider simplification",
                    'severity': 'info'
                })
            
            # Check for large inline math
            inline_math = re.findall(r'\$[^$]+\$', latex_content)
            long_inline = [m for m in inline_math if len(m) > 50]
            if long_inline:
                suggestions.append({
                    'type': 'math',
                    'message': f"Found {len(long_inline)} long inline math expressions, consider display math",
                    'severity': 'warning'
                })
            
            # Check for redundant spacing
            if re.search(r'\n\s*\n\s*\n', latex_content):
                suggestions.append({
                    'type': 'formatting',
                    'message': "Excessive blank lines found, consider cleanup",
                    'severity': 'info'
                })
            
            return suggestions
            
        except Exception as e:
            logger.warning(f"Optimization suggestion failed: {e}")
            return []
    
    def _normalize_whitespace(self, content: str) -> str:
        """Normalize whitespace in LaTeX content."""
        lines = content.split('\n')
        normalized_lines = []
        
        for line in lines:
            # Remove trailing whitespace
            line = line.rstrip()
            # Don't modify comments or verbatim content
            if not line.strip().startswith('%') and '\\verb' not in line:
                # Normalize multiple spaces (but preserve intentional spacing)
                line = re.sub(r'  +', ' ', line)
            normalized_lines.append(line)
        
        # Remove excessive blank lines
        result_lines = []
        blank_count = 0
        
        for line in normalized_lines:
            if not line.strip():
                blank_count += 1
                if blank_count <= 2:  # Allow max 2 consecutive blank lines
                    result_lines.append(line)
            else:
                blank_count = 0
                result_lines.append(line)
        
        return '\n'.join(result_lines)
    
    def _optimize_packages(self, content: str) -> str:
        """Optimize package usage in LaTeX content."""
        # Remove duplicate package imports
        lines = content.split('\n')
        seen_packages = set()
        optimized_lines = []
        
        for line in lines:
            if line.strip().startswith('\\usepackage'):
                if line not in seen_packages:
                    seen_packages.add(line)
                    optimized_lines.append(line)
                # Skip duplicate packages
            else:
                optimized_lines.append(line)
        
        return '\n'.join(optimized_lines)
    
    def _optimize_math(self, content: str) -> str:
        """Optimize mathematical expressions."""
        # Simplify common mathematical patterns
        optimized = content
        
        # Replace \frac{1}{2} with \half if defined
        # Replace common fractions with simpler forms
        # This is a placeholder for more sophisticated math optimization
        
        return optimized
    
    def _remove_redundant_commands(self, content: str) -> str:
        """Remove redundant LaTeX commands."""
        # Remove empty groups
        content = re.sub(r'\{\}', '', content)
        
        # Remove redundant spacing commands
        content = re.sub(r'\\,\\,+', '\\,', content)
        content = re.sub(r'\\;\\;+', '\\;', content)
        
        return content
    
    def _optimize_metadata(self, problem_data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize problem metadata."""
        optimized = problem_data.copy()
        
        # Normalize tags (lowercase, remove duplicates)
        if 'tags' in optimized and isinstance(optimized['tags'], list):
            tags = [tag.lower().strip() for tag in optimized['tags'] if tag.strip()]
            optimized['tags'] = list(dict.fromkeys(tags))  # Remove duplicates while preserving order
        
        # Normalize topics
        if 'topics' in optimized and isinstance(optimized['topics'], list):
            topics = [topic.strip() for topic in optimized['topics'] if topic.strip()]
            optimized['topics'] = list(dict.fromkeys(topics))
        
        return optimized
    
    def _optimize_tags_and_topics(self, problem_data: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize tags and topics for consistency."""
        optimized = problem_data.copy()
        
        # Tag normalization mapping
        tag_mapping = {
            'mcq': 'multiple_choice',
            'mc': 'multiple_choice',
            'calc': 'calculus',
            'diff': 'differential',
            'int': 'integral'
        }
        
        if 'tags' in optimized and isinstance(optimized['tags'], list):
            normalized_tags = []
            for tag in optimized['tags']:
                normalized_tag = tag_mapping.get(tag.lower(), tag.lower())
                if normalized_tag not in normalized_tags:
                    normalized_tags.append(normalized_tag)
            optimized['tags'] = normalized_tags
        
        return optimized
    
    def _calculate_math_complexity(self, content: str) -> float:
        """Calculate mathematical complexity factor."""
        complexity = 0.0
        
        # Count mathematical environments
        math_envs = ['equation', 'align', 'gather', 'multline', 'split']
        for env in math_envs:
            count = len(re.findall(rf'\\begin\{{{env}\}}', content))
            complexity += count * 0.2
        
        # Count inline math
        inline_count = len(re.findall(r'\$[^$]+\$', content))
        complexity += inline_count * 0.05
        
        # Count complex commands
        complex_commands = ['\\frac', '\\sum', '\\int', '\\prod', '\\lim']
        for cmd in complex_commands:
            count = content.count(cmd)
            complexity += count * 0.1
        
        return complexity
    
    def _calculate_package_complexity(self, content: str) -> float:
        """Calculate package complexity factor."""
        packages = self._extract_packages(content)
        
        # Heavy packages that increase compilation time
        heavy_packages = ['tikz', 'pgfplots', 'beamer', 'memoir', 'geometry']
        heavy_count = sum(1 for pkg in packages if any(heavy in pkg for heavy in heavy_packages))
        
        return len(packages) * 0.05 + heavy_count * 0.2
    
    def _calculate_graphics_complexity(self, content: str) -> float:
        """Calculate graphics complexity factor."""
        complexity = 0.0
        
        # Count graphics inclusions
        graphics_count = len(re.findall(r'\\includegraphics', content))
        complexity += graphics_count * 0.3
        
        # Count TikZ pictures
        tikz_count = len(re.findall(r'\\begin\{tikzpicture\}', content))
        complexity += tikz_count * 0.5
        
        return complexity
    
    def _extract_packages(self, content: str) -> List[str]:
        """Extract package names from LaTeX content."""
        package_pattern = r'\\usepackage(?:\[[^\]]*\])?\{([^}]+)\}'
        matches = re.findall(package_pattern, content)
        
        packages = []
        for match in matches:
            # Handle multiple packages in one command
            packages.extend([pkg.strip() for pkg in match.split(',')])
        
        return packages