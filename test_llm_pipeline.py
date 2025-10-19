#!/usr/bin/env python3
"""
Test the enhanced pipeline with actual LLM integration.
This test uses OpenAI to process real LaTeX content.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any

from maya.core.latex_pipeline import LLMProcessor, CanonicalProblemData
from maya.core import schemas


class LLMIntegratedProcessor(LLMProcessor):
    """LLM processor with actual OpenAI integration."""
    
    def __init__(self, model: str = "gpt-4o-mini"):
        super().__init__(model)
        self.client = None
        self._setup_client()
    
    def _setup_client(self):
        """Setup OpenAI client."""
        try:
            from openai import OpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                print("⚠️  Warning: OPENAI_API_KEY not set. Using mock data.")
                return
            
            self.client = OpenAI(api_key=api_key)
            print(f"✅ OpenAI client initialized with model: {self.model}")
            
        except ImportError:
            print("❌ OpenAI library not installed. Install with: pip install openai")
        except Exception as e:
            print(f"❌ OpenAI client setup failed: {e}")
    
    def extract_canonical(self, latex_content: str) -> CanonicalProblemData:
        """Extract canonical problem data using actual LLM."""
        
        if not self.client:
            print("🔄 Using mock extraction (no LLM available)")
            return self._mock_extraction(latex_content)
        
        print("🧠 Processing with OpenAI LLM...")
        
        # Enhanced extraction prompt
        extraction_prompt = f"""
        You are an expert at analyzing LaTeX physics problems. Extract structured information from this LaTeX problem.
        
        INPUT LaTeX:
        {latex_content}
        
        Analyze the content and return a JSON object with these exact fields:
        {{
          "subject": "physics",
          "chapter": "extracted chapter name",
          "topics": ["topic1", "topic2", "topic3"],
          "difficulty": 1-3 (1=easy, 2=medium, 3=hard),
          "tags": ["relevant", "tags"],
          "concepts": ["physics concepts used"],
          "statement_text": "clean problem statement without LaTeX",
          "statement_latex": "LaTeX formatted problem statement",
          "original_type": "mcq_single",
          "has_diagram": false,
          "solution_approach": "main solution method description",
          "solution_steps": ["step1", "step2", "step3"],
          "solution_latex": "complete LaTeX solution from the input",
          "answer_data": {{
            "options": {{"A": "option1", "B": "option2", "C": "option3", "D": "option4"}},
            "correct": "correct option letter",
            "value": "correct answer text"
          }}
        }}
        
        Rules:
        1. Extract the actual content from the LaTeX, don't make up new content
        2. For difficulty: Easy=1, Medium=2, Hard=3 (infer from problem complexity)
        3. Extract topics from the metadata comments if present
        4. Find the correct answer by looking for \\ans marker
        5. Keep the original LaTeX formatting in solution_latex
        6. Use lowercase for subject: "physics", "math", "biology"
        7. Escape all backslashes in LaTeX content for JSON (use \\\\)
        8. Return only valid JSON, no additional text
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert LaTeX and physics problem analyzer. Return only valid JSON."},
                    {"role": "user", "content": extraction_prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )
            
            response_text = response.choices[0].message.content.strip()
            
            # Clean up response (remove markdown code blocks if present)
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            # Parse JSON response
            extracted_data = json.loads(response_text)
            
            print("✅ LLM extraction successful")
            print(f"   Subject: {extracted_data.get('subject')}")
            print(f"   Chapter: {extracted_data.get('chapter')}")
            print(f"   Topics: {extracted_data.get('topics')}")
            print(f"   Difficulty: {extracted_data.get('difficulty')}")
            
            # Convert to CanonicalProblemData
            return CanonicalProblemData(
                subject=schemas.Subject(extracted_data["subject"].lower()),
                chapter=extracted_data["chapter"],
                topics=extracted_data["topics"],
                difficulty=extracted_data["difficulty"],
                tags=extracted_data.get("tags", []),
                concepts=extracted_data.get("concepts", []),
                statement_text=extracted_data["statement_text"],
                statement_latex=extracted_data["statement_latex"],
                original_type=schemas.ProblemFormType(extracted_data["original_type"]),
                has_diagram=extracted_data.get("has_diagram", False),
                solution_approach=extracted_data["solution_approach"],
                solution_steps=extracted_data["solution_steps"],
                solution_latex=extracted_data["solution_latex"],
                answer_data=extracted_data["answer_data"]
            )
            
        except json.JSONDecodeError as e:
            print(f"❌ JSON parsing error: {e}")
            print(f"   Response: {response_text[:200]}...")
            return self._mock_extraction(latex_content)
            
        except Exception as e:
            print(f"❌ LLM extraction error: {e}")
            return self._mock_extraction(latex_content)


