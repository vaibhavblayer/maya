#!/usr/bin/env python3
"""
Simple Maya Workflow Test - Core Functionality

This test focuses on the essential workflow:
1. LLM extraction from LaTeX
2. Single derived problem generation
3. Validation
"""

import os
import sys
from pathlib import Path

# Add Maya to path
sys.path.insert(0, str(Path(__file__).parent))

from maya.core.latex_pipeline import LLMProcessor, CanonicalProblemData
from maya.core.llm_service import get_llm_service
from maya.core import schemas


def test_latex_extraction():
    """Test LaTeX extraction with LLM."""
    print("🔍 Testing LaTeX Extraction")
    print("=" * 40)
    
    # Read a sample LaTeX file
    demo_file = Path("demo_content/src/src_tex/problem_1.tex")
    
    if not demo_file.exists():
        print("❌ Demo file not found")
        return False
    
    content = demo_file.read_text()
    print(f"📄 Processing: {demo_file.name}")
    print(f"📝 Content preview:")
    lines = content.split('\n')[:8]
    for line in lines:
        if line.strip():
            print(f"   {line}")
    print("   ...")
    
    # Test LLM extraction
    processor = LLMProcessor(model="gpt-5-mini", use_agentic=False)
    
    try:
        canonical = processor.extract_canonical(content)
        
        print(f"\n✅ Extraction Results:")
        print(f"   Subject: {canonical.subject.value}")
        print(f"   Chapter: {canonical.chapter}")
        print(f"   Topics: {canonical.topics}")
        print(f"   Difficulty: {canonical.difficulty}")
        print(f"   Type: {canonical.original_type.value}")
        print(f"   Statement: {canonical.statement_text[:80]}...")
        
        return canonical
        
    except Exception as e:
        print(f"❌ Extraction failed: {e}")
        return None


def test_derived_generation(canonical: CanonicalProblemData):
    """Test derived problem generation."""
    print(f"\n🎯 Testing Derived Problem Generation")
    print("=" * 45)
    
    processor = LLMProcessor(model="gpt-5-mini", use_agentic=False)
    
    # Test with one format only
    target_format = schemas.ProblemFormType.MCQ_MULTI
    
    print(f"🔄 Generating {target_format.value}...")
    
    try:
        derived = processor.generate_derived_problem(canonical, target_format)
        
        print(f"✅ Generation Results:")
        print(f"   Type: {derived.problem_type.value}")
        print(f"   Problem: {derived.problem_text[:100]}...")
        
        if derived.options:
            print(f"   Options: {list(derived.options.keys())}")
        
        if derived.correct_answer:
            print(f"   Answer: {derived.correct_answer}")
        
        print(f"   Solutions: {len(derived.solutions)} methods")
        
        # Test validation
        if derived.validation_result:
            print(f"   Validation: {'✅ Valid' if derived.validation_result.is_valid else '❌ Invalid'}")
        
        return derived
        
    except Exception as e:
        print(f"❌ Generation failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_llm_service_directly():
    """Test the LLM service directly."""
    print(f"\n🧠 Testing LLM Service Directly")
    print("=" * 40)
    
    service = get_llm_service()
    
    # Simple extraction test
    sample_latex = r"""
% chapter: Rotational Motion
% topics: [Angular momentum]
\item Kepler's second law is based on
\begin{tasks}(2)
\task Newton's first law
\task Conservation of angular momentum \ans
\end{tasks}
"""
    
    print("📝 Testing extraction...")
    response = service.extract_canonical_data(sample_latex)
    
    if response.success:
        print(f"✅ LLM Service working:")
        print(f"   Model: {response.model_used}")
        print(f"   Usage: {response.usage}")
        if response.parsed_data:
            print(f"   Subject: {response.parsed_data.get('subject')}")
            print(f"   Chapter: {response.parsed_data.get('chapter')}")
        return True
    else:
        print(f"❌ LLM Service failed: {response.error_message}")
        return False


def main():
    """Run the simple workflow test."""
    print("🚀 Maya Simple Workflow Test")
    print("=" * 50)
    
    # Check API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set.")
        print("   Set your API key: export OPENAI_API_KEY='your-key-here'")
        return False
    
    try:
        # Test 1: LLM Service
        llm_success = test_llm_service_directly()
        
        # Test 2: LaTeX Extraction
        canonical = test_latex_extraction()
        
        # Test 3: Derived Generation (only if extraction worked)
        derived = None
        if canonical:
            derived = test_derived_generation(canonical)
        
        # Summary
        print(f"\n" + "=" * 50)
        print("🎯 SIMPLE WORKFLOW TEST RESULTS")
        print("=" * 50)
        
        print(f"✅ LLM Service: {'Working' if llm_success else 'Failed'}")
        print(f"✅ LaTeX Extraction: {'Success' if canonical else 'Failed'}")
        print(f"✅ Derived Generation: {'Success' if derived else 'Failed'}")
        
        overall_success = llm_success and canonical is not None
        
        if overall_success:
            print(f"\n🎉 CORE FUNCTIONALITY: WORKING")
            print(f"   GPT-5 integration: ✅")
            print(f"   LaTeX processing: ✅")
            print(f"   Structured extraction: ✅")
            
            if derived:
                print(f"   Problem generation: ✅")
            else:
                print(f"   Problem generation: ⚠️  (needs debugging)")
        else:
            print(f"\n⚠️  CORE FUNCTIONALITY: NEEDS ATTENTION")
        
        return overall_success
        
    except Exception as e:
        print(f"\n💥 TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)