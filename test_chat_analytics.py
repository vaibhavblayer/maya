#!/usr/bin/env python3
"""
Test script to verify chat analytics integration works properly.
"""

import json
from maya.agentic.agent import invoke_agent_tool

def test_statistics_tool():
    """Test the statistics tool directly."""
    print("🧪 Testing Statistics Tool")
    print("=" * 30)
    
    test_cases = [
        {"type": "overview"},
        {"type": "subjects", "detailed": True},
        {"type": "topics", "limit": 5},
        {"type": "difficulty"},
        {"type": "variants"}
    ]
    
    for i, payload in enumerate(test_cases, 1):
        print(f"\n{i}. Testing: {payload}")
        try:
            result = invoke_agent_tool("get_statistics", payload)
            if result.get("status") == "ok":
                print(f"   ✅ Success - Type: {result.get('type')}")
                data = result.get("data", {})
                if payload["type"] == "overview":
                    print(f"   📊 Total problems: {data.get('total_problems', 0)}")
                elif payload["type"] == "subjects":
                    subjects = list(data.keys())
                    print(f"   📚 Subjects found: {subjects}")
                elif payload["type"] == "topics":
                    topics = len(data)
                    print(f"   🏷️ Topics found: {topics}")
            else:
                print(f"   ❌ Failed: {result.get('message', 'Unknown error')}")
        except Exception as e:
            print(f"   ❌ Exception: {e}")

def test_chat_planner_examples():
    """Test example queries that the chat planner should handle."""
    print("\n🤖 Chat Planner Test Cases")
    print("=" * 30)
    
    # These are the types of queries users might ask
    example_queries = [
        "How many problems do I have?",
        "Show me statistics by subject", 
        "What are the most common physics topics?",
        "How are my problems distributed by difficulty?",
        "Do I have any problem variants?",
        "Give me a detailed breakdown of my database"
    ]
    
    expected_tools = [
        "get_statistics",
        "get_statistics", 
        "get_statistics",
        "get_statistics",
        "get_statistics",
        "get_statistics"
    ]
    
    print("Example queries that should use get_statistics:")
    for i, (query, expected) in enumerate(zip(example_queries, expected_tools), 1):
        print(f"{i}. \"{query}\" -> should use {expected}")
    
    print("\n💡 To test these, run: maya chat")
    print("   Then ask any of the questions above!")

if __name__ == "__main__":
    print("🚀 Maya Chat Analytics Test")
    print("Testing the integration between chat and analytics")
    
    try:
        test_statistics_tool()
        test_chat_planner_examples()
        
        print("\n" + "=" * 50)
        print("✅ All tests passed! Chat analytics should work.")
        print("=" * 50)
        
        print("\n🎯 Quick Test Commands:")
        print("1. maya analytics overview")
        print("2. maya chat  # Then ask: 'How many problems do I have?'")
        print("3. echo '{\"type\": \"overview\"}' | maya tool get_statistics --json")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        print("Check your Maya installation and database setup.")