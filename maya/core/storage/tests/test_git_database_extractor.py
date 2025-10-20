"""
Tests for Git-to-Database Extraction Engine

This module tests the extraction engine components that parse Git repository
data and prepare it for database insertion.
"""

import pytest
import tempfile
import yaml
from pathlib import Path
from datetime import datetime
from unittest.mock import AsyncMock, patch

from maya.core.storage.git_database_extractor import (
    GitDatabaseExtractor,
    YAMLMetadataParser,
    LaTeXContentExtractor,
    RelationshipDetector,
    GitCommitTracker,
    ExtractionResult,
    ProblemExtractionData
)


class TestYAMLMetadataParser:
    """Test YAML metadata parsing functionality."""
    
    @pytest.fixture
    def parser(self):
        return YAMLMetadataParser()
    
    @pytest.fixture
    def temp_metadata_file(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            metadata = {
                'problem_id': 'test_001',
                'subject': 'physics',
                'chapter': 'mechanics',
                'topics': ['kinematics', 'dynamics'],
                'difficulty': 3,
                'tags': ['conceptual'],
                'status': 'draft'
            }
            yaml.dump(metadata, f)
            yield Path(f.name)
        Path(f.name).unlink()
    
    @pytest.mark.asyncio
    async def test_parse_metadata_file(self, parser, temp_metadata_file):
        """Test parsing a valid metadata file."""
        result = await parser.parse_metadata_file(temp_metadata_file)
        
        assert result['problem_id'] == 'test_001'
        assert result['subject'] == 'physics'
        assert result['chapter'] == 'mechanics'
        assert result['topics'] == ['kinematics', 'dynamics']
        assert result['difficulty'] == 3
        assert result['tags'] == ['conceptual']
        assert result['status'] == 'draft'
        
        # Check computed fields
        assert 'file_path' in result
        assert 'file_size' in result
        assert 'last_modified' in result
    
    @pytest.mark.asyncio
    async def test_parse_nonexistent_file(self, parser):
        """Test parsing a non-existent file raises ValueError."""
        with pytest.raises(ValueError, match="Metadata file not found"):
            await parser.parse_metadata_file(Path('/nonexistent/file.yaml'))
    
    @pytest.mark.asyncio
    async def test_parse_empty_metadata_file(self, parser):
        """Test parsing an empty metadata file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write('')  # Empty file
            temp_file = Path(f.name)
        
        try:
            result = await parser.parse_metadata_file(temp_file)
            
            # Should have default values
            assert 'problem_id' in result
            assert result['difficulty'] == 1
            assert result['topics'] == []
            assert result['tags'] == []
            
        finally:
            temp_file.unlink()


class TestLaTeXContentExtractor:
    """Test LaTeX content extraction functionality."""
    
    @pytest.fixture
    def extractor(self):
        return LaTeXContentExtractor()
    
    @pytest.fixture
    def temp_problem_dir(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            problem_dir = Path(temp_dir) / 'test_problem'
            problem_dir.mkdir()
            
            # Create problem.tex
            problem_tex = problem_dir / 'problem.tex'
            with open(problem_tex, 'w') as f:
                f.write(r'''
\documentclass{article}
\begin{document}
A particle moves with velocity $v = 10 \text{ m/s}$.
Calculate the kinetic energy using $E_k = \frac{1}{2}mv^2$.
\end{document}
''')
            
            # Create solution.tex
            solution_tex = problem_dir / 'solution.tex'
            with open(solution_tex, 'w') as f:
                f.write(r'''
\documentclass{article}
\begin{document}
The kinetic energy is:
$$E_k = \frac{1}{2}mv^2 = \frac{1}{2} \cdot 2 \cdot 10^2 = 100 \text{ J}$$
\end{document}
''')
            
            yield problem_dir
    
    @pytest.mark.asyncio
    async def test_extract_latex_content(self, extractor, temp_problem_dir):
        """Test extracting LaTeX content from problem directory."""
        result = await extractor.extract_latex_content(temp_problem_dir)
        
        assert result['problem_id'] == temp_problem_dir.name
        assert 'content_sections' in result
        assert 'problem' in result['content_sections']
        assert 'solution' in result['content_sections']
        
        # Check problem section
        problem_section = result['content_sections']['problem']
        assert 'raw_latex' in problem_section
        assert 'parsed_text' in problem_section
        assert 'math_expressions' in problem_section
        assert 'word_count' in problem_section
        assert 'complexity_score' in problem_section
        
        # Check that math expressions were extracted
        assert len(problem_section['math_expressions']) > 0
        
        # Check total metrics
        assert result['total_word_count'] > 0
        assert result['total_math_expressions'] > 0
        assert result['average_complexity_score'] >= 0
    
    @pytest.mark.asyncio
    async def test_extract_math_expressions(self, extractor):
        """Test extraction of mathematical expressions."""
        latex_content = r'''
        Inline math: $E = mc^2$
        Display math: $$F = ma$$
        Equation: \begin{equation} x = \frac{-b \pm \sqrt{b^2-4ac}}{2a} \end{equation}
        '''
        
        expressions = await extractor._extract_math_expressions(latex_content)
        
        assert len(expressions) >= 3
        assert 'E = mc^2' in expressions
        assert 'F = ma' in expressions
    
    @pytest.mark.asyncio
    async def test_parse_latex_to_text(self, extractor):
        """Test parsing LaTeX to plain text."""
        latex_content = r'\textbf{Bold text} and \emph{emphasized text} with $math$.'
        
        text = await extractor._parse_latex_to_text(latex_content)
        
        # Should remove LaTeX commands but keep content
        assert 'Bold text' in text
        assert 'emphasized text' in text
        assert '\\textbf' not in text
        assert '\\emph' not in text


class TestRelationshipDetector:
    """Test relationship detection functionality."""
    
    @pytest.fixture
    def temp_git_repo(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_dir = Path(temp_dir)
            
            # Create directory structure
            canonical_dir = repo_dir / 'canonical' / 'phy_001'
            canonical_dir.mkdir(parents=True)
            
            derived_dir = repo_dir / 'derived' / 'phy_001_mcq_single'
            derived_dir.mkdir(parents=True)
            
            variant_dir = repo_dir / 'variants' / 'phy_001_var_001'
            variant_dir.mkdir(parents=True)
            
            # Create parent.yaml in derived problem
            parent_yaml = derived_dir / 'parent.yaml'
            with open(parent_yaml, 'w') as f:
                yaml.dump({
                    'parent_id': 'phy_001',
                    'relationship_type': 'derived',
                    'derived_type': 'mcq_single'
                }, f)
            
            yield repo_dir
    
    @pytest.fixture
    def detector(self, temp_git_repo):
        return RelationshipDetector(temp_git_repo)
    
    @pytest.mark.asyncio
    async def test_detect_parent_relationship(self, detector, temp_git_repo):
        """Test detection of parent relationships."""
        derived_dir = temp_git_repo / 'derived' / 'phy_001_mcq_single'
        
        relationship = await detector._detect_parent_relationship(derived_dir)
        
        assert relationship is not None
        assert relationship['parent_id'] == 'phy_001'
        assert relationship['child_id'] == 'phy_001_mcq_single'
        assert relationship['relationship_type'] == 'derived'
        assert relationship['detection_method'] == 'parent_yaml'
    
    @pytest.mark.asyncio
    async def test_detect_child_relationships(self, detector, temp_git_repo):
        """Test detection of child relationships."""
        relationships = await detector._detect_child_relationships('phy_001')
        
        assert len(relationships) >= 2  # Should find derived and variant
        
        # Check for derived relationship
        derived_rel = next((r for r in relationships if r['relationship_type'] == 'derived'), None)
        assert derived_rel is not None
        assert derived_rel['parent_id'] == 'phy_001'
        assert derived_rel['child_id'] == 'phy_001_mcq_single'
        
        # Check for variant relationship
        variant_rel = next((r for r in relationships if r['relationship_type'] == 'variant'), None)
        assert variant_rel is not None
        assert variant_rel['parent_id'] == 'phy_001'
        assert variant_rel['child_id'] == 'phy_001_var_001'


class TestGitDatabaseExtractor:
    """Test the main extraction engine."""
    
    @pytest.fixture
    def temp_git_repo(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_dir = Path(temp_dir)
            
            # Create a simple problem structure
            canonical_dir = repo_dir / 'canonical' / 'test_001'
            canonical_dir.mkdir(parents=True)
            
            # Create metadata.yaml
            metadata_file = canonical_dir / 'metadata.yaml'
            with open(metadata_file, 'w') as f:
                yaml.dump({
                    'problem_id': 'test_001',
                    'subject': 'physics',
                    'difficulty': 2
                }, f)
            
            # Create problem.tex
            problem_tex = canonical_dir / 'problem.tex'
            with open(problem_tex, 'w') as f:
                f.write(r'Simple problem with $E = mc^2$.')
            
            yield repo_dir
    
    @pytest.fixture
    def extractor(self, temp_git_repo):
        return GitDatabaseExtractor(temp_git_repo)
    
    @pytest.mark.asyncio
    async def test_extract_single_problem(self, extractor, temp_git_repo):
        """Test extracting a single problem."""
        result = await extractor.extract_single_problem('test_001')
        
        assert result is not None
        assert result.problem_id == 'test_001'
        assert result.problem_type == 'canonical'
        assert result.metadata['subject'] == 'physics'
        assert result.metadata['difficulty'] == 2
        
        # Check content extraction
        assert 'content_sections' in result.content_sections
        
        # Check file hash
        assert result.file_hash != ''
        
        # Check timestamps
        assert isinstance(result.last_modified, datetime)
        assert isinstance(result.extraction_timestamp, datetime)
    
    @pytest.mark.asyncio
    async def test_extract_nonexistent_problem(self, extractor):
        """Test extracting a non-existent problem returns None."""
        result = await extractor.extract_single_problem('nonexistent')
        assert result is None
    
    @pytest.mark.asyncio
    @patch('subprocess.run')
    async def test_extract_all_problems(self, mock_subprocess, extractor, temp_git_repo):
        """Test extracting all problems from repository."""
        # Mock subprocess calls for git operations
        mock_subprocess.return_value.stdout = ''
        mock_subprocess.return_value.returncode = 0
        
        result = await extractor.extract_all_problems()
        
        assert isinstance(result, ExtractionResult)
        assert result.problems_extracted >= 1  # Should find at least our test problem
        assert len(result.errors) == 0  # Should have no errors
        assert 'extraction_duration_seconds' in result.performance_metrics