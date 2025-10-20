"""
Tests for the conflict resolution classes.

This module tests conflict resolution functionality for Maya LaTeX files
and metadata with intelligent conflict detection and resolution strategies.
"""

import pytest
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
import yaml

from maya.core.collaboration.conflict_resolution import (
    ConflictType, ConflictMarker, ConflictResolution,
    LaTeXConflictResolver, MetadataConflictResolver, ConflictResolutionManager
)


class TestConflictMarker:
    """Test ConflictMarker dataclass."""
    
    def test_conflict_marker_creation(self):
        """Test ConflictMarker creation."""
        marker = ConflictMarker(
            start_line=5,
            separator_line=10,
            end_line=15,
            ours_content=['line1', 'line2'],
            theirs_content=['line3', 'line4']
        )
        
        assert marker.start_line == 5
        assert marker.separator_line == 10
        assert marker.end_line == 15
        assert marker.ours_content == ['line1', 'line2']
        assert marker.theirs_content == ['line3', 'line4']
        assert marker.base_content is None


class TestConflictResolution:
    """Test ConflictResolution dataclass."""
    
    def test_conflict_resolution_creation(self):
        """Test ConflictResolution creation."""
        resolution = ConflictResolution(
            conflict_type=ConflictType.LATEX_CONTENT,
            resolution_strategy="merge",
            resolved_content="merged content",
            confidence=0.8,
            manual_review_needed=False,
            explanation="Merged successfully"
        )
        
        assert resolution.conflict_type == ConflictType.LATEX_CONTENT
        assert resolution.resolution_strategy == "merge"
        assert resolution.resolved_content == "merged content"
        assert resolution.confidence == 0.8
        assert resolution.manual_review_needed is False
        assert resolution.explanation == "Merged successfully"


