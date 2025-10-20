"""
Database Schema Design for Git Data Extraction

This module defines comprehensive database schemas for extracting and storing
Git repository data in an optional database layer for performance optimization.

Key Design Principles:
1. Normalized schema design for efficient storage and queries
2. Optimized indexes for common query patterns
3. Full-text search capabilities for LaTeX content
4. Relationship tracking with graph traversal support
5. Analytics pre-computation and caching tables
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Union
from enum import Enum
from datetime import datetime
from pathlib import Path
import json


class DatabaseEngine(Enum):
    """Supported database engines with schema variations."""
    SQLITE = "sqlite"
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    MONGODB = "mongodb"


class IndexType(Enum):
    """Types of database indexes."""
    PRIMARY = "primary"
    UNIQUE = "unique"
    INDEX = "index"
    FULLTEXT = "fulltext"
    COMPOSITE = "composite"
    PARTIAL = "partial"


@dataclass
class ColumnDefinition:
    """Definition of a database column."""
    name: str
    data_type: str
    nullable: bool = True
    default: Optional[Any] = None
    primary_key: bool = False
    foreign_key: Optional[str] = None
    unique: bool = False
    description: str = ""


@dataclass
class IndexDefinition:
    """Definition of a database index."""
    name: str
    columns: List[str]
    index_type: IndexType
    unique: bool = False
    partial_condition: Optional[str] = None
    description: str = ""


@dataclass
class TableDefinition:
    """Definition of a database table."""
    name: str
    columns: List[ColumnDefinition]
    indexes: List[IndexDefinition] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    description: str = ""
    
    def get_create_sql(self, engine: DatabaseEngine) -> str:
        """Generate CREATE TABLE SQL for the specified engine."""
        if engine == DatabaseEngine.SQLITE:
            return self._generate_sqlite_sql()
        elif engine == DatabaseEngine.POSTGRESQL:
            return self._generate_postgresql_sql()
        elif engine == DatabaseEngine.MYSQL:
            return self._generate_mysql_sql()
        else:
            raise ValueError(f"Unsupported database engine: {engine}")
    
    def _generate_sqlite_sql(self) -> str:
        """Generate SQLite CREATE TABLE statement."""
        column_defs = []
        
        for col in self.columns:
            col_def = f"{col.name} {col.data_type}"
            
            if col.primary_key:
                col_def += " PRIMARY KEY"
            
            if not col.nullable:
                col_def += " NOT NULL"
            
            if col.default is not None:
                if isinstance(col.default, str):
                    col_def += f" DEFAULT '{col.default}'"
                else:
                    col_def += f" DEFAULT {col.default}"
            
            if col.unique:
                col_def += " UNIQUE"
            
            column_defs.append(col_def)
        
        # Add foreign key constraints
        for col in self.columns:
            if col.foreign_key:
                column_defs.append(f"FOREIGN KEY ({col.name}) REFERENCES {col.foreign_key}")
        
        # Add custom constraints
        column_defs.extend(self.constraints)
        
        sql = f"CREATE TABLE {self.name} (\n"
        sql += ",\n".join(f"  {col_def}" for col_def in column_defs)
        sql += "\n);"
        
        return sql
    
    def _generate_postgresql_sql(self) -> str:
        """Generate PostgreSQL CREATE TABLE statement."""
        # Similar to SQLite but with PostgreSQL-specific syntax
        return self._generate_sqlite_sql().replace("TEXT", "VARCHAR(255)")
    
    def _generate_mysql_sql(self) -> str:
        """Generate MySQL CREATE TABLE statement."""
        # Similar to SQLite but with MySQL-specific syntax
        return self._generate_sqlite_sql().replace("TEXT", "VARCHAR(255)")


class DatabaseSchemaDesign:
    """
    Complete database schema design for Maya Git data extraction.
    
    This class defines all tables, indexes, and relationships needed
    to efficiently store and query Git repository data.
    """
    
    def __init__(self):
        self.tables = {}
        self._define_core_tables()
        self._define_content_tables()
        self._define_relationship_tables()
        self._define_analytics_tables()
        self._define_sync_tables()
    
    def _define_core_tables(self) -> None:
        """Define core problem metadata tables."""
        
        # Problem Metadata Table
        self.tables['problem_metadata'] = TableDefinition(
            name="problem_metadata",
            description="Core problem metadata extracted from YAML files",
            columns=[
                ColumnDefinition("problem_id", "VARCHAR(255)", primary_key=True, 
                               description="Unique problem identifier"),
                ColumnDefinition("problem_type", "VARCHAR(50)", nullable=False,
                               description="Type: canonical, derived, variant"),
                ColumnDefinition("subject", "VARCHAR(100)", nullable=False,
                               description="Subject area (physics, mathematics, etc.)"),
                ColumnDefinition("chapter", "VARCHAR(255)",
                               description="Chapter or topic area"),
                ColumnDefinition("difficulty", "INTEGER",
                               description="Difficulty level (1-5)"),
                ColumnDefinition("status", "VARCHAR(50)", default="'draft'",
                               description="Problem status (draft, review, approved)"),
                
                # Timestamps
                ColumnDefinition("created_at", "TIMESTAMP", nullable=False,
                               description="Problem creation timestamp"),
                ColumnDefinition("updated_at", "TIMESTAMP", nullable=False,
                               description="Last update timestamp"),
                ColumnDefinition("git_commit_hash", "VARCHAR(40)", nullable=False,
                               description="Git commit hash of last update"),
                
                # Content hashes for change detection
                ColumnDefinition("metadata_hash", "VARCHAR(64)", nullable=False,
                               description="SHA-256 hash of metadata content"),
                ColumnDefinition("latex_content_hash", "VARCHAR(64)",
                               description="SHA-256 hash of LaTeX content"),
                
                # File system information
                ColumnDefinition("file_path", "TEXT", nullable=False,
                               description="Relative path to problem directory"),
                ColumnDefinition("source_file", "TEXT",
                               description="Original source file if ingested"),
                
                # Searchable JSON fields
                ColumnDefinition("topics_json", "TEXT",
                               description="JSON array of topics"),
                ColumnDefinition("tags_json", "TEXT",
                               description="JSON array of tags"),
                ColumnDefinition("metadata_json", "TEXT",
                               description="Complete metadata as JSON"),
            ],
            indexes=[
                IndexDefinition("idx_problem_type_status", ["problem_type", "status"], IndexType.INDEX,
                              description="Index for filtering by type and status"),
                IndexDefinition("idx_subject_difficulty", ["subject", "difficulty"], IndexType.INDEX,
                              description="Index for subject and difficulty queries"),
                IndexDefinition("idx_git_commit", ["git_commit_hash"], IndexType.INDEX,
                              description="Index for Git commit tracking"),
                IndexDefinition("idx_updated_at", ["updated_at"], IndexType.INDEX,
                              description="Index for temporal queries"),
                IndexDefinition("idx_metadata_hash", ["metadata_hash"], IndexType.INDEX,
                              description="Index for change detection"),
            ]
        )
        
        # Problem Topics Table (normalized)
        self.tables['problem_topics'] = TableDefinition(
            name="problem_topics",
            description="Normalized problem topics for efficient querying",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("problem_id", "VARCHAR(255)", nullable=False,
                               foreign_key="problem_metadata(problem_id)",
                               description="Reference to problem"),
                ColumnDefinition("topic", "VARCHAR(255)", nullable=False,
                               description="Topic name"),
                ColumnDefinition("topic_category", "VARCHAR(100)",
                               description="Topic category or hierarchy"),
            ],
            indexes=[
                IndexDefinition("idx_problem_topics", ["problem_id"], IndexType.INDEX,
                              description="Index for problem topic lookups"),
                IndexDefinition("idx_topic_search", ["topic"], IndexType.INDEX,
                              description="Index for topic-based searches"),
                IndexDefinition("idx_topic_category", ["topic_category"], IndexType.INDEX,
                              description="Index for topic category queries"),
            ]
        )
        
        # Problem Tags Table (normalized)
        self.tables['problem_tags'] = TableDefinition(
            name="problem_tags",
            description="Normalized problem tags for efficient querying",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("problem_id", "VARCHAR(255)", nullable=False,
                               foreign_key="problem_metadata(problem_id)",
                               description="Reference to problem"),
                ColumnDefinition("tag", "VARCHAR(100)", nullable=False,
                               description="Tag name"),
                ColumnDefinition("tag_type", "VARCHAR(50)",
                               description="Tag type (conceptual, computational, etc.)"),
            ],
            indexes=[
                IndexDefinition("idx_problem_tags", ["problem_id"], IndexType.INDEX,
                              description="Index for problem tag lookups"),
                IndexDefinition("idx_tag_search", ["tag"], IndexType.INDEX,
                              description="Index for tag-based searches"),
                IndexDefinition("idx_tag_type", ["tag_type"], IndexType.INDEX,
                              description="Index for tag type queries"),
            ]
        )
    
    def _define_content_tables(self) -> None:
        """Define LaTeX content and full-text search tables."""
        
        # LaTeX Content Table
        self.tables['latex_content'] = TableDefinition(
            name="latex_content",
            description="LaTeX content with full-text search capabilities",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("problem_id", "VARCHAR(255)", nullable=False,
                               foreign_key="problem_metadata(problem_id)",
                               description="Reference to problem"),
                ColumnDefinition("content_type", "VARCHAR(50)", nullable=False,
                               description="Content type: problem, solution"),
                
                # Content fields
                ColumnDefinition("raw_latex", "TEXT", nullable=False,
                               description="Original LaTeX content"),
                ColumnDefinition("parsed_text", "TEXT",
                               description="LaTeX parsed to plain text for search"),
                ColumnDefinition("math_expressions", "TEXT",
                               description="JSON array of mathematical expressions"),
                
                # Content analysis
                ColumnDefinition("word_count", "INTEGER",
                               description="Word count of content"),
                ColumnDefinition("complexity_score", "REAL",
                               description="Content complexity score (0-1)"),
                ColumnDefinition("readability_score", "REAL",
                               description="Content readability score (0-1)"),
                ColumnDefinition("math_complexity", "REAL",
                               description="Mathematical complexity score (0-1)"),
                
                # Change tracking
                ColumnDefinition("content_hash", "VARCHAR(64)", nullable=False,
                               description="SHA-256 hash of content"),
                ColumnDefinition("git_commit_hash", "VARCHAR(40)", nullable=False,
                               description="Git commit hash of last update"),
                ColumnDefinition("updated_at", "TIMESTAMP", nullable=False,
                               description="Last update timestamp"),
            ],
            indexes=[
                IndexDefinition("idx_problem_content", ["problem_id", "content_type"], IndexType.INDEX,
                              description="Index for problem content lookups"),
                IndexDefinition("idx_content_hash", ["content_hash"], IndexType.INDEX,
                              description="Index for change detection"),
                IndexDefinition("idx_complexity", ["complexity_score", "readability_score"], IndexType.INDEX,
                              description="Index for complexity-based queries"),
                IndexDefinition("idx_fulltext_search", ["parsed_text"], IndexType.FULLTEXT,
                              description="Full-text search index"),
            ]
        )
        
        # Mathematical Expressions Table
        self.tables['math_expressions'] = TableDefinition(
            name="math_expressions",
            description="Extracted mathematical expressions for specialized search",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("problem_id", "VARCHAR(255)", nullable=False,
                               foreign_key="problem_metadata(problem_id)",
                               description="Reference to problem"),
                ColumnDefinition("content_type", "VARCHAR(50)", nullable=False,
                               description="Content type: problem, solution"),
                
                # Expression data
                ColumnDefinition("expression_latex", "TEXT", nullable=False,
                               description="LaTeX representation of expression"),
                ColumnDefinition("expression_text", "TEXT",
                               description="Text representation of expression"),
                ColumnDefinition("expression_type", "VARCHAR(100)",
                               description="Type of expression (equation, formula, etc.)"),
                ColumnDefinition("variables", "TEXT",
                               description="JSON array of variables in expression"),
                ColumnDefinition("constants", "TEXT",
                               description="JSON array of constants in expression"),
                
                # Position and context
                ColumnDefinition("position_in_content", "INTEGER",
                               description="Position of expression in content"),
                ColumnDefinition("context_before", "TEXT",
                               description="Text context before expression"),
                ColumnDefinition("context_after", "TEXT",
                               description="Text context after expression"),
            ],
            indexes=[
                IndexDefinition("idx_problem_expressions", ["problem_id"], IndexType.INDEX,
                              description="Index for problem expression lookups"),
                IndexDefinition("idx_expression_type", ["expression_type"], IndexType.INDEX,
                              description="Index for expression type queries"),
                IndexDefinition("idx_expression_search", ["expression_text"], IndexType.FULLTEXT,
                              description="Full-text search on expressions"),
            ]
        )
        
        # Content Assets Table
        self.tables['content_assets'] = TableDefinition(
            name="content_assets",
            description="Images, diagrams, and other assets referenced in content",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("problem_id", "VARCHAR(255)", nullable=False,
                               foreign_key="problem_metadata(problem_id)",
                               description="Reference to problem"),
                
                # Asset information
                ColumnDefinition("asset_path", "TEXT", nullable=False,
                               description="Relative path to asset file"),
                ColumnDefinition("asset_type", "VARCHAR(50)", nullable=False,
                               description="Asset type: image, diagram, data"),
                ColumnDefinition("asset_format", "VARCHAR(20)",
                               description="File format: png, jpg, svg, etc."),
                ColumnDefinition("file_size_bytes", "INTEGER",
                               description="File size in bytes"),
                
                # Asset metadata
                ColumnDefinition("alt_text", "TEXT",
                               description="Alternative text description"),
                ColumnDefinition("caption", "TEXT",
                               description="Asset caption or description"),
                ColumnDefinition("usage_context", "TEXT",
                               description="Context where asset is used"),
                
                # Change tracking
                ColumnDefinition("file_hash", "VARCHAR(64)", nullable=False,
                               description="SHA-256 hash of asset file"),
                ColumnDefinition("git_commit_hash", "VARCHAR(40)", nullable=False,
                               description="Git commit hash of last update"),
                ColumnDefinition("updated_at", "TIMESTAMP", nullable=False,
                               description="Last update timestamp"),
            ],
            indexes=[
                IndexDefinition("idx_problem_assets", ["problem_id"], IndexType.INDEX,
                              description="Index for problem asset lookups"),
                IndexDefinition("idx_asset_type", ["asset_type"], IndexType.INDEX,
                              description="Index for asset type queries"),
                IndexDefinition("idx_file_hash", ["file_hash"], IndexType.INDEX,
                              description="Index for asset change detection"),
            ]
        )
    
    def _define_relationship_tables(self) -> None:
        """Define problem relationship and hierarchy tables."""
        
        # Problem Relationships Table
        self.tables['problem_relationships'] = TableDefinition(
            name="problem_relationships",
            description="Problem hierarchies and dependencies with graph traversal support",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                
                # Relationship fields
                ColumnDefinition("parent_id", "VARCHAR(255)", nullable=False,
                               foreign_key="problem_metadata(problem_id)",
                               description="Parent problem ID"),
                ColumnDefinition("child_id", "VARCHAR(255)", nullable=False,
                               foreign_key="problem_metadata(problem_id)",
                               description="Child problem ID"),
                ColumnDefinition("relationship_type", "VARCHAR(50)", nullable=False,
                               description="Relationship type: derived, variant"),
                
                # Relationship metadata
                ColumnDefinition("derivation_strategy", "VARCHAR(100)",
                               description="Strategy used for derived problems"),
                ColumnDefinition("variant_strategy", "VARCHAR(100)",
                               description="Strategy used for variant problems"),
                ColumnDefinition("generation_model", "VARCHAR(100)",
                               description="AI model used for generation"),
                ColumnDefinition("generation_parameters", "TEXT",
                               description="JSON of generation parameters"),
                
                # Hierarchy information
                ColumnDefinition("depth_level", "INTEGER", nullable=False,
                               description="Distance from root canonical problem"),
                ColumnDefinition("path_to_root", "TEXT",
                               description="JSON array of IDs from root to this problem"),
                ColumnDefinition("is_leaf", "BOOLEAN", default=True,
                               description="Whether this is a leaf node"),
                
                # Quality metrics
                ColumnDefinition("similarity_score", "REAL",
                               description="Similarity score to parent (0-1)"),
                ColumnDefinition("quality_score", "REAL",
                               description="Generated content quality score (0-1)"),
                
                # Change tracking
                ColumnDefinition("created_at", "TIMESTAMP", nullable=False,
                               description="Relationship creation timestamp"),
                ColumnDefinition("git_commit_hash", "VARCHAR(40)", nullable=False,
                               description="Git commit hash when created"),
            ],
            indexes=[
                IndexDefinition("idx_parent_relationships", ["parent_id"], IndexType.INDEX,
                              description="Index for parent relationship lookups"),
                IndexDefinition("idx_child_relationships", ["child_id"], IndexType.INDEX,
                              description="Index for child relationship lookups"),
                IndexDefinition("idx_relationship_type", ["relationship_type", "depth_level"], IndexType.INDEX,
                              description="Index for relationship type and depth queries"),
                IndexDefinition("idx_generation_model", ["generation_model"], IndexType.INDEX,
                              description="Index for generation model queries"),
                IndexDefinition("idx_quality_scores", ["similarity_score", "quality_score"], IndexType.INDEX,
                              description="Index for quality-based queries"),
            ],
            constraints=[
                "UNIQUE(parent_id, child_id)",  # Prevent duplicate relationships
                "CHECK(parent_id != child_id)",  # Prevent self-relationships
            ]
        )
        
        # Relationship Graph Cache Table
        self.tables['relationship_graph_cache'] = TableDefinition(
            name="relationship_graph_cache",
            description="Pre-computed relationship graphs for fast traversal",
            columns=[
                ColumnDefinition("cache_key", "VARCHAR(255)", primary_key=True,
                               description="Cache key (problem_id + depth + direction)"),
                ColumnDefinition("root_problem_id", "VARCHAR(255)", nullable=False,
                               foreign_key="problem_metadata(problem_id)",
                               description="Root problem for graph traversal"),
                ColumnDefinition("max_depth", "INTEGER", nullable=False,
                               description="Maximum depth of cached graph"),
                ColumnDefinition("direction", "VARCHAR(20)", nullable=False,
                               description="Traversal direction: up, down, both"),
                
                # Cached graph data
                ColumnDefinition("graph_json", "TEXT", nullable=False,
                               description="JSON representation of relationship graph"),
                ColumnDefinition("node_count", "INTEGER", nullable=False,
                               description="Number of nodes in cached graph"),
                ColumnDefinition("edge_count", "INTEGER", nullable=False,
                               description="Number of edges in cached graph"),
                
                # Cache metadata
                ColumnDefinition("computation_time_ms", "INTEGER",
                               description="Time taken to compute graph (ms)"),
                ColumnDefinition("git_commit_hash", "VARCHAR(40)", nullable=False,
                               description="Git state when graph was computed"),
                ColumnDefinition("created_at", "TIMESTAMP", nullable=False,
                               description="Cache creation timestamp"),
                ColumnDefinition("expires_at", "TIMESTAMP",
                               description="Cache expiration timestamp"),
                ColumnDefinition("hit_count", "INTEGER", default=0,
                               description="Number of times cache was accessed"),
                ColumnDefinition("last_accessed", "TIMESTAMP",
                               description="Last cache access timestamp"),
            ],
            indexes=[
                IndexDefinition("idx_root_problem_graph", ["root_problem_id", "max_depth"], IndexType.INDEX,
                              description="Index for graph cache lookups"),
                IndexDefinition("idx_cache_expiration", ["expires_at"], IndexType.INDEX,
                              description="Index for cache cleanup"),
                IndexDefinition("idx_git_commit_graph", ["git_commit_hash"], IndexType.INDEX,
                              description="Index for Git-based cache invalidation"),
            ]
        )
    
    def _define_analytics_tables(self) -> None:
        """Define analytics cache and pre-computation tables."""
        
        # Analytics Cache Table
        self.tables['analytics_cache'] = TableDefinition(
            name="analytics_cache",
            description="Cache for expensive analytics computations",
            columns=[
                ColumnDefinition("cache_key", "VARCHAR(255)", primary_key=True,
                               description="Unique cache key (hash of query parameters)"),
                ColumnDefinition("query_type", "VARCHAR(100)", nullable=False,
                               description="Type of analytics query"),
                ColumnDefinition("query_category", "VARCHAR(50)",
                               description="Query category: distribution, trend, comparison"),
                
                # Cache data
                ColumnDefinition("result_json", "TEXT", nullable=False,
                               description="JSON-encoded analytics result"),
                ColumnDefinition("result_summary", "TEXT",
                               description="Human-readable summary of results"),
                ColumnDefinition("computation_time_ms", "INTEGER",
                               description="Time taken to compute result (ms)"),
                
                # Cache metadata
                ColumnDefinition("parameters_hash", "VARCHAR(64)", nullable=False,
                               description="Hash of input parameters"),
                ColumnDefinition("git_commit_hash", "VARCHAR(40)", nullable=False,
                               description="Git state when computed"),
                ColumnDefinition("data_version", "INTEGER", default=1,
                               description="Version of data schema used"),
                
                # Cache lifecycle
                ColumnDefinition("created_at", "TIMESTAMP", nullable=False,
                               description="Cache creation timestamp"),
                ColumnDefinition("expires_at", "TIMESTAMP",
                               description="Cache expiration timestamp"),
                ColumnDefinition("hit_count", "INTEGER", default=0,
                               description="Number of cache hits"),
                ColumnDefinition("last_accessed", "TIMESTAMP",
                               description="Last access timestamp"),
                
                # Quality metrics
                ColumnDefinition("confidence_score", "REAL",
                               description="Confidence in cached result (0-1)"),
                ColumnDefinition("data_freshness_score", "REAL",
                               description="Freshness of underlying data (0-1)"),
            ],
            indexes=[
                IndexDefinition("idx_query_type_params", ["query_type", "parameters_hash"], IndexType.INDEX,
                              description="Index for analytics query lookups"),
                IndexDefinition("idx_cache_expiration_analytics", ["expires_at"], IndexType.INDEX,
                              description="Index for cache cleanup"),
                IndexDefinition("idx_git_commit_analytics", ["git_commit_hash"], IndexType.INDEX,
                              description="Index for Git-based cache invalidation"),
                IndexDefinition("idx_query_category", ["query_category"], IndexType.INDEX,
                              description="Index for query category analysis"),
                IndexDefinition("idx_hit_count", ["hit_count"], IndexType.INDEX,
                              description="Index for cache usage analysis"),
            ]
        )
        
        # Subject Distribution Cache
        self.tables['subject_distribution_cache'] = TableDefinition(
            name="subject_distribution_cache",
            description="Pre-computed subject and topic distributions",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("subject", "VARCHAR(100)", nullable=False,
                               description="Subject name"),
                ColumnDefinition("chapter", "VARCHAR(255)",
                               description="Chapter name (optional)"),
                
                # Distribution data
                ColumnDefinition("total_problems", "INTEGER", nullable=False,
                               description="Total problems in this category"),
                ColumnDefinition("canonical_count", "INTEGER", default=0,
                               description="Number of canonical problems"),
                ColumnDefinition("derived_count", "INTEGER", default=0,
                               description="Number of derived problems"),
                ColumnDefinition("variant_count", "INTEGER", default=0,
                               description="Number of variant problems"),
                
                # Difficulty distribution
                ColumnDefinition("difficulty_distribution", "TEXT",
                               description="JSON of difficulty level counts"),
                ColumnDefinition("avg_difficulty", "REAL",
                               description="Average difficulty level"),
                
                # Status distribution
                ColumnDefinition("status_distribution", "TEXT",
                               description="JSON of status counts"),
                ColumnDefinition("completion_rate", "REAL",
                               description="Percentage of approved problems"),
                
                # Update tracking
                ColumnDefinition("git_commit_hash", "VARCHAR(40)", nullable=False,
                               description="Git state when computed"),
                ColumnDefinition("updated_at", "TIMESTAMP", nullable=False,
                               description="Last update timestamp"),
            ],
            indexes=[
                IndexDefinition("idx_subject_chapter", ["subject", "chapter"], IndexType.INDEX,
                              description="Index for subject/chapter lookups"),
                IndexDefinition("idx_total_problems", ["total_problems"], IndexType.INDEX,
                              description="Index for size-based queries"),
                IndexDefinition("idx_completion_rate", ["completion_rate"], IndexType.INDEX,
                              description="Index for completion analysis"),
            ]
        )
        
        # Performance Metrics Table
        self.tables['performance_metrics'] = TableDefinition(
            name="performance_metrics",
            description="Performance metrics for database operations and optimization",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("metric_type", "VARCHAR(100)", nullable=False,
                               description="Type of metric: search, analytics, sync"),
                ColumnDefinition("operation_name", "VARCHAR(255)", nullable=False,
                               description="Specific operation being measured"),
                
                # Performance data
                ColumnDefinition("execution_time_ms", "INTEGER", nullable=False,
                               description="Execution time in milliseconds"),
                ColumnDefinition("memory_usage_mb", "REAL",
                               description="Memory usage in megabytes"),
                ColumnDefinition("cpu_usage_percent", "REAL",
                               description="CPU usage percentage"),
                ColumnDefinition("io_operations", "INTEGER",
                               description="Number of I/O operations"),
                
                # Context data
                ColumnDefinition("data_size", "INTEGER",
                               description="Size of data processed"),
                ColumnDefinition("result_count", "INTEGER",
                               description="Number of results returned"),
                ColumnDefinition("parameters_json", "TEXT",
                               description="JSON of operation parameters"),
                
                # Quality metrics
                ColumnDefinition("success", "BOOLEAN", nullable=False,
                               description="Whether operation succeeded"),
                ColumnDefinition("error_message", "TEXT",
                               description="Error message if operation failed"),
                ColumnDefinition("accuracy_score", "REAL",
                               description="Accuracy of results (0-1)"),
                
                # Timestamp
                ColumnDefinition("recorded_at", "TIMESTAMP", nullable=False,
                               description="When metric was recorded"),
            ],
            indexes=[
                IndexDefinition("idx_metric_type_operation", ["metric_type", "operation_name"], IndexType.INDEX,
                              description="Index for metric lookups"),
                IndexDefinition("idx_execution_time", ["execution_time_ms"], IndexType.INDEX,
                              description="Index for performance analysis"),
                IndexDefinition("idx_recorded_at", ["recorded_at"], IndexType.INDEX,
                              description="Index for temporal analysis"),
                IndexDefinition("idx_success_rate", ["success"], IndexType.INDEX,
                              description="Index for success rate analysis"),
            ]
        )
    
    def _define_sync_tables(self) -> None:
        """Define Git synchronization tracking tables."""
        
        # Git Commit Tracking Table
        self.tables['git_commit_tracking'] = TableDefinition(
            name="git_commit_tracking",
            description="Tracking of Git commits and sync operations",
            columns=[
                ColumnDefinition("commit_hash", "VARCHAR(40)", primary_key=True,
                               description="Git commit hash"),
                
                # Git commit information
                ColumnDefinition("commit_message", "TEXT", nullable=False,
                               description="Git commit message"),
                ColumnDefinition("author_name", "VARCHAR(255)", nullable=False,
                               description="Commit author name"),
                ColumnDefinition("author_email", "VARCHAR(255)", nullable=False,
                               description="Commit author email"),
                ColumnDefinition("commit_timestamp", "TIMESTAMP", nullable=False,
                               description="Git commit timestamp"),
                ColumnDefinition("branch_name", "VARCHAR(255)",
                               description="Git branch name"),
                
                # Sync tracking
                ColumnDefinition("sync_status", "VARCHAR(50)", default="'pending'",
                               description="Sync status: pending, processing, completed, failed"),
                ColumnDefinition("sync_started_at", "TIMESTAMP",
                               description="When sync processing started"),
                ColumnDefinition("sync_completed_at", "TIMESTAMP",
                               description="When sync processing completed"),
                ColumnDefinition("sync_error_message", "TEXT",
                               description="Error message if sync failed"),
                ColumnDefinition("sync_retry_count", "INTEGER", default=0,
                               description="Number of sync retry attempts"),
                
                # Change summary
                ColumnDefinition("files_changed", "INTEGER", default=0,
                               description="Number of files changed in commit"),
                ColumnDefinition("problems_affected", "INTEGER", default=0,
                               description="Number of problems affected by changes"),
                ColumnDefinition("relationships_changed", "INTEGER", default=0,
                               description="Number of relationships affected"),
                
                # Performance metrics
                ColumnDefinition("sync_duration_ms", "INTEGER",
                               description="Time taken for sync processing (ms)"),
                ColumnDefinition("data_processed_mb", "REAL",
                               description="Amount of data processed (MB)"),
            ],
            indexes=[
                IndexDefinition("idx_sync_status_timestamp", ["sync_status", "commit_timestamp"], IndexType.INDEX,
                              description="Index for sync status queries"),
                IndexDefinition("idx_commit_timestamp", ["commit_timestamp"], IndexType.INDEX,
                              description="Index for temporal commit queries"),
                IndexDefinition("idx_author", ["author_email"], IndexType.INDEX,
                              description="Index for author-based queries"),
                IndexDefinition("idx_branch", ["branch_name"], IndexType.INDEX,
                              description="Index for branch-based queries"),
            ]
        )
        
        # Sync Operations Log
        self.tables['sync_operations_log'] = TableDefinition(
            name="sync_operations_log",
            description="Detailed log of sync operations and events",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("operation_id", "VARCHAR(255)", nullable=False,
                               description="Unique operation identifier"),
                ColumnDefinition("operation_type", "VARCHAR(50)", nullable=False,
                               description="Type: full_sync, incremental_sync, manual_sync"),
                
                # Operation details
                ColumnDefinition("git_commit_hash", "VARCHAR(40)",
                               foreign_key="git_commit_tracking(commit_hash)",
                               description="Associated Git commit"),
                ColumnDefinition("trigger_type", "VARCHAR(50)", nullable=False,
                               description="What triggered sync: commit, schedule, manual"),
                ColumnDefinition("trigger_details", "TEXT",
                               description="Additional trigger information"),
                
                # Timing information
                ColumnDefinition("started_at", "TIMESTAMP", nullable=False,
                               description="Operation start time"),
                ColumnDefinition("completed_at", "TIMESTAMP",
                               description="Operation completion time"),
                ColumnDefinition("duration_ms", "INTEGER",
                               description="Operation duration in milliseconds"),
                
                # Results
                ColumnDefinition("status", "VARCHAR(50)", nullable=False,
                               description="Operation status: success, failed, cancelled"),
                ColumnDefinition("problems_processed", "INTEGER", default=0,
                               description="Number of problems processed"),
                ColumnDefinition("relationships_processed", "INTEGER", default=0,
                               description="Number of relationships processed"),
                ColumnDefinition("errors_encountered", "INTEGER", default=0,
                               description="Number of errors during operation"),
                ColumnDefinition("error_details", "TEXT",
                               description="Detailed error information"),
                
                # Performance metrics
                ColumnDefinition("throughput_problems_per_sec", "REAL",
                               description="Processing throughput (problems/second)"),
                ColumnDefinition("memory_peak_mb", "REAL",
                               description="Peak memory usage during operation"),
                ColumnDefinition("cpu_avg_percent", "REAL",
                               description="Average CPU usage during operation"),
            ],
            indexes=[
                IndexDefinition("idx_operation_type_status", ["operation_type", "status"], IndexType.INDEX,
                              description="Index for operation analysis"),
                IndexDefinition("idx_started_at", ["started_at"], IndexType.INDEX,
                              description="Index for temporal analysis"),
                IndexDefinition("idx_git_commit_sync", ["git_commit_hash"], IndexType.INDEX,
                              description="Index for commit-based sync lookups"),
                IndexDefinition("idx_trigger_type", ["trigger_type"], IndexType.INDEX,
                              description="Index for trigger analysis"),
            ]
        )
        
        # Database Health Monitoring
        self.tables['database_health'] = TableDefinition(
            name="database_health",
            description="Database health and performance monitoring",
            columns=[
                ColumnDefinition("id", "INTEGER", primary_key=True,
                               description="Auto-increment primary key"),
                ColumnDefinition("check_timestamp", "TIMESTAMP", nullable=False,
                               description="When health check was performed"),
                
                # Database metrics
                ColumnDefinition("database_size_mb", "REAL", nullable=False,
                               description="Total database size in MB"),
                ColumnDefinition("table_count", "INTEGER", nullable=False,
                               description="Number of tables in database"),
                ColumnDefinition("total_records", "INTEGER", nullable=False,
                               description="Total number of records"),
                ColumnDefinition("index_size_mb", "REAL",
                               description="Total size of indexes in MB"),
                
                # Performance metrics
                ColumnDefinition("avg_query_time_ms", "REAL",
                               description="Average query execution time"),
                ColumnDefinition("slow_query_count", "INTEGER", default=0,
                               description="Number of slow queries"),
                ColumnDefinition("connection_count", "INTEGER",
                               description="Number of active connections"),
                ColumnDefinition("cache_hit_rate", "REAL",
                               description="Database cache hit rate (0-1)"),
                
                # Health indicators
                ColumnDefinition("health_score", "REAL", nullable=False,
                               description="Overall health score (0-1)"),
                ColumnDefinition("status", "VARCHAR(50)", nullable=False,
                               description="Health status: healthy, warning, critical"),
                ColumnDefinition("issues_detected", "TEXT",
                               description="JSON array of detected issues"),
                ColumnDefinition("recommendations", "TEXT",
                               description="JSON array of optimization recommendations"),
                
                # System resources
                ColumnDefinition("memory_usage_mb", "REAL",
                               description="Database memory usage in MB"),
                ColumnDefinition("cpu_usage_percent", "REAL",
                               description="Database CPU usage percentage"),
                ColumnDefinition("disk_usage_percent", "REAL",
                               description="Database disk usage percentage"),
            ],
            indexes=[
                IndexDefinition("idx_check_timestamp", ["check_timestamp"], IndexType.INDEX,
                              description="Index for temporal health analysis"),
                IndexDefinition("idx_health_status", ["status", "health_score"], IndexType.INDEX,
                              description="Index for health status queries"),
                IndexDefinition("idx_database_size", ["database_size_mb"], IndexType.INDEX,
                              description="Index for size-based analysis"),
            ]
        )
    
    def get_all_tables(self) -> Dict[str, TableDefinition]:
        """Get all table definitions."""
        return self.tables.copy()
    
    def get_table_creation_order(self) -> List[str]:
        """Get tables in dependency order for creation."""
        # Define creation order based on foreign key dependencies
        return [
            'problem_metadata',
            'problem_topics',
            'problem_tags',
            'latex_content',
            'math_expressions',
            'content_assets',
            'problem_relationships',
            'relationship_graph_cache',
            'analytics_cache',
            'subject_distribution_cache',
            'performance_metrics',
            'git_commit_tracking',
            'sync_operations_log',
            'database_health'
        ]
    
    def generate_schema_sql(self, engine: DatabaseEngine) -> str:
        """Generate complete schema SQL for the specified database engine."""
        sql_statements = []
        
        # Add header comment
        sql_statements.append(f"-- Maya Database Schema for {engine.value}")
        sql_statements.append(f"-- Generated on {datetime.now()}")
        sql_statements.append("-- This schema supports Git data extraction and performance optimization")
        sql_statements.append("")
        
        # Create tables in dependency order
        for table_name in self.get_table_creation_order():
            table_def = self.tables[table_name]
            sql_statements.append(f"-- Table: {table_name}")
            sql_statements.append(f"-- {table_def.description}")
            sql_statements.append(table_def.get_create_sql(engine))
            sql_statements.append("")
        
        # Create indexes
        sql_statements.append("-- Indexes")
        for table_name in self.get_table_creation_order():
            table_def = self.tables[table_name]
            for index in table_def.indexes:
                sql_statements.append(self._generate_index_sql(table_name, index, engine))
        
        return "\n".join(sql_statements)
    
    def _generate_index_sql(self, table_name: str, index: IndexDefinition, engine: DatabaseEngine) -> str:
        """Generate SQL for creating an index."""
        if engine == DatabaseEngine.SQLITE:
            index_type = ""
            if index.index_type == IndexType.UNIQUE:
                index_type = "UNIQUE "
            
            columns = ", ".join(index.columns)
            sql = f"CREATE {index_type}INDEX {index.name} ON {table_name} ({columns});"
            
            if index.partial_condition:
                sql = sql[:-1] + f" WHERE {index.partial_condition};"
            
            return sql
        
        elif engine == DatabaseEngine.POSTGRESQL:
            # PostgreSQL-specific index syntax
            index_type = ""
            if index.index_type == IndexType.UNIQUE:
                index_type = "UNIQUE "
            elif index.index_type == IndexType.FULLTEXT:
                # PostgreSQL uses GIN indexes for full-text search
                return f"CREATE INDEX {index.name} ON {table_name} USING GIN (to_tsvector('english', {index.columns[0]}));"
            
            columns = ", ".join(index.columns)
            sql = f"CREATE {index_type}INDEX {index.name} ON {table_name} ({columns});"
            
            if index.partial_condition:
                sql = sql[:-1] + f" WHERE {index.partial_condition};"
            
            return sql
        
        else:
            # Default SQL standard syntax
            columns = ", ".join(index.columns)
            return f"CREATE INDEX {index.name} ON {table_name} ({columns});"
    
    def get_schema_documentation(self) -> Dict[str, Any]:
        """Generate comprehensive schema documentation."""
        documentation = {
            'schema_version': '1.0',
            'generated_at': datetime.now().isoformat(),
            'description': 'Database schema for Maya Git data extraction and performance optimization',
            'tables': {},
            'relationships': [],
            'indexes_summary': {},
            'performance_considerations': []
        }
        
        # Document each table
        for table_name, table_def in self.tables.items():
            documentation['tables'][table_name] = {
                'description': table_def.description,
                'column_count': len(table_def.columns),
                'index_count': len(table_def.indexes),
                'columns': [
                    {
                        'name': col.name,
                        'type': col.data_type,
                        'nullable': col.nullable,
                        'primary_key': col.primary_key,
                        'foreign_key': col.foreign_key,
                        'description': col.description
                    }
                    for col in table_def.columns
                ],
                'indexes': [
                    {
                        'name': idx.name,
                        'type': idx.index_type.value,
                        'columns': idx.columns,
                        'unique': idx.unique,
                        'description': idx.description
                    }
                    for idx in table_def.indexes
                ]
            }
        
        # Document relationships
        for table_name, table_def in self.tables.items():
            for col in table_def.columns:
                if col.foreign_key:
                    documentation['relationships'].append({
                        'from_table': table_name,
                        'from_column': col.name,
                        'to_table_column': col.foreign_key,
                        'relationship_type': 'foreign_key'
                    })
        
        # Index summary
        for index_type in IndexType:
            count = sum(
                len([idx for idx in table_def.indexes if idx.index_type == index_type])
                for table_def in self.tables.values()
            )
            documentation['indexes_summary'][index_type.value] = count
        
        # Performance considerations
        documentation['performance_considerations'] = [
            "Full-text search indexes on LaTeX content for fast content search",
            "Composite indexes on frequently queried column combinations",
            "Relationship graph caching for fast hierarchy traversal",
            "Analytics result caching for expensive computations",
            "Git commit tracking for incremental sync optimization",
            "Performance metrics collection for continuous optimization"
        ]
        
        return documentation