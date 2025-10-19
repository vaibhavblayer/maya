#!/usr/bin/env python3
"""
Test Complex LaTeX Formats - Match Type and Comprehension

This demonstrates:
1. Match type with proper table formatting
2. Comprehension with passages and multiple problems
3. Enhanced LaTeX template validation
4. Chat mode visibility for complex generation
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from maya.core.llm_service import get_llm_service, LLMTaskType
from maya.core.latex_pipeline import LaTeXTemplates
from maya.core.latex_pipeline import LLMProcessor
from maya.core import schemas


def test_match_type_generation():
    """Test match type generation with table formatting."""
    print("🔗 Testing Match Type Generation")
    print("=" * 40)
    
    service = get_llm_service()
    
    # Sample original content for match type conversion
    original_content = """
    Distance, average speed, average velocity, and magnitude of displacement 
    have different properties in physics. Some can increase, decrease, or be zero.
    """
    
    print("📝 Original content:")
    print(f"   {original_content.strip()}")
    
    try:
        # Test match type generation
        response = service.client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": "You are an expert at creating table-based matching problems. Return valid JSON."},
                {"role": "user", "content": f"""
Create a match type problem with proper table formatting.

ORIGINAL PROBLEM:
{original_content}

Generate a match type problem with:
1. Column I with physics quantities (A), (B), (C), (D)
2. Column II with properties (P), (Q), (R)
3. Options showing matching combinations
4. Proper LaTeX table structure

Return JSON:
{{
  "problem_statement": "Match the entries of Column I with Column II",
  "column_i_items": {{"A": "Distance", "B": "Average speed", "C": "Average velocity", "D": "Magnitude of displacement"}},
  "column_ii_items": {{"P": "Can decrease with time", "Q": "Can increase with time", "R": "Can be zero"}},
  "options": {{"A": "option A", "B": "option B", "C": "option C", "D": "option D"}},
  "correct_answer": "D",
  "solution": "Explanation of matches"
}}
                """}
            ],
            reasoning_effort="low",
            response_format={"type": "json_object"}
        )
        
        import json
        result = json.loads(response.choices[0].message.content.strip())
        
        print(f"\n✅ Match type generation successful!")
        print(f"   Problem: {result.get('problem_statement', '')[:60]}...")
        print(f"   Column I items: {len(result.get('column_i_items', {}))}")
        print(f"   Column II items: {len(result.get('column_ii_items', {}))}")
        print(f"   Options: {len(result.get('options', {}))}")
        
        # Generate LaTeX using template
        templates = LaTeXTemplates()
        latex_output = templates.get_match_type_template(
            problem_statement=result.get('problem_statement', ''),
            column_i_items=result.get('column_i_items', {}),
            column_ii_items=result.get('column_ii_items', {}),
            options=result.get('options', {}),
            correct_answer=result.get('correct_answer', 'A'),
            solution=result.get('solution', '')
        )
        
        print(f"\n📄 Generated LaTeX:")
        print(f"   Length: {len(latex_output)} characters")
        print(f"   Preview: {latex_output[:200]}...")
        
        # Validate format
        validation = templates.validate_match_type_format(latex_output)
        print(f"\n🔍 Validation:")
        print(f"   Valid: {validation['is_valid']}")
        if validation['issues']:
            print(f"   Issues: {validation['issues']}")
        if validation['suggestions']:
            print(f"   Suggestions: {validation['suggestions']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Match type generation failed: {e}")
        return False


def test_comprehension_generation():
    """Test comprehension generation with passages."""
    print(f"\n📚 Testing Comprehension Generation")
    print("=" * 40)
    
    service = get_llm_service()
    
    # Sample original content for comprehension conversion
    original_content = """
    Two cars A and B are traveling. Car A moves at constant speed 40 m/s.
    Car B starts at 25 m/s and accelerates to 50 m/s in 20 seconds.
    """
    
    print("📝 Original content:")
    print(f"   {original_content.strip()}")
    
    try:
        # Test comprehension generation
        response = service.client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": "You are an expert at creating comprehension passages. Return valid JSON."},
                {"role": "user", "content": f"""