class TestLaTeXConflictResolver:
    """Test LaTeX conflict resolution."""
    
    @pytest.fixture
    def latex_resolver(self):
        """Create LaTeXConflictResolver instance."""
        return LaTeXConflictResolver()
    
    def test_detect_conflicts_simple(self, latex_resolver):
        """Test detection of simple conflicts."""
        content = """Line 1
Line 2
<<<<<<< HEAD
Our content
=======
Their content
>>>>>>> branch
Line 3"""
        
        conflicts = latex_resolver.detect_conflicts(content)
        
        assert len(conflicts) == 1
        conflict = conflicts[0]
        assert conflict.start_line == 2
        assert conflict.separator_line == 4
        assert conflict.end_line == 6
        assert conflict.ours_content == ['Our content']
        assert conflict.theirs_content == ['Their content']
    
    def test_detect_conflicts_multiple(self, latex_resolver):
        """Test detection of multiple conflicts."""
        content = """Line 1
<<<<<<< HEAD
First our content
=======
First their content
>>>>>>> branch
Line 2
<<<<<<< HEAD
Second our content
=======
Second their content
>>>>>>> branch
Line 3"""
        
        conflicts = latex_resolver.detect_conflicts(content)
        
        assert len(conflicts) == 2
        
        # First conflict
        assert conflicts[0].ours_content == ['First our content']
        assert conflicts[0].theirs_content == ['First their content']
        
        # Second conflict
        assert conflicts[1].ours_content == ['Second our content']
        assert conflicts[1].theirs_content == ['Second their content']
    
    def test_detect_conflicts_multiline(self, latex_resolver):
        """Test detection of multiline conflicts."""
        content = """<<<<<<< HEAD
Line 1 ours
Line 2 ours
Line 3 ours
=======
Line 1 theirs
Line 2 theirs
>>>>>>> branch"""
        
        conflicts = latex_resolver.detect_conflicts(content)
        
        assert len(conflicts) == 1
        conflict = conflicts[0]
        assert len(conflict.ours_content) == 3
        assert len(conflict.theirs_content) == 2
        assert conflict.ours_content == ['Line 1 ours', 'Line 2 ours', 'Line 3 ours']
        assert conflict.theirs_content == ['Line 1 theirs', 'Line 2 theirs']
    
    def test_detect_conflicts_no_conflicts(self, latex_resolver):
        """Test detection when no conflicts exist."""
        content = """Line 1
Line 2
Line 3"""
        
        conflicts = latex_resolver.detect_conflicts(content)
        assert len(conflicts) == 0
    
    def test_resolve_latex_conflict_empty_ours(self, latex_resolver):
        """Test resolving conflict where our side is empty."""
        conflict = ConflictMarker(
            start_line=0,
            separator_line=1,
            end_line=3,
            ours_content=[''],
            theirs_content=['New content']
        )
        
        resolution = latex_resolver.resolve_latex_conflict(conflict)
        
        assert resolution.conflict_type == ConflictType.LATEX_CONTENT
        assert resolution.resolution_strategy == "accept_addition"
        assert resolution.resolved_content == "New content"
        assert resolution.confidence == 0.9
        assert "addition from incoming" in resolution.explanation
    
    def test_resolve_latex_conflict_empty_theirs(self, latex_resolver):
        """Test resolving conflict where their side is empty."""
        conflict = ConflictMarker(
            start_line=0,
            separator_line=1,
            end_line=3,
            ours_content=['Existing content'],
            theirs_content=['']
        )
        
        resolution = latex_resolver.resolve_latex_conflict(conflict)
        
        assert resolution.resolution_strategy == "keep_existing"
        assert resolution.resolved_content == "Existing content"
        assert resolution.confidence == 0.9
    
    def test_resolve_latex_conflict_mathematical_content(self, latex_resolver):
        """Test resolving conflict with mathematical content."""
        conflict = ConflictMarker(
            start_line=0,
            separator_line=2,
            end_line=4,
            ours_content=['$E = mc^2$'],
            theirs_content=['$E = mc^{2}$']
        )
        
        resolution = latex_resolver.resolve_latex_conflict(conflict)
        
        # Should detect mathematical content and apply appropriate strategy
        assert resolution.conflict_type == ConflictType.LATEX_CONTENT
        assert resolution.confidence > 0.0
    
    def test_resolve_latex_conflict_complex_manual_review(self, latex_resolver):
        """Test resolving complex conflict requiring manual review."""
        conflict = ConflictMarker(
            start_line=0,
            separator_line=3,
            end_line=6,
            ours_content=['Complex content 1', 'With multiple lines'],
            theirs_content=['Different complex content', 'Also multiple lines']
        )
        
        resolution = latex_resolver.resolve_latex_conflict(conflict)
        
        # Complex conflicts should require manual review
        assert resolution.manual_review_needed or resolution.confidence < 0.8
    
    def test_extract_latex_environments(self, latex_resolver):
        """Test LaTeX environment extraction."""
        text = """
        \\begin{equation}
        E = mc^2
        \\end{equation}
        
        \\begin{align}
        x &= 1 \\\\
        y &= 2
        \\end{align}
        """
        
        environments = latex_resolver._extract_latex_environments(text)
        
        assert 'equation' in environments
        assert 'align' in environments
        assert len(environments['equation']) == 1
        assert len(environments['align']) == 1
    
    def test_extract_maya_commands(self, latex_resolver):
        """Test Maya command extraction."""
        text = """
        \\problem{This is a problem}
        \\solution{This is the solution}
        \\difficulty{3}
        """
        
        commands = latex_resolver._extract_maya_commands(text)
        
        assert 'problem' in commands
        assert 'solution' in commands
        assert 'difficulty' in commands
    
    def test_is_mathematical_content(self, latex_resolver):
        """Test mathematical content detection."""
        math_text = "The equation is $E = mc^2$ and \\frac{1}{2}mv^2"
        non_math_text = "This is just regular text without math"
        
        assert latex_resolver._is_mathematical_content(math_text) is True
        assert latex_resolver._is_mathematical_content(non_math_text) is False
    
    def test_intelligent_line_merge(self, latex_resolver):
        """Test intelligent line-by-line merge."""
        ours_lines = ['Line 1', 'Line 2', 'Line 3']
        theirs_lines = ['Line 1', 'Modified Line 2', 'Line 3', 'Line 4']
        
        resolution = latex_resolver._intelligent_line_merge(ours_lines, theirs_lines)
        
        assert resolution is not None
        assert resolution.resolution_strategy == "intelligent_line_merge"
        assert resolution.confidence == 0.6


