"""
Conflict resolution tools for Maya LaTeX files and problem structures.

This module provides specialized tools for resolving Git merge conflicts
in LaTeX files, metadata, and Maya problem structures with intelligent
conflict detection and resolution strategies.
"""

import re
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum
import yaml
import logging
import difflib

logger = logging.getLogger(__name__)


class ConflictType(Enum):
    """Types of conflicts that can occur in Maya files."""
    LATEX_CONTENT = "latex_content"
    METADATA_FIELD = "metadata_field"
    YAML_STRUCTURE = "yaml_structure"
    BINARY_FILE = "binary_file"
    DIRECTORY_STRUCTURE = "directory_structure"


@dataclass
class ConflictMarker:
    """Represents a Git conflict marker in a file."""
    start_line: int
    separator_line: int
    end_line: int
    ours_content: List[str]
    theirs_content: List[str]
    base_content: Optional[List[str]] = None


@dataclass
class ConflictResolution:
    """Represents a resolved conflict."""
    conflict_type: ConflictType
    resolution_strategy: str
    resolved_content: str
    confidence: float  # 0.0 to 1.0
    manual_review_needed: bool = False
    explanation: str = ""


class LaTeXConflictResolver:
    """Resolves conflicts in LaTeX files with Maya-specific intelligence."""
    
    def __init__(self):
        """Initialize LaTeX conflict resolver."""
        self.latex_environments = [
            'document', 'equation', 'align', 'gather', 'multline',
            'array', 'matrix', 'cases', 'split', 'aligned',
            'itemize', 'enumerate', 'description', 'figure', 'table'
        ]
        
        self.maya_commands = [
            r'\\problem\{',
            r'\\solution\{',
            r'\\hint\{',
            r'\\difficulty\{',
            r'\\topic\{',
            r'\\concept\{'
        ]
    
    def detect_conflicts(self, file_content: str) -> List[ConflictMarker]:
        """
        Detect Git conflict markers in file content.
        
        Args:
            file_content: Content of the file with potential conflicts
            
        Returns:
            List of ConflictMarker objects
        """
        lines = file_content.split('\n')
        conflicts = []
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Look for conflict start marker
            if line.startswith('<<<<<<<'):
                start_line = i
                separator_line = None
                end_line = None
                
                # Find separator and end markers
                j = i + 1
                while j < len(lines):
                    current_line = lines[j].strip()
                    
                    if current_line.startswith('======='):
                        separator_line = j
                    elif current_line.startswith('>>>>>>>'):
                        end_line = j
                        break
                    
                    j += 1
                
                if separator_line is not None and end_line is not None:
                    # Extract content sections
                    ours_content = lines[start_line + 1:separator_line]
                    theirs_content = lines[separator_line + 1:end_line]
                    
                    conflicts.append(ConflictMarker(
                        start_line=start_line,
                        separator_line=separator_line,
                        end_line=end_line,
                        ours_content=ours_content,
                        theirs_content=theirs_content
                    ))
                    
                    i = end_line + 1
                else:
                    i += 1
            else:
                i += 1
        
        return conflicts
    
    def resolve_latex_conflict(self, conflict: ConflictMarker) -> ConflictResolution:
        """
        Resolve a LaTeX-specific conflict using intelligent strategies.
        
        Args:
            conflict: ConflictMarker object representing the conflict
            
        Returns:
            ConflictResolution with the resolved content
        """
        ours_text = '\n'.join(conflict.ours_content)
        theirs_text = '\n'.join(conflict.theirs_content)
        
        # Strategy 1: Check if one side is empty (addition/deletion)
        if not ours_text.strip() and theirs_text.strip():
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="accept_addition",
                resolved_content=theirs_text,
                confidence=0.9,
                explanation="Accepting addition from incoming changes"
            )
        elif ours_text.strip() and not theirs_text.strip():
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="keep_existing",
                resolved_content=ours_text,
                confidence=0.9,
                explanation="Keeping existing content (incoming deletion ignored)"
            )
        
        # Strategy 2: Check for LaTeX environment conflicts
        ours_envs = self._extract_latex_environments(ours_text)
        theirs_envs = self._extract_latex_environments(theirs_text)
        
        if ours_envs and theirs_envs:
            resolved = self._resolve_environment_conflict(ours_envs, theirs_envs, ours_text, theirs_text)
            if resolved:
                return resolved
        
        # Strategy 3: Check for Maya command conflicts
        ours_commands = self._extract_maya_commands(ours_text)
        theirs_commands = self._extract_maya_commands(theirs_text)
        
        if ours_commands or theirs_commands:
            resolved = self._resolve_maya_command_conflict(ours_commands, theirs_commands, ours_text, theirs_text)
            if resolved:
                return resolved
        
        # Strategy 4: Check for mathematical content
        if self._is_mathematical_content(ours_text) or self._is_mathematical_content(theirs_text):
            resolved = self._resolve_mathematical_conflict(ours_text, theirs_text)
            if resolved:
                return resolved
        
        # Strategy 5: Line-by-line intelligent merge
        resolved = self._intelligent_line_merge(conflict.ours_content, conflict.theirs_content)
        if resolved:
            return resolved
        
        # Fallback: Manual resolution needed
        return ConflictResolution(
            conflict_type=ConflictType.LATEX_CONTENT,
            resolution_strategy="manual_review",
            resolved_content=f"{ours_text}\n% CONFLICT: Manual review needed\n{theirs_text}",
            confidence=0.0,
            manual_review_needed=True,
            explanation="Complex conflict requires manual review"
        )
    
    def _extract_latex_environments(self, text: str) -> Dict[str, List[str]]:
        """Extract LaTeX environments from text."""
        environments = {}
        
        for env in self.latex_environments:
            pattern = rf'\\begin\{{{env}\}}(.*?)\\end\{{{env}\}}'
            matches = re.findall(pattern, text, re.DOTALL)
            if matches:
                environments[env] = matches
        
        return environments
    
    def _extract_maya_commands(self, text: str) -> Dict[str, List[str]]:
        """Extract Maya-specific commands from text."""
        commands = {}
        
        for cmd_pattern in self.maya_commands:
            matches = re.findall(cmd_pattern + r'([^}]*)}', text)
            if matches:
                command_name = cmd_pattern.replace(r'\\', '').replace(r'\{', '')
                commands[command_name] = matches
        
        return commands
    
    def _is_mathematical_content(self, text: str) -> bool:
        """Check if text contains mathematical content."""
        math_indicators = [
            r'\$.*?\$',  # Inline math
            r'\\\[.*?\\\]',  # Display math
            r'\\begin\{equation\}',
            r'\\begin\{align\}',
            r'\\frac\{',
            r'\\sqrt\{',
            r'\\sum',
            r'\\int',
            r'\\partial',
            r'\\nabla'
        ]
        
        return any(re.search(pattern, text) for pattern in math_indicators)
    
    def _resolve_environment_conflict(self, ours_envs: Dict, theirs_envs: Dict, 
                                    ours_text: str, theirs_text: str) -> Optional[ConflictResolution]:
        """Resolve conflicts in LaTeX environments."""
        # If both have the same environment types, try to merge content
        common_envs = set(ours_envs.keys()) & set(theirs_envs.keys())
        
        if common_envs:
            # For now, prefer the version with more content
            if len(ours_text) > len(theirs_text):
                return ConflictResolution(
                    conflict_type=ConflictType.LATEX_CONTENT,
                    resolution_strategy="prefer_longer_content",
                    resolved_content=ours_text,
                    confidence=0.7,
                    explanation="Chose version with more LaTeX content"
                )
            else:
                return ConflictResolution(
                    conflict_type=ConflictType.LATEX_CONTENT,
                    resolution_strategy="prefer_longer_content",
                    resolved_content=theirs_text,
                    confidence=0.7,
                    explanation="Chose version with more LaTeX content"
                )
        
        return None
    
    def _resolve_maya_command_conflict(self, ours_commands: Dict, theirs_commands: Dict,
                                     ours_text: str, theirs_text: str) -> Optional[ConflictResolution]:
        """Resolve conflicts in Maya-specific commands."""
        # Merge Maya commands intelligently
        all_commands = set(ours_commands.keys()) | set(theirs_commands.keys())
        
        if all_commands:
            # Try to combine both versions
            merged_content = []
            
            # Add content from both sides, avoiding duplicates
            ours_lines = ours_text.split('\n')
            theirs_lines = theirs_text.split('\n')
            
            # Simple merge strategy: combine unique lines
            all_lines = ours_lines + theirs_lines
            unique_lines = []
            seen = set()
            
            for line in all_lines:
                line_clean = line.strip()
                if line_clean and line_clean not in seen:
                    unique_lines.append(line)
                    seen.add(line_clean)
            
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="merge_maya_commands",
                resolved_content='\n'.join(unique_lines),
                confidence=0.8,
                explanation="Merged Maya commands from both versions"
            )
        
        return None
    
    def _resolve_mathematical_conflict(self, ours_text: str, theirs_text: str) -> Optional[ConflictResolution]:
        """Resolve conflicts in mathematical content."""
        # For mathematical content, be more conservative
        # Check if one is a subset of the other
        
        if ours_text.strip() in theirs_text:
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="accept_superset",
                resolved_content=theirs_text,
                confidence=0.8,
                explanation="Accepted version containing the other as subset"
            )
        elif theirs_text.strip() in ours_text:
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="accept_superset",
                resolved_content=ours_text,
                confidence=0.8,
                explanation="Kept version containing the other as subset"
            )
        
        return None
    
    def _intelligent_line_merge(self, ours_lines: List[str], theirs_lines: List[str]) -> Optional[ConflictResolution]:
        """Perform intelligent line-by-line merge."""
        # Use difflib to find common subsequences
        matcher = difflib.SequenceMatcher(None, ours_lines, theirs_lines)
        merged_lines = []
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                # Lines are the same, add them
                merged_lines.extend(ours_lines[i1:i2])
            elif tag == 'delete':
                # Lines only in ours - keep them
                merged_lines.extend(ours_lines[i1:i2])
            elif tag == 'insert':
                # Lines only in theirs - add them
                merged_lines.extend(theirs_lines[j1:j2])
            elif tag == 'replace':
                # Lines differ - need to decide
                ours_chunk = ours_lines[i1:i2]
                theirs_chunk = theirs_lines[j1:j2]
                
                # Simple heuristic: prefer non-empty, longer content
                if not any(line.strip() for line in ours_chunk):
                    merged_lines.extend(theirs_chunk)
                elif not any(line.strip() for line in theirs_chunk):
                    merged_lines.extend(ours_chunk)
                else:
                    # Both have content, add both with comment
                    merged_lines.extend(ours_chunk)
                    merged_lines.append("% Alternative version:")
                    merged_lines.extend(theirs_chunk)
        
        if merged_lines:
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="intelligent_line_merge",
                resolved_content='\n'.join(merged_lines),
                confidence=0.6,
                explanation="Performed intelligent line-by-line merge"
            )
        
        return None


