"""Example usage of the enhanced DPP generator.

This demonstrates how to create structured DPPs with organized files,
answer keys, and comprehensive metadata.
"""

from __future__ import annotations

from pathlib import Path

from maya.agentic import invoke_agent_tool, ProblemGenerationWorkflow
from maya.dpp import DPPGenerator


def example_basic_structured_dpp():
    """Example of creating a basic structured DPP."""
    print("=== Basic Structured DPP Creation ===")
    
    try:
        # Create DPP using the tool interface
        result = invoke_agent_tool("create_dpp", {
            "format": "structured",
            "count": 5,
            "topics": ["Kinematics", "Forces"],
            "title": "Physics Practice Set - Mechanics",
            "subject": "Physics",
            "include_solutions": True,
            "include_answer_key": True,
        })
        
        if result["status"] == "success":
            print(f"✅ DPP created successfully!")
            print(f"📁 Directory: {result['output_path']}")
            print(f"📄 Main file: {result['main_file']}")
            print(f"🔑 Answer key: {result['answer_key_file']}")
            print(f"📊 Total problems: {result['total_problems']}")
            
            files_info = result.get('files_created', {})
            print(f"📝 Files created:")
            print(f"   - Problem files: {files_info.get('problem_files', 0)}")
            print(f"   - Summary files: {files_info.get('summary_files', 0)}")
        else:
            print(f"❌ DPP creation failed: {result}")
            
    except Exception as e:
        print(f"❌ Error: {e}")


def example_custom_dpp_with_metadata():
    """Example of creating a DPP with custom metadata."""
    print("\n=== Custom DPP with Metadata ===")
    
    try:
        result = invoke_agent_tool("create_dpp", {
            "format": "structured",
            "count": 8,
            "topics": ["Rotational Motion", "Gravitation"],
            "difficulty_max": 2,
            "title": "JEE Main Practice - Advanced Mechanics",
            "subject": "Physics",
            "include_solutions": True,
            "include_answer_key": True,
        })
        
        if result["status"] == "success":
            dpp_dir = Path(result["output_path"])
            
            print(f"✅ Advanced DPP created!")
            print(f"📁 Location: {dpp_dir}")
            
            # Show directory structure
            print(f"\n📂 Directory structure:")
            for item in sorted(dpp_dir.rglob("*")):
                if item.is_file():
                    rel_path = item.relative_to(dpp_dir)
                    print(f"   📄 {rel_path}")
                    
            # Show README content preview
            readme_file = dpp_dir / "README.md"
            if readme_file.exists():
                print(f"\n📖 README preview:")
                lines = readme_file.read_text().split('\n')[:10]
                for line in lines:
                    print(f"   {line}")
                if len(readme_file.read_text().split('\n')) > 10:
                    print("   ...")
                    
        else:
            print(f"❌ Failed: {result}")
            
    except Exception as e:
        print(f"❌ Error: {e}")


def example_workflow_dpp_generation():
    """Example using the workflow class for DPP generation."""
    print("\n=== Workflow-based DPP Generation ===")
    
    try:
        workflow = ProblemGenerationWorkflow(model="gpt-5-mini")
        
        # Generate DPP with variants
        result = workflow.generate_dpp_with_variants(
            topics=["Electrostatics", "Current Electricity"],
            count=6,
            title="Electricity & Magnetism - Practice Set",
            include_mcq=True,
            include_integer=True,
            structured=True,
        )
        
        print(f"✅ Workflow DPP created!")
        print(f"📁 Directory: {result.get('dpp_directory')}")
        print(f"📄 Main file: {result.get('main_file')}")
        print(f"🔄 Variants generated: {result['variants_generated']}")
        
        if result.get('variant_details'):
            print(f"📝 Variant types:")
            for variant_type, variant_result in result['variant_details']:
                status = variant_result.get('status', 'unknown')
                print(f"   - {variant_type}: {status}")
                
    except Exception as e:
        print(f"❌ Workflow error: {e}")


