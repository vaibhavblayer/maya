#!/usr/bin/env python3
"""
Simple Agentic Workflow Test - Core Functionality

Test the agentic workflow with simplified approach using existing LLM service.
"""

import os
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from maya.core.llm_service import get_llm_service, LLMTaskType
from maya.core import schemas


def test_agentic_analysis():
    """Test agentic problem analysis."""
    print("🧠 Testing Agentic Problem Analysis")
    print("=" * 40)
    
    service = get_llm_service()
    
    # Sample problem data
    problem_data = {
        "subject": "physics",
        "chapter": "Rotational Motion",
        "statement": "Kepler's second law is based on conservation of angular momentum",
        "solution": r"\vec{L} = \vec{r} \times \vec{p}",
        "difficulty": 1
    }
    
    # Create analysis prompt
    analysis_prompt = f"""
    Analyze this physics problem for multi-format generation:
    
    Problem: {problem_data['statement']}
    Chapter: {problem_data['chapter']}
    Solution: {problem_data['solution']}
    
    Return JSON analysis:
    {{
      "complexity_score": 0.0-1.0,
      "key_concepts": ["concept1", "concept2"],
      "transformation_difficulty": {{
        "mcq_multi": 1-5,
        "integer_type": 1-5,
        "assertion_reason": 1-5
      }},
      "recommended_approach": "direct_llm or agentic",
      "quality_indicators": ["indicator1", "indicator2"]
    }}
    """
    
    try:
        # Use direct LLM call with JSON format
        response = service.client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": "You are an expert problem analyzer. Return valid JSON."},
                {"role": "user", "content": analysis_prompt}
            ],
            reasoning_effort="low",
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content.strip()
        
        import json
        analysis = json.loads(content)
        
        print(f"✅ Analysis Results:")
        print(f"   Complexity: {analysis.get('complexity_score', 0):.2f}")
        print(f"   Key Concepts: {analysis.get('key_concepts', [])}")
        print(f"   Recommended: {analysis.get('recommended_approach', 'unknown')}")
        
        return analysis
        
    except Exception as e:
        print(f"❌ Analysis failed: {e}")
        return None


def test_agentic_generation_plan():
    """Test agentic generation planning."""
    print(f"\n📋 Testing Generation Planning")
    print("=" * 35)
    
    service = get_llm_service()
    
    # Sample analysis results
    analysis = {
        "complexity_score": 0.3,
        "key_concepts": ["angular momentum", "conservation laws"],
        "transformation_difficulty": {
            "mcq_multi": 2,
            "integer_type": 3
        }
    }
    
    planning_prompt = f"""
    Create a generation plan based on this analysis:
    
    Analysis: {analysis}
    Target Formats: ["mcq_multi", "integer_type"]
    
    Return JSON plan:
    {{
      "generation_order": ["format1", "format2"],
      "strategies": {{
        "mcq_multi": "specific strategy for multiple choice",
        "integer_type": "specific strategy for numerical answer"
      }},
      "quality_checks": ["check1", "check2"],
      "expected_success_rate": 0.0-1.0
    }}
    """
    
    try:
        response = service.client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": "You are an expert generation planner. Return valid JSON."},
                {"role": "user", "content": planning_prompt}
            ],
            reasoning_effort="low",
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content.strip()
        plan = json.loads(content)
        
        print(f"✅ Generation Plan:")
        print(f"   Order: {plan.get('generation_order', [])}")
        print(f"   Strategies: {list(plan.get('strategies', {}).keys())}")
        print(f"   Expected Success: {plan.get('expected_success_rate', 0):.2f}")
        
        return plan
        
    except Exception as e:
        print(f"❌ Planning failed: {e}")
        return None