class MetadataConflictResolver:
    """Resolves conflicts in YAML metadata files."""
    
    def resolve_yaml_conflict(self, conflict: ConflictMarker) -> ConflictResolution:
        """
        Resolve conflicts in YAML metadata files.
        
        Args:
            conflict: ConflictMarker object representing the conflict
            
        Returns:
            ConflictResolution with the resolved content
        """
        try:
            ours_yaml = yaml.safe_load('\n'.join(conflict.ours_content))
            theirs_yaml = yaml.safe_load('\n'.join(conflict.theirs_content))
            
            # Merge YAML dictionaries intelligently
            merged_yaml = self._merge_yaml_dicts(ours_yaml, theirs_yaml)
            
            # Convert back to YAML string
            resolved_content = yaml.dump(merged_yaml, default_flow_style=False, sort_keys=True)
            
            return ConflictResolution(
                conflict_type=ConflictType.METADATA_FIELD,
                resolution_strategy="yaml_merge",
                resolved_content=resolved_content,
                confidence=0.9,
                explanation="Merged YAML metadata from both versions"
            )
            
        except yaml.YAMLError as e:
            # YAML parsing failed, fall back to text merge
            return ConflictResolution(
                conflict_type=ConflictType.YAML_STRUCTURE,
                resolution_strategy="manual_review",
                resolved_content='\n'.join(conflict.ours_content + ["# CONFLICT: YAML merge failed"] + conflict.theirs_content),
                confidence=0.0,
                manual_review_needed=True,
                explanation=f"YAML parsing failed: {e}"
            )
    
    def _merge_yaml_dicts(self, ours: Any, theirs: Any) -> Any:
        """
        Recursively merge two YAML structures.
        
        Args:
            ours: Our version of the YAML data
            theirs: Their version of the YAML data
            
        Returns:
            Merged YAML data
        """
        if isinstance(ours, dict) and isinstance(theirs, dict):
            merged = ours.copy()
            
            for key, value in theirs.items():
                if key in merged:
                    # Key exists in both, merge recursively
                    merged[key] = self._merge_yaml_dicts(merged[key], value)
                else:
                    # Key only in theirs, add it
                    merged[key] = value
            
            return merged
        
        elif isinstance(ours, list) and isinstance(theirs, list):
            # Merge lists by combining unique elements
            merged = ours.copy()
            for item in theirs:
                if item not in merged:
                    merged.append(item)
            return merged
        
        else:
            # For scalar values, prefer non-empty values
            if not ours and theirs:
                return theirs
            elif ours and not theirs:
                return ours
            elif ours == theirs:
                return ours
            else:
                # Values differ, prefer theirs (incoming changes)
                return theirs


