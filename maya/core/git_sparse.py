"""
Git sparse checkout integration for Maya's Git-based workflow.

This module provides sparse checkout functionality to handle large repositories
efficiently by only checking out specific directories or file patterns.
"""

import subprocess
from pathlib import Path
from typing import List, Optional, Set, Dict, Any
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SparseCheckoutConfig:
    """Configuration for sparse checkout patterns."""
    patterns: List[str]
    cone_mode: bool = True
    enabled: bool = False


class GitSparseError(Exception):
    """Base exception for Git sparse checkout operations."""
    pass


class GitSparse:
    """
    Git sparse checkout integration for handling large repositories.
    
    Provides functionality to selectively checkout only needed parts of
    large Maya repositories, improving performance and reducing disk usage.
    """
    
    # Default sparse checkout patterns for Maya repositories
    DEFAULT_MAYA_PATTERNS = [
        # Always include configuration and metadata
        ".maya/",
        ".gitattributes",
        ".gitignore", 
        "README.md",
        "manifest.json",
        
        # Include canonical problems by default
        "canonical/",
        
        # Exclude large derived/variant directories by default
        "!derived/",
        "!variants/"
    ]
    
    def __init__(self, repo_path: Path):
        """
        Initialize Git sparse checkout integration.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path).resolve()
        self.git_dir = self.repo_path / ".git"
        self.sparse_checkout_file = self.git_dir / "info" / "sparse-checkout"
    
    def _run_git_command(self, args: List[str], check_output: bool = False) -> Optional[str]:
        """
        Run a Git command with proper error handling.
        
        Args:
            args: Git command arguments
            check_output: Whether to return command output
            
        Returns:
            Command output if check_output=True, None otherwise
            
        Raises:
            GitSparseError: For various Git operation failures
        """
        cmd = ["git"] + args
        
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
            raise GitSparseError(f"Git sparse checkout command failed: {error_msg}")
        
        except FileNotFoundError:
            raise GitSparseError("Git is not installed or not found in PATH")
    
    def is_sparse_checkout_available(self) -> bool:
        """
        Check if Git sparse checkout is available (Git 2.25+).
        
        Returns:
            True if sparse checkout is available
        """
        try:
            # Check Git version
            version_output = self._run_git_command(["--version"], check_output=True)
            if version_output:
                # Extract version number
                import re
                version_match = re.search(r'git version (\d+)\.(\d+)', version_output)
                if version_match:
                    major, minor = int(version_match.group(1)), int(version_match.group(2))
                    # Sparse checkout was significantly improved in Git 2.25
                    return major > 2 or (major == 2 and minor >= 25)
            
            return False
            
        except GitSparseError:
            return False
    
    def is_sparse_checkout_enabled(self) -> bool:
        """
        Check if sparse checkout is currently enabled.
        
        Returns:
            True if sparse checkout is enabled
        """
        try:
            output = self._run_git_command(["config", "core.sparseCheckout"], check_output=True)
            return output.lower() == "true"
        except GitSparseError:
            return False
    
    def enable_sparse_checkout(self, cone_mode: bool = True) -> None:
        """
        Enable sparse checkout for the repository.
        
        Args:
            cone_mode: Whether to use cone mode (recommended for performance)
            
        Raises:
            GitSparseError: If enabling sparse checkout fails
        """
        if not self.is_sparse_checkout_available():
            raise GitSparseError("Git sparse checkout not available (requires Git 2.25+)")
        
        logger.info("Enabling Git sparse checkout")
        
        # Enable sparse checkout
        self._run_git_command(["config", "core.sparseCheckout", "true"])
        
        # Enable cone mode if requested (better performance)
        if cone_mode:
            self._run_git_command(["config", "core.sparseCheckoutCone", "true"])
        
        # Initialize with default Maya patterns
        self.set_sparse_patterns(self.DEFAULT_MAYA_PATTERNS, cone_mode=cone_mode)
    
    def disable_sparse_checkout(self) -> None:
        """
        Disable sparse checkout and checkout all files.
        
        Raises:
            GitSparseError: If disabling sparse checkout fails
        """
        logger.info("Disabling Git sparse checkout")
        
        # Disable sparse checkout
        self._run_git_command(["config", "core.sparseCheckout", "false"])
        self._run_git_command(["config", "--unset", "core.sparseCheckoutCone"])
        
        # Remove sparse-checkout file
        if self.sparse_checkout_file.exists():
            self.sparse_checkout_file.unlink()
        
        # Checkout all files
        self._run_git_command(["read-tree", "-m", "-u", "HEAD"])
    
    def set_sparse_patterns(self, patterns: List[str], cone_mode: bool = True) -> None:
        """
        Set sparse checkout patterns.
        
        Args:
            patterns: List of patterns to include/exclude
            cone_mode: Whether to use cone mode patterns
            
        Raises:
            GitSparseError: If setting patterns fails
        """
        if not self.is_sparse_checkout_enabled():
            raise GitSparseError("Sparse checkout is not enabled")
        
        logger.info(f"Setting sparse checkout patterns: {patterns}")
        
        # Ensure the info directory exists
        info_dir = self.git_dir / "info"
        info_dir.mkdir(exist_ok=True)
        
        if cone_mode:
            # Use git sparse-checkout set command for cone mode
            self._run_git_command(["sparse-checkout", "set"] + patterns)
        else:
            # Write patterns directly to sparse-checkout file
            with open(self.sparse_checkout_file, 'w') as f:
                for pattern in patterns:
                    f.write(f"{pattern}\n")
            
            # Apply the sparse checkout
            self._run_git_command(["read-tree", "-m", "-u", "HEAD"])
    
    def add_sparse_patterns(self, patterns: List[str]) -> None:
        """
        Add patterns to existing sparse checkout configuration.
        
        Args:
            patterns: Patterns to add
            
        Raises:
            GitSparseError: If adding patterns fails
        """
        current_patterns = self.get_sparse_patterns()
        new_patterns = list(set(current_patterns + patterns))
        self.set_sparse_patterns(new_patterns)
    
    def remove_sparse_patterns(self, patterns: List[str]) -> None:
        """
        Remove patterns from sparse checkout configuration.
        
        Args:
            patterns: Patterns to remove
            
        Raises:
            GitSparseError: If removing patterns fails
        """
        current_patterns = self.get_sparse_patterns()
        new_patterns = [p for p in current_patterns if p not in patterns]
        self.set_sparse_patterns(new_patterns)
    
    def get_sparse_patterns(self) -> List[str]:
        """
        Get current sparse checkout patterns.
        
        Returns:
            List of current patterns
        """
        if not self.is_sparse_checkout_enabled():
            return []
        
        try:
            # Try using git sparse-checkout list first (cone mode)
            output = self._run_git_command(["sparse-checkout", "list"], check_output=True)
            if output:
                return [line.strip() for line in output.split('\n') if line.strip()]
        except GitSparseError:
            pass
        
        # Fall back to reading sparse-checkout file directly
        if self.sparse_checkout_file.exists():
            with open(self.sparse_checkout_file, 'r') as f:
                return [line.strip() for line in f if line.strip()]
        
        return []
    
    def get_sparse_status(self) -> Dict[str, Any]:
        """
        Get sparse checkout status information.
        
        Returns:
            Dictionary with sparse checkout status
        """
        return {
            "available": self.is_sparse_checkout_available(),
            "enabled": self.is_sparse_checkout_enabled(),
            "cone_mode": self._is_cone_mode_enabled(),
            "patterns": self.get_sparse_patterns(),
            "checked_out_files": self._get_checked_out_file_count()
        }
    
    def _is_cone_mode_enabled(self) -> bool:
        """Check if cone mode is enabled."""
        try:
            output = self._run_git_command(["config", "core.sparseCheckoutCone"], check_output=True)
            return output.lower() == "true"
        except GitSparseError:
            return False
    
    def _get_checked_out_file_count(self) -> int:
        """Get count of currently checked out files."""
        try:
            output = self._run_git_command(["ls-files"], check_output=True)
            if output:
                return len([line for line in output.split('\n') if line.strip()])
            return 0
        except GitSparseError:
            return 0
    
    def setup_maya_sparse_checkout(self, include_derived: bool = False, include_variants: bool = False) -> None:
        """
        Set up sparse checkout optimized for Maya repositories.
        
        Args:
            include_derived: Whether to include derived problems
            include_variants: Whether to include variant problems
            
        Raises:
            GitSparseError: If setup fails
        """
        if not self.is_sparse_checkout_available():
            logger.warning("Git sparse checkout not available, skipping setup")
            return
        
        patterns = self.DEFAULT_MAYA_PATTERNS.copy()
        
        # Remove exclusion patterns and add inclusion patterns based on options
        if include_derived:
            patterns = [p for p in patterns if p != "!derived/"]
            patterns.append("derived/")
        
        if include_variants:
            patterns = [p for p in patterns if p != "!variants/"]
            patterns.append("variants/")
        
        # Enable sparse checkout if not already enabled
        if not self.is_sparse_checkout_enabled():
            self.enable_sparse_checkout(cone_mode=True)
        else:
            self.set_sparse_patterns(patterns, cone_mode=True)
        
        logger.info(f"Maya sparse checkout configured with patterns: {patterns}")
    
    def checkout_specific_problems(self, problem_ids: List[str], problem_types: Optional[List[str]] = None) -> None:
        """
        Checkout only specific problems and their related files.
        
        Args:
            problem_ids: List of problem IDs to checkout
            problem_types: Optional list of problem types ('canonical', 'derived', 'variants')
            
        Raises:
            GitSparseError: If checkout fails
        """
        if not problem_types:
            problem_types = ['canonical', 'derived', 'variants']
        
        patterns = [
            # Always include basic configuration
            ".maya/",
            ".gitattributes",
            ".gitignore",
            "README.md",
            "manifest.json"
        ]
        
        # Add patterns for specific problems
        for problem_id in problem_ids:
            for problem_type in problem_types:
                if problem_type == 'canonical':
                    patterns.append(f"canonical/{problem_id}/")
                elif problem_type == 'derived':
                    patterns.append(f"derived/{problem_id}_*/")
                elif problem_type == 'variants':
                    patterns.append(f"variants/{problem_id}_*/")
        
        self.set_sparse_patterns(patterns, cone_mode=True)
        logger.info(f"Checked out specific problems: {problem_ids}")
    
    def expand_checkout_to_include(self, additional_patterns: List[str]) -> None:
        """
        Expand current sparse checkout to include additional patterns.
        
        Args:
            additional_patterns: Patterns to add to checkout
        """
        self.add_sparse_patterns(additional_patterns)
        logger.info(f"Expanded checkout to include: {additional_patterns}")
    
    def optimize_for_workflow(self, workflow_type: str) -> None:
        """
        Optimize sparse checkout for specific Maya workflows.
        
        Args:
            workflow_type: Type of workflow ('content-creation', 'review', 'development')
        """
        base_patterns = [
            ".maya/",
            ".gitattributes", 
            ".gitignore",
            "README.md",
            "manifest.json"
        ]
        
        if workflow_type == 'content-creation':
            # Content creators need canonical problems and templates
            patterns = base_patterns + [
                "canonical/",
                ".maya/templates/"
            ]
        elif workflow_type == 'review':
            # Reviewers need to see all problem types
            patterns = base_patterns + [
                "canonical/",
                "derived/",
                "variants/"
            ]
        elif workflow_type == 'development':
            # Developers need minimal checkout for testing
            patterns = base_patterns + [
                "canonical/*/metadata.yaml",  # Just metadata for testing
                "!canonical/*/assets/",       # Exclude large assets
                "!canonical/*/images/"
            ]
        else:
            raise GitSparseError(f"Unknown workflow type: {workflow_type}")
        
        self.set_sparse_patterns(patterns, cone_mode=True)
        logger.info(f"Optimized sparse checkout for {workflow_type} workflow")
    
    def get_checkout_size_estimate(self) -> Dict[str, int]:
        """
        Estimate the size impact of current sparse checkout configuration.
        
        Returns:
            Dictionary with size estimates in bytes
        """
        try:
            # Get total repository size
            total_output = self._run_git_command(["count-objects", "-v"], check_output=True)
            total_size = 0
            if total_output:
                for line in total_output.split('\n'):
                    if line.startswith('size-pack'):
                        total_size = int(line.split()[1]) * 1024  # Convert KB to bytes
                        break
            
            # Get current working tree size
            current_output = self._run_git_command(["ls-files", "-s"], check_output=True)
            current_size = 0
            if current_output:
                for line in current_output.split('\n'):
                    if line.strip():
                        parts = line.split()
                        if len(parts) >= 2:
                            current_size += int(parts[1])
            
            return {
                "total_repository_size": total_size,
                "current_checkout_size": current_size,
                "size_reduction_bytes": total_size - current_size,
                "size_reduction_percent": ((total_size - current_size) / total_size * 100) if total_size > 0 else 0
            }
            
        except (GitSparseError, ValueError, IndexError):
            return {
                "total_repository_size": 0,
                "current_checkout_size": 0,
                "size_reduction_bytes": 0,
                "size_reduction_percent": 0
            }