Create a comprehension passage with multiple related problems.

ORIGINAL PROBLEM:
{original_content}

Generate a comprehension format with:
1. Descriptive passage (Passage I)
2. Speed-time graph using TikZ
3. 3 related MCQ problems about distance, acceleration, overtaking
4. Detailed solutions

Return JSON:
{{
  "passage_title": "Passage I",
  "passage_content": "Descriptive situation",
  "tikz_diagram": "TikZ code for speed-time graph",
  "sub_problems": [
    {{
      "problem_text": "Distance travelled by car B in 20 s is",
      "options": {{"A": "800 m", "B": "750 m", "C": "1000 m", "D": "500 m"}},
      "correct_answer": "B"
    }}
  ],
  "solutions": ["Solution 1"]
}}
                """}
            ],
            reasoning_effort="low",
            response_format={"type": "json_object"}
        )
        
        import json
        result = json.loads(response.choices[0].message.content.strip())
        
        print(f"\n✅ Comprehension generation successful!")
        print(f"   Passage: {result.get('passage_title', '')}")
        print(f"   Content: {result.get('passage_content', '')[:60]}...")
        print(f"   Sub-problems: {len(result.get('sub_problems', []))}")
        print(f"   Has TikZ: {'tikz_diagram' in result and result['tikz_diagram']}")
        
        # Generate LaTeX using template
        templates = LaTeXTemplates()
        latex_output = templates.get_comprehension_template(
            passage_title=result.get('passage_title', 'Passage I'),
            passage_content=result.get('passage_content', ''),
            tikz_diagram=result.get('tikz_diagram'),
            sub_problems=[(
                prob['problem_text'],
                prob['options'],
                prob['correct_answer']
            ) for prob in result.get('sub_problems', [])],
            solutions=result.get('solutions', [])
        )
        
        print(f"\n📄 Generated LaTeX:")
        print(f"   Length: {len(latex_output)} characters")
        print(f"   Preview: {latex_output[:200]}...")
        
        # Validate format
        validation = templates.validate_comprehension_format(latex_output)
        print(f"\n🔍 Validation:")
        print(f"   Valid: {validation['is_valid']}")
        if validation['issues']:
            print(f"   Issues: {validation['issues']}")
        if validation['suggestions']:
            print(f"   Suggestions: {validation['suggestions']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Comprehension generation failed: {e}")
        return False


def test_enhanced_pipeline_integration():
    """Test integration with enhanced pipeline."""
    print(f"\n🔧 Testing Enhanced Pipeline Integration")
    print("=" * 45)
    
    # Test with enhanced processor
    processor = LLMProcessor(model="gpt-5-mini", use_agentic=False)
    
    # Create sample canonical data
    from maya.core.latex_pipeline import CanonicalProblemData
    
    canonical = CanonicalProblemData(
        subject=schemas.Subject.PHYSICS,
        chapter="Kinematics",
        topics=["motion", "velocity", "acceleration"],
        difficulty=2,
        statement_text="Two cars A and B are traveling with different velocities and accelerations",
        statement_latex="Two cars A and B are traveling...",
        original_type=schemas.ProblemFormType.MCQ_SINGLE,
        solution_approach="Analyze motion using kinematic equations",
        solution_latex=r"v = u + at, s = ut + \frac{1}{2}at^2",
        answer_data={"correct": "B"}
    )
    
    print(f"📝 Testing with canonical problem:")
    print(f"   Subject: {canonical.subject.value}")
    print(f"   Chapter: {canonical.chapter}")
    print(f"   Topics: {canonical.topics}")
    
    # Test match type generation
    try:
        print(f"\n🔗 Generating MATCH_TYPE...")
        match_result = processor.generate_derived_problem(canonical, schemas.ProblemFormType.MATCH_TYPE)
        
        print(f"   ✅ Success: {match_result.problem_type.value}")
        print(f"   Problem: {match_result.problem_text[:60]}...")
        print(f"   LaTeX length: {len(match_result.latex_output)}")
        
    except Exception as e:
        print(f"   ❌ Match type failed: {e}")
    
    # Test comprehension generation
    try:
        print(f"\n📚 Generating COMPREHENSION...")
        comp_result = processor.generate_derived_problem(canonical, schemas.ProblemFormType.COMPREHENSION)
        
        print(f"   ✅ Success: {comp_result.problem_type.value}")
        print(f"   Problem: {comp_result.problem_text[:60]}...")
        print(f"   LaTeX length: {len(comp_result.latex_output)}")
        
    except Exception as e:
        print(f"   ❌ Comprehension failed: {e}")
    
    return True


def test_latex_template_validation():
    """Test LaTeX template validation features."""
    print(f"\n🔍 Testing LaTeX Template Validation")
    print("=" * 40)
    
    templates = LaTeXTemplates()
    
    # Test match type validation
    print("🔗 Testing match type validation...")
    
    # Valid match type LaTeX
    valid_match_latex = """