class TestMetadataConflictResolver:
    """Test metadata conflict resolution."""
    
    @pytest.fixture
    def metadata_resolver(self):
        """Create MetadataConflictResolver instance."""
        return MetadataConflictResolver()
    
    def test_resolve_yaml_conflict_success(self, metadata_resolver):
        """Test successful YAML conflict resolution."""
        conflict = ConflictMarker(
            start_line=0,
            separator_line=3,
            end_line=6,
            ours_content=[
                'problem_id: phy_001',
                'difficulty: 3',
                'tags: ["physics", "mechanics"]'
            ],
            theirs_content=[
                'problem_id: phy_001',
                'difficulty: 4',
                'tags: ["physics", "mechanics", "rotation"]'
            ]
        )
        
        resolution = metadata_resolver.resolve_yaml_conflict(conflict)
        
        assert resolution.conflict_type == ConflictType.METADATA_FIELD
        assert resolution.resolution_strategy == "yaml_merge"
        assert resolution.confidence == 0.9
        
        # Check that YAML was merged
        resolved_yaml = yaml.safe_load(resolution.resolved_content)
        assert resolved_yaml['problem_id'] == 'phy_001'
        assert 'physics' in resolved_yaml['tags']
        assert 'mechanics' in resolved_yaml['tags']
        assert 'rotation' in resolved_yaml['tags']
    
    def test_resolve_yaml_conflict_parse_error(self, metadata_resolver):
        """Test YAML conflict resolution with parse error."""
        conflict = ConflictMarker(
            start_line=0,
            separator_line=2,
            end_line=4,
            ours_content=['invalid: yaml: content'],
            theirs_content=['also: invalid: yaml']
        )
        
        resolution = metadata_resolver.resolve_yaml_conflict(conflict)
        
        assert resolution.conflict_type == ConflictType.YAML_STRUCTURE
        assert resolution.resolution_strategy == "manual_review"
        assert resolution.confidence == 0.0
        assert resolution.manual_review_needed is True
    
    def test_merge_yaml_dicts_simple(self, metadata_resolver):
        """Test simple YAML dictionary merge."""
        ours = {'a': 1, 'b': 2}
        theirs = {'b': 3, 'c': 4}
        
        merged = metadata_resolver._merge_yaml_dicts(ours, theirs)
        
        assert merged['a'] == 1
        assert merged['b'] == 3  # theirs takes precedence
        assert merged['c'] == 4
    
    def test_merge_yaml_dicts_nested(self, metadata_resolver):
        """Test nested YAML dictionary merge."""
        ours = {
            'metadata': {'version': 1, 'author': 'alice'},
            'tags': ['physics']
        }
        theirs = {
            'metadata': {'version': 2, 'reviewer': 'bob'},
            'tags': ['physics', 'mechanics']
        }
        
        merged = metadata_resolver._merge_yaml_dicts(ours, theirs)
        
        assert merged['metadata']['version'] == 2  # theirs takes precedence
        assert merged['metadata']['author'] == 'alice'  # preserved from ours
        assert merged['metadata']['reviewer'] == 'bob'  # added from theirs
        assert 'physics' in merged['tags']
        assert 'mechanics' in merged['tags']
    
    def test_merge_yaml_dicts_lists(self, metadata_resolver):
        """Test YAML list merge."""
        ours = ['a', 'b', 'c']
        theirs = ['b', 'c', 'd']
        
        merged = metadata_resolver._merge_yaml_dicts(ours, theirs)
        
        assert 'a' in merged
        assert 'b' in merged
        assert 'c' in merged
        assert 'd' in merged
        assert len(merged) == 4  # No duplicates
    
    def test_merge_yaml_dicts_scalars(self, metadata_resolver):
        """Test scalar value merge."""
        # Test different scalar combinations
        assert metadata_resolver._merge_yaml_dicts('', 'value') == 'value'
        assert metadata_resolver._merge_yaml_dicts('value', '') == 'value'
        assert metadata_resolver._merge_yaml_dicts('same', 'same') == 'same'
        assert metadata_resolver._merge_yaml_dicts('ours', 'theirs') == 'theirs'


