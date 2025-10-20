"""
Git-to-Database Extraction Engine

This module implements the extraction engine that parses Git repository data
and prepares it for database insertion. It handles YAML metadata parsing,
LaTeX content extraction, and relationship detection from Git structure.

This is a future enhancement component that enables optional database layer
synchronization while maintaining Git as the authoritative source.
"""

import asyncio
import hashlib
import json
import re
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum

import logging

logger = logging.getLogger(__name__)


class ExtractionEventType(Enum):
    """Types of extraction events."""
    PROBLEM_CREATED = "problem_created"
    PROBLEM_MODIFIED = "problem_modified"
    PROBLEM_DELETED = "problem_deleted"
    RELATIONSHIP_CREATED = "relationship_created"
    RELATIONSHIP_MODIFIED = "relationship_modified"
    METADATA_UPDATED = "metadata_updated"


@dataclass
class ExtractionResult:
    """Result of a data extraction operation."""
    extraction_id: str
    timestamp: datetime
    problems_extracted: int
    relationships_extracted: int
    content_sections_extracted: int
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    performance_metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProblemExtractionData:
    """Extracted data for a single problem."""
    problem_id: str
    problem_type: str  # canonical, derived, variant
    file_path: Path
    metadata: Dict[str, Any]
    content_sections: Dict[str, Any]
    relationships: List[Dict[str, Any]]
    file_hash: str
    last_modified: datetime
    extraction_timestamp: datetime