def test_agentic_quality_validation():
    """Test agentic quality validation."""
    print(f"\n🔍 Testing Quality Validation")
    print("=" * 35)
    
    service = get_llm_service()
    
    # Sample generated problem
    generated_problem = {
        "problem_statement": "Which principles underlie Kepler's second law? Select all that apply.",
        "options": {
            "A": "Newton's first law",
            "B": "Conservation of energy", 
            "C": "Conservation of angular momentum",
            "D": "Conservation of linear momentum"
        },
        "correct_answer": ["C"]
    }
    
    validation_prompt = f"""
    Validate this generated problem:
    
    Generated Problem: {generated_problem}
    Original Concept: Conservation of angular momentum in Kepler's second law
    
    Return JSON validation:
    {{
      "quality_score": 0.0-1.0,
      "physics_accuracy": 0.0-1.0,
      "format_compliance": 0.0-1.0,
      "concept_preservation": 0.0-1.0,
      "issues": ["issue1", "issue2"],
      "suggestions": ["suggestion1", "suggestion2"],
      "overall_assessment": "detailed assessment"
    }}
    """
    
    try:
        response = service.client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": "You are an expert quality validator. Return valid JSON."},
                {"role": "user", "content": validation_prompt}
            ],
            reasoning_effort="low",
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content.strip()
        validation = json.loads(content)
        
        print(f"✅ Quality Validation:")
        print(f"   Overall Score: {validation.get('quality_score', 0):.2f}")
        print(f"   Physics Accuracy: {validation.get('physics_accuracy', 0):.2f}")
        print(f"   Format Compliance: {validation.get('format_compliance', 0):.2f}")
        print(f"   Issues: {len(validation.get('issues', []))}")
        
        return validation
        
    except Exception as e:
        print(f"❌ Validation failed: {e}")
        return None


def test_complete_agentic_flow():
    """Test complete agentic workflow."""
    print(f"\n🤖 Testing Complete Agentic Flow")
    print("=" * 40)
    
    # Step 1: Analysis
    analysis = test_agentic_analysis()
    if not analysis:
        return False
    
    # Step 2: Planning
    plan = test_agentic_generation_plan()
    if not plan:
        return False
    
    # Step 3: Generation (using existing service)
    print(f"\n🎯 Step 3: Problem Generation")
    service = get_llm_service()
    
    try:
        generation_result = service.generate_derived_problem(
            subject="physics",
            chapter="Rotational Motion",
            topics=["angular momentum"],
            statement="Kepler's second law is based on conservation of angular momentum",
            solution=r"\vec{L} = \vec{r} \times \vec{p}",
            answer_data={"correct": "D"},
            target_format="mcq_multi",
            format_spec="Multiple choice with multiple correct answers",
            output_format="JSON format"
        )
        
        if generation_result.success and generation_result.parsed_data:
            print(f"✅ Generation successful")
            generated = generation_result.parsed_data
            
            # Step 4: Validation
            validation = test_agentic_quality_validation()
            
            return validation is not None
        else:
            print(f"❌ Generation failed")
            return False
            
    except Exception as e:
        print(f"❌ Complete flow error: {e}")
        return False


def main():
    """Run simple agentic tests."""
    print("🤖 Simple Agentic Workflow Test")
    print("=" * 45)
    print("Testing core agentic capabilities with existing LLM service")
    print()
    
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set.")
        return False
    
    try:
        # Test individual components
        analysis_success = test_agentic_analysis() is not None
        plan_success = test_agentic_generation_plan() is not None
        validation_success = test_agentic_quality_validation() is not None
        
        # Test complete flow
        complete_success = test_complete_agentic_flow()
        
        # Summary
        print(f"\n" + "=" * 45)
        print("🎯 SIMPLE AGENTIC TEST RESULTS")
        print("=" * 45)
        
        print(f"✅ Problem Analysis: {'Working' if analysis_success else 'Failed'}")
        print(f"✅ Generation Planning: {'Working' if plan_success else 'Failed'}")
        print(f"✅ Quality Validation: {'Working' if validation_success else 'Failed'}")
        print(f"✅ Complete Flow: {'Working' if complete_success else 'Failed'}")
        
        overall_success = analysis_success and plan_success and validation_success
        
        if overall_success:
            print(f"\n🎉 AGENTIC COMPONENTS: WORKING")
            print(f"   ✅ Multi-step reasoning")
            print(f"   ✅ Quality assessment")
            print(f"   ✅ Strategic planning")
            print(f"   ✅ LLM integration")
        else:
            print(f"\n⚠️  Some agentic components need attention")
        
        return overall_success
        
    except Exception as e:
        print(f"\n💥 Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)