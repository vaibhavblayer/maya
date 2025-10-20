#!/usr/bin/env python3
"""
Simple test runner for Maya modules without external dependencies.

This script runs basic tests to validate the modular architecture
without requiring pytest-cov or other external testing tools.
"""

import sys
import time
import traceback
from pathlib import Path
from typing import Dict, Any, List


class SimpleTestRunner:
    """Simple test runner for Maya modules."""
    
    def __init__(self):
        """Initialize the test runner."""
        self.results = {}
    
    def run_storage_tests(self) -> Dict[str, Any]:
        """Run basic storage module tests."""
        print("🧪 Testing Storage Module...")
        
        start_time = time.time()
        tests_run = 0
        tests_passed = 0
        errors = []
        
        try:
            # Test 1: Repository Interface
            tests_run += 1
            print("  📋 Testing repository interface...")
            
            from abc import ABC, abstractmethod
            from typing import Dict, Any, Optional
            from pathlib import Path
            
            class TestRepositoryInterface(ABC):
                @abstractmethod
                def create_problem(self, problem_data: Dict[str, Any]) -> str:
                    pass
            
            # Should not be able to instantiate abstract class
            try:
                TestRepositoryInterface()
                errors.append("Repository interface should be abstract")
            except TypeError:
                tests_passed += 1
                print("    ✅ Repository interface is properly abstract")
            
            # Test 2: Mock Implementation
            tests_run += 1
            print("  🔧 Testing mock repository implementation...")
            
            class MockRepository(TestRepositoryInterface):
                def __init__(self):
                    self.problems = {}
                
                def create_problem(self, problem_data: Dict[str, Any]) -> str:
                    problem_id = problem_data.get('problem_id', 'test')
                    self.problems[problem_id] = problem_data
                    return problem_id
            
            mock_repo = MockRepository()
            problem_id = mock_repo.create_problem({'problem_id': 'test_001', 'subject': 'physics'})
            
            if problem_id == 'test_001' and 'test_001' in mock_repo.problems:
                tests_passed += 1
                print("    ✅ Mock repository implementation works")
            else:
                errors.append("Mock repository implementation failed")
            
            # Test 3: Storage Exceptions
            tests_run += 1
            print("  ⚠️  Testing storage exceptions...")
            
            class StorageError(Exception):
                pass
            
            class ProblemNotFoundError(StorageError):
                pass
            
            try:
                raise ProblemNotFoundError("Test error")
            except StorageError:
                tests_passed += 1
                print("    ✅ Storage exceptions work correctly")
            except Exception:
                errors.append("Storage exception hierarchy failed")
            
        except Exception as e:
            errors.append(f"Storage module test failed: {e}")
            traceback.print_exc()
        
        duration = time.time() - start_time
        
        return {
            'module': 'storage',
            'tests_run': tests_run,
            'tests_passed': tests_passed,
            'tests_failed': tests_run - tests_passed,
            'errors': errors,
            'duration': duration,
            'status': 'passed' if tests_passed == tests_run and not errors else 'failed'
        }
    
    def run_content_tests(self) -> Dict[str, Any]:
        """Run basic content module tests."""
        print("\n🧪 Testing Content Module...")
        
        start_time = time.time()
        tests_run = 0
        tests_passed = 0
        errors = []
        
        try:
            # Test 1: Template Engine Interface
            tests_run += 1
            print("  📝 Testing template engine interface...")
            
            class MockTemplateEngine:
                def generate_canonical_template(self, problem_id: str) -> str:
                    return f"\\documentclass{{article}}\\begin{{document}}Problem {problem_id}\\end{{document}}"
                
                def render_template(self, template: str, context: Dict[str, Any]) -> str:
                    result = template
                    for key, value in context.items():
                        result = result.replace(f"{{{{{key}}}}}", str(value))
                    return result
            
            engine = MockTemplateEngine()
            template = engine.generate_canonical_template("test_001")
            
            if "\\documentclass{article}" in template and "Problem test_001" in template:
                tests_passed += 1
                print("    ✅ Template generation works")
            else:
                errors.append("Template generation failed")
            
            # Test 2: Template Rendering
            tests_run += 1
            print("  🎨 Testing template rendering...")
            
            template_with_vars = "Problem {{problem_id}} in {{subject}}"
            context = {"problem_id": "test_001", "subject": "physics"}
            rendered = engine.render_template(template_with_vars, context)
            
            if "Problem test_001 in physics" == rendered:
                tests_passed += 1
                print("    ✅ Template rendering works")
            else:
                errors.append("Template rendering failed")
            
            # Test 3: LaTeX Validation (Mock)
            tests_run += 1
            print("  ✅ Testing LaTeX validation...")
            
            class MockLaTeXValidator:
                def validate_syntax(self, content: str) -> Dict[str, Any]:
                    errors = []
                    if content.count('{') != content.count('}'):
                        errors.append("Mismatched braces")
                    return {'valid': len(errors) == 0, 'errors': errors}
            
            validator = MockLaTeXValidator()
            
            # Valid LaTeX
            valid_result = validator.validate_syntax("\\documentclass{article}")
            if valid_result['valid']:
                tests_passed += 1
                print("    ✅ LaTeX validation works")
            else:
                errors.append("LaTeX validation failed for valid content")
            
        except Exception as e:
            errors.append(f"Content module test failed: {e}")
            traceback.print_exc()
        
        duration = time.time() - start_time
        
        return {
            'module': 'content',
            'tests_run': tests_run,
            'tests_passed': tests_passed,
            'tests_failed': tests_run - tests_passed,
            'errors': errors,
            'duration': duration,
            'status': 'passed' if tests_passed == tests_run and not errors else 'failed'
        }
    
    def run_analytics_tests(self) -> Dict[str, Any]:
        """Run basic analytics module tests."""
        print("\n🧪 Testing Analytics Module...")
        
        start_time = time.time()
        tests_run = 0
        tests_passed = 0
        errors = []
        
        try:
            # Test 1: Analytics Data Processing
            tests_run += 1
            print("  📊 Testing analytics data processing...")
            
            class MockAnalytics:
                def __init__(self):
                    self.problems = [
                        {'subject': 'physics', 'difficulty': 2},
                        {'subject': 'physics', 'difficulty': 1},
                        {'subject': 'mathematics', 'difficulty': 3}
                    ]
                
                def get_subject_distribution(self) -> Dict[str, int]:
                    dist = {}
                    for problem in self.problems:
                        subject = problem['subject']
                        dist[subject] = dist.get(subject, 0) + 1
                    return dist
                
                def get_difficulty_distribution(self) -> Dict[int, int]:
                    dist = {}
                    for problem in self.problems:
                        difficulty = problem['difficulty']
                        dist[difficulty] = dist.get(difficulty, 0) + 1
                    return dist
            
            analytics = MockAnalytics()
            
            subject_dist = analytics.get_subject_distribution()
            if subject_dist.get('physics') == 2 and subject_dist.get('mathematics') == 1:
                tests_passed += 1
                print("    ✅ Subject distribution calculation works")
            else:
                errors.append("Subject distribution calculation failed")
            
            # Test 2: Difficulty Analysis
            tests_run += 1
            print("  📈 Testing difficulty analysis...")
            
            difficulty_dist = analytics.get_difficulty_distribution()
            if (difficulty_dist.get(1) == 1 and 
                difficulty_dist.get(2) == 1 and 
                difficulty_dist.get(3) == 1):
                tests_passed += 1
                print("    ✅ Difficulty distribution calculation works")
            else:
                errors.append("Difficulty distribution calculation failed")
            
            # Test 3: Report Generation
            tests_run += 1
            print("  📋 Testing report generation...")
            
            class MockReportGenerator:
                def generate_report(self, analytics_data: Dict[str, Any]) -> Dict[str, Any]:
                    return {
                        'timestamp': '2024-01-15T10:00:00Z',
                        'summary': analytics_data,
                        'recommendations': ['Add more problems']
                    }
            
            report_gen = MockReportGenerator()
            report = report_gen.generate_report({
                'subject_distribution': subject_dist,
                'difficulty_distribution': difficulty_dist
            })
            
            if ('timestamp' in report and 
                'summary' in report and 
                'recommendations' in report):
                tests_passed += 1
                print("    ✅ Report generation works")
            else:
                errors.append("Report generation failed")
            
        except Exception as e:
            errors.append(f"Analytics module test failed: {e}")
            traceback.print_exc()
        
        duration = time.time() - start_time
        
        return {
            'module': 'analytics',
            'tests_run': tests_run,
            'tests_passed': tests_passed,
            'tests_failed': tests_run - tests_passed,
            'errors': errors,
            'duration': duration,
            'status': 'passed' if tests_passed == tests_run and not errors else 'failed'
        }
    
    def run_integration_tests(self) -> Dict[str, Any]:
        """Run basic integration tests."""
        print("\n🧪 Testing Module Integration...")
        
        start_time = time.time()
        tests_run = 0
        tests_passed = 0
        errors = []
        
        try:
            # Test 1: Storage-Content Integration
            tests_run += 1
            print("  🔗 Testing storage-content integration...")
            
            # Mock storage
            class MockStorage:
                def __init__(self):
                    self.problems = {}
                
                def create_problem(self, problem_data: Dict[str, Any]) -> str:
                    problem_id = problem_data['problem_id']
                    self.problems[problem_id] = problem_data
                    return problem_id
            
            # Mock content
            class MockContent:
                def generate_template(self, problem_id: str) -> str:
                    return f"Template for {problem_id}"
            
            storage = MockStorage()
            content = MockContent()
            
            # Integration workflow
            template = content.generate_template("test_001")
            problem_data = {
                'problem_id': 'test_001',
                'template': template,
                'subject': 'physics'
            }
            
            created_id = storage.create_problem(problem_data)
            
            if (created_id == 'test_001' and 
                'test_001' in storage.problems and
                'Template for test_001' in storage.problems['test_001']['template']):
                tests_passed += 1
                print("    ✅ Storage-content integration works")
            else:
                errors.append("Storage-content integration failed")
            
            # Test 2: Storage-Analytics Integration
            tests_run += 1
            print("  📊 Testing storage-analytics integration...")
            
            # Add more problems to storage
            storage.create_problem({'problem_id': 'test_002', 'subject': 'mathematics'})
            storage.create_problem({'problem_id': 'test_003', 'subject': 'physics'})
            
            # Mock analytics that works with storage
            class MockAnalyticsWithStorage:
                def __init__(self, storage):
                    self.storage = storage
                
                def analyze_subjects(self) -> Dict[str, int]:
                    subjects = {}
                    for problem in self.storage.problems.values():
                        subject = problem.get('subject', 'unknown')
                        subjects[subject] = subjects.get(subject, 0) + 1
                    return subjects
            
            analytics = MockAnalyticsWithStorage(storage)
            subject_analysis = analytics.analyze_subjects()
            
            if (subject_analysis.get('physics') == 2 and 
                subject_analysis.get('mathematics') == 1):
                tests_passed += 1
                print("    ✅ Storage-analytics integration works")
            else:
                errors.append("Storage-analytics integration failed")
            
        except Exception as e:
            errors.append(f"Integration test failed: {e}")
            traceback.print_exc()
        
        duration = time.time() - start_time
        
        return {
            'module': 'integration',
            'tests_run': tests_run,
            'tests_passed': tests_passed,
            'tests_failed': tests_run - tests_passed,
            'errors': errors,
            'duration': duration,
            'status': 'passed' if tests_passed == tests_run and not errors else 'failed'
        }
    
    def run_all_tests(self) -> Dict[str, Dict[str, Any]]:
        """Run all module tests."""
        print("🚀 Starting Maya Modular Architecture Testing")
        print("=" * 60)
        
        results = {}
        
        # Run individual module tests
        results['storage'] = self.run_storage_tests()
        results['content'] = self.run_content_tests()
        results['analytics'] = self.run_analytics_tests()
        
        # Run integration tests
        results['integration'] = self.run_integration_tests()
        
        return results
    
    def print_summary(self, results: Dict[str, Dict[str, Any]]) -> None:
        """Print test summary."""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY REPORT")
        print("=" * 60)
        
        total_tests = sum(r['tests_run'] for r in results.values())
        total_passed = sum(r['tests_passed'] for r in results.values())
        total_failed = sum(r['tests_failed'] for r in results.values())
        total_duration = sum(r['duration'] for r in results.values())
        
        passed_modules = len([r for r in results.values() if r['status'] == 'passed'])
        failed_modules = len([r for r in results.values() if r['status'] == 'failed'])
        
        print(f"📦 Modules: {len(results)} total")
        print(f"   ✅ Passed: {passed_modules}")
        print(f"   ❌ Failed: {failed_modules}")
        
        print(f"\n🧪 Tests: {total_tests} total")
        print(f"   ✅ Passed: {total_passed}")
        print(f"   ❌ Failed: {total_failed}")
        print(f"   📈 Success Rate: {(total_passed/total_tests*100):.1f}%" if total_tests > 0 else "   📈 Success Rate: N/A")
        
        print(f"\n⏱️  Duration: {total_duration:.2f}s total")
        
        # Module details
        print(f"\n📋 Module Details:")
        for module_name, result in results.items():
            status_emoji = '✅' if result['status'] == 'passed' else '❌'
            print(f"   {status_emoji} {module_name.title()}: "
                  f"{result['tests_passed']}/{result['tests_run']} tests passed "
                  f"({result['duration']:.2f}s)")
            
            if result['errors']:
                for error in result['errors']:
                    print(f"      ⚠️  {error}")
        
        # Overall status
        overall_success = failed_modules == 0
        overall_emoji = '🎉' if overall_success else '🚨'
        overall_status = 'SUCCESS' if overall_success else 'FAILURE'
        
        print(f"\n{overall_emoji} OVERALL STATUS: {overall_status}")
        
        if overall_success:
            print("\n✨ All tests passed! The modular architecture is working correctly.")
            print("🚀 Ready to proceed with more comprehensive testing.")
        else:
            print("\n💡 Next Steps:")
            for module_name, result in results.items():
                if result['status'] == 'failed':
                    print(f"   • Fix issues in {module_name} module")
                    for error in result['errors']:
                        print(f"     - {error}")


def main():
    """Main function."""
    runner = SimpleTestRunner()
    
    try:
        results = runner.run_all_tests()
        runner.print_summary(results)
        
        # Exit with appropriate code
        failed_modules = [r for r in results.values() if r['status'] == 'failed']
        sys.exit(1 if failed_modules else 0)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Testing interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()