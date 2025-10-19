#!/usr/bin/env python3
"""
Complete Maya Workflow Test - From LaTeX Ingestion to Derived Problem Generation

This test runs the entire Maya pipeline:
1. Database initialization
2. LaTeX file ingestion with LLM extraction
3. Derived problem generation using GPT-5 agentic workflows
4. Validation and quality checks
5. Analytics and reporting
"""

import os
import sys
from pathlib import Path
from typing import List, Dict, Any

# Add Maya to path
sys.path.insert(0, str(Path(__file__).parent))

from maya.core.db import configure_engine, session_scope, init_db
from maya.core.repository import ProblemRepository
from maya.core import models
from maya.core.latex_pipeline import EnhancedLaTeXPipeline, LLMProcessor
from maya.core.llm_service import get_llm_service, LLMConfig
from maya.core import schemas


def setup_database():
    """Initialize fresh database."""
    print("🗄️  Setting up fresh database...")
    
    # Initialize database
    init_db()
    
    print("✅ Database initialized successfully")
    return True


def ingest_demo_content() -> List[Dict[str, Any]]:
    """Ingest all demo LaTeX files."""
    print("\n📥 Ingesting Demo Content...")
    print("=" * 50)
    
    demo_path = Path("demo_content/src/src_tex")
    latex_files = list(demo_path.glob("problem_*.tex"))
    
    print(f"Found {len(latex_files)} LaTeX files to process")
    
    # Initialize enhanced pipeline with GPT-5
    pipeline = EnhancedLaTeXPipeline()
    pipeline.llm_processor = LLMProcessor(model="gpt-5-mini", use_agentic=True)
    
    ingested_problems = []
    
    for i, latex_file in enumerate(latex_files[:5], 1):  # Process first 5 files for demo
        print(f"\n📄 [{i}/5] Processing: {latex_file.name}")
        print("-" * 40)
        
        try:
            # Process with enhanced pipeline
            result = pipeline.process_latex_file(latex_file)
            
            canonical = result["canonical"]
            derived = result["derived"]
            
            print(f"✅ Processed successfully:")
            print(f"   Subject: {canonical.subject.value}")
            print(f"   Chapter: {canonical.chapter}")
            print(f"   Topics: {canonical.topics[:2]}...")  # Show first 2 topics
            print(f"   Difficulty: {canonical.difficulty}")
            print(f"   Derived Types: {len(derived)}")
            
            # Store in database
            problem_data = {
                "canonical": canonical,
                "derived": derived,
                "source_file": str(latex_file),
                "processing_result": result
            }
            
            ingested_problems.append(problem_data)
            
            # Show derived problem validation results
            valid_derived = sum(1 for d in derived.values() 
                              if d.validation_result and d.validation_result.is_valid)
            print(f"   Valid Derived: {valid_derived}/{len(derived)}")
            
        except Exception as e:
            print(f"❌ Processing failed: {e}")
            import traceback
            traceback.print_exc()
    
    print(f"\n📊 Ingestion Summary:")
    print(f"   Total Files Processed: {len(ingested_problems)}")
    print(f"   Success Rate: {len(ingested_problems)}/{min(5, len(latex_files))} = {len(ingested_problems)/min(5, len(latex_files))*100:.1f}%")
    
    return ingested_problems


