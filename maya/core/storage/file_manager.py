"""
File management utilities for Maya storage operations.

This module provides utilities for file operations, path management,
and file system interactions used by storage backends.
"""

import os
import shutil
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

logger = logging.getLogger(__name__)


class FileManagerError(Exception):
    """Base exception for file manager operations."""
    pass


class FileManager:
    """
    Utility class for file system operations in Maya storage.
    
    Provides safe file operations with proper error handling,
    backup capabilities, and validation.
    """
    
    def __init__(self, base_path: Path):
        """
        Initialize FileManager with a base path.
        
        Args:
            base_path: Base directory for file operations
        """
        self.base_path = Path(base_path).resolve()
    
    def ensure_directory(self, path: Union[str, Path]) -> Path:
        """
        Ensure a directory exists, creating it if necessary.
        
        Args:
            path: Directory path (relative to base_path or absolute)
            
        Returns:
            Path: The resolved directory path
            
        Raises:
            FileManagerError: If directory creation fails
        """
        try:
            dir_path = self._resolve_path(path)
            dir_path.mkdir(parents=True, exist_ok=True)
            return dir_path
        except OSError as e:
            raise FileManagerError(f"Failed to create directory {path}: {e}")
    
    def write_file(self, path: Union[str, Path], content: str, encoding: str = 'utf-8') -> Path:
        """
        Write content to a file, creating directories as needed.
        
        Args:
            path: File path (relative to base_path or absolute)
            content: Content to write
            encoding: File encoding
            
        Returns:
            Path: The resolved file path
            
        Raises:
            FileManagerError: If file writing fails
        """
        try:
            file_path = self._resolve_path(path)
            
            # Ensure parent directory exists
            self.ensure_directory(file_path.parent)
            
            # Write file
            file_path.write_text(content, encoding=encoding)
            
            logger.debug(f"Wrote file: {file_path}")
            return file_path
            
        except OSError as e:
            raise FileManagerError(f"Failed to write file {path}: {e}")
    
    def read_file(self, path: Union[str, Path], encoding: str = 'utf-8') -> str:
        """
        Read content from a file.
        
        Args:
            path: File path (relative to base_path or absolute)
            encoding: File encoding
            
        Returns:
            str: File content
            
        Raises:
            FileManagerError: If file reading fails
        """
        try:
            file_path = self._resolve_path(path)
            
            if not file_path.exists():
                raise FileManagerError(f"File not found: {path}")
            
            return file_path.read_text(encoding=encoding)
            
        except OSError as e:
            raise FileManagerError(f"Failed to read file {path}: {e}")
    
    def copy_file(self, src: Union[str, Path], dst: Union[str, Path]) -> Path:
        """
        Copy a file from source to destination.
        
        Args:
            src: Source file path
            dst: Destination file path
            
        Returns:
            Path: The destination file path
            
        Raises:
            FileManagerError: If file copying fails
        """
        try:
            src_path = self._resolve_path(src)
            dst_path = self._resolve_path(dst)
            
            if not src_path.exists():
                raise FileManagerError(f"Source file not found: {src}")
            
            # Ensure destination directory exists
            self.ensure_directory(dst_path.parent)
            
            # Copy file
            shutil.copy2(src_path, dst_path)
            
            logger.debug(f"Copied file: {src_path} -> {dst_path}")
            return dst_path
            
        except OSError as e:
            raise FileManagerError(f"Failed to copy file {src} to {dst}: {e}")
    
    def move_file(self, src: Union[str, Path], dst: Union[str, Path]) -> Path:
        """
        Move a file from source to destination.
        
        Args:
            src: Source file path
            dst: Destination file path
            
        Returns:
            Path: The destination file path
            
        Raises:
            FileManagerError: If file moving fails
        """
        try:
            src_path = self._resolve_path(src)
            dst_path = self._resolve_path(dst)
            
            if not src_path.exists():
                raise FileManagerError(f"Source file not found: {src}")
            
            # Ensure destination directory exists
            self.ensure_directory(dst_path.parent)
            
            # Move file
            shutil.move(str(src_path), str(dst_path))
            
            logger.debug(f"Moved file: {src_path} -> {dst_path}")
            return dst_path
            
        except OSError as e:
            raise FileManagerError(f"Failed to move file {src} to {dst}: {e}")
    
    def delete_file(self, path: Union[str, Path]) -> bool:
        """
        Delete a file.
        
        Args:
            path: File path to delete
            
        Returns:
            bool: True if file was deleted, False if it didn't exist
            
        Raises:
            FileManagerError: If file deletion fails
        """
        try:
            file_path = self._resolve_path(path)
            
            if not file_path.exists():
                return False
            
            file_path.unlink()
            
            logger.debug(f"Deleted file: {file_path}")
            return True
            
        except OSError as e:
            raise FileManagerError(f"Failed to delete file {path}: {e}")
    
    def delete_directory(self, path: Union[str, Path], recursive: bool = False) -> bool:
        """
        Delete a directory.
        
        Args:
            path: Directory path to delete
            recursive: Whether to delete recursively
            
        Returns:
            bool: True if directory was deleted, False if it didn't exist
            
        Raises:
            FileManagerError: If directory deletion fails
        """
        try:
            dir_path = self._resolve_path(path)
            
            if not dir_path.exists():
                return False
            
            if not dir_path.is_dir():
                raise FileManagerError(f"Path is not a directory: {path}")
            
            if recursive:
                shutil.rmtree(dir_path)
            else:
                dir_path.rmdir()
            
            logger.debug(f"Deleted directory: {dir_path}")
            return True
            
        except OSError as e:
            raise FileManagerError(f"Failed to delete directory {path}: {e}")
    
    def list_files(self, path: Union[str, Path], pattern: str = "*", recursive: bool = False) -> List[Path]:
        """
        List files in a directory.
        
        Args:
            path: Directory path to list
            pattern: File pattern to match
            recursive: Whether to search recursively
            
        Returns:
            List[Path]: List of matching file paths
            
        Raises:
            FileManagerError: If directory listing fails
        """
        try:
            dir_path = self._resolve_path(path)
            
            if not dir_path.exists():
                return []
            
            if not dir_path.is_dir():
                raise FileManagerError(f"Path is not a directory: {path}")
            
            if recursive:
                files = list(dir_path.rglob(pattern))
            else:
                files = list(dir_path.glob(pattern))
            
            # Filter to only files (not directories)
            return [f for f in files if f.is_file()]
            
        except OSError as e:
            raise FileManagerError(f"Failed to list files in {path}: {e}")
    
    def file_exists(self, path: Union[str, Path]) -> bool:
        """
        Check if a file exists.
        
        Args:
            path: File path to check
            
        Returns:
            bool: True if file exists, False otherwise
        """
        try:
            file_path = self._resolve_path(path)
            return file_path.exists() and file_path.is_file()
        except OSError:
            return False
    
    def directory_exists(self, path: Union[str, Path]) -> bool:
        """
        Check if a directory exists.
        
        Args:
            path: Directory path to check
            
        Returns:
            bool: True if directory exists, False otherwise
        """
        try:
            dir_path = self._resolve_path(path)
            return dir_path.exists() and dir_path.is_dir()
        except OSError:
            return False
    
    def get_file_info(self, path: Union[str, Path]) -> Dict[str, Any]:
        """
        Get information about a file.
        
        Args:
            path: File path
            
        Returns:
            Dict: File information including size, modification time, etc.
            
        Raises:
            FileManagerError: If file doesn't exist or info retrieval fails
        """
        try:
            file_path = self._resolve_path(path)
            
            if not file_path.exists():
                raise FileManagerError(f"File not found: {path}")
            
            stat = file_path.stat()
            
            return {
                'path': str(file_path),
                'size': stat.st_size,
                'modified_time': datetime.fromtimestamp(stat.st_mtime),
                'created_time': datetime.fromtimestamp(stat.st_ctime),
                'is_file': file_path.is_file(),
                'is_directory': file_path.is_dir(),
                'permissions': oct(stat.st_mode)[-3:]
            }
            
        except OSError as e:
            raise FileManagerError(f"Failed to get file info for {path}: {e}")
    
    def backup_file(self, path: Union[str, Path], backup_suffix: str = ".bak") -> Optional[Path]:
        """
        Create a backup of a file.
        
        Args:
            path: File path to backup
            backup_suffix: Suffix to add to backup file
            
        Returns:
            Optional[Path]: Backup file path if created, None if original doesn't exist
            
        Raises:
            FileManagerError: If backup creation fails
        """
        try:
            file_path = self._resolve_path(path)
            
            if not file_path.exists():
                return None
            
            backup_path = file_path.with_suffix(file_path.suffix + backup_suffix)
            
            # If backup already exists, add timestamp
            if backup_path.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = file_path.with_suffix(f"{file_path.suffix}.{timestamp}{backup_suffix}")
            
            return self.copy_file(file_path, backup_path)
            
        except Exception as e:
            raise FileManagerError(f"Failed to backup file {path}: {e}")
    
    def _resolve_path(self, path: Union[str, Path]) -> Path:
        """
        Resolve a path relative to the base path.
        
        Args:
            path: Path to resolve
            
        Returns:
            Path: Resolved absolute path
        """
        path_obj = Path(path)
        
        if path_obj.is_absolute():
            return path_obj.resolve()
        else:
            return (self.base_path / path_obj).resolve()