class YAMLMetadataParser:
    """
    Parser for YAML metadata files in Git repository.
    
    Handles parsing of metadata.yaml and parent.yaml files with
    validation and error handling.
    """
    
    def __init__(self):
        self._yaml_cache = {}
        self._schema_validators = {}
    
    async def parse_metadata_file(self, metadata_file: Path) -> Dict[str, Any]:
        """
        Parse a metadata.yaml file and return structured data.
        
        Args:
            metadata_file: Path to metadata.yaml file
            
        Returns:
            Dict containing parsed metadata
            
        Raises:
            ValueError: If YAML parsing fails or validation fails
        """
        try:
            # Check cache first
            file_key = str(metadata_file)
            file_stat = metadata_file.stat()
            cache_key = f"{file_key}_{file_stat.st_mtime}"
            
            if cache_key in self._yaml_cache:
                return self._yaml_cache[cache_key]
            
            # Read and parse YAML
            with open(metadata_file, 'r', encoding='utf-8') as f:
                yaml_content = f.read()
            
            metadata = yaml.safe_load(yaml_content)
            
            if metadata is None:
                metadata = {}
            
            # Add computed fields
            metadata['file_path'] = str(metadata_file)
            metadata['file_size'] = file_stat.st_size
            metadata['last_modified'] = datetime.fromtimestamp(file_stat.st_mtime)
            
            # Validate metadata structure
            validated_metadata = await self._validate_metadata(metadata, metadata_file)
            
            # Cache the result
            self._yaml_cache[cache_key] = validated_metadata
            
            return validated_metadata
            
        except yaml.YAMLError as e:
            raise ValueError(f"YAML parsing error in {metadata_file}: {e}")
        except FileNotFoundError:
            raise ValueError(f"Metadata file not found: {metadata_file}")
        except Exception as e:
            raise ValueError(f"Error parsing metadata file {metadata_file}: {e}")
    
    async def parse_parent_file(self, parent_file: Path) -> Dict[str, Any]:
        """
        Parse a parent.yaml file for relationship information.
        
        Args:
            parent_file: Path to parent.yaml file
            
        Returns:
            Dict containing parent relationship data
        """
        try:
            with open(parent_file, 'r', encoding='utf-8') as f:
                yaml_content = f.read()
            
            parent_data = yaml.safe_load(yaml_content)
            
            if parent_data is None:
                parent_data = {}
            
            # Add computed fields
            parent_data['file_path'] = str(parent_file)
            parent_data['last_modified'] = datetime.fromtimestamp(parent_file.stat().st_mtime)
            
            # Validate parent relationship structure
            validated_parent = await self._validate_parent_relationship(parent_data, parent_file)
            
            return validated_parent
            
        except yaml.YAMLError as e:
            raise ValueError(f"YAML parsing error in {parent_file}: {e}")
        except FileNotFoundError:
            # Parent file is optional for canonical problems
            return {}
        except Exception as e:
            raise ValueError(f"Error parsing parent file {parent_file}: {e}")
    
    async def _validate_metadata(self, metadata: Dict[str, Any], file_path: Path) -> Dict[str, Any]:
        """Validate and normalize metadata structure."""
        validated = metadata.copy()
        
        # Ensure required fields have defaults
        validated.setdefault('problem_id', file_path.parent.name)
        validated.setdefault('type', self._determine_problem_type(file_path))
        validated.setdefault('subject', 'unknown')
        validated.setdefault('chapter', '')
        validated.setdefault('topics', [])
        validated.setdefault('difficulty', 1)
        validated.setdefault('tags', [])
        validated.setdefault('status', 'draft')
        validated.setdefault('created_at', datetime.now().isoformat())
        validated.setdefault('created_by', 'unknown')
        
        # Normalize data types
        if isinstance(validated.get('topics'), str):
            validated['topics'] = [validated['topics']]
        if isinstance(validated.get('tags'), str):
            validated['tags'] = [validated['tags']]
        
        # Validate difficulty is numeric
        try:
            validated['difficulty'] = int(validated['difficulty'])
        except (ValueError, TypeError):
            validated['difficulty'] = 1
        
        return validated
    
    async def _validate_parent_relationship(self, parent_data: Dict[str, Any], file_path: Path) -> Dict[str, Any]:
        """Validate and normalize parent relationship data."""
        validated = parent_data.copy()
        
        # Ensure required fields
        if 'parent_id' not in validated:
            # Try to extract from directory name
            problem_dir_name = file_path.parent.name
            if '_' in problem_dir_name:
                parts = problem_dir_name.split('_')
                if len(parts) >= 2:
                    validated['parent_id'] = parts[0]
        
        validated.setdefault('relationship_type', self._determine_problem_type(file_path))
        validated.setdefault('generation_timestamp', datetime.now().isoformat())
        
        return validated
    
    def _determine_problem_type(self, file_path: Path) -> str:
        """Determine problem type from file path."""
        path_parts = file_path.parts
        
        if 'canonical' in path_parts:
            return 'canonical'
        elif 'derived' in path_parts:
            return 'derived'
        elif 'variants' in path_parts:
            return 'variant'
        else:
            return 'unknown'


