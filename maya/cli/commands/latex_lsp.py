"""
LaTeX Language Server Protocol (LSP) support for Maya.

This module provides LSP-like functionality for LaTeX editing in Maya,
including real-time syntax checking and auto-completion suggestions.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
import click

from maya.core.content.latex_editor_helpers import LaTeXEditingAssistant, LaTeXError, LaTeXSuggestion


class LaTeXLanguageServer:
    """
    Simplified language server for LaTeX editing support.
    
    Provides JSON-based communication for editor integration.
    """
    
    def __init__(self):
        """Initialize the language server."""
        self.assistant = LaTeXEditingAssistant()
    
    def check_syntax(self, text: str) -> Dict[str, Any]:
        """
        Check LaTeX syntax and return errors in LSP-like format.
        
        Args:
            text: LaTeX text to check
            
        Returns:
            Dictionary with diagnostics information
        """
        errors = self.assistant.detect_errors(text)
        
        diagnostics = []
        for error in errors:
            diagnostic = {
                "range": {
                    "start": {"line": error.line_number - 1, "character": error.column},
                    "end": {"line": error.line_number - 1, "character": error.column + 10}
                },
                "severity": 1,  # Error
                "message": error.message,
                "source": "maya-latex"
            }
            
            if error.suggested_fix:
                diagnostic["codeActions"] = [{
                    "title": f"Fix: {error.suggested_fix}",
                    "kind": "quickfix"
                }]
            
            diagnostics.append(diagnostic)
        
        return {
            "diagnostics": diagnostics,
            "status": "error" if diagnostics else "ok"
        }
    
    def get_completions(self, text: str, line: int, character: int) -> Dict[str, Any]:
        """
        Get auto-completion suggestions.
        
        Args:
            text: Full LaTeX text
            line: Current line number (0-based)
            character: Current character position
            
        Returns:
            Dictionary with completion items
        """
        # Calculate cursor position in full text
        lines = text.splitlines()
        cursor_position = sum(len(l) + 1 for l in lines[:line]) + character
        
        suggestions = self.assistant.get_suggestions(text, cursor_position)
        
        completion_items = []
        for suggestion in suggestions:
            item = {
                "label": suggestion.text,
                "kind": self._suggestion_kind_to_lsp(suggestion.element_type),
                "detail": suggestion.description,
                "insertText": suggestion.insert_text,
                "documentation": f"Maya LaTeX: {suggestion.description}"
            }
            completion_items.append(item)
        
        return {
            "items": completion_items,
            "isIncomplete": False
        }
    
    def _suggestion_kind_to_lsp(self, element_type: str) -> int:
        """Convert Maya suggestion type to LSP completion kind."""
        mapping = {
            "command": 3,      # Function
            "environment": 7,  # Class
            "math": 12,        # Value
            "option": 13,      # Enum
            "package": 9       # Module
        }
        return mapping.get(element_type, 1)  # Default to Text


@click.group()
def lsp():
    """LaTeX Language Server Protocol support."""
    pass


@lsp.command()
@click.option('--stdin', is_flag=True, help='Read from stdin')
@click.argument('file_path', type=click.Path(path_type=Path), required=False)
def check(stdin: bool, file_path: Optional[Path]):
    """
    Check LaTeX syntax and output diagnostics in JSON format.
    
    FILE_PATH: Path to LaTeX file (or use --stdin)
    """
    try:
        if stdin:
            text = sys.stdin.read()
        elif file_path and file_path.exists():
            text = file_path.read_text(encoding='utf-8')
        else:
            click.echo(json.dumps({"error": "No input provided"}))
            return
        
        server = LaTeXLanguageServer()
        result = server.check_syntax(text)
        
        click.echo(json.dumps(result, indent=2))
        
    except Exception as e:
        click.echo(json.dumps({"error": str(e)}))


@lsp.command()
@click.option('--line', type=int, required=True, help='Line number (0-based)')
@click.option('--character', type=int, required=True, help='Character position')
@click.option('--stdin', is_flag=True, help='Read from stdin')
@click.argument('file_path', type=click.Path(path_type=Path), required=False)
def complete(line: int, character: int, stdin: bool, file_path: Optional[Path]):
    """
    Get auto-completion suggestions in JSON format.
    
    FILE_PATH: Path to LaTeX file (or use --stdin)
    """
    try:
        if stdin:
            text = sys.stdin.read()
        elif file_path and file_path.exists():
            text = file_path.read_text(encoding='utf-8')
        else:
            click.echo(json.dumps({"error": "No input provided"}))
            return
        
        server = LaTeXLanguageServer()
        result = server.get_completions(text, line, character)
        
        click.echo(json.dumps(result, indent=2))
        
    except Exception as e:
        click.echo(json.dumps({"error": str(e)}))


@lsp.command()
def capabilities():
    """
    Output server capabilities in JSON format.
    """
    capabilities = {
        "textDocumentSync": 1,  # Full document sync
        "completionProvider": {
            "triggerCharacters": ["\\", "{", "["]
        },
        "diagnosticProvider": True,
        "documentFormattingProvider": True,
        "hoverProvider": True
    }
    
    click.echo(json.dumps(capabilities, indent=2))


@lsp.command()
@click.option('--stdin', is_flag=True, help='Read from stdin')
@click.argument('file_path', type=click.Path(path_type=Path), required=False)
def format(stdin: bool, file_path: Optional[Path]):
    """
    Format LaTeX code and output in JSON format.
    
    FILE_PATH: Path to LaTeX file (or use --stdin)
    """
    try:
        if stdin:
            text = sys.stdin.read()
        elif file_path and file_path.exists():
            text = file_path.read_text(encoding='utf-8')
        else:
            click.echo(json.dumps({"error": "No input provided"}))
            return
        
        assistant = LaTeXEditingAssistant()
        formatted_text = assistant.format_code(text)
        
        result = {
            "formatted": formatted_text,
            "changes": len(text.splitlines()) != len(formatted_text.splitlines())
        }
        
        click.echo(json.dumps(result, indent=2))
        
    except Exception as e:
        click.echo(json.dumps({"error": str(e)}))


# Integration with main CLI
def register_lsp_commands(cli_group):
    """Register LSP commands with main CLI."""
    cli_group.add_command(lsp)