"""
Git hooks for Maya problem validation and collaboration features.

This module provides Git hooks that validate problem files, metadata,
and LaTeX content before commits to ensure data integrity and consistency.
"""

import os
import sys
import yaml
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ValidationError:
    """Represents a validation error found in problem files."""
    file_path: str
    error_type: str
    message: str
    line_number: Optional[int] = None


class ProblemValidator:
    """Validates Maya problem files for Git hooks."""
    
    def __init__(self, repo_path: Path):
        """
        Initialize validator with repository path.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path)
        self.maya_config_path = self.repo_path / ".maya" / "config.yaml"
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load Maya configuration from .maya/config.yaml."""
        if self.maya_config_path.exists():
            try:
                with open(self.maya_config_path, 'r') as f:
                    return yaml.safe_load(f) or {}
            except Exception as e:
                logger.warning(f"Could not load Maya config: {e}")
        return {}
    
    def validate_metadata_yaml(self, file_path: Path) -> List[ValidationError]:
        """
        Validate metadata.yaml file structure and content.
        
        Args:
            file_path: Path to metadata.yaml file
            
        Returns:
            List of validation errors
        """
        errors = []
        
        try:
            with open(file_path, 'r') as f:
                metadata = yaml.safe_load(f)
        except yaml.YAMLError as e:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="yaml_syntax",
                message=f"Invalid YAML syntax: {e}",
                line_number=getattr(e, 'problem_mark', {}).get('line')
            ))
            return errors
        except Exception as e:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="file_error",
                message=f"Could not read file: {e}"
            ))
            return errors
        
        if not isinstance(metadata, dict):
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="structure",
                message="Metadata must be a YAML dictionary"
            ))
            return errors
        
        # Required fields for all problem types
        required_fields = ['problem_id', 'type', 'created_at']
        for field in required_fields:
            if field not in metadata:
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="missing_field",
                    message=f"Required field '{field}' is missing"
                ))
        
        # Validate problem_id format
        if 'problem_id' in metadata:
            problem_id = metadata['problem_id']
            if not isinstance(problem_id, str) or not re.match(r'^[a-zA-Z0-9_]+$', problem_id):
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="invalid_format",
                    message="problem_id must be alphanumeric with underscores only"
                ))
        
        # Validate problem type
        if 'type' in metadata:
            valid_types = ['canonical', 'derived', 'variant']
            if metadata['type'] not in valid_types:
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="invalid_value",
                    message=f"type must be one of: {', '.join(valid_types)}"
                ))
        
        # Validate difficulty if present
        if 'difficulty' in metadata:
            difficulty = metadata['difficulty']
            if not isinstance(difficulty, int) or not (1 <= difficulty <= 5):
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="invalid_value",
                    message="difficulty must be an integer between 1 and 5"
                ))
        
        # Validate tags if present
        if 'tags' in metadata:
            tags = metadata['tags']
            if not isinstance(tags, list):
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="invalid_type",
                    message="tags must be a list"
                ))
            elif not all(isinstance(tag, str) for tag in tags):
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="invalid_type",
                    message="all tags must be strings"
                ))
        
        return errors
    
    def validate_parent_yaml(self, file_path: Path) -> List[ValidationError]:
        """
        Validate parent.yaml file for derived/variant problems.
        
        Args:
            file_path: Path to parent.yaml file
            
        Returns:
            List of validation errors
        """
        errors = []
        
        try:
            with open(file_path, 'r') as f:
                parent_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="yaml_syntax",
                message=f"Invalid YAML syntax: {e}",
                line_number=getattr(e, 'problem_mark', {}).get('line')
            ))
            return errors
        except Exception as e:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="file_error",
                message=f"Could not read file: {e}"
            ))
            return errors
        
        if not isinstance(parent_data, dict):
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="structure",
                message="Parent data must be a YAML dictionary"
            ))
            return errors
        
        # Required fields
        required_fields = ['parent_id', 'relationship_type']
        for field in required_fields:
            if field not in parent_data:
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="missing_field",
                    message=f"Required field '{field}' is missing"
                ))
        
        # Validate relationship_type
        if 'relationship_type' in parent_data:
            valid_types = ['derived', 'variant']
            if parent_data['relationship_type'] not in valid_types:
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="invalid_value",
                    message=f"relationship_type must be one of: {', '.join(valid_types)}"
                ))
        
        # Validate derived_type for derived problems
        if parent_data.get('relationship_type') == 'derived':
            if 'derived_type' not in parent_data:
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="missing_field",
                    message="derived_type is required for derived problems"
                ))
            else:
                valid_derived_types = ['mcq_single', 'mcq_multi', 'integer', 'subjective', 'match', 'assertion_reason']
                if parent_data['derived_type'] not in valid_derived_types:
                    errors.append(ValidationError(
                        file_path=str(file_path),
                        error_type="invalid_value",
                        message=f"derived_type must be one of: {', '.join(valid_derived_types)}"
                    ))
        
        # Validate variant_strategy for variant problems
        if parent_data.get('relationship_type') == 'variant':
            if 'variant_strategy' not in parent_data:
                errors.append(ValidationError(
                    file_path=str(file_path),
                    error_type="missing_field",
                    message="variant_strategy is required for variant problems"
                ))
        
        return errors
    
    def validate_latex_file(self, file_path: Path) -> List[ValidationError]:
        """
        Validate LaTeX file for basic syntax and Maya-specific requirements.
        
        Args:
            file_path: Path to LaTeX file
            
        Returns:
            List of validation errors
        """
        errors = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="file_error",
                message=f"Could not read LaTeX file: {e}"
            ))
            return errors
        
        lines = content.split('\n')
        
        # Check for basic LaTeX structure
        has_begin_document = any('\\begin{document}' in line for line in lines)
        has_end_document = any('\\end{document}' in line for line in lines)
        
        if not has_begin_document:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="latex_structure",
                message="LaTeX file missing \\begin{document}"
            ))
        
        if not has_end_document:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="latex_structure",
                message="LaTeX file missing \\end{document}"
            ))
        
        # Check for balanced braces and environments
        brace_count = 0
        environment_stack = []
        
        for line_num, line in enumerate(lines, 1):
            # Count braces
            brace_count += line.count('{') - line.count('}')
            
            # Track environments
            begin_matches = re.finditer(r'\\begin\{([^}]+)\}', line)
            for match in begin_matches:
                environment_stack.append((match.group(1), line_num))
            
            end_matches = re.finditer(r'\\end\{([^}]+)\}', line)
            for match in end_matches:
                env_name = match.group(1)
                if not environment_stack:
                    errors.append(ValidationError(
                        file_path=str(file_path),
                        error_type="latex_syntax",
                        message=f"Unmatched \\end{{{env_name}}} at line {line_num}",
                        line_number=line_num
                    ))
                else:
                    last_env, last_line = environment_stack.pop()
                    if last_env != env_name:
                        errors.append(ValidationError(
                            file_path=str(file_path),
                            error_type="latex_syntax",
                            message=f"Environment mismatch: \\begin{{{last_env}}} at line {last_line} closed with \\end{{{env_name}}} at line {line_num}",
                            line_number=line_num
                        ))
        
        # Check for unbalanced braces
        if brace_count != 0:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="latex_syntax",
                message=f"Unbalanced braces: {brace_count} extra {'opening' if brace_count > 0 else 'closing'} braces"
            ))
        
        # Check for unclosed environments
        for env_name, line_num in environment_stack:
            errors.append(ValidationError(
                file_path=str(file_path),
                error_type="latex_syntax",
                message=f"Unclosed environment \\begin{{{env_name}}} at line {line_num}",
                line_number=line_num
            ))
        
        return errors
    
    def validate_directory_structure(self, problem_dir: Path) -> List[ValidationError]:
        """
        Validate problem directory structure and required files.
        
        Args:
            problem_dir: Path to problem directory
            
        Returns:
            List of validation errors
        """
        errors = []
        
        # Check if directory exists
        if not problem_dir.exists():
            errors.append(ValidationError(
                file_path=str(problem_dir),
                error_type="missing_directory",
                message="Problem directory does not exist"
            ))
            return errors
        
        # Check for required files
        metadata_file = problem_dir / "metadata.yaml"
        problem_tex = problem_dir / "problem.tex"
        
        if not metadata_file.exists():
            errors.append(ValidationError(
                file_path=str(metadata_file),
                error_type="missing_file",
                message="metadata.yaml file is required"
            ))
        
        if not problem_tex.exists():
            errors.append(ValidationError(
                file_path=str(problem_tex),
                error_type="missing_file",
                message="problem.tex file is required"
            ))
        
        # Check for parent.yaml in derived/variant directories
        parent_indicators = ['derived/', 'variants/']
        if any(indicator in str(problem_dir) for indicator in parent_indicators):
            parent_file = problem_dir / "parent.yaml"
            if not parent_file.exists():
                errors.append(ValidationError(
                    file_path=str(parent_file),
                    error_type="missing_file",
                    message="parent.yaml file is required for derived/variant problems"
                ))
        
        return errors
    
    def validate_problem_files(self, file_paths: List[str]) -> List[ValidationError]:
        """
        Validate all problem-related files in the given list.
        
        Args:
            file_paths: List of file paths to validate
            
        Returns:
            List of all validation errors found
        """
        all_errors = []
        
        # Group files by problem directory
        problem_dirs = set()
        yaml_files = []
        tex_files = []
        
        for file_path in file_paths:
            path = Path(file_path)
            
            # Skip non-Maya files
            if not any(part in str(path) for part in ['canonical/', 'derived/', 'variants/', '.maya/']):
                continue
            
            if path.name == 'metadata.yaml':
                yaml_files.append(path)
                problem_dirs.add(path.parent)
            elif path.name == 'parent.yaml':
                yaml_files.append(path)
                problem_dirs.add(path.parent)
            elif path.suffix == '.tex':
                tex_files.append(path)
                problem_dirs.add(path.parent)
        
        # Validate directory structures
        for problem_dir in problem_dirs:
            all_errors.extend(self.validate_directory_structure(problem_dir))
        
        # Validate YAML files
        for yaml_file in yaml_files:
            if yaml_file.name == 'metadata.yaml':
                all_errors.extend(self.validate_metadata_yaml(yaml_file))
            elif yaml_file.name == 'parent.yaml':
                all_errors.extend(self.validate_parent_yaml(yaml_file))
        
        # Validate LaTeX files
        for tex_file in tex_files:
            all_errors.extend(self.validate_latex_file(tex_file))
        
        return all_errors


