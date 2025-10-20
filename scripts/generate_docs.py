#!/usr/bin/env python3
"""
Automated documentation generation script.

This script generates and updates documentation from code docstrings,
README files, and other sources.
"""

import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
import tempfile
import shutil
from datetime import datetime
import ast
import inspect
import importlib.util


class DocumentationGenerator:
    """Automated documentation generator."""
    
    def __init__(self, project_root: Path):
        self.project_root = Path(project_root)
        self.docs_dir = self.project_root / "docs"
        self.api_docs_dir = self.docs_dir / "api"
        self.maya_dir = self.project_root / "maya"
        
        # Ensure directories exist
        self.docs_dir.mkdir(exist_ok=True)
        self.api_docs_dir.mkdir(exist_ok=True)
    
    def extract_module_info(self, module_path: Path) -> Dict[str, Any]:
        """Extract information from a Python module."""
        try:
            with open(module_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            
            module_info = {
                "path": str(module_path.relative_to(self.project_root)),
                "docstring": ast.get_docstring(tree),
                "classes": [],
                "functions": [],
                "imports": []
            }
            
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_info = {
                        "name": node.name,
                        "docstring": ast.get_docstring(node),
                        "methods": []
                    }
                    
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            method_info = {
                                "name": item.name,
                                "docstring": ast.get_docstring(item),
                                "args": [arg.arg for arg in item.args.args],
                                "is_private": item.name.startswith('_')
                            }
                            class_info["methods"].append(method_info)
                    
                    module_info["classes"].append(class_info)
                
                elif isinstance(node, ast.FunctionDef) and not any(
                    isinstance(parent, ast.ClassDef) for parent in ast.walk(tree)
                    if hasattr(parent, 'body') and node in getattr(parent, 'body', [])
                ):
                    function_info = {
                        "name": node.name,
                        "docstring": ast.get_docstring(node),
                        "args": [arg.arg for arg in node.args.args],
                        "is_private": node.name.startswith('_')
                    }
                    module_info["functions"].append(function_info)
                
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            module_info["imports"].append(alias.name)
                    else:
                        module_info["imports"].append(node.module or "")
            
            return module_info
            
        except Exception as e:
            print(f"⚠️  Error parsing {module_path}: {e}")
            return {
                "path": str(module_path.relative_to(self.project_root)),
                "error": str(e)
            }
    
    def generate_module_docs(self, module_path: Path) -> str:
        """Generate markdown documentation for a module."""
        module_info = self.extract_module_info(module_path)
        
        if "error" in module_info:
            return f"# {module_path.name}\n\n**Error parsing module:** {module_info['error']}\n"
        
        doc = f"# {module_path.stem}\n\n"
        
        # Module path
        doc += f"**Module:** `{module_info['path']}`\n\n"
        
        # Module docstring
        if module_info["docstring"]:
            doc += f"{module_info['docstring']}\n\n"
        
        # Classes
        if module_info["classes"]:
            doc += "## Classes\n\n"
            for class_info in module_info["classes"]:
                doc += f"### {class_info['name']}\n\n"
                if class_info["docstring"]:
                    doc += f"{class_info['docstring']}\n\n"
                
                # Public methods
                public_methods = [m for m in class_info["methods"] if not m["is_private"]]
                if public_methods:
                    doc += "#### Methods\n\n"
                    for method in public_methods:
                        doc += f"##### `{method['name']}({', '.join(method['args'])})`\n\n"
                        if method["docstring"]:
                            doc += f"{method['docstring']}\n\n"
        
        # Functions
        public_functions = [f for f in module_info["functions"] if not f["is_private"]]
        if public_functions:
            doc += "## Functions\n\n"
            for function in public_functions:
                doc += f"### `{function['name']}({', '.join(function['args'])})`\n\n"
                if function["docstring"]:
                    doc += f"{function['docstring']}\n\n"
        
        return doc
    
    def generate_api_documentation(self) -> Dict[str, Any]:
        """Generate API documentation for all modules."""
        print("📚 Generating API documentation...")
        
        generated_files = []
        errors = []
        
        # Find all Python files in the maya directory
        for py_file in self.maya_dir.rglob("*.py"):
            if py_file.name == "__init__.py":
                continue
            
            try:
                # Generate documentation
                doc_content = self.generate_module_docs(py_file)
                
                # Create corresponding documentation file
                relative_path = py_file.relative_to(self.maya_dir)
                doc_path = self.api_docs_dir / relative_path.with_suffix('.md')
                
                # Ensure parent directory exists
                doc_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Write documentation
                with open(doc_path, 'w', encoding='utf-8') as f:
                    f.write(doc_content)
                
                generated_files.append(str(doc_path.relative_to(self.project_root)))
                print(f"✅ Generated docs for {relative_path}")
                
            except Exception as e:
                error_msg = f"Failed to generate docs for {py_file}: {e}"
                errors.append(error_msg)
                print(f"❌ {error_msg}")
        
        # Generate API index
        self.generate_api_index(generated_files)
        
        result = {
            "timestamp": datetime.now().isoformat(),
            "generated_files": generated_files,
            "errors": errors,
            "total_files": len(generated_files),
            "total_errors": len(errors)
        }
        
        print(f"📊 Generated documentation for {len(generated_files)} modules")
        if errors:
            print(f"⚠️  {len(errors)} errors occurred")
        
        return result
    
    def generate_api_index(self, generated_files: List[str]) -> None:
        """Generate an index file for the API documentation."""
        index_content = "# Maya API Documentation\n\n"
        index_content += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        index_content += "## Modules\n\n"
        
        # Group files by directory
        modules_by_dir = {}
        for file_path in sorted(generated_files):
            path_obj = Path(file_path)
            dir_name = str(path_obj.parent.relative_to(Path("docs/api")))
            if dir_name == ".":
                dir_name = "Root"
            
            if dir_name not in modules_by_dir:
                modules_by_dir[dir_name] = []
            
            modules_by_dir[dir_name].append(path_obj)
        
        for dir_name, files in modules_by_dir.items():
            index_content += f"### {dir_name}\n\n"
            for file_path in files:
                module_name = file_path.stem
                relative_path = file_path.relative_to(Path("docs"))
                index_content += f"- [{module_name}]({relative_path})\n"
            index_content += "\n"
        
        # Write index file
        index_path = self.api_docs_dir / "index.md"
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(index_content)
        
        print(f"✅ Generated API index at {index_path.relative_to(self.project_root)}")
    
    def update_readme_toc(self) -> bool:
        """Update table of contents in README.md."""
        readme_path = self.project_root / "README.md"
        
        if not readme_path.exists():
            print("⚠️  README.md not found")
            return False
        
        try:
            with open(readme_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Find headers in the README
            headers = []
            lines = content.split('\n')
            
            for line in lines:
                if line.startswith('#'):
                    level = len(line) - len(line.lstrip('#'))
                    title = line.lstrip('# ').strip()
                    anchor = title.lower().replace(' ', '-').replace('/', '').replace('(', '').replace(')', '')
                    headers.append((level, title, anchor))
            
            # Generate TOC
            toc_lines = ["## Table of Contents\n"]
            for level, title, anchor in headers:
                if level > 1:  # Skip the main title
                    indent = "  " * (level - 2)
                    toc_lines.append(f"{indent}- [{title}](#{anchor})")
            
            toc_content = "\n".join(toc_lines) + "\n"
            
            # Replace existing TOC or add new one
            toc_start = "## Table of Contents"
            toc_end_patterns = ["## ", "# "]
            
            if toc_start in content:
                # Replace existing TOC
                start_idx = content.find(toc_start)
                end_idx = len(content)
                
                for pattern in toc_end_patterns:
                    next_section = content.find(pattern, start_idx + len(toc_start))
                    if next_section != -1:
                        end_idx = min(end_idx, next_section)
                
                new_content = content[:start_idx] + toc_content + "\n" + content[end_idx:]
            else:
                # Add TOC after the first header
                first_header_end = content.find('\n', content.find('#'))
                if first_header_end != -1:
                    new_content = content[:first_header_end + 1] + "\n" + toc_content + "\n" + content[first_header_end + 1:]
                else:
                    new_content = content + "\n\n" + toc_content
            
            # Write updated README
            with open(readme_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            print("✅ Updated README.md table of contents")
            return True
            
        except Exception as e:
            print(f"❌ Error updating README TOC: {e}")
            return False
    
    def generate_changelog(self) -> bool:
        """Generate changelog from git history."""
        changelog_path = self.project_root / "CHANGELOG.md"
        
        try:
            # Get git log
            result = subprocess.run(
                ["git", "log", "--oneline", "--decorate", "--graph", "--all", "-50"],
                capture_output=True,
                text=True,
                check=True,
                cwd=self.project_root
            )
            
            changelog_content = "# Changelog\n\n"
            changelog_content += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            changelog_content += "## Recent Changes\n\n"
            changelog_content += "```\n"
            changelog_content += result.stdout
            changelog_content += "```\n\n"
            
            # Get recent tags
            try:
                tags_result = subprocess.run(
                    ["git", "tag", "--sort=-version:refname", "-10"],
                    capture_output=True,
                    text=True,
                    check=True,
                    cwd=self.project_root
                )
                
                if tags_result.stdout.strip():
                    changelog_content += "## Recent Tags\n\n"
                    for tag in tags_result.stdout.strip().split('\n'):
                        changelog_content += f"- {tag}\n"
                    changelog_content += "\n"
                    
            except subprocess.CalledProcessError:
                pass  # No tags or git error
            
            with open(changelog_path, 'w', encoding='utf-8') as f:
                f.write(changelog_content)
            
            print(f"✅ Generated changelog at {changelog_path.relative_to(self.project_root)}")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Error generating changelog: {e}")
            return False


def main():
    """Main entry point for documentation generation script."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Automated documentation generation")
    parser.add_argument("--project-root", type=Path, default=Path.cwd(), help="Project root directory")
    parser.add_argument("--api-docs", action="store_true", help="Generate API documentation")
    parser.add_argument("--readme-toc", action="store_true", help="Update README table of contents")
    parser.add_argument("--changelog", action="store_true", help="Generate changelog from git history")
    parser.add_argument("--all", action="store_true", help="Generate all documentation")
    
    args = parser.parse_args()
    
    generator = DocumentationGenerator(args.project_root)
    
    success = True
    
    if args.all or args.api_docs:
        result = generator.generate_api_documentation()
        if result["total_errors"] > 0:
            success = False
    
    if args.all or args.readme_toc:
        if not generator.update_readme_toc():
            success = False
    
    if args.all or args.changelog:
        if not generator.generate_changelog():
            success = False
    
    if not any([args.api_docs, args.readme_toc, args.changelog, args.all]):
        # Default: generate all
        result = generator.generate_api_documentation()
        generator.update_readme_toc()
        generator.generate_changelog()
        
        if result["total_errors"] > 0:
            success = False
    
    if not success:
        print("❌ Some documentation generation tasks failed")
        sys.exit(1)
    else:
        print("✅ Documentation generation completed successfully")


if __name__ == "__main__":
    main()