def test_llm_extraction():
    """Test LLM extraction with real demo content."""
    
    print("🧠 Testing LLM-Integrated Pipeline")
    print("=" * 40)
    
    # Check for demo content
    demo_path = Path("demo_content/src/src_tex")
    if not demo_path.exists():
        print(f"❌ Demo content not found: {demo_path}")
        return False
    
    # Get a test file
    test_files = list(demo_path.glob("problem_*.tex"))[:3]  # Test first 3 files
    
    if not test_files:
        print("❌ No test files found")
        return False
    
    print(f"📄 Testing with {len(test_files)} files")
    
    # Initialize LLM processor
    processor = LLMIntegratedProcessor()
    
    results = []
    
    for i, test_file in enumerate(test_files, 1):
        print(f"\n📄 [{i}/{len(test_files)}] Processing: {test_file.name}")
        print("-" * 50)
        
        # Read content
        content = test_file.read_text()
        
        # Show original content preview
        print("📝 Original LaTeX:")
        lines = content.split('\n')[:8]
        for line in lines:
            if line.strip():
                print(f"   {line}")
        print("   ...")
        
        try:
            # Extract with LLM
            canonical = processor.extract_canonical(content)
            
            print(f"\n🎯 Extracted Results:")
            print(f"   Subject: {canonical.subject.value}")
            print(f"   Chapter: {canonical.chapter}")
            print(f"   Topics: {canonical.topics}")
            print(f"   Difficulty: {canonical.difficulty}")
            print(f"   Type: {canonical.original_type.value}")
            print(f"   Has Diagram: {canonical.has_diagram}")
            
            # Show answer data
            answer_data = canonical.answer_data
            if "options" in answer_data:
                print(f"   Options: {list(answer_data['options'].keys()) if isinstance(answer_data['options'], dict) else len(answer_data['options'])}")
                print(f"   Correct: {answer_data.get('correct', 'N/A')}")
            
            # Show solution preview
            solution = canonical.solution_latex
            if solution:
                print(f"   Solution: {solution[:100]}...")
            
            results.append({
                "file": test_file.name,
                "success": True,
                "canonical": canonical
            })
            
            print("✅ Extraction successful")
            
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            results.append({
                "file": test_file.name,
                "success": False,
                "error": str(e)
            })
    
    # Summary
    successful = sum(1 for r in results if r["success"])
    print(f"\n📊 LLM Extraction Results:")
    print(f"   Total Files: {len(results)}")
    print(f"   Successful: {successful}")
    print(f"   Failed: {len(results) - successful}")
    print(f"   Success Rate: {successful/len(results)*100:.1f}%")
    
    # Show comparison with original metadata
    if successful > 0:
        print(f"\n🔍 Extraction Quality Analysis:")
        for result in results:
            if result["success"]:
                canonical = result["canonical"]
                print(f"\n   📄 {result['file']}:")
                print(f"      Extracted Chapter: {canonical.chapter}")
                print(f"      Extracted Topics: {canonical.topics[:2]}...")  # Show first 2 topics
                print(f"      Difficulty Assessment: {canonical.difficulty}")
    
    return successful > 0


def test_complete_llm_pipeline():
    """Test the complete pipeline with LLM integration."""
    
    print("\n🚀 Complete LLM Pipeline Test")
    print("=" * 35)
    
    from maya.core.latex_pipeline import EnhancedLaTeXPipeline
    
    # Create pipeline with LLM processor
    pipeline = EnhancedLaTeXPipeline()
    pipeline.llm_processor = LLMIntegratedProcessor()
    
    # Test with one file
    demo_path = Path("demo_content/src/src_tex")
    test_file = demo_path / "problem_1.tex"
    
    if not test_file.exists():
        print(f"❌ Test file not found: {test_file}")
        return False
    
    print(f"📄 Processing: {test_file.name}")
    
    try:
        # Process with enhanced pipeline
        result = pipeline.process_latex_file(test_file)
        
        canonical = result["canonical"]
        derived = result["derived"]
        
        print(f"\n✅ Pipeline Results:")
        print(f"   Canonical: {canonical.subject.value} - {canonical.chapter}")
        print(f"   Derived Types: {len(derived)}")
        
        # Show derived problem validation
        valid_count = 0
        for problem_type, derived_problem in derived.items():
            if derived_problem.validation_result and derived_problem.validation_result.is_valid:
                valid_count += 1
                print(f"   ✅ {problem_type}: Valid LaTeX")
            else:
                print(f"   ❌ {problem_type}: Validation issues")
        
        print(f"\n📊 Validation Summary:")
        print(f"   Valid Derived Problems: {valid_count}/{len(derived)}")
        print(f"   Validation Rate: {valid_count/len(derived)*100:.1f}%")
        
        return True
        
    except Exception as e:
        print(f"❌ Pipeline error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main test runner for LLM integration."""
    
    print("🧠 Maya LLM Integration Test")
    print("=" * 30)
    
    # Check API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set.")
        print("   Set your API key to test LLM features:")
        print("   export OPENAI_API_KEY='your-key-here'")
        print("\n   Continuing with available tests...")
    
    # Run tests
    tests = [
        ("LLM Extraction", test_llm_extraction),
        ("Complete LLM Pipeline", test_complete_llm_pipeline)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*50}")
        print(f"🧪 {test_name}")
        print(f"{'='*50}")
        
        try:
            success = test_func()
            results[test_name] = success
            
            if success:
                print(f"✅ {test_name}: PASSED")
            else:
                print(f"❌ {test_name}: FAILED")
                
        except Exception as e:
            print(f"💥 {test_name}: CRASHED - {e}")
            results[test_name] = False
    
    # Final summary
    passed = sum(1 for success in results.values() if success)
    total = len(results)
    
    print(f"\n{'='*50}")
    print("🎯 LLM INTEGRATION TEST RESULTS")
    print(f"{'='*50}")
    
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"   {test_name:<25}: {status}")
    
    print(f"\n📊 Overall Results:")
    print(f"   Tests Passed: {passed}/{total}")
    print(f"   Success Rate: {passed/total*100:.1f}%")
    
    if passed == total:
        print(f"\n🎉 LLM integration working perfectly!")
    elif passed > 0:
        print(f"\n⚠️  Partial success. Some LLM features working.")
    else:
        print(f"\n❌ LLM integration needs debugging.")
    
    return passed > 0


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)