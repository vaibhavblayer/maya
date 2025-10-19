#!/usr/bin/env python3
"""
Maya Analytics Demo - How to check your database statistics

This script demonstrates all the ways you can analyze your Maya database:
1. CLI commands for interactive use
2. Tool commands for programmatic access
3. Chat integration for natural language queries
"""

import json
import subprocess
import sys
from pathlib import Path

def run_command(cmd):
    """Run a command and return the result."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return result.returncode, result.stdout, result.stderr
    except Exception as e:
        return 1, "", str(e)

def demo_cli_analytics():
    """Demonstrate CLI analytics commands."""
    print("=" * 60)
    print("📊 MAYA DATABASE ANALYTICS - CLI COMMANDS")
    print("=" * 60)
    
    commands = [
        ("maya analytics overview", "General database overview"),
        ("maya analytics subjects", "Statistics by subject"),
        ("maya analytics subjects --detailed", "Detailed subject breakdown"),
        ("maya analytics topics", "Topic analysis (all subjects)"),
        ("maya analytics topics --subject physics", "Physics topics only"),
        ("maya analytics topics --limit 10", "Top 10 topics"),
        ("maya analytics difficulty", "Difficulty distribution"),
        ("maya analytics variants", "Variant relationships"),
    ]
    
    for cmd, description in commands:
        print(f"\n🔍 {description}")
        print(f"Command: {cmd}")
        print("-" * 40)
        
        # Replace 'maya' with python -c for demo
        python_cmd = cmd.replace("maya", "python -c \"from maya.cli import cli; cli(sys.argv[1:])\" --")
        code, stdout, stderr = run_command(python_cmd)
        
        if code == 0:
            print(stdout[:500] + "..." if len(stdout) > 500 else stdout)
        else:
            print(f"❌ Error: {stderr}")

def demo_tool_commands():
    """Demonstrate tool commands for programmatic access."""
    print("\n" + "=" * 60)
    print("🛠️  MAYA ANALYTICS - TOOL COMMANDS")
    print("=" * 60)
    
    tool_examples = [
        ({"type": "overview"}, "Database overview"),
        ({"type": "subjects", "detailed": True}, "Detailed subject stats"),
        ({"type": "topics", "subject": "physics", "limit": 5}, "Top 5 physics topics"),
        ({"type": "difficulty"}, "Difficulty distribution"),
        ({"type": "variants"}, "Variant analysis"),
    ]
    
    for payload, description in tool_examples:
        print(f"\n🔧 {description}")
        print(f"Payload: {json.dumps(payload, indent=2)}")
        print("-" * 40)
        
        # Create temp file with payload
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(payload, f)
            temp_file = f.name
        
        try:
            cmd = f'python -c "from maya.cli import cli; cli(sys.argv[1:])" -- tool get_statistics --json --input {temp_file}'
            code, stdout, stderr = run_command(cmd)
            
            if code == 0:
                try:
                    result = json.loads(stdout)
                    print(json.dumps(result, indent=2)[:500] + "..." if len(stdout) > 500 else json.dumps(result, indent=2))
                except json.JSONDecodeError:
                    print(stdout[:500] + "..." if len(stdout) > 500 else stdout)
            else:
                print(f"❌ Error: {stderr}")
        finally:
            Path(temp_file).unlink(missing_ok=True)

def demo_chat_integration():
    """Show how analytics work in chat."""
    print("\n" + "=" * 60)
    print("💬 MAYA ANALYTICS - CHAT INTEGRATION")
    print("=" * 60)
    
    chat_examples = [
        "How many problems do I have in my database?",
        "Show me statistics by subject",
        "What are the most common topics in physics?",
        "How are my problems distributed by difficulty?",
        "Do I have any problem variants?",
        "Give me a detailed breakdown of my math problems",
    ]
    
    print("You can ask Maya these natural language questions:")
    print()
    for i, question in enumerate(chat_examples, 1):
        print(f"{i}. \"{question}\"")
    
    print("\nThe chat agent will automatically use the get_statistics tool to answer!")
    print("\nTo start a chat session, run:")
    print("maya chat")

def show_quick_reference():
    """Show a quick reference guide."""
    print("\n" + "=" * 60)
    print("📚 QUICK REFERENCE GUIDE")
    print("=" * 60)
    
    print("""
CLI COMMANDS:
├── maya analytics overview              # Total problems, subjects, variants
├── maya analytics subjects             # Breakdown by subject
├── maya analytics topics               # Most common topics
├── maya analytics difficulty           # Easy/Medium/Hard distribution
└── maya analytics variants             # Variant relationships

TOOL COMMAND:
└── maya tool get_statistics --json     # Programmatic access
    Input: {"type": "overview|subjects|topics|difficulty|variants"}

CHAT INTEGRATION:
└── maya chat                           # Natural language queries
    "How many physics problems do I have?"
    "Show me topic statistics"

JSON OUTPUT:
Add --json to any analytics command for machine-readable output

FILTERING:
├── --subject physics                   # Filter by subject
├── --detailed                          # More detailed breakdown
├── --limit 10                          # Limit number of results
└── --min-count 2                       # Minimum count threshold
""")

if __name__ == "__main__":
    print("🚀 Maya Database Analytics Demo")
    print("This demo shows you how to analyze your Maya database")
    
    # Check if Maya is available
    code, _, _ = run_command("python -c \"from maya.cli import cli; print('Maya CLI available')\"")
    if code != 0:
        print("❌ Maya CLI not available. Make sure you're in the right environment.")
        sys.exit(1)
    
    try:
        demo_cli_analytics()
        demo_tool_commands()
        demo_chat_integration()
        show_quick_reference()
        
        print("\n" + "=" * 60)
        print("✅ Demo completed! Try these commands with your own database.")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n\n👋 Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Demo error: {e}")