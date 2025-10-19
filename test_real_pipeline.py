#!/usr/bin/env python3
"""
Real-world test of the enhanced LaTeX pipeline with actual content and LLM integration.
This test uses the demo content and integrates with Maya's existing systems.
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any

from maya.core.latex_pipeline import EnhancedLaTeXPipeline, CanonicalProblemData
from maya.core.enhanced_schemas import EnhancedProblemMetadata, LaTeXContent, AnswerStructure
from maya.core.db import session_scope, init_db
from maya.core import repository, schemas
from maya.cli import cli


class RealPipelineTest:
    """Real-world pipeline test with actual content and LLM integration."""
    
    def __init__(self):
        self.demo_content_path = Path("demo_content")
        self.tex_files_path = self.demo_content_path / "src" / "src_tex"
        self.images_path = self.demo_content_path / "images"
        self.results = []
    
    def setup_database(self):
        """Initialize Maya database for testing."""
        print("🔧 Setting up Maya database...")
        
        # Initialize database
        init_db()
        
        with session_scope() as session:
            repo = repository.ProblemRepository(session)
            initial_count = repo.count_problems()
            print(f"   Initial problem count: {initial_count}")
        
        return True
    
    def test_existing_ingestion(self):
        """Test with Maya's existing ingestion system first."""
        print("\n📥 Testing Existing Maya Ingestion")
        print("=" * 40)
        
        # Test with a single LaTeX file using existing system
        test_file = self.tex_files_path / "problem_1.tex"
        
        if not test_file.exists():
            print(f"❌ Test file not found: {test_file}")
            return False
        
        print(f"📄 Processing: {test_file.name}")
        
        try:
            # Use Maya's existing CLI ingestion
            from click.testing import CliRunner
            runner = CliRunner()
            
            result = runner.invoke(cli, [
                'ingest', 'tex', str(test_file),
                '--subject', 'physics',
                '--problem-id', 'phy_real_test_001',
                '--no-interactive'
            ])
            
            if result.exit_code == 0:
                print("✅ Existing ingestion successful")
                print(f"   Output: {result.output[:200]}...")
                return True
            else:
                print(f"❌ Existing ingestion failed: {result.output}")
                return False
                
        except Exception as e:
            print(f"❌ Ingestion error: {e}")
            return False
    
    def test_enhanced_pipeline_single(self):
        """Test enhanced pipeline with a single file."""
        print("\n🚀 Testing Enhanced Pipeline (Single File)")
        print("=" * 45)
        
        test_file = self.tex_files_path / "problem_1.tex"
        
        if not test_file.exists():
            print(f"❌ Test file not found: {test_file}")
            return False
        
        print(f"📄 Processing: {test_file.name}")
        
        try:
            # Read and display the content
            content = test_file.read_text()
            print(f"📝 Content preview:")
            lines = content.split('\\n')[:10]
            for line in lines:
                if line.strip():
                    print(f"   {line}")
            print("   ...")
            
            # Initialize enhanced pipeline
            pipeline = EnhancedLaTeXPipeline()
            
            # Process the file
            print("\n🧠 Processing with Enhanced Pipeline...")
            result = pipeline.process_latex_file(test_file)
            
            # Display results
            canonical = result["canonical"]
            print(f"\n✅ Canonical Extraction Results:")
            print(f"   Subject: {canonical.subject.value}")
            print(f"   Chapter: {canonical.chapter}")
            print(f"   Topics: {canonical.topics}")
            print(f"   Difficulty: {canonical.difficulty}")
            print(f"   Original Type: {canonical.original_type.value}")
            print(f"   Quality Score: {canonical.quality_score}")
            
            # Display derived problems
            derived = result["derived"]
            print(f"\n🔄 Derived Problems Generated: {len(derived)}")
            
            for problem_type, derived_problem in derived.items():
                print(f"   📋 {problem_type}:")
                print(f"      - LaTeX Length: {len(derived_problem.latex_output)} chars")
                
                if derived_problem.validation_result:
                    validation = derived_problem.validation_result
                    status = "✅ VALID" if validation.is_valid else "❌ INVALID"
                    print(f"      - Validation: {status}")
                    if not validation.is_valid:
                        print(f"      - Errors: {validation.errors}")
                else:
                    print(f"      - Validation: ⏳ Pending")
            
            # Store result for analysis
            self.results.append({
                "file": test_file.name,
                "canonical": canonical,
                "derived_count": len(derived),
                "success": True
            })
            
            return True
            
        except Exception as e:
            print(f"❌ Enhanced pipeline error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_enhanced_pipeline_batch(self, max_files: int = 3):
        """Test enhanced pipeline with multiple files."""
        print(f"\n📦 Testing Enhanced Pipeline (Batch - {max_files} files)")
        print("=" * 55)
        
        tex_files = list(self.tex_files_path.glob("problem_*.tex"))[:max_files]
        
        if not tex_files:
            print("❌ No LaTeX files found")
            return False
        
        print(f"📄 Processing {len(tex_files)} files...")
        
        pipeline = EnhancedLaTeXPipeline()
        batch_results = []
        
        for i, tex_file in enumerate(tex_files, 1):
            print(f"\n📄 [{i}/{len(tex_files)}] Processing: {tex_file.name}")
            
            try:
                result = pipeline.process_latex_file(tex_file)
                
                canonical = result["canonical"]
                derived = result["derived"]
                
                print(f"   ✅ Success: {canonical.subject.value} - {canonical.chapter}")
                print(f"   📊 Derived: {len(derived)} types generated")
                
                # Quick validation check
                valid_count = sum(1 for d in derived.values() 
                                if d.validation_result and d.validation_result.is_valid)
                print(f"   ✅ Validated: {valid_count}/{len(derived)} types")
                
                batch_results.append({
                    "file": tex_file.name,
                    "success": True,
                    "canonical": canonical,
                    "derived_count": len(derived),
                    "valid_count": valid_count
                })
                
            except Exception as e:
                print(f"   ❌ Error: {e}")
                batch_results.append({
                    "file": tex_file.name,
                    "success": False,
                    "error": str(e)
                })
        
        # Batch summary
        successful = sum(1 for r in batch_results if r["success"])
        print(f"\n📊 Batch Results:")
        print(f"   Total Files: {len(batch_results)}")
        print(f"   Successful: {successful}")
        print(f"   Failed: {len(batch_results) - successful}")
        print(f"   Success Rate: {successful/len(batch_results)*100:.1f}%")
        
        if successful > 0:
            avg_derived = sum(r.get("derived_count", 0) for r in batch_results if r["success"]) / successful
            print(f"   Avg Derived Types: {avg_derived:.1f}")
        
        self.results.extend(batch_results)
        return successful > 0
    
    def test_integration_with_maya_db(self):
        """Test integration with Maya's database system."""
        print("\n🗄️ Testing Maya Database Integration")
        print("=" * 40)
        
        if not self.results:
            print("❌ No results to integrate")
            return False
        
        try:
            with session_scope() as session:
                repo = repository.ProblemRepository(session)
                
                # Get initial count
                initial_count = repo.count_problems()
                print(f"📊 Initial problem count: {initial_count}")
                
                # Try to create a problem record from our enhanced data
                for result in self.results[:1]:  # Test with first successful result
                    if not result["success"]:
                        continue
                    
                    canonical = result["canonical"]
                    
                    # Convert enhanced canonical to Maya's schema
                    problem_record = schemas.ProblemRecord(
                        problem_id=f"phy_enhanced_test_{hash(result['file']) % 10000}",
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
                    
                    # Create the problem
                    created_problem = repo.create_problem(problem_record)
                    session.commit()
                    
                    print(f"✅ Created problem: {created_problem.id}")
                    print(f"   Subject: {created_problem.subject}")
                    print(f"   Chapter: {created_problem.chapter}")
                    print(f"   Topics: {created_problem.topics}")
                    
                    break
                
                # Get final count
                final_count = repo.count_problems()
                print(f"📊 Final problem count: {final_count}")
                print(f"📈 Problems added: {final_count - initial_count}")
                
                return True
                
        except Exception as e:
            print(f"❌ Database integration error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_analytics_integration(self):
        """Test the enhanced analytics with real data."""
        print("\n📊 Testing Analytics Integration")
        print("=" * 35)
        
        try:
            # Use Maya's analytics system
            from maya.cli.tool_utils import tool_get_statistics
            
            # Get overview statistics
            overview = tool_get_statistics({"type": "overview"})
            
            if overview["status"] == "ok":
                data = overview["data"]
                print("✅ Analytics Overview:")
                
                if "summary" in data:
                    summary = data["summary"]
                    print(f"   Total Problems: {summary.get('total_problems', 'N/A')}")
                    print(f"   Total Derived: {summary.get('total_derived', 'N/A')}")
                    print(f"   Most Popular Subject: {summary.get('most_popular_subject', 'N/A')}")
                else:
                    # Legacy format
                    print(f"   Total Problems: {data.get('total_problems', 'N/A')}")
                    print(f"   Derived Problems: {data.get('derived_problems', 'N/A')}")
                    print(f"   Subjects: {list(data.get('subjects', {}).keys())}")
                
                return True
            else:
                print(f"❌ Analytics failed: {overview.get('message', 'Unknown error')}")
                return False
                
        except Exception as e:
            print(f"❌ Analytics error: {e}")
            return False
    
    def run_complete_test(self):
        """Run the complete real-world test suite."""
        print("🚀 Maya Enhanced Pipeline - Real World Test")
        print("=" * 50)
        
        # Check prerequisites
        if not self.tex_files_path.exists():
            print(f"❌ LaTeX files directory not found: {self.tex_files_path}")
            return False
        
        if not self.images_path.exists():
            print(f"❌ Images directory not found: {self.images_path}")
            return False
        
        tex_count = len(list(self.tex_files_path.glob("*.tex")))
        img_count = len(list(self.images_path.glob("*.png")))
        
        print(f"📁 Demo Content Found:")
        print(f"   LaTeX Files: {tex_count}")
        print(f"   Images: {img_count}")
        
        if tex_count == 0:
            print("❌ No LaTeX files found")
            return False
        
        # Run test sequence
        tests = [
            ("Database Setup", self.setup_database),
            ("Existing Ingestion", self.test_existing_ingestion),
            ("Enhanced Pipeline (Single)", self.test_enhanced_pipeline_single),
            ("Enhanced Pipeline (Batch)", self.test_enhanced_pipeline_batch),
            ("Maya DB Integration", self.test_integration_with_maya_db),
            ("Analytics Integration", self.test_analytics_integration)
        ]
        
        results = {}
        
        for test_name, test_func in tests:
            print(f"\n{'='*60}")
            print(f"🧪 Running: {test_name}")
            print(f"{'='*60}")
            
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
        print(f"\n{'='*60}")
        print("🎯 FINAL TEST RESULTS")
        print(f"{'='*60}")
        
        passed = sum(1 for success in results.values() if success)
        total = len(results)
        
        for test_name, success in results.items():
            status = "✅ PASS" if success else "❌ FAIL"
            print(f"   {test_name:<25}: {status}")
        
        print(f"\n📊 Overall Results:")
        print(f"   Tests Passed: {passed}/{total}")
        print(f"   Success Rate: {passed/total*100:.1f}%")
        
        if passed == total:
            print(f"\n🎉 ALL TESTS PASSED! Enhanced pipeline is ready for production.")
        elif passed > total // 2:
            print(f"\n⚠️  Most tests passed. Some issues need attention.")
        else:
            print(f"\n❌ Multiple test failures. Pipeline needs debugging.")
        
        return passed == total


def main():
    """Main test runner."""
    
    # Check environment
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  Warning: OPENAI_API_KEY not set. LLM features may not work.")
        print("   Set your API key: export OPENAI_API_KEY='your-key-here'")
        print("   Continuing with mock data...")
    
    # Run the test
    tester = RealPipelineTest()
    success = tester.run_complete_test()
    
    return 0 if success else 1


if __name__ == "__main__":
    exit(main())