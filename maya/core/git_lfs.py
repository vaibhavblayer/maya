"""
Git LFS (Large File Storage) integration for Maya's Git-based workflow.

This module provides Git LFS support for handling binary files like images,
PDFs, and other large assets efficiently in Maya repositories.
"""

import subprocess
from pathlib import Path
from typing import List, Optional, Set, Dict, Any
import logging
import mimetypes
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class LFSFile:
    """Represents a file tracked by Git LFS."""
    path: Path
    size: int
    oid: str
    pointer_size: int


class GitLFSError(Exception):
    """Base exception for Git LFS operations."""
    pass


class GitLFSNotInstalledError(GitLFSError):
    """Exception when Git LFS is not installed."""
    pass


class GitLFS:
    """
    Git LFS integration for handling large binary files.
    
    Provides automatic detection of binary files, LFS configuration,
    and efficient handling of large assets in Maya repositories.
    """
    
    # Default file extensions that should use LFS
    DEFAULT_LFS_EXTENSIONS = {
        # Images
        '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.tif', '.svg',
        '.webp', '.ico', '.psd', '.ai', '.eps',
        
        # Documents
        '.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx',
        
        # Archives
        '.zip', '.tar', '.gz', '.bz2', '.7z', '.rar',
        
        # Media
        '.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm',
        '.mp3', '.wav', '.flac', '.aac', '.ogg',
        
        # Other binary formats
        '.exe', '.dll', '.so', '.dylib', '.bin', '.dat'
    }
    
    # File size threshold for automatic LFS tracking (in bytes)
    DEFAULT_SIZE_THRESHOLD = 100 * 1024  # 100KB
    
    def __init__(self, repo_path: Path):
        """
        Initialize Git LFS integration.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path).resolve()
        self.git_dir = self.repo_path / ".git"
        self.lfs_extensions = self.DEFAULT_LFS_EXTENSIONS.copy()
        self.size_threshold = self.DEFAULT_SIZE_THRESHOLD
    
    def _run_git_lfs_command(self, args: List[str], check_output: bool = False) -> Optional[str]:
        """
        Run a Git LFS command with proper error handling.
        
        Args:
            args: Git LFS command arguments
            check_output: Whether to return command output
            
        Returns:
            Command output if check_output=True, None otherwise
            
        Raises:
            GitLFSError: For various Git LFS operation failures
        """
        cmd = ["git", "lfs"] + args
        
        try:
            if check_output:
                result = subprocess.run(
                    cmd,
                    cwd=self.repo_path,
                    capture_output=True,
                    text=True,
                    check=True
                )
                return result.stdout.strip()
            else:
                subprocess.run(
                    cmd,
                    cwd=self.repo_path,
                    check=True,
                    capture_output=True
                )
                return None
                
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.decode() if isinstance(e.stderr, bytes) else str(e.stderr)
            
            if "git-lfs" in error_msg and "not found" in error_msg:
                raise GitLFSNotInstalledError("Git LFS is not installed")
            else:
                raise GitLFSError(f"Git LFS command failed: {error_msg}")
        
        except FileNotFoundError:
            raise GitLFSNotInstalledError("Git LFS is not installed or not found in PATH")
    
    def is_lfs_available(self) -> bool:
        """
        Check if Git LFS is available and installed.
        
        Returns:
            True if Git LFS is available
        """
        try:
            self._run_git_lfs_command(["version"], check_output=True)
            return True
        except GitLFSError:
            return False
    
    def is_lfs_initialized(self) -> bool:
        """
        Check if Git LFS is initialized in the repository.
        
        Returns:
            True if Git LFS is initialized
        """
        if not self.is_lfs_available():
            return False
        
        # Check if .gitattributes exists and has LFS rules
        gitattributes_path = self.repo_path / ".gitattributes"
        if gitattributes_path.exists():
            content = gitattributes_path.read_text()
            return "filter=lfs" in content
        
        return False
    
    def initialize_lfs(self) -> None:
        """
        Initialize Git LFS in the repository.
        
        Raises:
            GitLFSNotInstalledError: If Git LFS is not installed
            GitLFSError: If LFS initialization fails
        """
        if not self.is_lfs_available():
            raise GitLFSNotInstalledError("Git LFS is not installed")
        
        logger.info(f"Initializing Git LFS in {self.repo_path}")
        
        # Install LFS hooks
        self._run_git_lfs_command(["install"])
        
        # Track default file types for Maya
        self._setup_default_tracking()
    
    def _setup_default_tracking(self) -> None:
        """Set up default LFS tracking for Maya-specific file types."""
        # Track common binary file extensions
        for ext in self.lfs_extensions:
            self.track_pattern(f"*{ext}")
        
        # Track specific Maya asset directories
        maya_asset_patterns = [
            "*/assets/**",
            "*/images/**",
            "*/figures/**",
            "*/diagrams/**"
        ]
        
        for pattern in maya_asset_patterns:
            self.track_pattern(pattern)
    
    def track_pattern(self, pattern: str) -> None:
        """
        Track a file pattern with Git LFS.
        
        Args:
            pattern: File pattern to track (e.g., "*.png", "assets/**")
            
        Raises:
            GitLFSError: If tracking setup fails
        """
        logger.info(f"Setting up LFS tracking for pattern: {pattern}")
        self._run_git_lfs_command(["track", pattern])
    
    def untrack_pattern(self, pattern: str) -> None:
        """
        Stop tracking a file pattern with Git LFS.
        
        Args:
            pattern: File pattern to stop tracking
            
        Raises:
            GitLFSError: If untracking fails
        """
        logger.info(f"Removing LFS tracking for pattern: {pattern}")
        self._run_git_lfs_command(["untrack", pattern])
    
    def get_tracked_patterns(self) -> List[str]:
        """
        Get list of patterns currently tracked by Git LFS.
        
        Returns:
            List of tracked patterns
            
        Raises:
            GitLFSError: If listing tracked patterns fails
        """
        try:
            output = self._run_git_lfs_command(["track"], check_output=True)
            
            patterns = []
            if output:
                for line in output.split('\n'):
                    line = line.strip()
                    if line and not line.startswith('Listing'):
                        # Extract pattern from output like "*.png (Git LFS)"
                        if '(' in line:
                            pattern = line.split('(')[0].strip()
                            patterns.append(pattern)
            
            return patterns
            
        except GitLFSError:
            return []
    
    def is_file_tracked_by_lfs(self, file_path: Path) -> bool:
        """
        Check if a specific file is tracked by Git LFS.
        
        Args:
            file_path: Path to the file to check
            
        Returns:
            True if file is tracked by LFS
        """
        if not self.is_lfs_initialized():
            return False
        
        try:
            # Use git check-attr to see if file has LFS filter
            result = subprocess.run(
                ["git", "check-attr", "filter", str(file_path)],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            return "filter: lfs" in result.stdout
            
        except subprocess.CalledProcessError:
            return False
    
    def should_use_lfs(self, file_path: Path) -> bool:
        """
        Determine if a file should use Git LFS based on extension and size.
        
        Args:
            file_path: Path to the file to check
            
        Returns:
            True if file should use LFS
        """
        if not file_path.exists():
            return False
        
        # Check file extension
        if file_path.suffix.lower() in self.lfs_extensions:
            return True
        
        # Check file size
        try:
            if file_path.stat().st_size > self.size_threshold:
                return True
        except OSError:
            pass
        
        # Check MIME type for binary files
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type and not mime_type.startswith('text/'):
            return True
        
        return False
    
    def get_lfs_files(self) -> List[LFSFile]:
        """
        Get list of files currently stored in Git LFS.
        
        Returns:
            List of LFSFile objects
            
        Raises:
            GitLFSError: If listing LFS files fails
        """
        if not self.is_lfs_initialized():
            return []
        
        try:
            output = self._run_git_lfs_command(["ls-files", "-l"], check_output=True)
            
            lfs_files = []
            if output:
                for line in output.split('\n'):
                    line = line.strip()
                    if not line:
                        continue
                    
                    # Parse LFS ls-files output
                    # Format: "oid size path"
                    parts = line.split(None, 2)
                    if len(parts) >= 3:
                        oid = parts[0]
                        size = int(parts[1])
                        path = Path(parts[2])
                        
                        # Get pointer file size
                        pointer_size = 0
                        full_path = self.repo_path / path
                        if full_path.exists():
                            try:
                                pointer_size = full_path.stat().st_size
                            except OSError:
                                pass
                        
                        lfs_files.append(LFSFile(
                            path=path,
                            size=size,
                            oid=oid,
                            pointer_size=pointer_size
                        ))
            
            return lfs_files
            
        except GitLFSError:
            return []
    
    def pull_lfs_files(self, patterns: Optional[List[str]] = None) -> None:
        """
        Pull LFS files from remote.
        
        Args:
            patterns: Optional list of patterns to pull (default: all)
            
        Raises:
            GitLFSError: If LFS pull fails
        """
        logger.info("Pulling LFS files from remote")
        
        cmd = ["pull"]
        if patterns:
            cmd.extend(patterns)
        
        self._run_git_lfs_command(cmd)
    
    def push_lfs_files(self, remote: str = "origin") -> None:
        """
        Push LFS files to remote.
        
        Args:
            remote: Remote name to push to
            
        Raises:
            GitLFSError: If LFS push fails
        """
        logger.info(f"Pushing LFS files to remote: {remote}")
        self._run_git_lfs_command(["push", remote])
    
    def migrate_to_lfs(self, patterns: List[str], include_ref: str = "HEAD") -> None:
        """
        Migrate existing files to Git LFS.
        
        Args:
            patterns: File patterns to migrate
            include_ref: Git reference to include in migration
            
        Raises:
            GitLFSError: If migration fails
        """
        logger.info(f"Migrating files to LFS: {patterns}")
        
        cmd = ["migrate", "import", f"--include-ref={include_ref}"]
        for pattern in patterns:
            cmd.extend(["--include", pattern])
        
        self._run_git_lfs_command(cmd)
    
    def get_lfs_status(self) -> Dict[str, Any]:
        """
        Get Git LFS status information.
        
        Returns:
            Dictionary with LFS status information
        """
        status = {
            "available": self.is_lfs_available(),
            "initialized": self.is_lfs_initialized(),
            "tracked_patterns": [],
            "lfs_files_count": 0,
            "total_lfs_size": 0
        }
        
        if status["initialized"]:
            try:
                status["tracked_patterns"] = self.get_tracked_patterns()
                lfs_files = self.get_lfs_files()
                status["lfs_files_count"] = len(lfs_files)
                status["total_lfs_size"] = sum(f.size for f in lfs_files)
            except GitLFSError:
                pass
        
        return status
    
    def configure_lfs_extensions(self, extensions: Set[str]) -> None:
        """
        Configure file extensions that should use LFS.
        
        Args:
            extensions: Set of file extensions (including dots)
        """
        self.lfs_extensions = extensions
    
    def configure_size_threshold(self, threshold: int) -> None:
        """
        Configure file size threshold for automatic LFS tracking.
        
        Args:
            threshold: Size threshold in bytes
        """
        self.size_threshold = threshold
    
    def auto_setup_for_maya(self) -> None:
        """
        Automatically set up Git LFS for Maya repositories with optimal settings.
        
        This method configures LFS for typical Maya use cases including
        mathematical diagrams, problem images, and other binary assets.
        """
        if not self.is_lfs_available():
            logger.warning("Git LFS not available, skipping auto-setup")
            return
        
        if not self.is_lfs_initialized():
            self.initialize_lfs()
        
        # Maya-specific patterns
        maya_patterns = [
            # Problem assets
            "canonical/*/assets/**",
            "derived/*/assets/**", 
            "variants/*/assets/**",
            
            # Common image formats in problem directories
            "canonical/*/*.png",
            "canonical/*/*.jpg", 
            "canonical/*/*.jpeg",
            "canonical/*/*.pdf",
            "derived/*/*.png",
            "derived/*/*.jpg",
            "derived/*/*.jpeg", 
            "derived/*/*.pdf",
            "variants/*/*.png",
            "variants/*/*.jpg",
            "variants/*/*.jpeg",
            "variants/*/*.pdf"
        ]
        
        for pattern in maya_patterns:
            try:
                self.track_pattern(pattern)
            except GitLFSError as e:
                logger.warning(f"Could not track pattern {pattern}: {e}")
        
        logger.info("Git LFS auto-setup completed for Maya repository")