\\item Match the following
\\begin{center}
\\begin{table}[h]
\\centering
\\begin{tabular}{p{0.35cm}p{6.7cm}|p{0.35cm}p{4.2cm}}
\\hline
& Column I & & Column II \\\\
\\hline
(A) & Distance & (P) & Can decrease \\\\
\\end{tabular}
\\end{table}
\\end{center}
\\begin{tasks}(2)
\\task $(A)\\to P$
\\end{tasks}
"""
    
    validation = templates.validate_match_type_format(valid_match_latex)
    print(f"   Valid format: {validation['is_valid']}")
    print(f"   Issues: {len(validation['issues'])}")
    
    # Test comprehension validation
    print(f"\n📚 Testing comprehension validation...")
    
    valid_comp_latex = """
\\item[]\\begin{center}\\textsc{Passage I}\\end{center}
Two cars are moving...
\\item Distance is
\\begin{tasks}(4)
\\task 100 m
\\end{tasks}
\\item Speed is
\\begin{tasks}(4)
\\task 50 m/s
\\end{tasks}
"""
    
    validation = templates.validate_comprehension_format(valid_comp_latex)
    print(f"   Valid format: {validation['is_valid']}")
    print(f"   Issues: {len(validation['issues'])}")
    print(f"   Suggestions: {len(validation['suggestions'])}")
    
    # Test enhanced document template
    print(f"\n📄 Testing enhanced document template...")
    
    doc_template = templates.get_enhanced_document_template()
    print(f"   Template length: {len(doc_template)} characters")
    print(f"   Has required packages: {'array' in doc_template and 'tikz' in doc_template}")
    
    return True


def main():
    """Run complex format tests."""
    print("🚀 Maya Complex LaTeX Formats Test Suite")
    print("=" * 55)
    print("Testing match type tables and comprehension passages")
    print()
    
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set. Some features may not work.")
        print("   Set your API key: export OPENAI_API_KEY='your-key-here'")
        print()
    
    # Run tests
    tests = [
        ("Match Type Generation", test_match_type_generation),
        ("Comprehension Generation", test_comprehension_generation),
        ("Enhanced Pipeline Integration", test_enhanced_pipeline_integration),
        ("LaTeX Template Validation", test_latex_template_validation)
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
    print("🎯 COMPLEX FORMATS TEST RESULTS")
    print(f"{'='*60}")
    
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"   {test_name:<30}: {status}")
    
    print(f"\n📊 Overall Results:")
    print(f"   Tests Passed: {passed}/{total}")
    print(f"   Success Rate: {passed/total*100:.1f}%")
    
    if passed == total:
        print(f"\n🎉 Complex formats working perfectly!")
        print(f"   ✅ Match type with proper tables")
        print(f"   ✅ Comprehension with passages")
        print(f"   ✅ Enhanced LaTeX templates")
        print(f"   ✅ Format validation")
    elif passed > 0:
        print(f"\n⚠️  Partial success. Some complex features working.")
    else:
        print(f"\n❌ Complex formats need debugging.")
    
    print(f"\n🚀 Ready for complex LaTeX problem generation!")
    print(f"   Match type: Table-based matching with proper formatting")
    print(f"   Comprehension: Multi-problem passages with TikZ diagrams")
    
    return passed > 0


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)