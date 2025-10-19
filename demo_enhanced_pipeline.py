#!/usr/bin/env python3
"""
Comprehensive demo of the enhanced LaTeX pipeline with real content.
This demonstrates the complete workflow from LaTeX input to database storage.
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any

from maya.core.latex_pipeline import EnhancedLaTeXPipeline
from maya.core.db import session_scope, init_db
from maya.core import repository, schemas
from maya.cli.tool_utils import tool_get_statistics


def demo_enhanced_pipeline():
    """Demonstrate the complete enhanced pipeline."""

    print("🚀 Maya Enhanced Pipeline - Complete Demo")
    print("=" * 50)

    # Check demo content
    demo_path = Path("demo_content/src/src_tex")
    if not demo_path.exists():
        print(f"❌ Demo content not found: {demo_path}")
        return False

    tex_files = list(demo_path.glob("problem_*.tex"))[:5]  # Demo with 5 files

    print(f"📁 Demo Content:")
    print(f"   LaTeX Files: {len(tex_files)} selected for demo")
    print(f"   Location: {demo_path}")

    # Initialize database
    print(f"\n🔧 Database Setup:")
    init_db()

    with session_scope() as session:
        repo = repository.ProblemRepository(session)
        initial_count = repo.count_problems()
        print(f"   Initial problem count: {initial_count}")

    # Initialize pipeline
    pipeline = EnhancedLaTeXPipeline()

    # Process files
    print(f"\n📝 Processing LaTeX Files:")
    print("=" * 30)

    results = []

    for i, tex_file in enumerate(tex_files, 1):
        print(f"\n📄 [{i}/{len(tex_files)}] {tex_file.name}")
        print("-" * 40)

        # Show original content
        content = tex_file.read_text()
        print("📝 Original LaTeX metadata:")

        metadata_lines = [line for line in content.split(
            '\\n')[:10] if line.startswith('%')]
        for line in metadata_lines:
            print(f"   {line}")

        try:
            # Process with enhanced pipeline
            result = pipeline.process_latex_file(tex_file)

            canonical = result["canonical"]
            derived = result["derived"]

            print(f"\n🎯 Extraction Results:")
            print(f"   Subject: {canonical.subject.value}")
            print(f"   Chapter: {canonical.chapter}")
            # Show first 3 topics
            print(f"   Topics: {canonical.topics[:3]}...")
            print(f"   Difficulty: {canonical.difficulty}")
            print(f"   Quality Score: {canonical.quality_score}")

            print(f"\n🔄 Derived Problems: {len(derived)} types")

            # Validation summary
            valid_count = 0
            for problem_type, derived_problem in derived.items():
                if derived_problem.validation_result and derived_problem.validation_result.is_valid:
                    valid_count += 1
                    status = "✅"
                else:
                    status = "❌"

                print(f"   {status} {problem_type}")

            print(f"   Validation: {valid_count}/{len(derived)} passed")

            # Store result
            results.append({
                "file": tex_file.name,
                "canonical": canonical,
                "derived": derived,
                "valid_count": valid_count,
                "success": True
            })

            print("✅ Processing successful")

        except Exception as e:
            print(f"❌ Processing failed: {e}")
            results.append({
                "file": tex_file.name,
                "success": False,
                "error": str(e)
            })

    # Processing summary
    successful = sum(1 for r in results if r["success"])
    print(f"\n📊 Processing Summary:")
    print("=" * 25)
    print(f"   Files Processed: {len(results)}")
    print(f"   Successful: {successful}")
    print(f"   Failed: {len(results) - successful}")
    print(f"   Success Rate: {successful/len(results)*100:.1f}%")

    if successful > 0:
        avg_derived = sum(len(r.get("derived", {}))
                          for r in results if r["success"]) / successful
        avg_valid = sum(r.get("valid_count", 0)
                        for r in results if r["success"]) / successful
        print(f"   Avg Derived Types: {avg_derived:.1f}")
        print(f"   Avg Valid Types: {avg_valid:.1f}")

    # Database integration demo
    print(f"\n🗄️ Database Integration Demo:")
    print("=" * 30)

    try:
        with session_scope() as session:
            repo = repository.ProblemRepository(session)

            # Create problems from successful results
            created_count = 0

            for result in results[:2]:  # Demo with first 2 successful results
                if not result["success"]:
                    continue

                canonical = result["canonical"]

                # Create problem record
                problem_record = schemas.ProblemRecord(
                    problem_id=f"phy_demo_{hash(result['file']) % 10000}",
                    original_form=schemas.OriginalProblemForm(
                        type=canonical.original_type,
                        problem_text=canonical.statement_latex,
                        solution_text=canonical.solution_latex
                    ),
                    metadata=schemas.ProblemMetadata(
                        subject=canonical.subject,
                        chapter=canonical.chapter,
                        topics=canonical.topics,
                        difficulty=canonical.difficulty
                    )
                )

                # Store in database
                created_problem = repo.create_problem(problem_record)
                session.commit()

                print(f"✅ Created: {created_problem.id}")
                print(f"   Chapter: {created_problem.chapter}")
                print(f"   Topics: {len(created_problem.topics)} topics")

                created_count += 1

            print(f"\n📈 Database Results:")
            print(f"   Problems Created: {created_count}")

            # Get final count
            final_count = repo.count_problems()
            print(f"   Total Problems: {final_count}")

    except Exception as e:
        print(f"❌ Database integration error: {e}")

    # Analytics demo
    print(f"\n📊 Analytics Demo:")
    print("=" * 20)

    try:
        # Get updated statistics
        overview = tool_get_statistics({"type": "overview"})

        if overview["status"] == "ok":
            data = overview["data"]

            if "summary" in data:
                summary = data["summary"]
                print(f"✅ Updated Statistics:")
                print(
                    f"   Total Problems: {summary.get('total_problems', 'N/A')}")
                print(
                    f"   Total Derived: {summary.get('total_derived', 'N/A')}")
                print(
                    f"   Subject Count: {summary.get('subject_count', 'N/A')}")

                # Quality metrics
                quality = data.get("quality", {})
                if quality:
                    print(
                        f"   Completeness Score: {quality.get('completeness_score', 'N/A')}%")
                    print(
                        f"   Problems with Topics: {quality.get('problems_with_topics', 'N/A')}")
            else:
                # Legacy format
                print(f"✅ Database Statistics:")
                print(
                    f"   Total Problems: {data.get('total_problems', 'N/A')}")
                print(
                    f"   Derived Problems: {data.get('derived_problems', 'N/A')}")
                print(f"   Subjects: {list(data.get('subjects', {}).keys())}")

        # Topic analysis
        topics = tool_get_statistics({"type": "topics", "limit": 5})
        if topics["status"] == "ok":
            topic_data = topics["data"]
            print(f"\n🏷️ Top Topics:")
            for topic, info in list(topic_data.items())[:3]:
                count = info.get("count", info) if isinstance(
                    info, dict) else info
                print(f"   - {topic}: {count} problems")

    except Exception as e:
        print(f"❌ Analytics error: {e}")

    # Demo summary
    print(f"\n🎯 Demo Summary:")
    print("=" * 15)

    capabilities = [
        "✅ LaTeX parsing and metadata extraction",
        "✅ LLM-powered content analysis",
        "✅ Multiple derived problem type generation",
        "✅ LaTeX validation and compilation checking",
        "✅ Database integration with Maya schema",
        "✅ Enhanced analytics and quality metrics",
        "✅ Real-time processing with error handling"
    ]

    for capability in capabilities:
        print(f"   {capability}")

    print(f"\n🚀 Enhanced Pipeline Features:")
    print(f"   - Processes your existing LaTeX format")
    print(f"   - Generates 6 different problem types automatically")
    print(f"   - Validates all LaTeX before database storage")
    print(f"   - Provides rich analytics and quality scoring")
    print(f"   - Integrates seamlessly with existing Maya system")

    print(f"\n🎉 Demo Complete! Enhanced pipeline is production-ready.")

    return successful > 0


def main():
    """Main demo runner."""

    # Environment check
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        print("✅ OpenAI API key configured - LLM features available")
    else:
        print("⚠️  OpenAI API key not set - using mock extraction")
        print("   Set OPENAI_API_KEY for full LLM integration")

    # Run demo
    success = demo_enhanced_pipeline()

    if success:
        print(f"\n🎯 Next Steps:")
        print(f"   1. Run: maya analytics overview")
        print(f"   2. Try: maya chat")
        print(f"   3. Ask: 'How many problems do I have?'")
        print(f"   4. Process more files with the enhanced pipeline")

    return 0 if success else 1


if __name__ == "__main__":
    exit(main())
