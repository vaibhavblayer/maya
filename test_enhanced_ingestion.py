#!/usr/bin/env python3
"""
Test Enhanced Ingestion - Chat Mode and Resumable Processing

This demonstrates:
1. Real-time LLM response visibility in chat mode
2. Resumable processing with state persistence
3. Progress tracking and error recovery
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from maya.core.enhanced_ingestion import EnhancedIngestionWorkflow
from maya.core.db import init_db


def test_chat_mode_ingestion():
    """Test ingestion with chat mode visibility."""
    print("🤖 Testing Enhanced Ingestion with Chat Mode")
    print("=" * 50)
    
    # Initialize database
    init_db()
    
    # Create workflow with chat mode
    workflow = EnhancedIngestionWorkflow(chat_mode=True)
    
    # Test with demo content
    demo_path = Path("demo_content/src/src_tex")
    
    if not demo_path.exists():
        print("❌ Demo content not found")
        return False
    
    print(f"📁 Processing directory: {demo_path}")
    print("🔍 This will show all LLM calls and responses in real-time")
    print()
    
    # Process first 2 files only for demo
    tex_files = list(demo_path.glob("*.tex"))[:2]
    
    results = {"processed": 0, "failed": 0, "skipped": 0}
    
    for tex_file in tex_files:
        print(f"\n{'='*60}")
        print(f"Processing: {tex_file.name}")
        print(f"{'='*60}")
        
        try:
            result = workflow.ingest_tex_file(tex_file)
            
            if result:
                results["processed"] += 1
                print(f"✅ Success: {result}")
            else:
                results["failed"] += 1
                print("❌ Failed")
                
        except Exception as e:
            results["failed"] += 1
            print(f"💥 Error: {e}")
    
    # Show summary
    print(f"\n{'='*60}")
    print("📊 CHAT MODE INGESTION SUMMARY")
    print(f"{'='*60}")
    
    print(f"✅ Processed: {results['processed']}")
    print(f"❌ Failed: {results['failed']}")
    print(f"⏭️  Skipped: {results['skipped']}")
    
    # Show processing summary
    summary = workflow.get_processing_summary()
    if summary["total"] > 0:
        print(f"\n📈 Processing Statistics:")
        print(f"   Total files: {summary['total']}")
        print(f"   Total time: {summary['total_processing_time']:.1f}s")
        print(f"   Total LLM calls: {summary['total_llm_calls']}")
        print(f"   Total tokens: {summary['total_tokens_used']}")
        print(f"   Avg time per file: {summary['average_time_per_file']:.1f}s")
    
    return results["processed"] > 0


def test_resumable_processing():
    """Test resumable processing functionality."""
    print(f"\n🔄 Testing Resumable Processing")
    print("=" * 40)
    
    # Initialize database
    init_db()
    
    # Create workflow
    workflow = EnhancedIngestionWorkflow(chat_mode=True)
    
    demo_path = Path("demo_content/src/src_tex")
    
    if not demo_path.exists():
        print("❌ Demo content not found")
        return False
    
    print("📋 Step 1: Initial processing (will create state file)")
    
    # First run - process some files
    results1 = workflow.ingest_tex_directory(
        directory_path=demo_path,
        recursive=False,
        resume=False  # Fresh start
    )
    
    print(f"✅ First run: {results1}")
    
    print(f"\n📋 Step 2: Resume processing (will load state and skip completed)")
    
    # Second run - should resume and skip completed files
    workflow2 = EnhancedIngestionWorkflow(chat_mode=True)
    results2 = workflow2.ingest_tex_directory(
        directory_path=demo_path,
        recursive=False,
        resume=True  # Resume mode
    )
    
    print(f"✅ Second run: {results2}")
    
    # Show that files were skipped
    if results2["skipped"] > 0:
        print(f"🎉 Resume functionality working: {results2['skipped']} files skipped")
        return True
    else:
        print("⚠️  No files were skipped - resume might not be working")
        return False


def test_state_persistence():
    """Test state file persistence."""
    print(f"\n💾 Testing State Persistence")
    print("=" * 35)
    
    workflow = EnhancedIngestionWorkflow(chat_mode=False)
    
    # Check if state file exists
    state_file = Path(".maya_processing_state.json")
    
    if state_file.exists():
        print(f"📄 State file exists: {state_file}")
        
        # Load and show state
        workflow._load_processing_state()
        
        if workflow.processing_records:
            print(f"📊 Loaded {len(workflow.processing_records)} processing records")
            
            # Show some records
            for i, (path, record) in enumerate(list(workflow.processing_records.items())[:3]):
                print(f"   {i+1}. {Path(path).name}: {record.state.value}")
                if record.problem_id:
                    print(f"      Problem ID: {record.problem_id}")
                if record.processing_time > 0:
                    print(f"      Time: {record.processing_time:.1f}s")
            
            if len(workflow.processing_records) > 3:
                print(f"   ... and {len(workflow.processing_records) - 3} more")
            
            return True
        else:
            print("📄 State file exists but no records loaded")
            return False
    else:
        print("📄 No state file found")
        return False


def test_llm_visibility():
    """Test LLM call visibility in chat mode."""
    print(f"\n👁️  Testing LLM Visibility")
    print("=" * 30)
    
    from maya.core.llm_service import get_llm_service
    from maya.core.enhanced_ingestion import ChatModeReporter
    from rich.console import Console
    
    console = Console()
    reporter = ChatModeReporter(console, enabled=True)
    
    print("🧠 Simulating LLM calls with visibility...")
    
    # Simulate LLM service call
    service = get_llm_service()
    
    # Test extraction call
    reporter.report_llm_call("latex_extraction", "gpt-5-mini", "low")
    
    # Simulate response
    from maya.core.llm_service import LLMResponse, LLMTaskType
    
    mock_response = LLMResponse(
        success=True,
        content='{"subject": "physics", "chapter": "Rotational Motion", "topics": ["angular momentum"]}',
        parsed_data={"subject": "physics", "chapter": "Rotational Motion"},
        model_used="gpt-5-mini",
        task_type=LLMTaskType.EXTRACTION,
        usage={"total_tokens": 150, "prompt_tokens": 50, "completion_tokens": 100}
    )
    
    reporter.report_llm_response(mock_response, show_content=True)
    
    # Test agentic step
    reporter.report_agentic_step("Problem Analysis", "Analyzing physics concepts for optimal transformation")
    
    # Show stats
    stats = reporter.get_stats()
    console.print(f"\n📊 [cyan]Reporter Stats[/cyan]: {stats['llm_calls']} calls, {stats['total_tokens']} tokens")
    
    return True


def main():
    """Run enhanced ingestion tests."""
    print("🚀 Maya Enhanced Ingestion Test Suite")
    print("=" * 55)
    print("Testing chat mode visibility and resumable processing")
    print()
    
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set. Some features may not work.")
        print("   Set your API key: export OPENAI_API_KEY='your-key-here'")
        print()
    
    # Run tests
    tests = [
        ("LLM Visibility", test_llm_visibility),
        ("Chat Mode Ingestion", test_chat_mode_ingestion),
        ("Resumable Processing", test_resumable_processing),
        ("State Persistence", test_state_persistence)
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
    print("🎯 ENHANCED INGESTION TEST RESULTS")
    print(f"{'='*60}")
    
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"   {test_name:<25}: {status}")
    
    print(f"\n📊 Overall Results:")
    print(f"   Tests Passed: {passed}/{total}")
    print(f"   Success Rate: {passed/total*100:.1f}%")
    
    if passed == total:
        print(f"\n🎉 Enhanced ingestion working perfectly!")
        print(f"   ✅ Chat mode with LLM visibility")
        print(f"   ✅ Resumable processing")
        print(f"   ✅ State persistence")
        print(f"   ✅ Progress tracking")
    elif passed > 0:
        print(f"\n⚠️  Partial success. Some features working.")
    else:
        print(f"\n❌ Enhanced ingestion needs debugging.")
    
    print(f"\n🚀 Ready for: maya ingest tex ./demo_content/src/src_tex --chat-mode --resume")
    
    return passed > 0


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)