class GitHookManager:
    """Manages Git hooks for Maya problem validation."""
    
    def __init__(self, repo_path: Path):
        """
        Initialize Git hook manager.
        
        Args:
            repo_path: Path to the Git repository
        """
        self.repo_path = Path(repo_path)
        self.hooks_dir = self.repo_path / ".git" / "hooks"
        self.validator = ProblemValidator(repo_path)
    
    def install_hooks(self) -> None:
        """Install Maya Git hooks in the repository."""
        if not self.hooks_dir.exists():
            self.hooks_dir.mkdir(parents=True)
        
        # Install pre-commit hook
        self._install_pre_commit_hook()
        
        # Install commit-msg hook
        self._install_commit_msg_hook()
        
        logger.info("Maya Git hooks installed successfully")
    
    def _install_pre_commit_hook(self) -> None:
        """Install pre-commit hook for problem validation."""
        hook_path = self.hooks_dir / "pre-commit"
        
        hook_content = f'''#!/usr/bin/env python3
"""
Maya pre-commit hook for problem validation.
This hook validates problem files before allowing commits.
"""

import sys
import subprocess
from pathlib import Path

# Add Maya to Python path
maya_path = Path(__file__).parent.parent.parent
sys.path.insert(0, str(maya_path))

try:
    from maya.core.collaboration.git_hooks import GitHookManager
    
    # Get staged files
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        capture_output=True,
        text=True,
        check=True
    )
    
    staged_files = result.stdout.strip().split('\n') if result.stdout.strip() else []
    
    if not staged_files:
        sys.exit(0)
    
    # Validate staged files
    hook_manager = GitHookManager(Path.cwd())
    errors = hook_manager.validator.validate_problem_files(staged_files)
    
    if errors:
        print("\n❌ Maya Problem Validation Errors:")
        print("=" * 50)
        
        for error in errors:
            print(f"\n📁 File: {{error.file_path}}")
            print(f"🔍 Type: {{error.error_type}}")
            print(f"💬 Message: {{error.message}}")
            if error.line_number:
                print(f"📍 Line: {{error.line_number}}")
        
        print("\n" + "=" * 50)
        print("Please fix the above errors before committing.")
        print("Use 'git diff --cached' to see staged changes.")
        sys.exit(1)
    
    print("✅ Maya problem validation passed!")
    sys.exit(0)
    
except ImportError as e:
    print(f"Warning: Could not import Maya validation: {{e}}")
    print("Skipping Maya problem validation.")
    sys.exit(0)
except Exception as e:
    print(f"Error during Maya validation: {{e}}")
    sys.exit(1)
'''
        
        with open(hook_path, 'w') as f:
            f.write(hook_content)
        
        # Make hook executable
        hook_path.chmod(0o755)
    
    def _install_commit_msg_hook(self) -> None:
        """Install commit-msg hook for commit message validation."""
        hook_path = self.hooks_dir / "commit-msg"
        
        hook_content = r'''#!/usr/bin/env python3
"""
Maya commit-msg hook for commit message validation.
This hook validates commit messages for Maya-specific conventions.
"""

import sys
import re
from pathlib import Path

def validate_commit_message(message: str) -> tuple[bool, str]:
    """
    Validate commit message according to Maya conventions.
    
    Args:
        message: Commit message to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    lines = message.strip().split('\n')
    
    if not lines or not lines[0].strip():
        return False, "Commit message cannot be empty"
    
    subject = lines[0].strip()
    
    # Check subject line length
    if len(subject) > 72:
        return False, f"Subject line too long ({len(subject)} chars). Keep it under 72 characters."
    
    # Check for Maya-specific patterns
    maya_patterns = [
        r'^(feat|fix|docs|style|refactor|test|chore)(\(.+\))?: .+',  # Conventional commits
        r'^(Add|Update|Fix|Remove|Refactor) .+',  # Simple imperative
        r'^(Problem|Template|Hook|Validation) .+',  # Maya-specific
    ]
    
    if not any(re.match(pattern, subject) for pattern in maya_patterns):
        return False, (
            "Commit message should follow one of these patterns:\n"
            "  - feat(scope): add new feature\n"
            "  - fix(scope): fix bug\n"
            "  - Add/Update/Fix/Remove something\n"
            "  - Problem/Template/Hook/Validation changes"
        )
    
    return True, ""

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: commit-msg <commit-msg-file>")
        sys.exit(1)
    
    commit_msg_file = Path(sys.argv[1])
    
    try:
        with open(commit_msg_file, 'r') as f:
            commit_message = f.read()
        
        is_valid, error_msg = validate_commit_message(commit_message)
        
        if not is_valid:
            print(f"\n❌ Invalid commit message:")
            print("=" * 50)
            print(error_msg)
            print("=" * 50)
            print("\nCurrent message:")
            print(f'"{commit_message.strip()}"')
            sys.exit(1)
        
        print("✅ Commit message validation passed!")
        sys.exit(0)
        
    except Exception as e:
        print(f"Error validating commit message: {e}")
        sys.exit(1)
'''
        
        with open(hook_path, 'w') as f:
            f.write(hook_content)
        
        # Make hook executable
        hook_path.chmod(0o755)
    
    def uninstall_hooks(self) -> None:
        """Remove Maya Git hooks from the repository."""
        hooks_to_remove = ["pre-commit", "commit-msg"]
        
        for hook_name in hooks_to_remove:
            hook_path = self.hooks_dir / hook_name
            if hook_path.exists():
                hook_path.unlink()
                logger.info(f"Removed {hook_name} hook")
        
        logger.info("Maya Git hooks uninstalled")
    
    def validate_staged_files(self) -> Tuple[bool, List[ValidationError]]:
        """
        Validate currently staged files.
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        try:
            # Get staged files
            result = subprocess.run(
                ["git", "diff", "--cached", "--name-only"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                check=True
            )
            
            staged_files = result.stdout.strip().split('\n') if result.stdout.strip() else []
            
            if not staged_files:
                return True, []
            
            # Validate files
            errors = self.validator.validate_problem_files(staged_files)
            return len(errors) == 0, errors
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to get staged files: {e}")
            return False, [ValidationError(
                file_path="git",
                error_type="git_error",
                message=f"Failed to get staged files: {e}"
            )]
        except Exception as e:
            logger.error(f"Validation error: {e}")
            return False, [ValidationError(
                file_path="validation",
                error_type="system_error",
                message=f"Validation system error: {e}"
            )]


def main():
    """Main entry point for Git hook execution."""
    if len(sys.argv) < 2:
        print("Usage: git_hooks.py <hook_type> [args...]")
        sys.exit(1)
    
    hook_type = sys.argv[1]
    repo_path = Path.cwd()
    
    hook_manager = GitHookManager(repo_path)
    
    if hook_type == "pre-commit":
        is_valid, errors = hook_manager.validate_staged_files()
        
        if not is_valid:
            print("\n❌ Maya Problem Validation Errors:")
            print("=" * 50)
            
            for error in errors:
                print(f"\n📁 File: {error.file_path}")
                print(f"🔍 Type: {error.error_type}")
                print(f"💬 Message: {error.message}")
                if error.line_number:
                    print(f"📍 Line: {error.line_number}")
            
            print("\n" + "=" * 50)
            print("Please fix the above errors before committing.")
            sys.exit(1)
        
        print("✅ Maya problem validation passed!")
        sys.exit(0)
    
    elif hook_type == "install":
        hook_manager.install_hooks()
        print("Maya Git hooks installed successfully!")
    
    elif hook_type == "uninstall":
        hook_manager.uninstall_hooks()
        print("Maya Git hooks uninstalled successfully!")
    
    else:
        print(f"Unknown hook type: {hook_type}")
        sys.exit(1)


if __name__ == "__main__":
    main()