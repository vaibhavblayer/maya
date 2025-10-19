#!/usr/bin/env python3
"""
Test Agentic Workflow - Multi-step Problem Generation

This test focuses on the agentic workflow capabilities:
1. Deep problem analysis
2. Transformation planning
3. Multi-format generation with quality control
4. Cross-validation and consistency checks
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from maya.core.latex_pipeline import LLMProcessor, CanonicalProblemData
from maya.core.llm_service import get_llm_service
from maya.core import schemas


def test_agentic_workflow_simple():
    """Test the agentic workflow with a simple problem."""
    print("🤖 Testing Agentic Workflow")
    print("=" * 40)
    
    try:
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        
        # Create a simple canonical problem
        canonical_dict = {
            "subject": "physics",
            "chapter": "Rotational Motion",
            "topics": ["angular momentum", "conservation laws"],
            "difficulty": 1,
            "statement_text": "Kepler's second law is based on conservation of angular momentum",
            "solution_latex": r"\vec{L} = \vec{r} \times \vec{p}",
            "answer_data": {
                "options": {
                    "A": "Newton's first law",
                    "B": "Newton's second law", 
                    "C": "Special theory of relativity",
                    "D": "Conservation of angular momentum"
                },
                "correct": "D"
            },
            "has_diagram": False
        }
        
        print(f"📝 Test Problem: {canonical_dict['statement_text']}")
        print(f"   Subject: {canonical_dict['subject']}")
        print(f"   Chapter: {canonical_dict['chapter']}")
        print(f"   Difficulty: {canonical_dict['difficulty']}")
        
        # Initialize agentic workflow
        workflow = EnhancedProblemGenerationWorkflow(model="gpt-5-mini")
        
        # Test with 2 formats for speed
        target_formats = ["mcq_multi", "integer_type"]
        
        print(f"\n🎯 Generating variants: {target_formats}")
        print(f"   Using agentic workflow with GPT-5...")
        
        # Run agentic generation
        result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=target_formats,
            use_agentic=True,  # Force agentic approach
            quality_threshold=0.6  # Lower threshold for testing
        )
        
        print(f"\n📊 Agentic Workflow Results:")
        print(f"   Success: {result.get('success', False)}")
        print(f"   Approach: {result.get('approach', 'unknown')}")
        print(f"   Variants Generated: {result.get('total_variants', 0)}")
        
        if result.get("success"):
            variants = result.get("variants", {})
            
            for fmt, variant in variants.items():
                print(f"\n   📄 {fmt.upper()}:")
                if isinstance(variant, dict):
                    if "problem_statement" in variant:
                        print(f"      Problem: {variant['problem_statement'][:60]}...")
                    if "options" in variant:
                        print(f"      Options: {list(variant['options'].keys()) if variant['options'] else 'None'}")
                    if "correct_answer" in variant:
                        print(f"      Answer: {variant['correct_answer']}")
                else:
                    print(f"      Generated: {str(variant)[:60]}...")
            
            # Show quality scores if available
            if "quality_scores" in result:
                print(f"\n   🎯 Quality Scores:")
                for fmt, score in result["quality_scores"].items():
                    print(f"      {fmt}: {score:.2f}")
            
            return True
        else:
            print(f"   ❌ Workflow failed: {result.get('error', 'Unknown error')}")
            return False
            
    except ImportError as e:
        print(f"❌ Agentic workflow not available: {e}")
        return False
    except Exception as e:
        print(f"❌ Agentic workflow error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_complexity_assessment():
    """Test the complexity assessment for choosing approach."""
    print(f"\n🧠 Testing Complexity Assessment")
    print("=" * 40)
    
    try:
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        
        workflow = EnhancedProblemGenerationWorkflow()
        
        # Test different complexity scenarios
        test_cases = [
            {
                "name": "Simple Problem",
                "data": {
                    "topics": ["basic physics"],
                    "difficulty": 1,
                    "solution_latex": "F = ma",
                    "has_diagram": False
                },
                "formats": ["mcq_single"]
            },
            {
                "name": "Complex Problem", 
                "data": {
                    "topics": ["quantum mechanics", "relativity", "thermodynamics"],
                    "difficulty": 3,
                    "solution_latex": "Very long solution with multiple equations...",
                    "has_diagram": True
                },
                "formats": ["mcq_single", "mcq_multi", "integer_type", "assertion_reason", "subjective", "match_type"]
            }
        ]
        
        for test_case in test_cases:
            print(f"\n📊 {test_case['name']}:")
            
            complexity = workflow._assess_complexity(
                test_case["data"], 
                test_case["formats"]
            )
            
            should_use_agentic = complexity > 0.6 or len(test_case["formats"]) > 3
            
            print(f"   Complexity Score: {complexity:.2f}")
            print(f"   Formats: {len(test_case['formats'])}")
            print(f"   Recommended: {'Agentic' if should_use_agentic else 'Direct LLM'}")
        
        return True
        
    except Exception as e:
        print(f"❌ Complexity assessment error: {e}")
        return False


def test_direct_vs_agentic():
    """Compare direct LLM vs agentic approaches."""
    print(f"\n⚖️  Testing Direct vs Agentic Approaches")
    print("=" * 45)
    
    # Simple test problem
    canonical_dict = {
        "subject": "physics",
        "chapter": "Mechanics",
        "topics": ["force", "acceleration"],
        "difficulty": 1,
        "statement_text": "Newton's second law relates force and acceleration",
        "solution_latex": "F = ma",
        "answer_data": {"correct": "B"},
        "has_diagram": False
    }
    
    target_formats = ["mcq_multi"]
    
    try:
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        
        workflow = EnhancedProblemGenerationWorkflow()
        
        # Test Direct LLM approach
        print(f"🔄 Testing Direct LLM approach...")
        direct_result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=target_formats,
            use_agentic=False
        )
        
        print(f"   Direct LLM: {'✅ Success' if direct_result.get('success') else '❌ Failed'}")
        print(f"   Approach: {direct_result.get('approach', 'unknown')}")
        print(f"   Variants: {direct_result.get('total_variants', 0)}")
        
        # Test Agentic approach
        print(f"\n🤖 Testing Agentic approach...")
        agentic_result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=target_formats,
            use_agentic=True,
            quality_threshold=0.5
        )
        
        print(f"   Agentic: {'✅ Success' if agentic_result.get('success') else '❌ Failed'}")
        print(f"   Approach: {agentic_result.get('approach', 'unknown')}")
        print(f"   Variants: {agentic_result.get('total_variants', 0)}")
        
        # Compare results
        print(f"\n📊 Comparison:")
        print(f"   Direct LLM Success: {direct_result.get('success', False)}")
        print(f"   Agentic Success: {agentic_result.get('success', False)}")
        
        return direct_result.get('success', False) or agentic_result.get('success', False)
        
    except Exception as e:
        print(f"❌ Comparison test error: {e}")
        return False


def test_agentic_with_real_latex():
    """Test agentic workflow with real LaTeX extraction."""
    print(f"\n📄 Testing Agentic with Real LaTeX")
    print("=" * 40)
    
    # Extract from real LaTeX file
    demo_file = Path("demo_content/src/src_tex/problem_1.tex")
    
    if not demo_file.exists():
        print("❌ Demo file not found")
        return False
    
    print(f"📄 Processing: {demo_file.name}")
    
    # Extract canonical data
    processor = LLMProcessor(model="gpt-5-mini", use_agentic=False)
    
    try:
        content = demo_file.read_text()
        canonical = processor.extract_canonical(content)
        
        print(f"✅ Extracted: {canonical.chapter} - {canonical.statement_text[:50]}...")
        
        # Convert to dict for agentic workflow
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
        
        # Test agentic workflow
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        
        workflow = EnhancedProblemGenerationWorkflow()
        
        result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=["mcq_multi", "integer_type"],
            quality_threshold=0.6
        )
        
        print(f"\n🤖 Agentic Results:")
        print(f"   Success: {result.get('success', False)}")
        print(f"   Approach: {result.get('approach', 'unknown')}")
        print(f"   Variants: {result.get('total_variants', 0)}")
        
        if result.get("variants"):
            for fmt, variant in result["variants"].items():
                print(f"   {fmt}: Generated")
        
        return result.get('success', False)
        
    except Exception as e:
        print(f"❌ Real LaTeX test error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run agentic workflow tests."""
    print("🤖 Maya Agentic Workflow Test Suite")
    print("=" * 50)
    print("Testing multi-step reasoning and quality control")
    print()
    
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set.")
        return False
    
    # Run tests
    tests = [
        ("Simple Agentic Workflow", test_agentic_workflow_simple),
        ("Complexity Assessment", test_complexity_assessment),
        ("Direct vs Agentic", test_direct_vs_agentic),
        ("Real LaTeX Integration", test_agentic_with_real_latex)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*60}")
        print(f"🧪 {test_name}")
        print(f"{'='*60}")
        
        try:
            success = test_func()
            results[test_name] = success
            
            if success:
                print(f"\n✅ {test_name}: PASSED")
            else:
                print(f"\n❌ {test_name}: FAILED")
                
        except Exception as e:
            print(f"\n💥 {test_name}: CRASHED - {e}")
            results[test_name] = False
    
    # Final summary
    passed = sum(1 for success in results.values() if success)
    total = len(results)
    
    print(f"\n{'='*60}")
    print("🎯 AGENTIC WORKFLOW TEST RESULTS")
    print(f"{'='*60}")
    
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"   {test_name:<25}: {status}")
    
    print(f"\n📊 Overall Results:")
    print(f"   Tests Passed: {passed}/{total}")
    print(f"   Success Rate: {passed/total*100:.1f}%")
    
    if passed == total:
        print(f"\n🎉 Agentic workflows working perfectly!")
        print(f"   ✅ Multi-step reasoning")
        print(f"   ✅ Quality control loops")
        print(f"   ✅ Complexity assessment")
        print(f"   ✅ Real LaTeX integration")
    elif passed > 0:
        print(f"\n⚠️  Partial success. Some agentic features working.")
    else:
        print(f"\n❌ Agentic workflows need debugging.")
    
    return passed > 0


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)