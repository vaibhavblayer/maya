"""Example usage of the improved Maya agentic module.

This demonstrates the enhanced capabilities and workflows available
in the improved agentic system.
"""

from __future__ import annotations

import logging
from typing import Any

# Configure logging to see what's happening
logging.basicConfig(level=logging.INFO)

def example_basic_agent_usage():
    """Example of basic agent configuration and tool usage."""
    print("=== Basic Agent Usage ===")
    
    from maya.agentic import (
        build_agent_config,
        invoke_agent_tool,
        get_available_tools,
        validate_agent_config
    )
    
    # Show available tools
    tools = get_available_tools()
    print(f"Available tools: {', '.join(tools)}")
    
    # Build agent configuration
    config = build_agent_config(
        model="gpt-5-mini",
        temperature=0.3,
        parallel_tool_calls=True,
        metadata={"purpose": "physics_problem_generation"}
    )
    
    # Validate configuration
    issues = validate_agent_config(config)
    if issues:
        print(f"Config issues: {issues}")
    else:
        print("✓ Agent configuration is valid")
    
    # Use a tool directly
    try:
        result = invoke_agent_tool("get_problems", {
            "subject": "physics",
            "limit": 3,
            "topics": ["Kinematics"]
        })
        print(f"Found {result['returned']} problems out of {result['total']} total")
        
        for problem in result['rows']:
            print(f"  - {problem['problem_id']}: {problem['chapter']} ({problem['type']})")
            
    except Exception as e:
        print(f"Tool execution failed: {e}")


def example_curriculum_usage():
    """Example of curriculum-aware functionality."""
    print("\n=== Curriculum Usage ===")
    
    from maya.agentic import (
        validate_selection,
        find_chapters_for_topic,
        suggest_topics_for_chapter,
        create_agent_with_curriculum
    )
    
    # Validate curriculum selection
    chapter = "Kinematics"
    topics = ["Speed", "Velocity", "Acceleration"]
    
    is_valid, missing = validate_selection(chapter, topics)
    if is_valid:
        print(f"✓ Valid selection: {chapter} with topics {topics}")
    else:
        print(f"✗ Invalid selection: missing {missing}")
    
    # Find chapters for a topic
    chapters = find_chapters_for_topic("energy")
    print(f"Chapters containing 'energy': {chapters}")
    
    # Get topic suggestions
    suggestions = suggest_topics_for_chapter("Electrostatics", ["basic", "easy"])
    print(f"Basic topics for Electrostatics: {suggestions[:3]}")
    
    # Note: create_agent_with_curriculum would need an actual OpenAI client
    # config = create_agent_with_curriculum(client, subject="physics")


def example_workflow_usage():
    """Example of high-level workflow usage."""
    print("\n=== Workflow Usage ===")
    
    from maya.agentic import (
        ProblemGenerationWorkflow,
        CurriculumWorkflow,
        create_comprehensive_study_set
    )
    
    # Create a problem generation workflow
    workflow = ProblemGenerationWorkflow(model="gpt-5-mini")
    
    try:
        # Generate a problem set with variants
        problem_set = workflow.create_problem_set(
            subject="physics",
            topics=["Kinematics", "Forces"],
            count=3,
            include_variants=True,
            variant_types=["mcq_single"]
        )
        
        print(f"Generated problem set:")
        print(f"  Base problems: {problem_set['base_count']}")
        print(f"  Total variants: {problem_set['total_generated']}")
        
        for problem_id, variants in problem_set['variants'].items():
            print(f"  {problem_id}: {list(variants.keys())}")
            
    except Exception as e:
        print(f"Problem set generation failed: {e}")
    
    # Curriculum workflow example
    curriculum_workflow = CurriculumWorkflow()
    
    try:
        coverage = curriculum_workflow.generate_chapter_coverage(
            chapter="Kinematics",
            problems_per_topic=2,
            max_topics=5
        )
        
        print(f"\nChapter coverage for {coverage['chapter']}:")
        print(f"  Topics covered: {coverage['topics_covered']}")
        print(f"  Total problems: {coverage['total_problems']}")
        
        for topic, info in coverage['coverage'].items():
            if 'error' not in info:
                print(f"  {topic}: {info['problems_found']} problems")
            
    except Exception as e:
        print(f"Chapter coverage generation failed: {e}")


def example_error_handling():
    """Example of improved error handling."""
    print("\n=== Error Handling ===")
    
    from maya.agentic import (
        invoke_agent_tool,
        ToolNotFoundError,
        ToolValidationError,
        AgentError
    )
    
    # Test unknown tool
    try:
        invoke_agent_tool("nonexistent_tool", {})
    except ToolNotFoundError as e:
        print(f"✓ Caught expected error: {e}")
    
    # Test invalid arguments
    try:
        invoke_agent_tool("get_problems", {"invalid_arg": "value"})
    except ToolValidationError as e:
        print(f"✓ Caught validation error: {e}")
    except Exception as e:
        print(f"Other error (may be expected): {e}")


def example_advanced_features():
    """Example of advanced features and customization."""
    print("\n=== Advanced Features ===")
    
    from maya.agentic import build_agent_config, get_available_tools, is_tool_available
    
    # Check tool availability
    for tool in ["get_problems", "generate_derived", "nonexistent_tool"]:
        available = is_tool_available(tool)
        status = "✓" if available else "✗"
        print(f"{status} Tool '{tool}' available: {available}")
    
    # Advanced agent configuration
    advanced_config = build_agent_config(
        model="gpt-5",
        name="maya-physics-specialist",
        temperature=0.2,
        top_p=0.9,
        tool_choice="auto",
        parallel_tool_calls=True,
        metadata={
            "subject_focus": "physics",
            "difficulty_level": "advanced",
            "created_by": "maya_agentic_system"
        }
    )
    
    print(f"Advanced config created with {len(advanced_config['tools'])} tools")
    print(f"Model: {advanced_config['model']}")
    print(f"Temperature: {advanced_config['temperature']}")
    print(f"Metadata: {advanced_config['metadata']}")


def main():
    """Run all examples."""
    print("Maya Agentic Module - Enhanced Usage Examples")
    print("=" * 50)
    
    try:
        example_basic_agent_usage()
        example_curriculum_usage()
        example_workflow_usage()
        example_error_handling()
        example_advanced_features()
        
        print("\n" + "=" * 50)
        print("✅ All examples completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Example execution failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()