class LaTeXContentExtractor:
    """
    Extractor for LaTeX content analysis and processing.
    
    Handles parsing LaTeX files, extracting mathematical expressions,
    calculating complexity scores, and preparing content for database storage.
    """
    
    def __init__(self):
        self._content_cache = {}
        self._math_expression_patterns = [
            r'\$([^$]+)\$',  # Inline math
            r'\$\$([^$]+)\$\$',  # Display math
            r'\\begin\{equation\}(.*?)\\end\{equation\}',  # Equation environment
            r'\\begin\{align\}(.*?)\\end\{align\}',  # Align environment
            r'\\begin\{gather\}(.*?)\\end\{gather\}',  # Gather environment
        ]
    
    async def extract_latex_content(self, problem_path: Path) -> Dict[str, Any]:
        """
        Extract and analyze LaTeX content from problem directory.
        
        Args:
            problem_path: Path to problem directory
            
        Returns:
            Dict containing extracted content data
        """
        content_data = {
            'problem_id': problem_path.name,
            'content_sections': {},
            'total_word_count': 0,
            'total_math_expressions': 0,
            'average_complexity_score': 0.0,
            'extraction_timestamp': datetime.now()
        }
        
        # Extract problem LaTeX
        problem_tex = problem_path / 'problem.tex'
        if problem_tex.exists():
            problem_content = await self._extract_single_latex_file(problem_tex)
            content_data['content_sections']['problem'] = problem_content
            content_data['total_word_count'] += problem_content['word_count']
            content_data['total_math_expressions'] += len(problem_content['math_expressions'])
        
        # Extract solution LaTeX
        solution_tex = problem_path / 'solution.tex'
        if solution_tex.exists():
            solution_content = await self._extract_single_latex_file(solution_tex)
            content_data['content_sections']['solution'] = solution_content
            content_data['total_word_count'] += solution_content['word_count']
            content_data['total_math_expressions'] += len(solution_content['math_expressions'])
        
        # Calculate average complexity score
        complexity_scores = []
        for section in content_data['content_sections'].values():
            complexity_scores.append(section['complexity_score'])
        
        if complexity_scores:
            content_data['average_complexity_score'] = sum(complexity_scores) / len(complexity_scores)
        
        return content_data
    
    async def _extract_single_latex_file(self, latex_file: Path) -> Dict[str, Any]:
        """Extract content from a single LaTeX file."""
        try:
            # Check cache
            file_stat = latex_file.stat()
            cache_key = f"{latex_file}_{file_stat.st_mtime}"
            
            if cache_key in self._content_cache:
                return self._content_cache[cache_key]
            
            # Read LaTeX content
            with open(latex_file, 'r', encoding='utf-8') as f:
                latex_content = f.read()
            
            # Extract and analyze content
            content_data = {
                'file_path': str(latex_file),
                'raw_latex': latex_content,
                'parsed_text': await self._parse_latex_to_text(latex_content),
                'math_expressions': await self._extract_math_expressions(latex_content),
                'word_count': len(latex_content.split()),
                'character_count': len(latex_content),
                'complexity_score': await self._calculate_complexity_score(latex_content),
                'file_hash': hashlib.md5(latex_content.encode()).hexdigest(),
                'last_modified': datetime.fromtimestamp(file_stat.st_mtime)
            }
            
            # Cache the result
            self._content_cache[cache_key] = content_data
            
            return content_data
            
        except Exception as e:
            logger.error(f"Error extracting LaTeX content from {latex_file}: {e}")
            return {
                'file_path': str(latex_file),
                'raw_latex': '',
                'parsed_text': '',
                'math_expressions': [],
                'word_count': 0,
                'character_count': 0,
                'complexity_score': 0.0,
                'file_hash': '',
                'last_modified': datetime.now(),
                'extraction_error': str(e)
            }
    
    async def _parse_latex_to_text(self, latex_content: str) -> str:
        """Parse LaTeX to plain text for search indexing."""
        # Remove LaTeX commands and environments
        text = latex_content
        
        # Remove comments
        text = re.sub(r'%.*$', '', text, flags=re.MULTILINE)
        
        # Remove common LaTeX commands
        text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', text)
        text = re.sub(r'\\[a-zA-Z]+', '', text)
        
        # Remove math environments but keep content
        text = re.sub(r'\$\$([^$]+)\$\$', r'\1', text)
        text = re.sub(r'\$([^$]+)\$', r'\1', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    async def _extract_math_expressions(self, latex_content: str) -> List[str]:
        """Extract mathematical expressions from LaTeX content."""
        expressions = []
        
        for pattern in self._math_expression_patterns:
            matches = re.findall(pattern, latex_content, re.DOTALL)
            expressions.extend(matches)
        
        # Clean up expressions
        cleaned_expressions = []
        for expr in expressions:
            cleaned = expr.strip()
            if cleaned and len(cleaned) > 1:  # Filter out single characters
                cleaned_expressions.append(cleaned)
        
        return cleaned_expressions
    
    async def _calculate_complexity_score(self, latex_content: str) -> float:
        """Calculate complexity score for LaTeX content."""
        score = 0.0
        
        # Base score from content length
        score += len(latex_content) * 0.001
        
        # Score from mathematical expressions
        math_expressions = await self._extract_math_expressions(latex_content)
        score += len(math_expressions) * 0.5
        
        # Score from complex LaTeX commands
        complex_commands = [
            r'\\frac', r'\\int', r'\\sum', r'\\prod', r'\\lim',
            r'\\sqrt', r'\\begin\{matrix\}', r'\\begin\{array\}',
            r'\\tikz', r'\\includegraphics'
        ]
        
        for command in complex_commands:
            matches = len(re.findall(command, latex_content))
            score += matches * 0.3
        
        # Normalize score to 0-10 range
        normalized_score = min(score / 10.0, 10.0)
        
        return round(normalized_score, 2)


class RelationshipDetector:
    """
    Detector for problem relationships from Git directory structure.
    
    Analyzes directory structure and metadata to detect parent-child
    relationships between canonical, derived, and variant problems.
    """
    
    def __init__(self, git_repo_path: Path):
        self.git_repo_path = Path(git_repo_path)
        self._relationship_cache = {}
    
    async def detect_relationships(self, problem_path: Path) -> List[Dict[str, Any]]:
        """
        Detect relationships for a problem from directory structure and metadata.
        
        Args:
            problem_path: Path to problem directory
            
        Returns:
            List of relationship dictionaries
        """
        relationships = []
        
        problem_id = problem_path.name
        problem_type = self._determine_problem_type(problem_path)
        
        # Detect parent relationship (for derived and variant problems)
        if problem_type in ['derived', 'variant']:
            parent_relationship = await self._detect_parent_relationship(problem_path)
            if parent_relationship:
                relationships.append(parent_relationship)
        
        # Detect child relationships (for canonical problems)
        if problem_type == 'canonical':
            child_relationships = await self._detect_child_relationships(problem_id)
            relationships.extend(child_relationships)
        
        return relationships
    
    async def _detect_parent_relationship(self, problem_path: Path) -> Optional[Dict[str, Any]]:
        """Detect parent relationship from parent.yaml or directory naming."""
        try:
            # First, try to read parent.yaml
            parent_file = problem_path / 'parent.yaml'
            if parent_file.exists():
                with open(parent_file, 'r', encoding='utf-8') as f:
                    parent_data = yaml.safe_load(f) or {}
                
                parent_id = parent_data.get('parent_id')
                if parent_id:
                    return {
                        'parent_id': parent_id,
                        'child_id': problem_path.name,
                        'relationship_type': self._determine_problem_type(problem_path),
                        'metadata': parent_data,
                        'detection_method': 'parent_yaml'
                    }
            
            # Fallback: try to extract from directory naming convention
            problem_dir_name = problem_path.name
            if '_' in problem_dir_name:
                parts = problem_dir_name.split('_')
                if len(parts) >= 2:
                    potential_parent_id = parts[0]
                    
                    # Verify parent exists
                    canonical_path = self.git_repo_path / 'canonical' / potential_parent_id
                    if canonical_path.exists():
                        return {
                            'parent_id': potential_parent_id,
                            'child_id': problem_path.name,
                            'relationship_type': self._determine_problem_type(problem_path),
                            'metadata': {},
                            'detection_method': 'directory_naming'
                        }
            
            return None
            
        except Exception as e:
            logger.error(f"Error detecting parent relationship for {problem_path}: {e}")
            return None
    
    async def _detect_child_relationships(self, parent_id: str) -> List[Dict[str, Any]]:
        """Detect child relationships for a canonical problem."""
        relationships = []
        
        try:
            # Check derived problems
            derived_dir = self.git_repo_path / 'derived'
            if derived_dir.exists():
                for child_dir in derived_dir.iterdir():
                    if child_dir.is_dir() and child_dir.name.startswith(f"{parent_id}_"):
                        relationships.append({
                            'parent_id': parent_id,
                            'child_id': child_dir.name,
                            'relationship_type': 'derived',
                            'metadata': {},
                            'detection_method': 'directory_scan'
                        })
            
            # Check variant problems
            variants_dir = self.git_repo_path / 'variants'
            if variants_dir.exists():
                for child_dir in variants_dir.iterdir():
                    if child_dir.is_dir() and child_dir.name.startswith(f"{parent_id}_var_"):
                        relationships.append({
                            'parent_id': parent_id,
                            'child_id': child_dir.name,
                            'relationship_type': 'variant',
                            'metadata': {},
                            'detection_method': 'directory_scan'
                        })
            
            return relationships
            
        except Exception as e:
            logger.error(f"Error detecting child relationships for {parent_id}: {e}")
            return []
    
    def _determine_problem_type(self, problem_path: Path) -> str:
        """Determine problem type from path."""
        path_parts = problem_path.parts
        
        if 'canonical' in path_parts:
            return 'canonical'
        elif 'derived' in path_parts:
            return 'derived'
        elif 'variants' in path_parts:
            return 'variant'
        else:
            return 'unknown'


class GitCommitTracker:
    """
    Tracker for Git commits to enable incremental sync management.
    
    Monitors Git commit history and identifies changes that need
    to be synchronized to the database.
    """
    
    def __init__(self, git_repo_path: Path):
        self.git_repo_path = Path(git_repo_path)
        self._commit_cache = {}
    
    async def get_commits_since(self, since_commit: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get Git commits since the specified commit.
        
        Args:
            since_commit: Commit hash to start from (None for all commits)
            
        Returns:
            List of commit information dictionaries
        """
        try:
            import subprocess
            
            # Build git log command
            cmd = ['git', 'log', '--pretty=format:%H|%an|%ae|%ad|%s', '--date=iso']
            
            if since_commit:
                cmd.append(f'{since_commit}..HEAD')
            
            # Execute git log
            result = subprocess.run(
                cmd,
                cwd=self.git_repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            commits = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    parts = line.split('|', 4)
                    if len(parts) == 5:
                        commits.append({
                            'hash': parts[0],
                            'author_name': parts[1],
                            'author_email': parts[2],
                            'timestamp': datetime.fromisoformat(parts[3].replace(' ', 'T')),
                            'message': parts[4],
                            'changed_files': await self._get_changed_files_in_commit(parts[0])
                        })
            
            return commits
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Git log command failed: {e}")
            return []
        except Exception as e:
            logger.error(f"Error getting Git commits: {e}")
            return []
    
    async def _get_changed_files_in_commit(self, commit_hash: str) -> List[str]:
        """Get files changed in a specific commit."""
        try:
            import subprocess
            
            result = subprocess.run(
                ['git', 'show', '--name-only', '--pretty=format:', commit_hash],
                cwd=self.git_repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            files = [f.strip() for f in result.stdout.strip().split('\n') if f.strip()]
            return files
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Git show command failed for commit {commit_hash}: {e}")
            return []
        except Exception as e:
            logger.error(f"Error getting changed files for commit {commit_hash}: {e}")
            return []
    
    async def get_current_commit_hash(self) -> Optional[str]:
        """Get the current Git commit hash."""
        try:
            import subprocess
            
            result = subprocess.run(
                ['git', 'rev-parse', 'HEAD'],
                cwd=self.git_repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            return result.stdout.strip()
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Git rev-parse command failed: {e}")
            return None
        except Exception as e:
            logger.error(f"Error getting current commit hash: {e}")
            return None


class GitDatabaseExtractor:
    """
    Main extraction engine that coordinates all extraction components.
    
    This class orchestrates YAML parsing, LaTeX extraction, relationship
    detection, and Git commit tracking to prepare data for database insertion.
    """
    
    def __init__(self, git_repo_path: Path):
        self.git_repo_path = Path(git_repo_path)
        
        # Initialize component extractors
        self.yaml_parser = YAMLMetadataParser()
        self.latex_extractor = LaTeXContentExtractor()
        self.relationship_detector = RelationshipDetector(git_repo_path)
        self.commit_tracker = GitCommitTracker(git_repo_path)
        
        # Extraction state
        self._extraction_cache = {}
        self._last_extraction_time = None
    
    async def extract_all_problems(self) -> ExtractionResult:
        """
        Extract data for all problems in the repository.
        
        Returns:
            ExtractionResult with extraction statistics and any errors
        """
        extraction_id = f"full_extraction_{datetime.now().isoformat()}"
        start_time = datetime.now()
        
        result = ExtractionResult(
            extraction_id=extraction_id,
            timestamp=start_time,
            problems_extracted=0,
            relationships_extracted=0,
            content_sections_extracted=0
        )
        
        try:
            # Extract from all problem directories
            for problem_type in ['canonical', 'derived', 'variants']:
                problem_dir = self.git_repo_path / problem_type
                if problem_dir.exists():
                    async for problem_data in self._extract_problems_from_directory(problem_dir):
                        result.problems_extracted += 1
                        result.content_sections_extracted += len(problem_data.content_sections)
                        result.relationships_extracted += len(problem_data.relationships)
            
            # Calculate performance metrics
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result.performance_metrics = {
                'extraction_duration_seconds': duration,
                'problems_per_second': result.problems_extracted / max(duration, 0.1),
                'total_files_processed': result.problems_extracted * 2,  # metadata + content files
                'average_extraction_time_per_problem': duration / max(result.problems_extracted, 1)
            }
            
            logger.info(f"Full extraction completed: {result.problems_extracted} problems in {duration:.2f}s")
            
        except Exception as e:
            result.errors.append(f"Full extraction failed: {e}")
            logger.error(f"Full extraction error: {e}")
        
        return result
    
    async def extract_incremental_changes(self, since_commit: Optional[str] = None) -> ExtractionResult:
        """
        Extract data for problems that have changed since the specified commit.
        
        Args:
            since_commit: Git commit hash to start from
            
        Returns:
            ExtractionResult with extraction statistics and any errors
        """
        extraction_id = f"incremental_extraction_{datetime.now().isoformat()}"
        start_time = datetime.now()
        
        result = ExtractionResult(
            extraction_id=extraction_id,
            timestamp=start_time,
            problems_extracted=0,
            relationships_extracted=0,
            content_sections_extracted=0
        )
        
        try:
            # Get commits since the specified commit
            commits = await self.commit_tracker.get_commits_since(since_commit)
            
            # Collect all changed files
            changed_files = set()
            for commit in commits:
                changed_files.update(commit['changed_files'])
            
            # Filter for Maya-relevant files
            maya_files = self._filter_maya_files(changed_files)
            
            # Extract data for changed problems
            processed_problems = set()
            for file_path in maya_files:
                problem_dir = self._get_problem_directory(Path(file_path))
                if problem_dir and problem_dir.name not in processed_problems:
                    try:
                        problem_data = await self._extract_single_problem(problem_dir)
                        if problem_data:
                            result.problems_extracted += 1
                            result.content_sections_extracted += len(problem_data.content_sections)
                            result.relationships_extracted += len(problem_data.relationships)
                            processed_problems.add(problem_dir.name)
                    except Exception as e:
                        result.errors.append(f"Error extracting {problem_dir}: {e}")
            
            # Calculate performance metrics
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            result.performance_metrics = {
                'extraction_duration_seconds': duration,
                'commits_processed': len(commits),
                'files_changed': len(changed_files),
                'maya_files_changed': len(maya_files),
                'problems_per_second': result.problems_extracted / max(duration, 0.1)
            }
            
            logger.info(f"Incremental extraction completed: {result.problems_extracted} problems in {duration:.2f}s")
            
        except Exception as e:
            result.errors.append(f"Incremental extraction failed: {e}")
            logger.error(f"Incremental extraction error: {e}")
        
        return result
    
    async def extract_single_problem(self, problem_id: str) -> Optional[ProblemExtractionData]:
        """
        Extract data for a single problem by ID.
        
        Args:
            problem_id: Unique identifier for the problem
            
        Returns:
            ProblemExtractionData or None if problem not found
        """
        # Find problem directory
        for problem_type in ['canonical', 'derived', 'variants']:
            problem_dir = self.git_repo_path / problem_type / problem_id
            if problem_dir.exists():
                return await self._extract_single_problem(problem_dir)
        
        return None
    
    async def _extract_problems_from_directory(self, directory: Path):
        """Async generator to extract problems from a directory."""
        try:
            for problem_dir in directory.iterdir():
                if problem_dir.is_dir():
                    problem_data = await self._extract_single_problem(problem_dir)
                    if problem_data:
                        yield problem_data
        except Exception as e:
            logger.error(f"Error extracting from directory {directory}: {e}")
    
    async def _extract_single_problem(self, problem_dir: Path) -> Optional[ProblemExtractionData]:
        """Extract data for a single problem directory."""
        try:
            problem_id = problem_dir.name
            problem_type = self._determine_problem_type(problem_dir)
            
            # Extract metadata
            metadata_file = problem_dir / 'metadata.yaml'
            metadata = {}
            if metadata_file.exists():
                metadata = await self.yaml_parser.parse_metadata_file(metadata_file)
            
            # Extract parent relationship if applicable
            parent_file = problem_dir / 'parent.yaml'
            if parent_file.exists():
                parent_data = await self.yaml_parser.parse_parent_file(parent_file)
                metadata['parent_relationship'] = parent_data
            
            # Extract LaTeX content
            content_sections = await self.latex_extractor.extract_latex_content(problem_dir)
            
            # Detect relationships
            relationships = await self.relationship_detector.detect_relationships(problem_dir)
            
            # Calculate file hash for change detection
            file_hash = await self._calculate_directory_hash(problem_dir)
            
            return ProblemExtractionData(
                problem_id=problem_id,
                problem_type=problem_type,
                file_path=problem_dir,
                metadata=metadata,
                content_sections=content_sections,
                relationships=relationships,
                file_hash=file_hash,
                last_modified=datetime.fromtimestamp(problem_dir.stat().st_mtime),
                extraction_timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error extracting problem {problem_dir}: {e}")
            return None
    
    def _filter_maya_files(self, file_paths: Set[str]) -> List[Path]:
        """Filter file paths to only include Maya-relevant files."""
        maya_files = []
        
        for file_path_str in file_paths:
            file_path = Path(file_path_str)
            
            # Include files in canonical/, derived/, variants/ directories
            if any(part in ['canonical', 'derived', 'variants'] for part in file_path.parts):
                maya_files.append(file_path)
            
            # Include .maya/ configuration files
            elif '.maya' in file_path.parts:
                maya_files.append(file_path)
        
        return maya_files
    
    def _get_problem_directory(self, file_path: Path) -> Optional[Path]:
        """Get the problem directory containing the file."""
        # Find the problem directory in the path
        for i, part in enumerate(file_path.parts):
            if part in ['canonical', 'derived', 'variants'] and i + 1 < len(file_path.parts):
                return self.git_repo_path / Path(*file_path.parts[:i+2])
        return None
    
    def _determine_problem_type(self, problem_path: Path) -> str:
        """Determine problem type from path."""
        path_parts = problem_path.parts
        
        if 'canonical' in path_parts:
            return 'canonical'
        elif 'derived' in path_parts:
            return 'derived'
        elif 'variants' in path_parts:
            return 'variant'
        else:
            return 'unknown'
    
    async def _calculate_directory_hash(self, directory: Path) -> str:
        """Calculate hash for directory contents to detect changes."""
        try:
            hash_md5 = hashlib.md5()
            
            # Hash all relevant files in the directory
            for file_path in sorted(directory.glob('*')):
                if file_path.is_file() and file_path.suffix in ['.yaml', '.tex']:
                    with open(file_path, 'rb') as f:
                        hash_md5.update(f.read())
            
            return hash_md5.hexdigest()
            
        except Exception as e:
            logger.error(f"Error calculating directory hash for {directory}: {e}")
            return ''