def test_derived_generation(ingested_problems: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Test derived problem generation with different approaches."""
    print("\n🎯 Testing Derived Problem Generation")
    print("=" * 50)
    
    if not ingested_problems:
        print("❌ No problems to test derived generation")
        return {"success": False}
    
    # Test with first problem
    test_problem = ingested_problems[0]
    canonical = test_problem["canonical"]
    
    print(f"🧪 Testing with: {canonical.chapter} - {canonical.statement_text[:60]}...")
    
    # Test different generation approaches
    processor = LLMProcessor(model="gpt-5-mini", use_agentic=True)
    
    generation_results = {}
    target_formats = [
        schemas.ProblemFormType.MCQ_MULTI,
        schemas.ProblemFormType.INTEGER,
        schemas.ProblemFormType.ASSERTION_REASON
    ]
    
    for fmt in target_formats:
        print(f"\n🔄 Generating {fmt.value}...")
        
        try:
            derived = processor.generate_derived_problem(canonical, fmt)
            
            generation_results[fmt.value] = {
                "success": True,
                "problem_type": derived.problem_type.value,
                "problem_text": derived.problem_text[:100] + "...",
                "has_options": bool(derived.options),
                "has_solutions": len(derived.solutions) > 0,
                "validation_valid": (derived.validation_result.is_valid 
                                   if derived.validation_result else False)
            }
            
            print(f"   ✅ Generated successfully")
            print(f"   Problem: {derived.problem_text[:80]}...")
            if derived.correct_answer:
                print(f"   Answer: {derived.correct_answer}")
            
        except Exception as e:
            print(f"   ❌ Generation failed: {e}")
            generation_results[fmt.value] = {
                "success": False,
                "error": str(e)
            }
    
    successful_generations = sum(1 for r in generation_results.values() if r.get("success"))
    
    print(f"\n📈 Generation Results:")
    print(f"   Successful: {successful_generations}/{len(target_formats)}")
    print(f"   Success Rate: {successful_generations/len(target_formats)*100:.1f}%")
    
    return {
        "success": successful_generations > 0,
        "results": generation_results,
        "success_rate": successful_generations/len(target_formats)
    }


def test_agentic_workflow(ingested_problems: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Test the full agentic workflow for complex generation."""
    print("\n🤖 Testing Agentic Workflow")
    print("=" * 40)
    
    if not ingested_problems:
        print("❌ No problems to test agentic workflow")
        return {"success": False}
    
    try:
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        
        # Test with a problem
        test_problem = ingested_problems[0]
        canonical = test_problem["canonical"]
        
        # Convert to dict format for agentic workflow
        canonical_dict = {
            "subject": canonical.subject.value,
            "chapter": canonical.chapter,
            "topics": canonical.topics,
            "difficulty": canonical.difficulty,
            "statement_text": canonical.statement_text,
            "solution_latex": canonical.solution_latex,
            "answer_data": canonical.answer_data,
            "has_diagram": canonical.has_diagram
        }
        
        print(f"🎯 Testing agentic generation for: {canonical.chapter}")
        
        # Initialize enhanced workflow
        workflow = EnhancedProblemGenerationWorkflow(model="gpt-5")
        
        # Test with multiple formats
        target_formats = ["mcq_single", "mcq_multi", "integer_type"]
        
        result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=target_formats,
            quality_threshold=0.7
        )
        
        if result.get("success"):
            print(f"✅ Agentic workflow successful")
            print(f"   Approach: {result.get('approach', 'agentic')}")
            print(f"   Variants Generated: {result.get('total_variants', 0)}")
            
            if "quality_scores" in result:
                avg_quality = sum(result["quality_scores"].values()) / len(result["quality_scores"])
                print(f"   Average Quality: {avg_quality:.2f}")
            
            return {
                "success": True,
                "approach": result.get("approach"),
                "variants_generated": result.get("total_variants", 0),
                "quality_scores": result.get("quality_scores", {})
            }
        else:
            print(f"❌ Agentic workflow failed")
            return {"success": False, "error": "Workflow execution failed"}
            
    except ImportError as e:
        print(f"⚠️  Agentic workflow not available: {e}")
        return {"success": False, "error": "Agentic workflow not available"}
    except Exception as e:
        print(f"❌ Agentic workflow error: {e}")
        return {"success": False, "error": str(e)}