def example_direct_generator_usage():
    """Example of using the DPP generator directly."""
    print("\n=== Direct Generator Usage ===")
    
    try:
        # First get some problems
        problems_result = invoke_agent_tool("get_problems", {
            "subject": "physics",
            "topics": ["Oscillations and Waves"],
            "limit": 4,
        })
        
        if not problems_result.get("rows"):
            print("❌ No problems found for direct generation")
            return
            
        # Convert to problem records (simplified for example)
        from maya.core import schemas
        
        problems = []
        for row in problems_result["rows"]:
            # This is a simplified conversion - in practice you'd get full records from the repository
            problem = schemas.ProblemRecord(
                problem_id=row["problem_id"],
                original_form=schemas.OriginalProblemForm(
                    type=schemas.ProblemFormType(row["type"]),
                    problem_text=row["problem_text"],
                    exam_tags=[],
                ),
                metadata=schemas.ProblemMetadata(
                    subject=schemas.Subject(row["subject"]),
                    chapter=row["chapter"],
                    topics=row["topics"],
                    difficulty=row["difficulty"],
                ),
            )
            problems.append(problem)
        
        # Use generator directly
        generator = DPPGenerator(Path.cwd())
        
        result = generator.generate_structured_dpp(
            problems=problems,
            title="Waves & Oscillations - Comprehensive Practice",
            subject="Physics",
            topics=["Oscillations and Waves"],
            difficulty_range="Medium to Hard",
            include_solutions=True,
            include_answer_key=True,
            custom_metadata={
                "exam_focus": "JEE Advanced",
                "time_limit": "3 hours",
                "max_marks": "100",
                "created_by": "Maya DPP Generator",
            }
        )
        
        print(f"✅ Direct generation successful!")
        print(f"📁 Directory: {result['dpp_directory']}")
        print(f"📊 Problems: {result['total_problems']}")
        print(f"📄 Files: {len(result['problem_files'])} problems, {len(result['summary_files'])} summaries")
        
        # Show custom metadata
        import json
        metadata_file = Path(result['dpp_directory']) / "metadata" / "dpp_info.json"
        if metadata_file.exists():
            metadata = json.loads(metadata_file.read_text())
            print(f"\n📋 Custom metadata:")
            print(f"   - Exam focus: {metadata.get('exam_focus')}")
            print(f"   - Time limit: {metadata.get('time_limit')}")
            print(f"   - Max marks: {metadata.get('max_marks')}")
            
    except Exception as e:
        print(f"❌ Direct generation error: {e}")


def example_legacy_format_comparison():
    """Example comparing legacy and new formats."""
    print("\n=== Format Comparison ===")
    
    try:
        # Legacy simple format
        simple_result = invoke_agent_tool("create_dpp", {
            "format": "simple",
            "count": 3,
            "topics": ["Kinematics"],
        })
        
        print(f"📄 Simple format: {simple_result.get('output_path')}")
        
        # New structured format
        structured_result = invoke_agent_tool("create_dpp", {
            "format": "structured", 
            "count": 3,
            "topics": ["Kinematics"],
            "title": "Kinematics Practice - Structured",
        })
        
        if structured_result.get("status") == "success":
            print(f"📁 Structured format: {structured_result.get('output_path')}")
            print(f"   📄 Main file: {Path(structured_result['main_file']).name}")
            print(f"   🔑 Answer key: {Path(structured_result['answer_key_file']).name}")
            
            # Count files in structured directory
            dpp_dir = Path(structured_result['output_path'])
            file_count = len(list(dpp_dir.rglob("*.tex")))
            json_count = len(list(dpp_dir.rglob("*.json")))
            
            print(f"   📊 Total files: {file_count} LaTeX, {json_count} JSON, 1 README, 1 script")
        
    except Exception as e:
        print(f"❌ Comparison error: {e}")


def main():
    """Run all DPP generation examples."""
    print("Maya Enhanced DPP Generator - Examples")
    print("=" * 50)
    
    try:
        example_basic_structured_dpp()
        example_custom_dpp_with_metadata()
        example_workflow_dpp_generation()
        example_direct_generator_usage()
        example_legacy_format_comparison()
        
        print("\n" + "=" * 50)
        print("✅ All examples completed!")
        print("\n💡 Tips:")
        print("- Use 'structured' format for organized, professional DPPs")
        print("- Include solutions and answer keys for complete practice sets")
        print("- Check the generated README.md for usage instructions")
        print("- Use the compile.sh script for easy LaTeX compilation")
        print("- Explore metadata files for detailed problem analysis")
        
    except Exception as e:
        print(f"\n❌ Examples failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()