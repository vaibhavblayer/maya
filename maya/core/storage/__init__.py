"""
Storage module for Maya - Data layer abstraction.

This module provides abstract interfaces and concrete implementations
for problem storage backends, with Git as the primary implementation.
"""

# Core storage interfaces
from .repository_interface import (
    RepositoryInterface, 
    StorageError, 
    ProblemNotFoundError, 
    ValidationError,
    RepositoryError
)
from .git_repository import GitRepository
from .file_manager import FileManager, FileManagerError

# Storage utilities
from .cache_manager import CacheManager, CacheError
from .validation import StorageValidator

# Git-related modules (existing functionality)
from .git_integration import GitRepository as BaseGitRepository, GitError, GitStatus, GitCommit
from .git_directory import GitDirectoryManager, GitDirectoryUtils
from .git_problem_repository import GitProblemRepository, GitProblemNotFoundError
from .git_schemas import (
    CanonicalProblemMetadata,
    ParentRelationshipMetadata, 
    GitProblemSchema,
    ProblemStatus,
    RelationshipType,
    VariantStrategy
)

# Performance and optimization
from .git_performance import GitPerformanceOptimizer, PerformanceMetrics, GitPerformanceError
from .git_cache import GitProblemCache, LRUCache
from .git_search import GitSearchIndex, SearchResult, GitSearchError
from .git_lfs import GitLFS, GitLFSError
from .git_sparse import GitSparse, GitSparseError

# Future enhancement: Database sync infrastructure
from .git_database_extractor import (
    GitDatabaseExtractor,
    YAMLMetadataParser,
    LaTeXContentExtractor,
    RelationshipDetector,
    GitCommitTracker,
    ExtractionResult,
    ProblemExtractionData,
    ExtractionEventType
)
from .git_database_sync import (
    GitDatabaseSyncEngine,
    GitHookManager,
    IncrementalSyncEngine,
    ConflictResolver,
    ManualSyncCommands,
    SyncOperation,
    SyncConflict,
    SyncMode,
    SyncStatus
)

__all__ = [
    # Core interfaces
    'RepositoryInterface',
    'GitRepository', 
    'FileManager',
    'CacheManager',
    'StorageValidator',
    
    # Exceptions
    'StorageError',
    'ProblemNotFoundError',
    'ValidationError', 
    'RepositoryError',
    'FileManagerError',
    'CacheError',
    
    # Git functionality
    'BaseGitRepository',
    'GitError',
    'GitStatus',
    'GitCommit',
    'GitDirectoryManager',
    'GitDirectoryUtils',
    'GitProblemRepository',
    'GitProblemNotFoundError',
    
    # Git schemas
    'CanonicalProblemMetadata',
    'ParentRelationshipMetadata',
    'GitProblemSchema',
    'ProblemStatus',
    'RelationshipType',
    'VariantStrategy',
    
    # Performance and optimization
    'GitPerformanceOptimizer',
    'PerformanceMetrics',
    'GitPerformanceError',
    'GitProblemCache',
    'LRUCache',
    'GitSearchIndex',
    'SearchResult',
    'GitSearchError',
    'GitLFS',
    'GitLFSError',
    'GitSparse',
    'GitSparseError',
    
    # Future enhancement: Database sync infrastructure
    'GitDatabaseExtractor',
    'YAMLMetadataParser',
    'LaTeXContentExtractor',
    'RelationshipDetector',
    'GitCommitTracker',
    'ExtractionResult',
    'ProblemExtractionData',
    'ExtractionEventType',
    'GitDatabaseSyncEngine',
    'GitHookManager',
    'IncrementalSyncEngine',
    'ConflictResolver',
    'ManualSyncCommands',
    'SyncOperation',
    'SyncConflict',
    'SyncMode',
    'SyncStatus'
]