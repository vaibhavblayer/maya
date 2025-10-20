"""
Web asset optimizer for Maya web module.

This module provides optimization capabilities for web assets
including CSS, JavaScript, images, and other web resources.
"""

import logging
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class WebAssetOptimizerError(Exception):
    """Exception for web asset optimizer operations."""
    pass


class WebAssetOptimizer:
    """
    Web asset optimizer for Maya web operations.
    
    Provides optimization for CSS, JavaScript, images, and other
    web assets to improve site performance.
    """
    
    def __init__(self):
        """Initialize web asset optimizer."""
        pass
    
    def optimize_css(self, css_content: str) -> str:
        """
        Optimize CSS content.
        
        Args:
            css_content: CSS content to optimize
            
        Returns:
            str: Optimized CSS content
        """
        try:
            optimized = css_content
            
            # Remove comments
            optimized = re.sub(r'/\*.*?\*/', '', optimized, flags=re.DOTALL)
            
            # Remove unnecessary whitespace
            optimized = re.sub(r'\s+', ' ', optimized)
            optimized = re.sub(r';\s*}', '}', optimized)
            optimized = re.sub(r'{\s*', '{', optimized)
            optimized = re.sub(r'}\s*', '}', optimized)
            optimized = re.sub(r':\s*', ':', optimized)
            optimized = re.sub(r';\s*', ';', optimized)
            
            # Remove trailing semicolons before closing braces
            optimized = re.sub(r';+}', '}', optimized)
            
            return optimized.strip()
            
        except Exception as e:
            logger.warning(f"CSS optimization failed: {e}")
            return css_content
    
    def optimize_javascript(self, js_content: str) -> str:
        """
        Optimize JavaScript content.
        
        Args:
            js_content: JavaScript content to optimize
            
        Returns:
            str: Optimized JavaScript content
        """
        try:
            optimized = js_content
            
            # Remove single-line comments (but preserve URLs)
            optimized = re.sub(r'(?<!:)//.*$', '', optimized, flags=re.MULTILINE)
            
            # Remove multi-line comments
            optimized = re.sub(r'/\*.*?\*/', '', optimized, flags=re.DOTALL)
            
            # Remove unnecessary whitespace
            optimized = re.sub(r'\s+', ' ', optimized)
            optimized = re.sub(r'{\s*', '{', optimized)
            optimized = re.sub(r'}\s*', '}', optimized)
            optimized = re.sub(r';\s*', ';', optimized)
            
            return optimized.strip()
            
        except Exception as e:
            logger.warning(f"JavaScript optimization failed: {e}")
            return js_content
    
    def optimize_html(self, html_content: str) -> str:
        """
        Optimize HTML content.
        
        Args:
            html_content: HTML content to optimize
            
        Returns:
            str: Optimized HTML content
        """
        try:
            optimized = html_content
            
            # Remove HTML comments (but preserve conditional comments)
            optimized = re.sub(r'<!--(?!\[if).*?-->', '', optimized, flags=re.DOTALL)
            
            # Remove unnecessary whitespace between tags
            optimized = re.sub(r'>\s+<', '><', optimized)
            
            # Remove leading/trailing whitespace from lines
            lines = optimized.split('\n')
            optimized_lines = [line.strip() for line in lines if line.strip()]
            optimized = '\n'.join(optimized_lines)
            
            return optimized
            
        except Exception as e:
            logger.warning(f"HTML optimization failed: {e}")
            return html_content
    
    def optimize_site_assets(self, site_path: Path) -> Dict[str, Any]:
        """
        Optimize all assets in a site directory.
        
        Args:
            site_path: Path to site directory
            
        Returns:
            Dict: Optimization results
        """
        try:
            results = {
                'optimized_files': 0,
                'total_size_before': 0,
                'total_size_after': 0,
                'files_processed': [],
                'errors': []
            }
            
            # Optimize CSS files
            for css_file in site_path.rglob("*.css"):
                try:
                    original_size = css_file.stat().st_size
                    results['total_size_before'] += original_size
                    
                    content = css_file.read_text(encoding='utf-8')
                    optimized_content = self.optimize_css(content)
                    
                    css_file.write_text(optimized_content, encoding='utf-8')
                    
                    new_size = css_file.stat().st_size
                    results['total_size_after'] += new_size
                    results['optimized_files'] += 1
                    
                    results['files_processed'].append({
                        'file': str(css_file.relative_to(site_path)),
                        'type': 'css',
                        'size_before': original_size,
                        'size_after': new_size,
                        'savings': original_size - new_size
                    })
                    
                except Exception as e:
                    results['errors'].append(f"Failed to optimize {css_file}: {e}")
            
            # Optimize JavaScript files
            for js_file in site_path.rglob("*.js"):
                try:
                    original_size = js_file.stat().st_size
                    results['total_size_before'] += original_size
                    
                    content = js_file.read_text(encoding='utf-8')
                    optimized_content = self.optimize_javascript(content)
                    
                    js_file.write_text(optimized_content, encoding='utf-8')
                    
                    new_size = js_file.stat().st_size
                    results['total_size_after'] += new_size
                    results['optimized_files'] += 1
                    
                    results['files_processed'].append({
                        'file': str(js_file.relative_to(site_path)),
                        'type': 'javascript',
                        'size_before': original_size,
                        'size_after': new_size,
                        'savings': original_size - new_size
                    })
                    
                except Exception as e:
                    results['errors'].append(f"Failed to optimize {js_file}: {e}")
            
            # Optimize HTML files
            for html_file in site_path.rglob("*.html"):
                try:
                    original_size = html_file.stat().st_size
                    results['total_size_before'] += original_size
                    
                    content = html_file.read_text(encoding='utf-8')
                    optimized_content = self.optimize_html(content)
                    
                    html_file.write_text(optimized_content, encoding='utf-8')
                    
                    new_size = html_file.stat().st_size
                    results['total_size_after'] += new_size
                    results['optimized_files'] += 1
                    
                    results['files_processed'].append({
                        'file': str(html_file.relative_to(site_path)),
                        'type': 'html',
                        'size_before': original_size,
                        'size_after': new_size,
                        'savings': original_size - new_size
                    })
                    
                except Exception as e:
                    results['errors'].append(f"Failed to optimize {html_file}: {e}")
            
            # Calculate total savings
            results['total_savings'] = results['total_size_before'] - results['total_size_after']
            results['savings_percentage'] = (
                (results['total_savings'] / results['total_size_before'] * 100)
                if results['total_size_before'] > 0 else 0
            )
            
            logger.info(f"Optimized {results['optimized_files']} files, "
                       f"saved {results['total_savings']} bytes "
                       f"({results['savings_percentage']:.1f}%)")
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to optimize site assets: {e}")
            return {
                'optimized_files': 0,
                'total_size_before': 0,
                'total_size_after': 0,
                'files_processed': [],
                'errors': [f"Failed to optimize site assets: {e}"],
                'total_savings': 0,
                'savings_percentage': 0
            }
    
    def compress_images(self, site_path: Path) -> Dict[str, Any]:
        """
        Compress images in the site directory.
        
        Args:
            site_path: Path to site directory
            
        Returns:
            Dict: Compression results
        """
        try:
            results = {
                'compressed_files': 0,
                'total_size_before': 0,
                'total_size_after': 0,
                'files_processed': [],
                'errors': []
            }
            
            # This is a placeholder for image compression
            # In a real implementation, you would use libraries like:
            # - Pillow for basic image optimization
            # - imageio for advanced compression
            # - External tools like optipng, jpegoptim, etc.
            
            image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
            
            for image_file in site_path.rglob("*"):
                if image_file.suffix.lower() in image_extensions:
                    try:
                        original_size = image_file.stat().st_size
                        results['total_size_before'] += original_size
                        
                        # Placeholder: In real implementation, compress the image
                        # For now, just record the file without modification
                        new_size = original_size  # No actual compression
                        results['total_size_after'] += new_size
                        
                        results['files_processed'].append({
                            'file': str(image_file.relative_to(site_path)),
                            'type': 'image',
                            'size_before': original_size,
                            'size_after': new_size,
                            'savings': 0  # No actual compression in placeholder
                        })
                        
                    except Exception as e:
                        results['errors'].append(f"Failed to process {image_file}: {e}")
            
            results['total_savings'] = results['total_size_before'] - results['total_size_after']
            
            logger.info(f"Processed {len(results['files_processed'])} image files")
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to compress images: {e}")
            return {
                'compressed_files': 0,
                'total_size_before': 0,
                'total_size_after': 0,
                'files_processed': [],
                'errors': [f"Failed to compress images: {e}"],
                'total_savings': 0
            }
    
    def generate_asset_manifest(self, site_path: Path) -> Dict[str, Any]:
        """
        Generate a manifest of all assets in the site.
        
        Args:
            site_path: Path to site directory
            
        Returns:
            Dict: Asset manifest
        """
        try:
            manifest = {
                'generated_at': str(Path(__file__).parent),
                'site_path': str(site_path),
                'assets': {
                    'css': [],
                    'javascript': [],
                    'html': [],
                    'images': [],
                    'other': []
                },
                'total_files': 0,
                'total_size': 0
            }
            
            # Categorize assets
            for asset_file in site_path.rglob("*"):
                if asset_file.is_file():
                    try:
                        file_info = {
                            'path': str(asset_file.relative_to(site_path)),
                            'size': asset_file.stat().st_size,
                            'extension': asset_file.suffix.lower()
                        }
                        
                        manifest['total_files'] += 1
                        manifest['total_size'] += file_info['size']
                        
                        # Categorize by file type
                        if asset_file.suffix.lower() == '.css':
                            manifest['assets']['css'].append(file_info)
                        elif asset_file.suffix.lower() == '.js':
                            manifest['assets']['javascript'].append(file_info)
                        elif asset_file.suffix.lower() == '.html':
                            manifest['assets']['html'].append(file_info)
                        elif asset_file.suffix.lower() in {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg'}:
                            manifest['assets']['images'].append(file_info)
                        else:
                            manifest['assets']['other'].append(file_info)
                            
                    except Exception as e:
                        logger.warning(f"Failed to process asset {asset_file}: {e}")
            
            return manifest
            
        except Exception as e:
            logger.error(f"Failed to generate asset manifest: {e}")
            return {
                'generated_at': str(Path(__file__).parent),
                'site_path': str(site_path),
                'assets': {
                    'css': [],
                    'javascript': [],
                    'html': [],
                    'images': [],
                    'other': []
                },
                'total_files': 0,
                'total_size': 0,
                'error': str(e)
            }