class ConflictResolutionManager:
    """Main manager for resolving conflicts in Maya repositories."""
    
    def __init__(self, repo_path: Path):
        """
        Initialize conflict resolution manager.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path)
        self.latex_resolver = LaTeXConflictResolver()
        self.metadata_resolver = MetadataConflictResolver()
    
    def find_conflicted_files(self) -> List[Path]:
        """
        Find all files with Git conflicts in the repository.
        
        Returns:
            List of file paths with conflicts
        """
        try:
            result = subprocess.run(
                ["git", "diff", "--name-only", "--diff-filter=U"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            conflicted_files = []
            if result.stdout.strip():
                for file_path in result.stdout.strip().split('\n'):
                    conflicted_files.append(self.repo_path / file_path)
            
            return conflicted_files
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to find conflicted files: {e}")
            return []
    
    def resolve_file_conflicts(self, file_path: Path) -> List[ConflictResolution]:
        """
        Resolve all conflicts in a single file.
        
        Args:
            file_path: Path to the conflicted file
            
        Returns:
            List of ConflictResolution objects
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            logger.error(f"Could not read file {file_path}: {e}")
            return []
        
        # Detect conflicts
        conflicts = self.latex_resolver.detect_conflicts(content)
        if not conflicts:
            return []
        
        resolutions = []
        
        # Resolve each conflict based on file type
        for conflict in conflicts:
            if file_path.suffix == '.tex':
                resolution = self.latex_resolver.resolve_latex_conflict(conflict)
            elif file_path.suffix in ['.yaml', '.yml']:
                resolution = self.metadata_resolver.resolve_yaml_conflict(conflict)
            else:
                # Generic text conflict resolution
                resolution = self._resolve_generic_conflict(conflict)
            
            resolutions.append(resolution)
        
        return resolutions
    
    def apply_resolutions(self, file_path: Path, resolutions: List[ConflictResolution]) -> bool:
        """
        Apply conflict resolutions to a file.
        
        Args:
            file_path: Path to the conflicted file
            resolutions: List of resolutions to apply
            
        Returns:
            True if all resolutions were applied successfully
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            logger.error(f"Could not read file {file_path}: {e}")
            return False
        
        # Detect conflicts again to get current state
        conflicts = self.latex_resolver.detect_conflicts(content)
        
        if len(conflicts) != len(resolutions):
            logger.error(f"Mismatch between conflicts ({len(conflicts)}) and resolutions ({len(resolutions)})")
            return False
        
        # Apply resolutions in reverse order (from end to start) to maintain line numbers
        lines = content.split('\n')
        
        for conflict, resolution in zip(reversed(conflicts), reversed(resolutions)):
            if resolution.manual_review_needed:
                logger.warning(f"Skipping manual review conflict in {file_path}")
                continue
            
            # Replace conflict section with resolved content
            resolved_lines = resolution.resolved_content.split('\n')
            lines[conflict.start_line:conflict.end_line + 1] = resolved_lines
        
        # Write resolved content back to file
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            
            logger.info(f"Applied {len(resolutions)} resolutions to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Could not write resolved file {file_path}: {e}")
            return False
    
    def _resolve_generic_conflict(self, conflict: ConflictMarker) -> ConflictResolution:
        """Resolve generic text conflicts."""
        ours_text = '\n'.join(conflict.ours_content)
        theirs_text = '\n'.join(conflict.theirs_content)
        
        # Simple strategy: if one side is empty, use the other
        if not ours_text.strip():
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="accept_addition",
                resolved_content=theirs_text,
                confidence=0.8,
                explanation="Accepted addition from incoming changes"
            )
        elif not theirs_text.strip():
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="keep_existing",
                resolved_content=ours_text,
                confidence=0.8,
                explanation="Kept existing content"
            )
        else:
            # Both have content, manual review needed
            return ConflictResolution(
                conflict_type=ConflictType.LATEX_CONTENT,
                resolution_strategy="manual_review",
                resolved_content=f"{ours_text}\n# CONFLICT: Manual review needed\n{theirs_text}",
                confidence=0.0,
                manual_review_needed=True,
                explanation="Both versions have content, manual review required"
            )
    
    def resolve_all_conflicts(self, auto_resolve: bool = True) -> Dict[str, List[ConflictResolution]]:
        """
        Resolve all conflicts in the repository.
        
        Args:
            auto_resolve: Whether to automatically apply high-confidence resolutions
            
        Returns:
            Dictionary mapping file paths to their resolutions
        """
        conflicted_files = self.find_conflicted_files()
        all_resolutions = {}
        
        for file_path in conflicted_files:
            logger.info(f"Resolving conflicts in {file_path}")
            
            resolutions = self.resolve_file_conflicts(file_path)
            all_resolutions[str(file_path)] = resolutions
            
            if auto_resolve:
                # Apply high-confidence resolutions automatically
                auto_resolutions = [r for r in resolutions if r.confidence >= 0.8 and not r.manual_review_needed]
                
                if auto_resolutions:
                    success = self.apply_resolutions(file_path, auto_resolutions)
                    if success:
                        logger.info(f"Auto-resolved {len(auto_resolutions)} conflicts in {file_path}")
        
        return all_resolutions
    
    def generate_conflict_report(self, resolutions: Dict[str, List[ConflictResolution]]) -> str:
        """
        Generate a human-readable conflict resolution report.
        
        Args:
            resolutions: Dictionary of resolutions by file path
            
        Returns:
            Formatted report string
        """
        report = ["# Maya Conflict Resolution Report", ""]
        
        total_conflicts = sum(len(res_list) for res_list in resolutions.values())
        auto_resolved = sum(1 for res_list in resolutions.values() 
                          for res in res_list 
                          if res.confidence >= 0.8 and not res.manual_review_needed)
        manual_review = total_conflicts - auto_resolved
        
        report.extend([
            f"**Total Conflicts:** {total_conflicts}",
            f"**Auto-Resolved:** {auto_resolved}",
            f"**Manual Review Needed:** {manual_review}",
            ""
        ])
        
        for file_path, file_resolutions in resolutions.items():
            if not file_resolutions:
                continue
                
            report.extend([
                f"## {file_path}",
                ""
            ])
            
            for i, resolution in enumerate(file_resolutions, 1):
                status = "✅ Auto-resolved" if resolution.confidence >= 0.8 and not resolution.manual_review_needed else "⚠️ Manual review"
                
                report.extend([
                    f"### Conflict {i}",
                    f"- **Type:** {resolution.conflict_type.value}",
                    f"- **Strategy:** {resolution.resolution_strategy}",
                    f"- **Confidence:** {resolution.confidence:.1%}",
                    f"- **Status:** {status}",
                    f"- **Explanation:** {resolution.explanation}",
                    ""
                ])
                
                if resolution.manual_review_needed:
                    report.extend([
                        "**Action Required:** Please review and resolve this conflict manually.",
                        ""
                    ])
        
        return '\n'.join(report)


def main():
    """Main entry point for conflict resolution."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: conflict_resolution.py <command> [options]")
        print("Commands:")
        print("  find - Find conflicted files")
        print("  resolve - Resolve all conflicts")
        print("  report - Generate conflict report")
        sys.exit(1)
    
    command = sys.argv[1]
    repo_path = Path.cwd()
    
    manager = ConflictResolutionManager(repo_path)
    
    if command == "find":
        conflicted_files = manager.find_conflicted_files()
        if conflicted_files:
            print("Conflicted files:")
            for file_path in conflicted_files:
                print(f"  - {file_path}")
        else:
            print("No conflicted files found.")
    
    elif command == "resolve":
        auto_resolve = "--auto" in sys.argv
        resolutions = manager.resolve_all_conflicts(auto_resolve=auto_resolve)
        
        if resolutions:
            report = manager.generate_conflict_report(resolutions)
            print(report)
        else:
            print("No conflicts found to resolve.")
    
    elif command == "report":
        resolutions = manager.resolve_all_conflicts(auto_resolve=False)
        if resolutions:
            report = manager.generate_conflict_report(resolutions)
            print(report)
        else:
            print("No conflicts found.")
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()