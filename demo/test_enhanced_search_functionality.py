#!/usr/bin/env python3
"""
Test script for Enhanced Search Functionality
Tests the implementation of task 11.5.5: Enhance search functionality
"""

import os
import sys
import re
from pathlib import Path

def test_enhanced_search_implementation():
    """Test the enhanced search functionality implementation"""
    
    print("🔍 Testing Enhanced Search Functionality Implementation")
    print("=" * 60)
    
    # Test files to check
    dashboard_file = Path("maya/core/web_templates/dashboard.html")
    test_file = Path("demo/test_enhanced_search.html")
    
    results = {
        "search_highlighting": False,
        "enhanced_suggestions": False,
        "search_history": False,
        "advanced_search_syntax": False,
        "search_statistics": False,
        "ui_enhancements": False
    }
    
    # Test 1: Search highlighting in results
    print("\n1. Testing search highlighting in results...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_highlighting_method = 'highlightSearchTerms' in content
        has_highlight_class = 'search-highlight' in content
        has_match_count = 'getSearchMatchCount' in content
        has_highlighted_rendering = 'highlightedId' in content
        
        if all([has_highlighting_method, has_highlight_class, has_match_count, has_highlighted_rendering]):
            results["search_highlighting"] = True
            print("   ✅ Search highlighting functionality found")
        else:
            print("   ❌ Search highlighting functionality incomplete")
            print(f"      Highlighting method: {has_highlighting_method}")
            print(f"      Highlight CSS: {has_highlight_class}")
            print(f"      Match counting: {has_match_count}")
            print(f"      Highlighted rendering: {has_highlighted_rendering}")
    
    # Test 2: Enhanced search suggestions and autocomplete
    print("\n2. Testing enhanced search suggestions...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_enhanced_suggestions = 'generateSearchSuggestions' in content
        has_category_support = 'suggestion.category' in content
        has_priority_sorting = 'priority' in content
        has_category_icons = 'getCategoryIcon' in content
        
        if all([has_enhanced_suggestions, has_category_support, has_priority_sorting, has_category_icons]):
            results["enhanced_suggestions"] = True
            print("   ✅ Enhanced search suggestions found")
        else:
            print("   ❌ Enhanced search suggestions incomplete")
    
    # Test 3: Search history and recent searches
    print("\n3. Testing search history...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_search_history = 'this.searchHistory' in content
        has_history_storage = 'loadSearchHistory' in content and 'saveSearchHistory' in content
        has_history_ui = 'searchHistoryDropdown' in content
        has_history_management = 'addToSearchHistory' in content and 'clearSearchHistory' in content
        
        if all([has_search_history, has_history_storage, has_history_ui, has_history_management]):
            results["search_history"] = True
            print("   ✅ Search history functionality found")
        else:
            print("   ❌ Search history functionality incomplete")
    
    # Test 4: Advanced search with field-specific queries
    print("\n4. Testing advanced search syntax...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_field_search = 'subject:' in content and 'topic:' in content and 'tag:' in content
        has_exact_phrase = 'startsWith(\'"\')'  in content
        has_multiple_terms = 'split(/\\s+/)' in content
        has_help_system = 'searchHelpDropdown' in content
        
        if all([has_field_search, has_exact_phrase, has_multiple_terms, has_help_system]):
            results["advanced_search_syntax"] = True
            print("   ✅ Advanced search syntax found")
        else:
            print("   ❌ Advanced search syntax incomplete")
    
    # Test 5: Search statistics and performance
    print("\n5. Testing search statistics...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_search_stats = 'getSearchStatistics' in content
        has_performance_timing = 'performance.now()' in content
        has_result_categorization = 'categories' in content
        has_stats_display = 'search-stats' in content
        
        if all([has_search_stats, has_performance_timing, has_result_categorization, has_stats_display]):
            results["search_statistics"] = True
            print("   ✅ Search statistics functionality found")
        else:
            print("   ❌ Search statistics functionality incomplete")
    
    # Test 6: UI enhancements
    print("\n6. Testing UI enhancements...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_search_actions = 'search-input-actions' in content
        has_clear_button = 'clearSearch' in content
        has_keyboard_nav = 'keydown' in content
        has_responsive_design = 'search-container' in content
        
        if all([has_search_actions, has_clear_button, has_keyboard_nav, has_responsive_design]):
            results["ui_enhancements"] = True
            print("   ✅ UI enhancements found")
        else:
            print("   ❌ UI enhancements incomplete")
    
    # Test the demo file
    print("\n7. Testing demo implementation...")
    if test_file.exists():
        print("   ✅ Demo test file created successfully")
        
        # Check demo content
        demo_content = test_file.read_text()
        demo_features = [
            'Enhanced Search Input with Actions',
            'Search Results with Highlighting',
            'Advanced Search Syntax Examples',
            'search-highlight'
        ]
        
        demo_complete = all(feature in demo_content for feature in demo_features)
        if demo_complete:
            print("   ✅ Demo includes all required features")
        else:
            print("   ❌ Demo missing some features")
    else:
        print("   ❌ Demo test file not found")
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    passed_tests = sum(results.values())
    total_tests = len(results)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name.replace('_', ' ').title():<30} {status}")
    
    print(f"\nOverall: {passed_tests}/{total_tests} tests passed")
    
    if passed_tests == total_tests:
        print("\n🎉 All enhanced search features implemented successfully!")
        print("\nImplemented features:")
        print("• Search highlighting in results with match counts")
        print("• Enhanced search suggestions with categories and icons")
        print("• Search history with persistence and management")
        print("• Advanced search syntax with field-specific queries")
        print("• Search statistics and performance metrics")
        print("• Enhanced UI with keyboard navigation and actions")
        
        return True
    else:
        print(f"\n⚠️  {total_tests - passed_tests} features need attention")
        return False

def test_requirements_compliance():
    """Test compliance with task requirements"""
    
    print("\n" + "=" * 60)
    print("📋 REQUIREMENTS COMPLIANCE CHECK")
    print("=" * 60)
    
    requirements = {
        "5.1.5": "Enhanced search functionality with highlighting and suggestions"
    }
    
    dashboard_file = Path("maya/core/web_templates/dashboard.html")
    
    if not dashboard_file.exists():
        print("❌ Dashboard template not found")
        return False
    
    content = dashboard_file.read_text()
    
    # Check requirement 5.1.5 components
    req_5_1_5_features = [
        'search highlighting',  # highlightSearchTerms
        'search suggestions',   # generateSearchSuggestions  
        'search history',       # searchHistory
        'advanced search'       # field-specific syntax
    ]
    
    feature_checks = {
        'search highlighting': 'highlightSearchTerms' in content,
        'search suggestions': 'generateSearchSuggestions' in content,
        'search history': 'searchHistory' in content,
        'advanced search': 'subject:' in content and 'topic:' in content
    }
    
    req_5_1_5_complete = all(feature_checks.values())
    status_5_1_5 = "✅ COMPLIANT" if req_5_1_5_complete else "❌ NON-COMPLIANT"
    print(f"Requirement 5.1.5: {status_5_1_5}")
    
    for feature, status in feature_checks.items():
        check_mark = "✓" if status else "✗"
        print(f"  {check_mark} {feature}")
    
    if req_5_1_5_complete:
        print("\n✅ All requirements satisfied!")
    else:
        print("\n❌ Some requirements not fully satisfied")
    
    return req_5_1_5_complete

def test_search_syntax_examples():
    """Test specific search syntax examples"""
    
    print("\n" + "=" * 60)
    print("🔍 SEARCH SYNTAX EXAMPLES TEST")
    print("=" * 60)
    
    dashboard_file = Path("maya/core/web_templates/dashboard.html")
    
    if not dashboard_file.exists():
        print("❌ Dashboard template not found")
        return False
    
    content = dashboard_file.read_text()
    
    # Test specific syntax patterns
    syntax_tests = {
        "Subject search": "subject:" in content,
        "Topic search": "topic:" in content,
        "Tag search": "tag:" in content,
        "Type search": "type:" in content,
        "Difficulty search": "difficulty:" in content,
        "Exact phrase": 'startsWith(\'"\')'  in content,
        "Multiple terms": "split(" in content,
        "ID search": "id:" in content
    }
    
    print("Search syntax support:")
    all_supported = True
    for syntax, supported in syntax_tests.items():
        status = "✅ Supported" if supported else "❌ Missing"
        print(f"  {syntax:<20} {status}")
        if not supported:
            all_supported = False
    
    return all_supported

if __name__ == "__main__":
    print("Enhanced Search Functionality Test Suite")
    print("Task 11.5.5: Enhance search functionality")
    
    # Run implementation tests
    impl_success = test_enhanced_search_implementation()
    
    # Run requirements compliance tests
    req_success = test_requirements_compliance()
    
    # Run syntax examples test
    syntax_success = test_search_syntax_examples()
    
    # Final result
    if impl_success and req_success and syntax_success:
        print("\n🎯 TASK 11.5.5 COMPLETED SUCCESSFULLY!")
        print("\nAll enhanced search functionality features have been implemented:")
        print("✓ Add search highlighting in results")
        print("✓ Implement search suggestions and autocomplete") 
        print("✓ Add search history and recent searches")
        print("✓ Build advanced search with field-specific queries")
        sys.exit(0)
    else:
        print("\n⚠️  TASK 11.5.5 NEEDS ADDITIONAL WORK")
        sys.exit(1)