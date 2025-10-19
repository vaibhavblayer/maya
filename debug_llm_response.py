#!/usr/bin/env python3
"""
Debug LLM Response - Check what GPT-5 is actually returning
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from maya.core.llm_service import get_llm_service, LLMTaskType


def debug_generation_response():
    """Debug what GPT-5 returns for problem generation."""
    print("🔍 Debugging LLM Generation Response")
    print("=" * 45)
    
    service = get_llm_service()
    
    # Test generation call
    response = service.generate_derived_problem(
        subject="physics",
        chapter="Rotational Motion",
        topics=["Angular momentum"],
        statement="Kepler's second law is based on conservation of angular momentum",
        solution=r"\vec{L} = \vec{r} \times \vec{p}",
        answer_data={"correct": "D", "options": {"A": "Newton's first law", "D": "Conservation of angular momentum"}},
        target_format="mcq_multi",
        format_spec="MCQ Multiple Choice Format: Keep SAME physics content, present as multiple choice with 4+ options, MULTIPLE correct answers possible",
        output_format="JSON format"
    )
    
    print(f"📊 Response Details:")
    print(f"   Success: {response.success}")
    print(f"   Model: {response.model_used}")
    print(f"   Usage: {response.usage}")
    
    if response.success:
        print(f"\n📝 Raw Content (first 500 chars):")
        print(f"   {response.content[:500]}...")
        
        print(f"\n🔍 Parsed Data:")
        print(f"   {response.parsed_data}")
        
        # Try manual JSON parsing
        try:
            import json
            
            content = response.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            
            parsed = json.loads(content)
            print(f"\n✅ Manual JSON Parse Success:")
            print(f"   Keys: {list(parsed.keys())}")
            
        except json.JSONDecodeError as e:
            print(f"\n❌ Manual JSON Parse Failed: {e}")
            print(f"   Content type: {type(response.content)}")
            print(f"   Content length: {len(response.content)}")
    
    else:
        print(f"❌ Response failed: {response.error_message}")


def debug_extraction_response():
    """Debug extraction response."""
    print(f"\n🔍 Debugging LLM Extraction Response")
    print("=" * 45)
    
    service = get_llm_service()
    
    sample_latex = r"""
% chapter: Rotational Motion
% topics: [Angular momentum]
\item Kepler's second law is based on
\begin{tasks}(2)
\task Newton's first law
\task Conservation of angular momentum \ans
\end{tasks}
"""
    
    response = service.extract_canonical_data(sample_latex)
    
    print(f"📊 Extraction Response:")
    print(f"   Success: {response.success}")
    print(f"   Model: {response.model_used}")
    print(f"   Has parsed data: {response.parsed_data is not None}")
    
    if response.parsed_data:
        print(f"   Parsed keys: {list(response.parsed_data.keys())}")
    
    print(f"\n📝 Raw content (first 300 chars):")
    print(f"   {response.content[:300]}...")


def main():
    """Debug LLM responses."""
    print("🐛 Maya LLM Response Debug")
    print("=" * 40)
    
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set.")
        return False
    
    # Debug extraction (working)
    debug_extraction_response()
    
    # Debug generation (not parsing)
    debug_generation_response()
    
    return True


if __name__ == "__main__":
    main()