class TestConflictResolutionManager:
    """Test ConflictResolutionManager."""
    
    @pytest.fixture
    def temp_repo_path(self, tmp_path):
        """Create temporary repository path."""
        return tmp_path / "test_repo"
    
    @pytest.fixture
    def conflict_manager(self, temp_repo_path):
        """Create ConflictResolutionManager instance."""
        temp_repo_path.mkdir(parents=True, exist_ok=True)
        return ConflictResolutionManager(temp_repo_path)
    
    def test_initialization(self, temp_repo_path):
        """Test ConflictResolutionManager initialization."""
        manager = ConflictResolutionManager(temp_repo_path)
        
        assert manager.repo_path == temp_repo_path
        assert isinstance(manager.latex_resolver, LaTeXConflictResolver)
        assert isinstance(manager.metadata_resolver, MetadataConflictResolver)
    
    def test_find_conflicted_files_success(self, conflict_manager):
        """Test finding conflicted files successfully."""
        mock_result = Mock()
        mock_result.stdout = "file1.tex\nfile2.yaml\nfile3.png"
        mock_result.returncode = 0
        
        with patch('subprocess.run', return_value=mock_result) as mock_run:
            conflicted_files = conflict_manager.find_conflicted_files()
            
            mock_run.assert_called_once_with(
                ["git", "diff", "--name-only", "--diff-filter=U"],
                cwd=conflict_manager.repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            assert len(conflicted_files) == 3
            assert conflict_manager.repo_path / "file1.tex" in conflicted_files
            assert conflict_manager.repo_path / "file2.yaml" in conflicted_files
            assert conflict_manager.repo_path / "file3.png" in conflicted_files
    
    def test_find_conflicted_files_no_conflicts(self, conflict_manager):
        """Test finding conflicted files when none exist."""
        mock_result = Mock()
        mock_result.stdout = ""
        mock_result.returncode = 0
        
        with patch('subprocess.run', return_value=mock_result):
            conflicted_files = conflict_manager.find_conflicted_files()
            assert len(conflicted_files) == 0
    
    def test_find_conflicted_files_error(self, conflict_manager):
        """Test finding conflicted files with Git error."""
        with patch('subprocess.run', side_effect=subprocess.CalledProcessError(1, 'git')):
            conflicted_files = conflict_manager.find_conflicted_files()
            assert len(conflicted_files) == 0
    
    def test_resolve_file_conflicts_tex_file(self, conflict_manager):
        """Test resolving conflicts in a .tex file."""
        tex_content = """Line 1
<<<<<<< HEAD
Our LaTeX content
=======
Their LaTeX content
>>>>>>> branch
Line 2"""
        
        tex_file = conflict_manager.repo_path / "problem.tex"
        
        with patch('builtins.open', mock_open(read_data=tex_content)):
            with patch.object(conflict_manager.latex_resolver, 'resolve_latex_conflict') as mock_resolve:
                mock_resolution = ConflictResolution(
                    conflict_type=ConflictType.LATEX_CONTENT,
                    resolution_strategy="merge",
                    resolved_content="Merged content",
                    confidence=0.8
                )
                mock_resolve.return_value = mock_resolution
                
                resolutions = conflict_manager.resolve_file_conflicts(tex_file)
                
                assert len(resolutions) == 1
                assert resolutions[0] == mock_resolution
                mock_resolve.assert_called_once()
    
    def test_resolve_file_conflicts_yaml_file(self, conflict_manager):
        """Test resolving conflicts in a .yaml file."""
        yaml_content = """key1: value1
<<<<<<< HEAD
key2: our_value
=======
key2: their_value
>>>>>>> branch
key3: value3"""
        
        yaml_file = conflict_manager.repo_path / "metadata.yaml"
        
        with patch('builtins.open', mock_open(read_data=yaml_content)):
            with patch.object(conflict_manager.metadata_resolver, 'resolve_yaml_conflict') as mock_resolve:
                mock_resolution = ConflictResolution(
                    conflict_type=ConflictType.METADATA_FIELD,
                    resolution_strategy="yaml_merge",
                    resolved_content="merged yaml",
                    confidence=0.9
                )
                mock_resolve.return_value = mock_resolution
                
                resolutions = conflict_manager.resolve_file_conflicts(yaml_file)
                
                assert len(resolutions) == 1
                assert resolutions[0] == mock_resolution
                mock_resolve.assert_called_once()
    
    def test_resolve_file_conflicts_generic_file(self, conflict_manager):
        """Test resolving conflicts in a generic file."""
        generic_content = """Line 1
<<<<<<< HEAD
Our content
=======
Their content
>>>>>>> branch
Line 2"""
        
        generic_file = conflict_manager.repo_path / "file.txt"
        
        with patch('builtins.open', mock_open(read_data=generic_content)):
            resolutions = conflict_manager.resolve_file_conflicts(generic_file)
            
            assert len(resolutions) == 1
            resolution = resolutions[0]
            assert resolution.conflict_type == ConflictType.LATEX_CONTENT
    
    def test_resolve_file_conflicts_read_error(self, conflict_manager):
        """Test resolving conflicts with file read error."""
        problem_file = conflict_manager.repo_path / "problem.tex"
        
        with patch('builtins.open', side_effect=Exception("Read failed")):
            resolutions = conflict_manager.resolve_file_conflicts(problem_file)
            assert len(resolutions) == 0
    
    def test_resolve_file_conflicts_no_conflicts(self, conflict_manager):
        """Test resolving file with no conflicts."""
        clean_content = """Line 1
Line 2
Line 3"""
        
        clean_file = conflict_manager.repo_path / "clean.tex"
        
        with patch('builtins.open', mock_open(read_data=clean_content)):
            resolutions = conflict_manager.resolve_file_conflicts(clean_file)
            assert len(resolutions) == 0
    
    def test_apply_resolutions_success(self, conflict_manager):
        """Test successfully applying resolutions."""
        content_with_conflicts = """Line 1
<<<<<<< HEAD
Our content
=======
Their content
>>>>>>> branch
Line 2"""
        
        resolved_content = "Resolved content"
        
        resolutions = [
            ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="merge",
                resolved_content=resolved_content,
                confidence=0.8,
                manual_review_needed=False
            )
        ]
        
        test_file = conflict_manager.repo_path / "test.tex"
        
        mock_file = mock_open(read_data=content_with_conflicts)
        with patch('builtins.open', mock_file):
            success = conflict_manager.apply_resolutions(test_file, resolutions)
            
            assert success is True
            
            # Check that file was written with resolved content
            handle = mock_file()
            write_calls = [call.args[0] for call in handle.write.call_args_list]
            written_content = ''.join(write_calls)
            assert resolved_content in written_content
    
    def test_apply_resolutions_manual_review_skipped(self, conflict_manager):
        """Test applying resolutions with manual review items skipped."""
        content_with_conflicts = """Line 1
<<<<<<< HEAD
Our content
=======
Their content
>>>>>>> branch
Line 2"""
        
        resolutions = [
            ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="manual_review",
                resolved_content="Manual content",
                confidence=0.0,
                manual_review_needed=True
            )
        ]
        
        test_file = conflict_manager.repo_path / "test.tex"
        
        with patch('builtins.open', mock_open(read_data=content_with_conflicts)):
            success = conflict_manager.apply_resolutions(test_file, resolutions)
            
            # Should succeed but skip manual review items
            assert success is True
    
    def test_apply_resolutions_mismatch_error(self, conflict_manager):
        """Test applying resolutions with conflict/resolution mismatch."""
        content_with_conflicts = """Line 1
<<<<<<< HEAD
Our content
=======
Their content
>>>>>>> branch
Line 2"""
        
        # Provide wrong number of resolutions
        resolutions = [
            ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="merge",
                resolved_content="Resolved 1",
                confidence=0.8
            ),
            ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="merge",
                resolved_content="Resolved 2",
                confidence=0.8
            )
        ]
        
        test_file = conflict_manager.repo_path / "test.tex"
        
        with patch('builtins.open', mock_open(read_data=content_with_conflicts)):
            success = conflict_manager.apply_resolutions(test_file, resolutions)
            
            assert success is False
    
    def test_apply_resolutions_read_error(self, conflict_manager):
        """Test applying resolutions with file read error."""
        resolutions = []
        test_file = conflict_manager.repo_path / "test.tex"
        
        with patch('builtins.open', side_effect=Exception("Read failed")):
            success = conflict_manager.apply_resolutions(test_file, resolutions)
            assert success is False
    
    def test_apply_resolutions_write_error(self, conflict_manager):
        """Test applying resolutions with file write error."""
        content = "Line 1\nLine 2"
        resolutions = []
        test_file = conflict_manager.repo_path / "test.tex"
        
        mock_file = mock_open(read_data=content)
        mock_file.return_value.write.side_effect = Exception("Write failed")
        
        with patch('builtins.open', mock_file):
            success = conflict_manager.apply_resolutions(test_file, resolutions)
            assert success is False
    
    def test_resolve_generic_conflict(self, conflict_manager):
        """Test resolving generic conflicts."""
        # Test empty ours
        conflict1 = ConflictMarker(0, 1, 2, [''], ['content'])
        resolution1 = conflict_manager._resolve_generic_conflict(conflict1)
        assert resolution1.resolution_strategy == "accept_addition"
        
        # Test empty theirs
        conflict2 = ConflictMarker(0, 1, 2, ['content'], [''])
        resolution2 = conflict_manager._resolve_generic_conflict(conflict2)
        assert resolution2.resolution_strategy == "keep_existing"
        
        # Test both have content
        conflict3 = ConflictMarker(0, 1, 2, ['ours'], ['theirs'])
        resolution3 = conflict_manager._resolve_generic_conflict(conflict3)
        assert resolution3.resolution_strategy == "manual_review"
        assert resolution3.manual_review_needed is True
    
    def test_resolve_all_conflicts_success(self, conflict_manager):
        """Test resolving all conflicts successfully."""
        mock_files = [
            conflict_manager.repo_path / "file1.tex",
            conflict_manager.repo_path / "file2.yaml"
        ]
        
        mock_resolutions = [
            [ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="merge",
                resolved_content="resolved",
                confidence=0.9
            )],
            [ConflictResolution(
                conflict_type=ConflictType.METADATA_FIELD,
                resolution_strategy="yaml_merge",
                resolved_content="resolved yaml",
                confidence=0.8
            )]
        ]
        
        with patch.object(conflict_manager, 'find_conflicted_files', return_value=mock_files):
            with patch.object(conflict_manager, 'resolve_file_conflicts', side_effect=mock_resolutions):
                with patch.object(conflict_manager, 'apply_resolutions', return_value=True) as mock_apply:
                    
                    all_resolutions = conflict_manager.resolve_all_conflicts(auto_resolve=True)
                    
                    assert len(all_resolutions) == 2
                    assert str(mock_files[0]) in all_resolutions
                    assert str(mock_files[1]) in all_resolutions
                    
                    # Should apply high-confidence resolutions
                    assert mock_apply.call_count == 2
    
    def test_resolve_all_conflicts_no_auto_resolve(self, conflict_manager):
        """Test resolving all conflicts without auto-resolve."""
        mock_files = [conflict_manager.repo_path / "file1.tex"]
        mock_resolutions = [[ConflictResolution(
            conflict_type=ConflictType.LATEX_CONTENT,
            resolution_strategy="merge",
            resolved_content="resolved",
            confidence=0.9
        )]]
        
        with patch.object(conflict_manager, 'find_conflicted_files', return_value=mock_files):
            with patch.object(conflict_manager, 'resolve_file_conflicts', side_effect=mock_resolutions):
                with patch.object(conflict_manager, 'apply_resolutions') as mock_apply:
                    
                    all_resolutions = conflict_manager.resolve_all_conflicts(auto_resolve=False)
                    
                    assert len(all_resolutions) == 1
                    # Should not apply any resolutions
                    mock_apply.assert_not_called()
    
    def test_generate_conflict_report(self, conflict_manager):
        """Test generating conflict resolution report."""
        resolutions = {
            'file1.tex': [
                ConflictResolution(
                    conflict_type=ConflictType.LATEX_CONTENT,
                    resolution_strategy="merge",
                    resolved_content="resolved",
                    confidence=0.9,
                    explanation="Merged successfully"
                ),
                ConflictResolution(
                    conflict_type=ConflictType.LATEX_CONTENT,
                    resolution_strategy="manual_review",
                    resolved_content="manual",
                    confidence=0.0,
                    manual_review_needed=True,
                    explanation="Requires manual review"
                )
            ],
            'file2.yaml': [
                ConflictResolution(
                    conflict_type=ConflictType.METADATA_FIELD,
                    resolution_strategy="yaml_merge",
                    resolved_content="yaml resolved",
                    confidence=0.8,
                    explanation="YAML merged"
                )
            ]
        }
        
        report = conflict_manager.generate_conflict_report(resolutions)
        
        assert "Maya Conflict Resolution Report" in report
        assert "Total Conflicts: 3" in report
        assert "Auto-Resolved: 2" in report
        assert "Manual Review Needed: 1" in report
        assert "file1.tex" in report
        assert "file2.yaml" in report
        assert "✅ Auto-resolved" in report
        assert "⚠️ Manual review" in report