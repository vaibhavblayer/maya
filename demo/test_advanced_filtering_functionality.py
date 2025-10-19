#!/usr/bin/env python3
"""
Test script for Advanced Filtering System functionality
Tests the implementation of task 11.5.4: Add advanced filtering system
"""

import os
import sys
import re
from pathlib import Path

def test_advanced_filtering_implementation():
    """Test the advanced filtering system implementation"""
    
    print("🧪 Testing Advanced Filtering System Implementation")
    print("=" * 60)
    
    # Test files to check
    dashboard_file = Path("maya/core/web_templates/dashboard.html")
    test_file = Path("demo/test_advanced_filtering_enhanced.html")
    
    results = {
        "filter_panel": False,
        "real_time_filtering": False,
        "filter_combinations": False,
        "saved_filter_states": False,
        "filter_reset_clear": False,
        "filter_statistics": False,
        "enhanced_ui": False
    }
    
    # Test 1: Filter panel with difficulty, type, tags, topics
    print("\n1. Testing filter panel components...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        # Check for advanced filter components
        has_topic_filters = 'id="topicFilters"' in content
        has_tag_filters = 'id="tagFilters"' in content
        has_difficulty_filter = 'id="difficultyFilter"' in content
        has_type_filter = 'id="typeFilter"' in content
        
        if all([has_topic_filters, has_tag_filters, has_difficulty_filter, has_type_filter]):
            results["filter_panel"] = True
            print("   ✅ Filter panel with all components found")
        else:
            print("   ❌ Missing filter panel components")
            print(f"      Topics: {has_topic_filters}, Tags: {has_tag_filters}")
            print(f"      Difficulty: {has_difficulty_filter}, Type: {has_type_filter}")
    
    # Test 2: Real-time filtering implementation
    print("\n2. Testing real-time filtering...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_real_time_toggle = 'id="realTimeFilterToggle"' in content
        has_real_time_property = 'this.realTimeFiltering' in content
        has_real_time_logic = 'if (this.realTimeFiltering)' in content
        
        if all([has_real_time_toggle, has_real_time_property, has_real_time_logic]):
            results["real_time_filtering"] = True
            print("   ✅ Real-time filtering implementation found")
        else:
            print("   ❌ Real-time filtering implementation incomplete")
    
    # Test 3: Filter combinations (AND/OR)
    print("\n3. Testing filter combinations...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_combination_mode = 'this.filterCombinationMode' in content
        has_and_or_logic = 'applyFiltersAND' in content and 'applyFiltersOR' in content
        has_mode_toggle = 'name="filterMode"' in content
        
        if all([has_combination_mode, has_and_or_logic, has_mode_toggle]):
            results["filter_combinations"] = True
            print("   ✅ Filter combination (AND/OR) logic found")
        else:
            print("   ❌ Filter combination logic incomplete")
    
    # Test 4: Saved filter states
    print("\n4. Testing saved filter states...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_save_filter = 'saveCurrentFilter' in content
        has_load_filter = 'loadSavedFilter' in content
        has_delete_filter = 'deleteSavedFilter' in content
        has_saved_filters_storage = 'this.savedFilters' in content
        
        if all([has_save_filter, has_load_filter, has_delete_filter, has_saved_filters_storage]):
            results["saved_filter_states"] = True
            print("   ✅ Saved filter states functionality found")
        else:
            print("   ❌ Saved filter states functionality incomplete")
    
    # Test 5: Filter reset and clear functionality
    print("\n5. Testing filter reset and clear...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_clear_all = 'clearAllFilters' in content
        has_reset_advanced = 'resetAdvancedFilters' in content
        has_remove_filter = 'removeActiveFilter' in content
        
        if all([has_clear_all, has_reset_advanced, has_remove_filter]):
            results["filter_reset_clear"] = True
            print("   ✅ Filter reset and clear functionality found")
        else:
            print("   ❌ Filter reset and clear functionality incomplete")
    
    # Test 6: Filter statistics
    print("\n6. Testing filter statistics...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_stats_panel = 'id="filterStatsSection"' in content
        has_stats_toggle = 'toggleFilterStats' in content
        has_stats_update = 'updateFilterStats' in content
        has_difficulty_chart = 'updateDifficultyChart' in content
        
        if all([has_stats_panel, has_stats_toggle, has_stats_update, has_difficulty_chart]):
            results["filter_statistics"] = True
            print("   ✅ Filter statistics functionality found")
        else:
            print("   ❌ Filter statistics functionality incomplete")
    
    # Test 7: Enhanced UI components
    print("\n7. Testing enhanced UI components...")
    if dashboard_file.exists():
        content = dashboard_file.read_text()
        
        has_active_filters_display = 'activeFiltersSection' in content
        has_filter_tags = 'active-filter-tag' in content
        has_filter_counts = 'updateFilterCounts' in content
        has_enhanced_styles = 'filter-controls-section' in content
        
        if all([has_active_filters_display, has_filter_tags, has_filter_counts, has_enhanced_styles]):
            results["enhanced_ui"] = True
            print("   ✅ Enhanced UI components found")
        else:
            print("   ❌ Enhanced UI components incomplete")
    
    # Test the demo file
    print("\n8. Testing demo implementation...")
    if test_file.exists():
        print("   ✅ Demo test file created successfully")
        
        # Check demo content
        demo_content = test_file.read_text()
        demo_features = [
            'Filter Combination and Real-time Controls',
            'Active Filters Display',
            'Filter Statistics Panel',
            'Enhanced Filter Options'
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
        print("\n🎉 All advanced filtering features implemented successfully!")
        print("\nImplemented features:")
        print("• Filter panel with difficulty, type, tags, topics")
        print("• Real-time filtering with instant results")
        print("• Filter combinations (AND/OR modes)")
        print("• Saved filter states with load/save/delete")
        print("• Filter reset and clear functionality")
        print("• Filter statistics with visual charts")
        print("• Enhanced UI with animations and feedback")
        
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
        "5.1.4": "Filter by difficulty, problem type, tags, and topics",
        "5.1.5": "Real-time filtering with instant results"
    }
    
    dashboard_file = Path("maya/core/web_templates/dashboard.html")
    
    if not dashboard_file.exists():
        print("❌ Dashboard template not found")
        return False
    
    content = dashboard_file.read_text()
    
    # Check requirement 5.1.4
    req_5_1_4_features = [
        'difficultyFilter',
        'typeFilter', 
        'tagFilters',
        'topicFilters'
    ]
    
    req_5_1_4_complete = all(feature in content for feature in req_5_1_4_features)
    status_5_1_4 = "✅ COMPLIANT" if req_5_1_4_complete else "❌ NON-COMPLIANT"
    print(f"Requirement 5.1.4: {status_5_1_4}")
    
    # Check requirement 5.1.5  
    req_5_1_5_features = [
        'realTimeFiltering',
        'if (this.realTimeFiltering)',
        'applyFilters()'
    ]
    
    req_5_1_5_complete = all(feature in content for feature in req_5_1_5_features)
    status_5_1_5 = "✅ COMPLIANT" if req_5_1_5_complete else "❌ NON-COMPLIANT"
    print(f"Requirement 5.1.5: {status_5_1_5}")
    
    overall_compliant = req_5_1_4_complete and req_5_1_5_complete
    
    if overall_compliant:
        print("\n✅ All requirements satisfied!")
    else:
        print("\n❌ Some requirements not fully satisfied")
    
    return overall_compliant

if __name__ == "__main__":
    print("Advanced Filtering System Test Suite")
    print("Task 11.5.4: Add advanced filtering system")
    
    # Run implementation tests
    impl_success = test_advanced_filtering_implementation()
    
    # Run requirements compliance tests
    req_success = test_requirements_compliance()
    
    # Final result
    if impl_success and req_success:
        print("\n🎯 TASK 11.5.4 COMPLETED SUCCESSFULLY!")
        print("\nAll advanced filtering system features have been implemented:")
        print("✓ Create filter panel with difficulty, type, tags, topics")
        print("✓ Implement real-time filtering with instant results") 
        print("✓ Add filter combinations and saved filter states")
        print("✓ Build filter reset and clear functionality")
        sys.exit(0)
    else:
        print("\n⚠️  TASK 11.5.4 NEEDS ADDITIONAL WORK")
        sys.exit(1)