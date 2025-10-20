"""
Asset manager for Maya content module.

This module provides asset management capabilities for problem content,
including image handling, file organization, and asset optimization.
"""

import logging
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import hashlib
import mimetypes

logger = logging.getLogger(__name__)


class AssetManagerError(Exception):
    """Exception for asset manager operations."""
    pass


class AssetManager:
    """
    Asset manager for Maya content operations.
    
    Provides management for problem assets including images, diagrams,
    and other files used in LaTeX content.
    """
    
    def __init__(self, base_path: Path):
        """
        Initialize asset manager.
        
        Args:
            base_path: Base path for asset storage
        """
        self.base_path = Path(base_path)
        self.assets_dir = self.base_path / "assets"
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        
        # Supported asset types
        self.supported_image_types = {'.png', '.jpg', '.jpeg', '.pdf', '.svg', '.eps'}
        self.supported_document_types = {'.pdf', '.tex', '.txt', '.md'}
        self.supported_data_types = {'.csv', '.json', '.xml', '.yaml'}
    
    def add_asset(self, asset_path: Union[str, Path], problem_id: str, 
                  asset_name: Optional[str] = None) -> Path:
        """
        Add an asset to the problem's asset directory.
        
        Args:
            asset_path: Path to the source asset file
            problem_id: Problem identifier
            asset_name: Optional custom name for the asset
            
        Returns:
            Path: Path to the stored asset
            
        Raises:
            AssetManagerError: If asset addition fails
        """
        try:
            source_path = Path(asset_path)
            
            if not source_path.exists():
                raise AssetManagerError(f"Source asset not found: {asset_path}")
            
            # Create problem-specific asset directory
            problem_assets_dir = self.assets_dir / problem_id
            problem_assets_dir.mkdir(parents=True, exist_ok=True)
            
            # Determine target filename
            if asset_name:
                target_name = asset_name
                if not Path(target_name).suffix:
                    target_name += source_path.suffix
            else:
                target_name = source_path.name
            
            target_path = problem_assets_dir / target_name
            
            # Check if asset already exists
            if target_path.exists():
                # Check if it's the same file
                if self._files_are_identical(source_path, target_path):
                    logger.info(f"Asset already exists and is identical: {target_path}")
                    return target_path
                else:
                    # Create unique name
                    target_path = self._get_unique_asset_path(problem_assets_dir, target_name)
            
            # Copy the asset
            shutil.copy2(source_path, target_path)
            
            logger.info(f"Added asset: {source_path} -> {target_path}")
            return target_path
            
        except Exception as e:
            raise AssetManagerError(f"Failed to add asset {asset_path}: {e}")
    
    def get_asset_path(self, problem_id: str, asset_name: str) -> Optional[Path]:
        """
        Get the path to a problem's asset.
        
        Args:
            problem_id: Problem identifier
            asset_name: Asset filename
            
        Returns:
            Optional[Path]: Asset path if found, None otherwise
        """
        try:
            asset_path = self.assets_dir / problem_id / asset_name
            return asset_path if asset_path.exists() else None
            
        except Exception as e:
            logger.warning(f"Failed to get asset path for {problem_id}/{asset_name}: {e}")
            return None
    
    def list_assets(self, problem_id: str) -> List[Dict[str, Any]]:
        """
        List all assets for a problem.
        
        Args:
            problem_id: Problem identifier
            
        Returns:
            List[Dict]: List of asset information
        """
        try:
            problem_assets_dir = self.assets_dir / problem_id
            
            if not problem_assets_dir.exists():
                return []
            
            assets = []
            for asset_file in problem_assets_dir.iterdir():
                if asset_file.is_file():
                    asset_info = self._get_asset_info(asset_file)
                    assets.append(asset_info)
            
            return sorted(assets, key=lambda x: x['name'])
            
        except Exception as e:
            logger.warning(f"Failed to list assets for {problem_id}: {e}")
            return []
    
    def remove_asset(self, problem_id: str, asset_name: str) -> bool:
        """
        Remove an asset from a problem.
        
        Args:
            problem_id: Problem identifier
            asset_name: Asset filename
            
        Returns:
            bool: True if asset was removed, False if not found
        """
        try:
            asset_path = self.assets_dir / problem_id / asset_name
            
            if not asset_path.exists():
                return False
            
            asset_path.unlink()
            
            # Remove empty directory if no assets remain
            problem_assets_dir = asset_path.parent
            if problem_assets_dir.exists() and not any(problem_assets_dir.iterdir()):
                problem_assets_dir.rmdir()
            
            logger.info(f"Removed asset: {asset_path}")
            return True
            
        except Exception as e:
            logger.warning(f"Failed to remove asset {problem_id}/{asset_name}: {e}")
            return False
    
    def optimize_assets(self, problem_id: str) -> Dict[str, Any]:
        """
        Optimize assets for a problem (compress images, etc.).
        
        Args:
            problem_id: Problem identifier
            
        Returns:
            Dict: Optimization results
        """
        try:
            results = {
                'optimized_count': 0,
                'size_saved': 0,
                'errors': []
            }
            
            assets = self.list_assets(problem_id)
            
            for asset in assets:
                try:
                    asset_path = Path(asset['path'])
                    original_size = asset['size']
                    
                    # Optimize based on file type
                    if asset['type'] == 'image':
                        optimized = self._optimize_image(asset_path)
                        if optimized:
                            new_size = asset_path.stat().st_size
                            results['size_saved'] += original_size - new_size
                            results['optimized_count'] += 1
                    
                except Exception as e:
                    results['errors'].append(f"Failed to optimize {asset['name']}: {e}")
            
            return results
            
        except Exception as e:
            logger.warning(f"Asset optimization failed for {problem_id}: {e}")
            return {'optimized_count': 0, 'size_saved': 0, 'errors': [str(e)]}
    
    def validate_assets(self, problem_id: str, latex_content: str) -> Dict[str, Any]:
        """
        Validate that all assets referenced in LaTeX content exist.
        
        Args:
            problem_id: Problem identifier
            latex_content: LaTeX content to check
            
        Returns:
            Dict: Validation results
        """
        try:
            results = {
                'valid': True,
                'missing_assets': [],
                'unused_assets': [],
                'referenced_assets': []
            }
            
            # Extract asset references from LaTeX content
            referenced_assets = self._extract_asset_references(latex_content)
            results['referenced_assets'] = referenced_assets
            
            # Check if referenced assets exist
            for asset_ref in referenced_assets:
                asset_path = self.get_asset_path(problem_id, asset_ref)
                if not asset_path:
                    results['missing_assets'].append(asset_ref)
                    results['valid'] = False
            
            # Check for unused assets
            existing_assets = [asset['name'] for asset in self.list_assets(problem_id)]
            unused_assets = set(existing_assets) - set(referenced_assets)
            results['unused_assets'] = list(unused_assets)
            
            return results
            
        except Exception as e:
            logger.warning(f"Asset validation failed for {problem_id}: {e}")
            return {'valid': False, 'error': str(e)}
    
    def copy_assets_to_problem(self, source_problem_id: str, target_problem_id: str) -> int:
        """
        Copy assets from one problem to another.
        
        Args:
            source_problem_id: Source problem identifier
            target_problem_id: Target problem identifier
            
        Returns:
            int: Number of assets copied
        """
        try:
            source_dir = self.assets_dir / source_problem_id
            target_dir = self.assets_dir / target_problem_id
            
            if not source_dir.exists():
                return 0
            
            target_dir.mkdir(parents=True, exist_ok=True)
            
            copied_count = 0
            for asset_file in source_dir.iterdir():
                if asset_file.is_file():
                    target_path = target_dir / asset_file.name
                    
                    # Avoid overwriting existing assets
                    if target_path.exists():
                        target_path = self._get_unique_asset_path(target_dir, asset_file.name)
                    
                    shutil.copy2(asset_file, target_path)
                    copied_count += 1
            
            logger.info(f"Copied {copied_count} assets from {source_problem_id} to {target_problem_id}")
            return copied_count
            
        except Exception as e:
            logger.warning(f"Failed to copy assets from {source_problem_id} to {target_problem_id}: {e}")
            return 0
    
    def _get_asset_info(self, asset_path: Path) -> Dict[str, Any]:
        """Get information about an asset file."""
        try:
            stat = asset_path.stat()
            mime_type, _ = mimetypes.guess_type(str(asset_path))
            
            # Determine asset type category
            suffix = asset_path.suffix.lower()
            if suffix in self.supported_image_types:
                asset_type = 'image'
            elif suffix in self.supported_document_types:
                asset_type = 'document'
            elif suffix in self.supported_data_types:
                asset_type = 'data'
            else:
                asset_type = 'other'
            
            return {
                'name': asset_path.name,
                'path': str(asset_path),
                'size': stat.st_size,
                'modified': stat.st_mtime,
                'type': asset_type,
                'mime_type': mime_type,
                'extension': suffix
            }
            
        except Exception as e:
            logger.warning(f"Failed to get asset info for {asset_path}: {e}")
            return {
                'name': asset_path.name,
                'path': str(asset_path),
                'error': str(e)
            }
    
    def _files_are_identical(self, path1: Path, path2: Path) -> bool:
        """Check if two files are identical using hash comparison."""
        try:
            return self._get_file_hash(path1) == self._get_file_hash(path2)
        except Exception:
            return False
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Get SHA256 hash of a file."""
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()
    
    def _get_unique_asset_path(self, directory: Path, filename: str) -> Path:
        """Get a unique asset path by adding a number suffix."""
        base_path = directory / filename
        
        if not base_path.exists():
            return base_path
        
        name_stem = Path(filename).stem
        suffix = Path(filename).suffix
        
        counter = 1
        while True:
            new_name = f"{name_stem}_{counter}{suffix}"
            new_path = directory / new_name
            if not new_path.exists():
                return new_path
            counter += 1
    
    def _extract_asset_references(self, latex_content: str) -> List[str]:
        """Extract asset references from LaTeX content."""
        import re
        
        references = []
        
        # Extract includegraphics references
        graphics_pattern = r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}'
        graphics_matches = re.findall(graphics_pattern, latex_content)
        references.extend(graphics_matches)
        
        # Extract input/include references
        input_pattern = r'\\(?:input|include)\{([^}]+)\}'
        input_matches = re.findall(input_pattern, latex_content)
        references.extend(input_matches)
        
        # Clean up references (remove paths, keep just filenames)
        cleaned_references = []
        for ref in references:
            # Remove directory paths
            filename = Path(ref).name
            if filename:
                cleaned_references.append(filename)
        
        return list(set(cleaned_references))  # Remove duplicates
    
    def _optimize_image(self, image_path: Path) -> bool:
        """
        Optimize an image file (placeholder implementation).
        
        Args:
            image_path: Path to image file
            
        Returns:
            bool: True if optimization was performed
        """
        # This is a placeholder for image optimization
        # In a real implementation, you might use PIL/Pillow to:
        # - Compress images
        # - Resize large images
        # - Convert to more efficient formats
        # - Remove metadata
        
        try:
            # For now, just return False (no optimization performed)
            return False
            
        except Exception as e:
            logger.warning(f"Image optimization failed for {image_path}: {e}")
            return False