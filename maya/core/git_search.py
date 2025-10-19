"""
Git-based search indexing for Maya's Git-based workflow.

This module provides fast search capabilities for problems stored in Git
repositories using efficient indexing and caching strategies.
"""

import json
import sqlite3
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
import yaml
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Represents a search result."""
    problem_id: str
    problem_type: str  # canonical, derived, variant
    title: str
    subject: str
    chapter: str
    topics: List[str]
    tags: List[str]
    difficulty: int
    content_preview: str
    file_path: str
    score: float
    matches: List[str]  # What matched in the search


@dataclass
class IndexEntry:
    """Represents an entry in the search index."""
    problem_id: str
    problem_type: str
    file_path: str
    metadata: Dict[str, Any]
    content_text: str
    content_hash: str
    last_modified: datetime
    indexed_at: datetime


class GitSearchError(Exception):
    """Base exception for Git search operations."""
    pass


class GitSearchIndex:
    """
    Search index for Git-based Maya repositories.
    
    Provides fast full-text search capabilities with metadata filtering
    and relevance scoring for problems stored in Git repositories.
    """
    
    def __init__(self, repo_path: Path, index_path: Optional[Path] = None):
        """
        Initialize search index.
        
        Args:
            repo_path: Path to the Git repository
            index_path: Optional custom path for index database
        """
        self.repo_path = Path(repo_path).resolve()
        self.index_path = index_path or (self.repo_path / ".maya" / "search_index.db")
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
    
    def _init_database(self) -> None:
        """Initialize the search index database."""
        with sqlite3.connect(self.index_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS search_index (
                    problem_id TEXT PRIMARY KEY,
                    problem_type TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    metadata TEXT NOT NULL,
                    content_text TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    last_modified TEXT NOT NULL,
                    indexed_at TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_problem_type ON search_index(problem_type)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_content_hash ON search_index(content_hash)
            """)
            
            # Create FTS (Full-Text Search) table
            conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS search_fts USING fts5(
                    problem_id,
                    problem_type,
                    title,
                    subject,
                    chapter,
                    topics,
                    tags,
                    content_text,
                    content='search_index',
                    content_rowid='rowid'
                )
            """)
            
            # Create triggers to keep FTS table in sync
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS search_index_ai AFTER INSERT ON search_index BEGIN
                    INSERT INTO search_fts(rowid, problem_id, problem_type, title, subject, chapter, topics, tags, content_text)
                    VALUES (new.rowid, new.problem_id, new.problem_type, 
                           json_extract(new.metadata, '$.title'),
                           json_extract(new.metadata, '$.subject'),
                           json_extract(new.metadata, '$.chapter'),
                           json_extract(new.metadata, '$.topics'),
                           json_extract(new.metadata, '$.tags'),
                           new.content_text);
                END
            """)
            
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS search_index_ad AFTER DELETE ON search_index BEGIN
                    INSERT INTO search_fts(search_fts, rowid, problem_id, problem_type, title, subject, chapter, topics, tags, content_text)
                    VALUES('delete', old.rowid, old.problem_id, old.problem_type,
                           json_extract(old.metadata, '$.title'),
                           json_extract(old.metadata, '$.subject'),
                           json_extract(old.metadata, '$.chapter'),
                           json_extract(old.metadata, '$.topics'),
                           json_extract(old.metadata, '$.tags'),
                           old.content_text);
                END
            """)
            
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS search_index_au AFTER UPDATE ON search_index BEGIN
                    INSERT INTO search_fts(search_fts, rowid, problem_id, problem_type, title, subject, chapter, topics, tags, content_text)
                    VALUES('delete', old.rowid, old.problem_id, old.problem_type,
                           json_extract(old.metadata, '$.title'),
                           json_extract(old.metadata, '$.subject'),
                           json_extract(old.metadata, '$.chapter'),
                           json_extract(old.metadata, '$.topics'),
                           json_extract(old.metadata, '$.tags'),
                           old.content_text);
                    INSERT INTO search_fts(rowid, problem_id, problem_type, title, subject, chapter, topics, tags, content_text)
                    VALUES (new.rowid, new.problem_id, new.problem_type,
                           json_extract(new.metadata, '$.title'),
                           json_extract(new.metadata, '$.subject'),
                           json_extract(new.metadata, '$.chapter'),
                           json_extract(new.metadata, '$.topics'),
                           json_extract(new.metadata, '$.tags'),
                           new.content_text);
                END
            """)
            
            conn.commit()
    
    def _get_file_hash(self, file_path: Path) -> str:
        """Get hash of file content for change detection."""
        try:
            content = file_path.read_bytes()
            return hashlib.sha256(content).hexdigest()
        except (OSError, IOError):
            return ""
    
    def _extract_text_from_latex(self, latex_content: str) -> str:
        """Extract readable text from LaTeX content."""
        # Remove LaTeX commands and environments
        text = re.sub(r'\\[a-zA-Z]+\*?(?:\[[^\]]*\])?(?:\{[^}]*\})*', ' ', latex_content)
        
        # Remove math environments but keep content
        text = re.sub(r'\$\$([^$]+)\$\$', r'\1', text)  # Display math
        text = re.sub(r'\$([^$]+)\$', r'\1', text)      # Inline math
        
        # Remove comments
        text = re.sub(r'%.*$', '', text, flags=re.MULTILINE)
        
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def _load_problem_metadata(self, problem_dir: Path) -> Optional[Dict[str, Any]]:
        """Load problem metadata from YAML file."""
        metadata_file = problem_dir / "metadata.yaml"
        if not metadata_file.exists():
            return None
        
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                metadata = yaml.safe_load(f)
                
            # Ensure required fields exist
            if not isinstance(metadata, dict):
                return None
                
            # Set defaults for missing fields
            metadata.setdefault('title', metadata.get('problem_id', ''))
            metadata.setdefault('subject', '')
            metadata.setdefault('chapter', '')
            metadata.setdefault('topics', [])
            metadata.setdefault('tags', [])
            metadata.setdefault('difficulty', 0)
            
            return metadata
            
        except (yaml.YAMLError, OSError, IOError) as e:
            logger.warning(f"Could not load metadata from {metadata_file}: {e}")
            return None
    
    def _load_problem_content(self, problem_dir: Path) -> str:
        """Load and extract text content from problem files."""
        content_parts = []
        
        # Load LaTeX files
        for latex_file in problem_dir.glob("*.tex"):
            try:
                latex_content = latex_file.read_text(encoding='utf-8')
                text_content = self._extract_text_from_latex(latex_content)
                content_parts.append(text_content)
            except (OSError, IOError) as e:
                logger.warning(f"Could not read {latex_file}: {e}")
        
        return ' '.join(content_parts)
    
    def _index_problem_directory(self, problem_dir: Path, problem_type: str) -> Optional[IndexEntry]:
        """Index a single problem directory."""
        try:
            # Extract problem ID from directory name
            problem_id = problem_dir.name
            
            # Load metadata
            metadata = self._load_problem_metadata(problem_dir)
            if not metadata:
                logger.warning(f"No valid metadata found for {problem_dir}")
                return None
            
            # Load content
            content_text = self._load_problem_content(problem_dir)
            
            # Get file modification time
            metadata_file = problem_dir / "metadata.yaml"
            last_modified = datetime.fromtimestamp(metadata_file.stat().st_mtime)
            
            # Calculate content hash
            content_hash = hashlib.sha256(
                (json.dumps(metadata, sort_keys=True) + content_text).encode()
            ).hexdigest()
            
            return IndexEntry(
                problem_id=problem_id,
                problem_type=problem_type,
                file_path=str(problem_dir.relative_to(self.repo_path)),
                metadata=metadata,
                content_text=content_text,
                content_hash=content_hash,
                last_modified=last_modified,
                indexed_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error indexing {problem_dir}: {e}")
            return None
    
    def rebuild_index(self, max_workers: int = 4) -> Dict[str, int]:
        """
        Rebuild the entire search index.
        
        Args:
            max_workers: Maximum number of worker threads
            
        Returns:
            Dictionary with indexing statistics
        """
        logger.info("Rebuilding search index")
        
        # Clear existing index
        with sqlite3.connect(self.index_path) as conn:
            conn.execute("DELETE FROM search_index")
            conn.commit()
        
        # Find all problem directories
        problem_dirs = []
        
        # Canonical problems
        canonical_dir = self.repo_path / "canonical"
        if canonical_dir.exists():
            for problem_dir in canonical_dir.iterdir():
                if problem_dir.is_dir():
                    problem_dirs.append((problem_dir, "canonical"))
        
        # Derived problems
        derived_dir = self.repo_path / "derived"
        if derived_dir.exists():
            for problem_dir in derived_dir.iterdir():
                if problem_dir.is_dir():
                    problem_dirs.append((problem_dir, "derived"))
        
        # Variant problems
        variants_dir = self.repo_path / "variants"
        if variants_dir.exists():
            for problem_dir in variants_dir.iterdir():
                if problem_dir.is_dir():
                    problem_dirs.append((problem_dir, "variants"))
        
        # Index problems in parallel
        indexed_count = 0
        error_count = 0
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit indexing tasks
            future_to_dir = {
                executor.submit(self._index_problem_directory, problem_dir, problem_type): (problem_dir, problem_type)
                for problem_dir, problem_type in problem_dirs
            }
            
            # Collect results and insert into database
            entries_to_insert = []
            
            for future in as_completed(future_to_dir):
                problem_dir, problem_type = future_to_dir[future]
                try:
                    entry = future.result()
                    if entry:
                        entries_to_insert.append(entry)
                        indexed_count += 1
                    else:
                        error_count += 1
                        
                    # Insert in batches
                    if len(entries_to_insert) >= 100:
                        self._insert_entries_batch(entries_to_insert)
                        entries_to_insert = []
                        
                except Exception as e:
                    logger.error(f"Error processing {problem_dir}: {e}")
                    error_count += 1
            
            # Insert remaining entries
            if entries_to_insert:
                self._insert_entries_batch(entries_to_insert)
        
        logger.info(f"Index rebuild complete: {indexed_count} indexed, {error_count} errors")
        
        return {
            "indexed": indexed_count,
            "errors": error_count,
            "total_directories": len(problem_dirs)
        }
    
    def _insert_entries_batch(self, entries: List[IndexEntry]) -> None:
        """Insert a batch of entries into the database."""
        with sqlite3.connect(self.index_path) as conn:
            conn.executemany("""
                INSERT OR REPLACE INTO search_index 
                (problem_id, problem_type, file_path, metadata, content_text, content_hash, last_modified, indexed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                (
                    entry.problem_id,
                    entry.problem_type,
                    entry.file_path,
                    json.dumps(entry.metadata),
                    entry.content_text,
                    entry.content_hash,
                    entry.last_modified.isoformat(),
                    entry.indexed_at.isoformat()
                )
                for entry in entries
            ])
            conn.commit()
    
    def update_index(self, problem_dirs: Optional[List[Path]] = None) -> Dict[str, int]:
        """
        Update the search index for changed files.
        
        Args:
            problem_dirs: Optional list of specific directories to update
            
        Returns:
            Dictionary with update statistics
        """
        if problem_dirs is None:
            # Find all problem directories that might have changed
            problem_dirs = []
            
            for problem_type in ["canonical", "derived", "variants"]:
                type_dir = self.repo_path / problem_type
                if type_dir.exists():
                    for problem_dir in type_dir.iterdir():
                        if problem_dir.is_dir():
                            problem_dirs.append(problem_dir)
        
        updated_count = 0
        error_count = 0
        
        for problem_dir in problem_dirs:
            try:
                # Determine problem type from path
                problem_type = problem_dir.parent.name
                if problem_type not in ["canonical", "derived", "variants"]:
                    continue
                
                # Check if update is needed
                if self._needs_update(problem_dir):
                    entry = self._index_problem_directory(problem_dir, problem_type)
                    if entry:
                        self._insert_entries_batch([entry])
                        updated_count += 1
                    else:
                        error_count += 1
                        
            except Exception as e:
                logger.error(f"Error updating index for {problem_dir}: {e}")
                error_count += 1
        
        return {
            "updated": updated_count,
            "errors": error_count,
            "checked": len(problem_dirs)
        }
    
    def _needs_update(self, problem_dir: Path) -> bool:
        """Check if a problem directory needs to be reindexed."""
        problem_id = problem_dir.name
        
        with sqlite3.connect(self.index_path) as conn:
            cursor = conn.execute(
                "SELECT content_hash, last_modified FROM search_index WHERE problem_id = ?",
                (problem_id,)
            )
            row = cursor.fetchone()
            
            if not row:
                return True  # Not indexed yet
            
            stored_hash, stored_modified = row
            
            # Check if metadata file has changed
            metadata_file = problem_dir / "metadata.yaml"
            if metadata_file.exists():
                current_modified = datetime.fromtimestamp(metadata_file.stat().st_mtime)
                if current_modified > datetime.fromisoformat(stored_modified):
                    return True
            
            # Check content hash
            metadata = self._load_problem_metadata(problem_dir)
            content_text = self._load_problem_content(problem_dir)
            
            if metadata:
                current_hash = hashlib.sha256(
                    (json.dumps(metadata, sort_keys=True) + content_text).encode()
                ).hexdigest()
                
                return current_hash != stored_hash
            
            return True
    
    def search(self, query: str, filters: Optional[Dict[str, Any]] = None, limit: int = 50) -> List[SearchResult]:
        """
        Search for problems using full-text search.
        
        Args:
            query: Search query string
            filters: Optional filters (subject, chapter, tags, difficulty, problem_type)
            limit: Maximum number of results
            
        Returns:
            List of search results sorted by relevance
        """
        if not query.strip():
            return []
        
        # Build FTS query
        fts_query = self._build_fts_query(query)
        
        # Build filter conditions
        filter_conditions = []
        filter_params = []
        
        if filters:
            if 'subject' in filters:
                filter_conditions.append("json_extract(si.metadata, '$.subject') = ?")
                filter_params.append(filters['subject'])
            
            if 'chapter' in filters:
                filter_conditions.append("json_extract(si.metadata, '$.chapter') = ?")
                filter_params.append(filters['chapter'])
            
            if 'problem_type' in filters:
                filter_conditions.append("si.problem_type = ?")
                filter_params.append(filters['problem_type'])
            
            if 'difficulty' in filters:
                if isinstance(filters['difficulty'], (list, tuple)):
                    min_diff, max_diff = filters['difficulty']
                    filter_conditions.append("json_extract(si.metadata, '$.difficulty') BETWEEN ? AND ?")
                    filter_params.extend([min_diff, max_diff])
                else:
                    filter_conditions.append("json_extract(si.metadata, '$.difficulty') = ?")
                    filter_params.append(filters['difficulty'])
            
            if 'tags' in filters:
                tags = filters['tags'] if isinstance(filters['tags'], list) else [filters['tags']]
                for tag in tags:
                    filter_conditions.append("json_extract(si.metadata, '$.tags') LIKE ?")
                    filter_params.append(f'%"{tag}"%')
        
        # Build SQL query
        sql = """
            SELECT 
                si.problem_id,
                si.problem_type,
                si.file_path,
                si.metadata,
                si.content_text,
                fts.rank
            FROM search_fts fts
            JOIN search_index si ON si.rowid = fts.rowid
        """
        
        if filter_conditions:
            sql += " WHERE " + " AND ".join(filter_conditions) + " AND fts MATCH ?"
        else:
            sql += " WHERE fts MATCH ?"
        
        sql += " ORDER BY fts.rank LIMIT ?"
        
        params = filter_params + [fts_query, limit]
        
        results = []
        
        with sqlite3.connect(self.index_path) as conn:
            cursor = conn.execute(sql, params)
            
            for row in cursor.fetchall():
                problem_id, problem_type, file_path, metadata_json, content_text, rank = row
                
                try:
                    metadata = json.loads(metadata_json)
                    
                    # Generate content preview
                    preview = self._generate_preview(content_text, query)
                    
                    # Find matches
                    matches = self._find_matches(query, metadata, content_text)
                    
                    result = SearchResult(
                        problem_id=problem_id,
                        problem_type=problem_type,
                        title=metadata.get('title', problem_id),
                        subject=metadata.get('subject', ''),
                        chapter=metadata.get('chapter', ''),
                        topics=metadata.get('topics', []),
                        tags=metadata.get('tags', []),
                        difficulty=metadata.get('difficulty', 0),
                        content_preview=preview,
                        file_path=file_path,
                        score=abs(rank),  # FTS5 returns negative ranks
                        matches=matches
                    )
                    
                    results.append(result)
                    
                except (json.JSONDecodeError, KeyError) as e:
                    logger.warning(f"Error processing search result for {problem_id}: {e}")
        
        return results
    
    def _build_fts_query(self, query: str) -> str:
        """Build FTS5 query from user query."""
        # Simple query building - can be enhanced with more sophisticated parsing
        terms = query.strip().split()
        
        # Escape special characters and build query
        escaped_terms = []
        for term in terms:
            # Remove special FTS characters
            clean_term = re.sub(r'[^\w\s]', '', term)
            if clean_term:
                escaped_terms.append(f'"{clean_term}"')
        
        return ' '.join(escaped_terms)
    
    def _generate_preview(self, content: str, query: str, max_length: int = 200) -> str:
        """Generate a preview snippet highlighting query matches."""
        if not content:
            return ""
        
        # Find the best snippet containing query terms
        query_terms = [term.lower() for term in query.split()]
        content_lower = content.lower()
        
        # Find first occurrence of any query term
        best_pos = len(content)
        for term in query_terms:
            pos = content_lower.find(term)
            if pos != -1 and pos < best_pos:
                best_pos = pos
        
        if best_pos == len(content):
            # No matches found, return beginning
            best_pos = 0
        
        # Extract snippet around the match
        start = max(0, best_pos - max_length // 2)
        end = min(len(content), start + max_length)
        
        snippet = content[start:end]
        
        # Add ellipsis if truncated
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."
        
        return snippet.strip()
    
    def _find_matches(self, query: str, metadata: Dict[str, Any], content: str) -> List[str]:
        """Find what parts of the problem matched the query."""
        matches = []
        query_terms = [term.lower() for term in query.split()]
        
        # Check metadata fields
        for field in ['title', 'subject', 'chapter']:
            value = str(metadata.get(field, '')).lower()
            for term in query_terms:
                if term in value:
                    matches.append(f"{field}: {metadata.get(field, '')}")
                    break
        
        # Check topics and tags
        for topic in metadata.get('topics', []):
            for term in query_terms:
                if term in topic.lower():
                    matches.append(f"topic: {topic}")
                    break
        
        for tag in metadata.get('tags', []):
            for term in query_terms:
                if term in tag.lower():
                    matches.append(f"tag: {tag}")
                    break
        
        # Check content
        content_lower = content.lower()
        for term in query_terms:
            if term in content_lower:
                matches.append("content")
                break
        
        return list(set(matches))  # Remove duplicates
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Get statistics about the search index."""
        with sqlite3.connect(self.index_path) as conn:
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total_problems,
                    COUNT(CASE WHEN problem_type = 'canonical' THEN 1 END) as canonical_count,
                    COUNT(CASE WHEN problem_type = 'derived' THEN 1 END) as derived_count,
                    COUNT(CASE WHEN problem_type = 'variants' THEN 1 END) as variants_count,
                    MAX(indexed_at) as last_indexed
                FROM search_index
            """)
            
            row = cursor.fetchone()
            
            return {
                "total_problems": row[0] if row else 0,
                "canonical_count": row[1] if row else 0,
                "derived_count": row[2] if row else 0,
                "variants_count": row[3] if row else 0,
                "last_indexed": row[4] if row else None,
                "index_file_size": self.index_path.stat().st_size if self.index_path.exists() else 0
            }
    
    def clear_index(self) -> None:
        """Clear the entire search index."""
        with sqlite3.connect(self.index_path) as conn:
            conn.execute("DELETE FROM search_index")
            conn.commit()
        
        logger.info("Search index cleared")
    
    def delete_index(self) -> None:
        """Delete the search index file."""
        if self.index_path.exists():
            self.index_path.unlink()
            logger.info(f"Search index deleted: {self.index_path}")