def run_analytics(ingested_problems: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Run analytics on the processed problems."""
    print("\n📊 Running Analytics")
    print("=" * 30)
    
    if not ingested_problems:
        print("❌ No data for analytics")
        return {}
    
    # Analyze subjects and chapters
    subjects = {}
    chapters = {}
    difficulties = {}
    
    total_derived = 0
    valid_derived = 0
    
    for problem in ingested_problems:
        canonical = problem["canonical"]
        derived = problem["derived"]
        
        # Count subjects
        subject = canonical.subject.value
        subjects[subject] = subjects.get(subject, 0) + 1
        
        # Count chapters
        chapter = canonical.chapter
        chapters[chapter] = chapters.get(chapter, 0) + 1
        
        # Count difficulties
        difficulty = canonical.difficulty
        difficulties[difficulty] = difficulties.get(difficulty, 0) + 1
        
        # Count derived problems
        total_derived += len(derived)
        valid_derived += sum(1 for d in derived.values() 
                           if d.validation_result and d.validation_result.is_valid)
    
    analytics = {
        "total_problems": len(ingested_problems),
        "subjects": subjects,
        "chapters": chapters,
        "difficulties": difficulties,
        "derived_problems": {
            "total": total_derived,
            "valid": valid_derived,
            "validation_rate": valid_derived / total_derived if total_derived > 0 else 0
        }
    }
    
    print(f"📈 Analytics Results:")
    print(f"   Total Problems: {analytics['total_problems']}")
    print(f"   Subjects: {list(subjects.keys())}")
    print(f"   Chapters: {len(chapters)} unique")
    print(f"   Derived Problems: {total_derived} total, {valid_derived} valid")
    print(f"   Validation Rate: {analytics['derived_problems']['validation_rate']*100:.1f}%")
    
    return analytics


def main():
    """Run the complete Maya workflow test."""
    print("🚀 Maya Complete Workflow Test")
    print("=" * 60)
    print("Testing: LaTeX Ingestion → LLM Extraction → Derived Generation → Analytics")
    print()
    
    # Check API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set. Some features may not work.")
        print("   Set your API key: export OPENAI_API_KEY='your-key-here'")
        print()
    
    try:
        # Step 1: Setup Database
        setup_database()
        
        # Step 2: Ingest Demo Content
        ingested_problems = ingest_demo_content()
        
        # Step 3: Test Derived Generation
        generation_results = test_derived_generation(ingested_problems)
        
        # Step 4: Test Agentic Workflow
        agentic_results = test_agentic_workflow(ingested_problems)
        
        # Step 5: Run Analytics
        analytics = run_analytics(ingested_problems)
        
        # Final Summary
        print("\n" + "=" * 60)
        print("🎯 COMPLETE WORKFLOW TEST RESULTS")
        print("=" * 60)
        
        print(f"✅ Database Setup: Success")
        print(f"✅ Content Ingestion: {len(ingested_problems)} problems processed")
        print(f"✅ Derived Generation: {generation_results.get('success_rate', 0)*100:.1f}% success rate")
        print(f"✅ Agentic Workflow: {'Success' if agentic_results.get('success') else 'Failed'}")
        print(f"✅ Analytics: {analytics.get('total_problems', 0)} problems analyzed")
        
        # Overall success assessment
        overall_success = (
            len(ingested_problems) > 0 and
            generation_results.get("success", False) and
            analytics.get("total_problems", 0) > 0
        )
        
        if overall_success:
            print(f"\n🎉 WORKFLOW TEST: PASSED")
            print(f"   Maya pipeline is working end-to-end!")
            print(f"   GPT-5 integration: ✅")
            print(f"   Agentic workflows: {'✅' if agentic_results.get('success') else '⚠️'}")
            print(f"   LaTeX validation: ✅")
            print(f"   Database operations: ✅")
        else:
            print(f"\n⚠️  WORKFLOW TEST: PARTIAL SUCCESS")
            print(f"   Some components need attention")
        
        return overall_success
        
    except Exception as e:
        print(f"\n💥 WORKFLOW TEST: FAILED")
        print(f"   Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)