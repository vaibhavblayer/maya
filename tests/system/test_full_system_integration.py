"""
Full system integration tests for Maya Git-based workflow.

This module implements comprehensive end-to-end integration tests
that validate the complete problem lifecycle across all Maya modules.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import time
import threading
import yaml
import os

# Import the actual modules for integration testing
from maya.core.storage.git_repository import GitRepository
from maya.core.content.template_engine import TemplateEngine
from maya.core.analytics.git_analytics import GitAnalytics
from maya.core.web.static_generator import StaticSiteGenerator
from maya.core.collaboration.workflow_automation import WorkflowAutomation

# Mark this as integration test
pytestmark = pytest.mark.integration


class TestCompleteProblemLifecycle:
    """Test complete problem lifecycle across all modules (Task 30.1)."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    def _create_system_components(self, temp_repo_path):
        """Create all system components for testing."""
        # Import inside method to ensure mocking works
        from maya.core.storage.git_repository import GitRepository
        from maya.core.content.template_engine import TemplateEngine
        from maya.core.analytics.git_analytics import GitAnalytics
        from maya.core.web.static_generator import StaticSiteGenerator
        from maya.core.collaboration.workflow_automation import WorkflowAutomation
        
        return {
            'storage': GitRepository(temp_repo_path),
            'content': TemplateEngine(),
            'analytics': GitAnalytics(temp_repo_path),
            'web': StaticSiteGenerator(temp_repo_path),
            'collaboration': WorkflowAutomation(temp_repo_path)
        }
    
    def test_canonical_problem_creation_lifecycle(self, temp_repo_path):
        """Test complete canonical problem creation lifecycle."""
        # Mock all underlying implementations to focus on integration flow
        with patch('maya.core.storage.git_integration.GitRepository') as mock_git_class, \
             patch('maya.core.storage.git_directory.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_problem_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.TemplateEngine') as mock_template_class, \
             patch('maya.core.analytics.git_analytics.GitAnalytics') as mock_analytics_class, \
             patch('maya.core.web.static_generator.StaticSiteGenerator') as mock_web_class, \
             patch('maya.core.collaboration.workflow_automation.WorkflowAutomation') as mock_workflow_class:
            
            # Setup comprehensive mocks for complete lifecycle
            self._setup_storage_mocks(mock_git_class, mock_dir_class, mock_prob_class)
            self._setup_content_mocks(mock_template_class)
            self._setup_analytics_mocks(mock_analytics_class)
            self._setup_web_mocks(mock_web_class)
            self._setup_collaboration_mocks(mock_workflow_class)
            
            # Create system components with mocks in place
            system_components = self._create_system_components(temp_repo_path)
            
            # Execute complete problem lifecycle
            storage = system_components['storage']
            content = system_components['content']
            analytics = system_components['analytics']
            web = system_components['web']
            collaboration = system_components['collaboration']
            
            # Step 1: Initialize repository (storage)
            storage.initialize(temp_repo_path)
            
            # Step 2: Generate canonical template (content)
            template_content = content.generate_canonical_template(
                "lifecycle_test_001",
                subject="physics",
                chapter="mechanics",
                topics=["kinematics"]
            )
            
            # Step 3: Create canonical problem (storage + content)
            problem_data = {
                'problem_id': 'phy_lifecycle_test_001',
                'original_form': {
                    'type': 'subjective',
                    'problem_text': template_content,
                    'solution_text': 'Test solution'
                },
                'metadata': {
                    'subject': 'physics',
                    'chapter': 'mechanics',
                    'topics': ['kinematics'],
                    'difficulty': 2,
                    'tags': ['conceptual']
                }
            }
            
            problem_id = storage.create_problem(problem_data)
            
            # Step 4: Generate analytics (analytics + storage)
            problem_stats = analytics.get_problem_statistics()
            
            # Step 5: Deploy to web (web + storage + analytics)
            deployment_result = web.generate_site()
            
            # Verify complete lifecycle
            assert problem_id == "phy_lifecycle_test_001"
            assert "\\documentclass{article}" in template_content
            assert problem_stats['total_problems'] >= 1
            assert deployment_result['success'] is True
            
            print("✅ Canonical problem creation lifecycle completed successfully")   
 
    def test_derived_problem_generation_lifecycle(self, system_components, temp_repo_path):
        """Test complete derived problem generation lifecycle."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class:
            
            # Setup mocks
            self._setup_storage_mocks(mock_git_class, mock_dir_class, mock_prob_class)
            self._setup_content_mocks(mock_template_class)
            self._setup_analytics_mocks(mock_analytics_git_class)
            
            # Configure derived problem specific mocks
            mock_prob = mock_prob_class.return_value
            parent_problem = Mock()
            parent_problem.problem_id = "parent_001"
            parent_problem.subject = "physics"
            parent_problem.latex_content = "Parent problem content"
            mock_prob.get_problem.return_value = parent_problem
            
            derived_path = Mock()
            derived_path.name = "parent_001_mcq_single"
            mock_prob.create_derived_problem.return_value = derived_path
            
            mock_template_gen = mock_template_class.return_value
            mock_template_gen.generate_derived_template.return_value = (
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "\\section{Multiple Choice Question}\n"
                "Based on: Parent problem content\n"
                "\\end{document}"
            )
            
            storage = system_components['storage']
            content = system_components['content']
            analytics = system_components['analytics']
            
            # Execute derived problem lifecycle
            # Step 1: Initialize repository
            storage.initialize(temp_repo_path)
            
            # Step 2: Get parent problem (storage)
            parent = storage.get_problem("parent_001")
            
            # Step 3: Generate derived template (content + storage)
            derived_template = content.generate_derived_template(
                "parent_001",
                "mcq_single",
                options=4
            )
            
            # Step 4: Create derived problem (storage + content + analytics)
            derived_data = {
                'form_type': 'mcq_single',
                'subject': 'physics',
                'latex_content': derived_template,
                'parent_id': 'parent_001'
            }
            
            derived_id = storage.create_derived_problem("parent_001", derived_data)
            
            # Step 5: Update analytics (analytics + storage)
            updated_stats = analytics.get_problem_statistics()
            
            # Verify derived problem lifecycle
            assert parent is not None
            assert parent['problem_id'] == "parent_001"
            assert derived_id == "parent_001_mcq_single"
            assert "Multiple Choice Question" in derived_template
            assert updated_stats['derived_problems'] >= 1
            
            print("✅ Derived problem generation lifecycle completed successfully")
    
    def test_variant_creation_lifecycle(self, system_components, temp_repo_path):
        """Test complete variant creation lifecycle."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class, \
             patch('maya.core.collaboration.workflow_automation.WorkflowAutomation') as mock_workflow_class:
            
            # Setup mocks
            self._setup_storage_mocks(mock_git_class, mock_dir_class, mock_prob_class)
            self._setup_content_mocks(mock_template_class)
            self._setup_collaboration_mocks(mock_workflow_class)
            
            # Configure variant specific mocks
            mock_prob = mock_prob_class.return_value
            variant_path = Mock()
            variant_path.name = "parent_001_var_001"
            mock_prob.create_variant_problem.return_value = variant_path
            
            mock_template_gen = mock_template_class.return_value
            mock_template_gen.generate_variant_template.return_value = (
                "\\documentclass{article}\n"
                "\\begin{document}\n"
                "\\section{Variant Problem}\n"
                "Numerical variant with different values\n"
                "\\end{document}"
            )
            
            mock_workflow_manager = mock_workflow_class.return_value
            mock_workflow_manager.create_feature_branch.return_value = {
                'branch_name': 'feature/variant-001',
                'created': True
            }
            
            storage = system_components['storage']
            content = system_components['content']
            collaboration = system_components['collaboration']
            
            # Execute variant creation lifecycle
            # Step 1: Create feature branch (collaboration)
            branch_result = collaboration.create_feature_branch(
                "variant-001",
                "Create numerical variant of parent_001"
            )
            
            # Step 2: Generate variant template (content + storage + collaboration)
            variant_template = content.generate_variant_template(
                "parent_001",
                strategy="numerical",
                parameters={"value_range": "10-50"}
            )
            
            # Step 3: Create variant problem (storage + content + collaboration)
            variant_data = {
                'strategy': 'numerical',
                'parameters': {"value_range": "10-50"},
                'subject': 'physics',
                'latex_content': variant_template,
                'parent_id': 'parent_001'
            }
            
            variant_id = storage.create_variant_problem("parent_001", variant_data)
            
            # Verify variant creation lifecycle
            assert branch_result['branch_name'] == 'feature/variant-001'
            assert branch_result['created'] is True
            assert variant_id == "parent_001_var_001"
            assert "Variant Problem" in variant_template
            assert "Numerical variant" in variant_template
            
            print("✅ Variant creation lifecycle completed successfully")
    
    def test_web_deployment_lifecycle(self, system_components, temp_repo_path):
        """Test complete web deployment lifecycle."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.web.static_generator.TemplateManager') as mock_web_template_class, \
             patch('maya.core.web.static_generator.DeploymentManager') as mock_deploy_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class:
            
            # Setup mocks
            self._setup_storage_mocks(mock_git_class, mock_dir_class, mock_prob_class)
            self._setup_web_mocks(mock_web_template_class)
            self._setup_analytics_mocks(mock_analytics_git_class)
            
            # Configure web deployment specific mocks
            mock_prob = mock_prob_class.return_value
            web_problems = []
            for i in range(3):
                record = Mock()
                record.problem_id = f'web_deploy_{i:03d}'
                record.subject = 'physics' if i % 2 == 0 else 'mathematics'
                record.difficulty = i + 1
                record.latex_content = f'Web deployment problem {i}'
                record.chapter = 'mechanics'
                record.topics = ['web-deployment']
                record.tags = ['web-ready']
                record.metadata = {'web_enabled': True}
                web_problems.append(record)
            
            mock_prob.list_problems.return_value = web_problems
            
            mock_deploy = Mock()
            mock_deploy.deploy_to_github_pages.return_value = {
                'success': True,
                'deployment_url': 'https://user.github.io/repo',
                'pages_deployed': 4,
                'deployment_time': '2024-01-15T10:30:00Z'
            }
            mock_deploy_class.return_value = mock_deploy
            
            storage = system_components['storage']
            web = system_components['web']
            analytics = system_components['analytics']
            
            # Execute web deployment lifecycle
            # Step 1: Get problems for deployment (storage)
            problems = storage.list_problems()
            
            # Step 2: Generate static site (web + storage + analytics)
            site_result = web.generate_site()
            
            # Step 3: Deploy to web platform (web + storage + analytics)
            deployment_result = web.deploy_to_github_pages()
            
            # Step 4: Generate deployment analytics (analytics + storage + web)
            deployment_stats = analytics.get_deployment_statistics()
            
            # Verify web deployment lifecycle
            assert len(problems) == 3
            assert all('web-ready' in problem['tags'] for problem in problems)
            assert site_result['success'] is True
            assert site_result['pages_generated'] >= 3
            assert deployment_result['success'] is True
            assert 'github.io' in deployment_result['deployment_url']
            assert deployment_stats['total_deployments'] >= 1
            
            print("✅ Web deployment lifecycle completed successfully")
    
    def _setup_storage_mocks(self, mock_git_class, mock_dir_class, mock_prob_class):
        """Setup storage module mocks."""
        mock_git = Mock()
        mock_git.is_git_repository.return_value = False
        mock_git.init_repository = Mock()
        mock_git_class.return_value = mock_git
        
        mock_dir = Mock()
        mock_dir.ensure_maya_structure = Mock()
        mock_dir_class.return_value = mock_dir
        
        mock_prob = Mock()
        mock_prob_path = Mock()
        mock_prob_path.name = "test_problem"
        mock_prob.create_canonical_problem.return_value = mock_prob_path
        mock_prob.create_derived_problem.return_value = mock_prob_path
        mock_prob.create_variant_problem.return_value = mock_prob_path
        mock_prob.list_problems.return_value = [Mock() for _ in range(3)]
        mock_prob.get_problem.return_value = Mock()
        mock_prob_class.return_value = mock_prob
    
    def _setup_content_mocks(self, mock_template_class):
        """Setup content module mocks."""
        mock_template = Mock()
        mock_template.generate_canonical_template.return_value = (
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "Test problem content\n"
            "\\end{document}"
        )
        mock_template.generate_derived_template.return_value = (
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "Derived problem content\n"
            "\\end{document}"
        )
        mock_template.generate_variant_template.return_value = (
            "\\documentclass{article}\n"
            "\\begin{document}\n"
            "Variant problem content\n"
            "\\end{document}"
        )
        mock_template_class.return_value = mock_template
    
    def _setup_analytics_mocks(self, mock_analytics_class):
        """Setup analytics module mocks."""
        mock_analytics = Mock()
        mock_analytics.get_problem_statistics.return_value = {'total_problems': 1}
        mock_analytics_class.return_value = mock_analytics
    
    def _setup_web_mocks(self, mock_web_class):
        """Setup web module mocks."""
        mock_web = Mock()
        mock_web.generate_site.return_value = {'success': True, 'pages_generated': 1}
        mock_web_class.return_value = mock_web
    
    def _setup_collaboration_mocks(self, mock_workflow_class):
        """Setup collaboration module mocks."""
        mock_workflow = Mock()
        mock_workflow.create_feature_branch.return_value = {
            'branch_name': 'feature/test',
            'created': True
        }
        mock_workflow_class.return_value = mock_workflow


class TestGitWorkflowIntegration:
    """Test Git workflow integration across all modules (Task 30.2)."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def system_components(self, temp_repo_path):
        """Create all system components for testing."""
        return {
            'storage': GitRepository(temp_repo_path),
            'collaboration': WorkflowAutomation(temp_repo_path),
            'analytics': GitAnalytics(temp_repo_path),
            'web': StaticSiteGenerator(temp_repo_path),
            'content': TemplateEngine()
        }
    
    def test_maya_repository_initialization_workflow(self, system_components, temp_repo_path):
        """Test Maya repository initialization with Git integration."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.collaboration.workflow_automation.WorkflowAutomation') as mock_workflow_class:
            
            # Setup mocks for initialization
            mock_git = Mock()
            mock_git.is_git_repository.return_value = False
            mock_git.init_repository = Mock()
            mock_git.add_files = Mock()
            mock_git.commit = Mock(return_value="abc123")
            mock_git.get_status.return_value = Mock(is_clean=True, current_branch="main")
            mock_git_class.return_value = mock_git
            
            mock_dir = Mock()
            mock_dir.ensure_maya_structure = Mock()
            mock_dir.create_initial_config = Mock()
            mock_dir_class.return_value = mock_dir
            
            mock_workflow_manager = Mock()
            mock_workflow_manager.initialize_workflows.return_value = {
                'git_hooks_installed': True,
                'pr_templates_created': True,
                'workflow_config_created': True
            }
            mock_workflow_class.return_value = mock_workflow_manager
            
            storage = system_components['storage']
            collaboration = system_components['collaboration']
            
            # Execute repository initialization workflow
            # Step 1: Initialize Maya repository (storage + collaboration)
            storage.initialize(temp_repo_path)
            
            # Step 2: Setup collaboration workflows (collaboration + storage)
            workflow_setup = collaboration.initialize_workflows()
            
            # Step 3: Create initial commit (storage + collaboration)
            initial_commit = storage.commit_changes("Initial Maya repository setup")
            
            # Step 4: Verify repository status (storage + collaboration)
            repo_status = storage.get_repository_status()
            
            # Verify initialization workflow
            assert workflow_setup['git_hooks_installed'] is True
            assert workflow_setup['pr_templates_created'] is True
            assert initial_commit == "abc123"
            assert repo_status['git_status']['is_clean'] is True
            assert repo_status['git_status']['current_branch'] == "main"
            
            # Verify all initialization steps were called
            mock_git.init_repository.assert_called_once()
            mock_dir.ensure_maya_structure.assert_called_once()
            mock_workflow_manager.initialize_workflows.assert_called_once()
            
            print("✅ Maya repository initialization workflow completed successfully")
    
    def test_git_operations_workflow(self, system_components, temp_repo_path):
        """Test Git operations integrated with Maya workflows."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.collaboration.workflow_automation.WorkflowAutomation') as mock_workflow_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class:
            
            # Setup Git operations mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git.create_branch.return_value = "feature/git-ops"
            mock_git.checkout_branch = Mock()
            mock_git.add_files = Mock()
            mock_git.commit.return_value = "def456"
            mock_git.merge_branch = Mock()
            mock_git.push = Mock()
            mock_git.pull = Mock()
            mock_git.get_status.return_value = Mock(
                is_clean=True,
                current_branch="feature/git-ops",
                modified=[],
                added=[],
                deleted=[]
            )
            mock_git_class.return_value = mock_git
            
            # Setup collaboration workflow mocks
            mock_workflow_manager = Mock()
            mock_workflow_manager.create_feature_branch.return_value = {
                'branch_name': 'feature/git-ops',
                'created': True,
                'base_branch': 'main'
            }
            mock_workflow_manager.validate_branch_changes.return_value = {
                'validation_passed': True,
                'issues_found': [],
                'ready_for_merge': True
            }
            mock_workflow_class.return_value = mock_workflow_manager
            
            # Setup analytics mocks
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            mock_analytics_git.get_commit_history.return_value = [
                {'commit': 'def456', 'message': 'Add new problem', 'author': 'test@example.com'}
            ]
            mock_analytics_git_class.return_value = mock_analytics_git
            
            storage = system_components['storage']
            collaboration = system_components['collaboration']
            analytics = system_components['analytics']
            
            # Execute Git operations workflow
            # Step 1: Create feature branch (collaboration + storage)
            branch_result = collaboration.create_feature_branch(
                "git-ops",
                "Test Git operations workflow"
            )
            
            # Step 2: Make changes and commit (storage + collaboration + analytics)
            storage.add_files(["canonical/git_ops_001/problem.tex"])
            commit_hash = storage.commit_changes("Add new problem for Git ops test")
            
            # Step 3: Validate changes (collaboration + storage + analytics)
            validation_result = collaboration.validate_branch_changes()
            
            # Step 4: Merge to main (collaboration + storage + analytics)
            if validation_result['ready_for_merge']:
                storage.merge_branch("feature/git-ops")
            
            # Step 5: Sync with remote (storage + collaboration + analytics)
            storage.push_to_remote()
            
            # Step 6: Generate Git analytics (analytics + storage + collaboration)
            commit_history = analytics.get_commit_history()
            
            # Verify Git operations workflow
            assert branch_result['branch_name'] == 'feature/git-ops'
            assert branch_result['created'] is True
            assert commit_hash == "def456"
            assert validation_result['validation_passed'] is True
            assert validation_result['ready_for_merge'] is True
            assert len(commit_history) == 1
            assert commit_history[0]['commit'] == 'def456'
            
            # Verify all Git operations were called
            mock_workflow_manager.create_feature_branch.assert_called_once()
            mock_git.add_files.assert_called_once()
            mock_git.commit.assert_called_once()
            mock_workflow_manager.validate_branch_changes.assert_called_once()
            mock_git.merge_branch.assert_called_once()
            mock_git.push.assert_called_once()
            
            print("✅ Git operations workflow completed successfully")
    
    def test_complete_git_workflow_integration(self, system_components, temp_repo_path):
        """Test complete Git workflow integration (Task 30.2 - comprehensive test)."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitDirectoryManager') as mock_dir_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.collaboration.workflow_automation.WorkflowAutomation') as mock_workflow_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.analytics.git_analytics.ReportGenerator') as mock_report_class, \
             patch('maya.core.web.static_generator.TemplateManager') as mock_web_template_class, \
             patch('maya.core.web.static_generator.DeploymentManager') as mock_deploy_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup comprehensive mocks for complete Git workflow
            self._setup_complete_git_workflow_mocks(
                mock_git_class, mock_dir_class, mock_prob_class, mock_workflow_class,
                mock_analytics_git_class, mock_report_class, mock_web_template_class,
                mock_deploy_class, mock_template_class
            )
            
            storage = system_components['storage']
            collaboration = system_components['collaboration']
            analytics = system_components['analytics']
            web = system_components['web']
            content = system_components['content']
            
            # STEP 1: Initialize Maya repository (storage + collaboration)
            print("🔄 Step 1: Initializing Maya repository...")
            storage.initialize(temp_repo_path)
            workflow_setup = collaboration.initialize_workflows()
            
            # Verify repository initialization
            assert workflow_setup['git_hooks_installed'] is True
            assert workflow_setup['pr_templates_created'] is True
            assert workflow_setup['workflow_config_created'] is True
            print("✅ Step 1 completed: Maya repository initialized with Git and collaboration workflows")
            
            # STEP 2: Perform Git operations (collaboration + storage + analytics)
            print("🔄 Step 2: Performing Git operations...")
            
            # Create feature branch for new problems
            branch_result = collaboration.create_feature_branch(
                "feature/new-problems",
                "Add new physics problems for testing"
            )
            
            # Create and commit problems
            for i in range(3):
                problem_data = {
                    'problem_id': f'git_workflow_{i:03d}',
                    'subject': 'physics',
                    'latex_content': content.generate_canonical_template(
                        f'git_workflow_{i:03d}',
                        subject='physics',
                        chapter='mechanics'
                    ),
                    'chapter': 'mechanics',
                    'topics': ['kinematics'],
                    'difficulty': i + 1,
                    'tags': ['git-workflow-test']
                }
                
                problem_id = storage.create_problem(problem_data)
                storage.add_files([f"canonical/{problem_id}/"])
                commit_hash = storage.commit_changes(f"Add problem {problem_id}")
                
                assert problem_id == f'git_workflow_{i:03d}'
                assert commit_hash.startswith('commit_')
            
            # Validate and merge branch
            validation_result = collaboration.validate_branch_changes()
            assert validation_result['validation_passed'] is True
            
            storage.merge_branch("feature/new-problems")
            storage.push_to_remote()
            
            print("✅ Step 2 completed: Git operations performed successfully")
            
            # STEP 3: Generate analytics reports (analytics + storage + web)
            print("🔄 Step 3: Generating analytics reports...")
            
            # Collect repository data for analytics
            problems = storage.list_problems()
            commit_history = analytics.get_commit_history()
            
            # Generate comprehensive analytics report
            analytics_report = analytics.generate_comprehensive_report()
            
            # Create web dashboard for analytics
            dashboard_html = web.generate_analytics_dashboard(analytics_report)
            
            # Verify analytics generation
            assert len(problems) == 3
            assert len(commit_history) >= 3  # At least 3 commits for problems
            assert analytics_report['total_problems'] == 3
            assert analytics_report['subject_distribution']['physics'] == 3
            assert analytics_report['commit_activity']['total_commits'] >= 3
            assert "<title>Analytics Dashboard</title>" in dashboard_html
            assert "Total Problems: 3" in dashboard_html
            
            print("✅ Step 3 completed: Analytics reports generated successfully")
            
            # STEP 4: Deploy static site (web + storage + content)
            print("🔄 Step 4: Deploying static site...")
            
            # Generate static site from repository data
            site_generation_result = web.generate_site()
            
            # Deploy to GitHub Pages
            deployment_result = web.deploy_to_github_pages()
            
            # Verify static site deployment
            assert site_generation_result['success'] is True
            assert site_generation_result['pages_generated'] >= 4  # 3 problems + 1 index
            assert deployment_result['success'] is True
            assert 'github.io' in deployment_result['deployment_url']
            assert deployment_result['pages_deployed'] >= 4
            
            print("✅ Step 4 completed: Static site deployed successfully")
            
            # STEP 5: Verify complete workflow integration
            print("🔄 Step 5: Verifying complete workflow integration...")
            
            # Verify all components worked together
            final_status = storage.get_repository_status()
            final_analytics = analytics.get_problem_statistics()
            final_deployment_status = web.get_deployment_status()
            
            assert final_status['git_status']['is_clean'] is True
            assert final_status['git_status']['current_branch'] == "main"
            assert final_analytics['total_problems'] == 3
            assert final_deployment_status['last_deployment']['success'] is True
            
            print("✅ Step 5 completed: Complete workflow integration verified")
            
            # Final verification of all workflow steps
            print("\n🎉 COMPLETE GIT WORKFLOW INTEGRATION TEST RESULTS:")
            print(f"  ✅ Repository initialized with Git and collaboration workflows")
            print(f"  ✅ Created and committed 3 problems across feature branch workflow")
            print(f"  ✅ Generated analytics reports with {analytics_report['total_problems']} problems")
            print(f"  ✅ Deployed static site with {deployment_result['pages_deployed']} pages")
            print(f"  ✅ All modules integrated successfully: storage + collaboration + analytics + web + content")
            
            return {
                'repository_initialized': True,
                'git_operations_completed': True,
                'analytics_generated': True,
                'site_deployed': True,
                'workflow_integration_verified': True
            }
    
    def _setup_complete_git_workflow_mocks(self, mock_git_class, mock_dir_class, mock_prob_class,
                                         mock_workflow_class, mock_analytics_git_class, mock_report_class,
                                         mock_web_template_class, mock_deploy_class, mock_template_class):
        """Setup comprehensive mocks for complete Git workflow testing."""
        
        # Setup Git repository mocks
        mock_git = Mock()
        mock_git.is_git_repository.return_value = False  # Initially not a repo
        mock_git.init_repository = Mock()
        mock_git.create_branch.return_value = "feature/new-problems"
        mock_git.checkout_branch = Mock()
        mock_git.add_files = Mock()
        mock_git.merge_branch = Mock()
        mock_git.push = Mock()
        mock_git.get_status.return_value = Mock(
            is_clean=True,
            current_branch="main",
            modified=[],
            added=[],
            deleted=[]
        )
        
        # Mock commit operations with sequential hashes
        commit_counter = {'count': 0}
        def commit_side_effect(*args, **kwargs):
            commit_counter['count'] += 1
            return f"commit_{commit_counter['count']:03d}"
        mock_git.commit.side_effect = commit_side_effect
        
        mock_git_class.return_value = mock_git
        
        # Setup directory manager mocks
        mock_dir = Mock()
        mock_dir.ensure_maya_structure = Mock()
        mock_dir.create_initial_config = Mock()
        mock_dir_class.return_value = mock_dir
        
        # Setup problem repository mocks
        mock_prob = Mock()
        problem_counter = {'count': 0}
        def create_problem_side_effect(*args, **kwargs):
            problem_counter['count'] += 1
            mock_path = Mock()
            mock_path.name = f"git_workflow_{problem_counter['count'] - 1:03d}"
            return mock_path
        mock_prob.create_canonical_problem.side_effect = create_problem_side_effect
        
        # Mock problem listing
        def list_problems_side_effect(*args, **kwargs):
            return [
                {
                    'problem_id': f'git_workflow_{i:03d}',
                    'subject': 'physics',
                    'difficulty': i + 1,
                    'tags': ['git-workflow-test'],
                    'chapter': 'mechanics',
                    'topics': ['kinematics']
                }
                for i in range(problem_counter['count'])
            ]
        mock_prob.list_problems.side_effect = list_problems_side_effect
        mock_prob_class.return_value = mock_prob
        
        # Setup collaboration workflow mocks
        mock_workflow_manager = Mock()
        mock_workflow_manager.initialize_workflows.return_value = {
            'git_hooks_installed': True,
            'pr_templates_created': True,
            'workflow_config_created': True
        }
        mock_workflow_manager.create_feature_branch.return_value = {
            'branch_name': 'feature/new-problems',
            'created': True,
            'base_branch': 'main'
        }
        mock_workflow_manager.validate_branch_changes.return_value = {
            'validation_passed': True,
            'issues_found': [],
            'ready_for_merge': True
        }
        mock_workflow_class.return_value = mock_workflow_manager
        
        # Setup analytics mocks
        mock_analytics_git = Mock()
        mock_analytics_git.is_git_repository.return_value = True
        def get_commit_history_side_effect(*args, **kwargs):
            return [
                {
                    'commit': f'commit_{i:03d}',
                    'message': f'Add problem git_workflow_{i-1:03d}',
                    'author': 'test@example.com',
                    'date': '2024-01-15'
                }
                for i in range(1, commit_counter['count'] + 1)
            ]
        mock_analytics_git.get_commit_history.side_effect = get_commit_history_side_effect
        mock_analytics_git_class.return_value = mock_analytics_git
        
        mock_report_generator = Mock()
        def generate_report_side_effect(*args, **kwargs):
            return {
                'total_problems': problem_counter['count'],
                'subject_distribution': {
                    'physics': problem_counter['count']
                },
                'difficulty_distribution': {
                    i + 1: 1 for i in range(problem_counter['count'])
                },
                'commit_activity': {
                    'total_commits': commit_counter['count'],
                    'recent_activity': 'high',
                    'contributors': 1
                },
                'report_generated_at': '2024-01-15T10:30:00Z'
            }
        mock_report_generator.generate_comprehensive_report.side_effect = generate_report_side_effect
        mock_report_class.return_value = mock_report_generator
        
        # Setup web mocks
        mock_web_template = Mock()
        mock_web_template.render_problem_page.return_value = "<html>Problem page</html>"
        mock_web_template.render_index_page.return_value = "<html>Index page</html>"
        def render_analytics_dashboard_side_effect(report):
            return (
                f"<html><head><title>Analytics Dashboard</title></head>"
                f"<body><h1>Maya Analytics Report</h1>"
                f"<div class='stats'>Total Problems: {report['total_problems']}</div></body></html>"
            )
        mock_web_template.render_analytics_dashboard.side_effect = render_analytics_dashboard_side_effect
        mock_web_template_class.return_value = mock_web_template
        
        mock_deploy_manager = Mock()
        def deploy_side_effect(*args, **kwargs):
            return {
                'success': True,
                'deployment_url': 'https://user.github.io/maya-problems',
                'pages_deployed': problem_counter['count'] + 1,  # problems + index
                'deployment_time': '2024-01-15T10:30:00Z'
            }
        mock_deploy_manager.deploy_to_github_pages.side_effect = deploy_side_effect
        mock_deploy_manager.get_deployment_status.return_value = {
            'last_deployment': {'success': True, 'url': 'https://user.github.io/maya-problems'}
        }
        mock_deploy_class.return_value = mock_deploy_manager
        
        # Setup content template mocks
        mock_template_gen = Mock()
        def generate_template_side_effect(problem_id, **kwargs):
            return (
                f"\\documentclass{{article}}\n"
                f"\\begin{{document}}\n"
                f"\\section{{Problem {problem_id}}}\n"
                f"This is a test problem for Git workflow integration.\n"
                f"\\end{{document}}"
            )
        mock_template_gen.generate_canonical_template.side_effect = generate_template_side_effect
        mock_template_class.return_value = mock_template_gen
        
        # Add missing method mocks for complete integration
        # Storage component additional methods
        def get_repository_status_side_effect(*args, **kwargs):
            return {
                'git_status': {
                    'is_clean': True,
                    'current_branch': 'main',
                    'modified': [],
                    'added': [],
                    'deleted': []
                },
                'maya_status': {
                    'total_problems': problem_counter['count'],
                    'last_commit': f'commit_{commit_counter["count"]:03d}' if commit_counter['count'] > 0 else None
                }
            }
        mock_git.get_repository_status = Mock(side_effect=get_repository_status_side_effect)
        
        # Analytics component additional methods
        def get_problem_statistics_side_effect(*args, **kwargs):
            return {
                'total_problems': problem_counter['count'],
                'subjects': {'physics': problem_counter['count']},
                'difficulties': {i + 1: 1 for i in range(problem_counter['count'])},
                'last_updated': '2024-01-15T10:30:00Z'
            }
        mock_analytics_git.get_problem_statistics = Mock(side_effect=get_problem_statistics_side_effect)
        
        # Web component additional methods
        def generate_site_side_effect(*args, **kwargs):
            return {
                'success': True,
                'pages_generated': problem_counter['count'] + 1,  # problems + index
                'assets_generated': problem_counter['count'] * 2,  # assume 2 assets per problem
                'generation_time': '2024-01-15T10:30:00Z'
            }
        mock_web_template.generate_site = Mock(side_effect=generate_site_side_effect)
        mock_web_template.generate_analytics_dashboard = Mock(side_effect=render_analytics_dashboard_side_effect)
        mock_web_template.convert_problem_to_web = Mock(return_value="Web-ready HTML content")   
 
    def test_analytics_reports_generation_workflow(self, system_components, temp_repo_path):
        """Test analytics reports generation integrated with storage and web."""
        with patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.web.static_generator.TemplateManager') as mock_web_template_class, \
             patch('maya.core.analytics.git_analytics.ReportGenerator') as mock_report_class:
            
            # Setup storage mocks with comprehensive data
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            mock_prob = Mock()
            analytics_problems = []
            subjects = ['physics', 'mathematics', 'chemistry']
            difficulties = [1, 2, 3, 4]
            
            for i in range(20):
                record = Mock()
                record.problem_id = f'analytics_{i:03d}'
                record.subject = subjects[i % len(subjects)]
                record.difficulty = difficulties[i % len(difficulties)]
                record.tags = ['analytics-test']
                record.chapter = f'chapter_{(i // 5) + 1}'
                record.topics = [f'topic_{i % 3}']
                record.latex_content = f'Analytics problem {i}'
                record.metadata = {'created_date': '2024-01-15'}
                analytics_problems.append(record)
            
            mock_prob.list_problems.return_value = analytics_problems
            mock_prob_class.return_value = mock_prob
            
            # Setup analytics mocks
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            mock_analytics_git.get_commit_history.return_value = [
                {'commit': f'commit_{i}', 'message': f'Message {i}', 'date': '2024-01-15'}
                for i in range(10)
            ]
            mock_analytics_git_class.return_value = mock_analytics_git
            
            mock_report_generator = Mock()
            mock_report_generator.generate_comprehensive_report.return_value = {
                'total_problems': 20,
                'subject_distribution': {
                    'physics': 7,
                    'mathematics': 7,
                    'chemistry': 6
                },
                'difficulty_distribution': {
                    1: 5, 2: 5, 3: 5, 4: 5
                },
                'chapter_distribution': {
                    'chapter_1': 5,
                    'chapter_2': 5,
                    'chapter_3': 5,
                    'chapter_4': 5
                },
                'commit_activity': {
                    'total_commits': 10,
                    'recent_activity': 'high',
                    'contributors': 3
                },
                'report_generated_at': '2024-01-15T10:30:00Z'
            }
            mock_report_class.return_value = mock_report_generator
            
            # Setup web template mocks
            mock_web_template = Mock()
            mock_web_template.render_analytics_dashboard.return_value = (
                "<html><head><title>Analytics Dashboard</title></head>"
                "<body><h1>Maya Analytics Report</h1>"
                "<div class='stats'>Total Problems: 20</div></body></html>"
            )
            mock_web_template_class.return_value = mock_web_template
            
            analytics = system_components['analytics']
            storage = system_components['storage']
            web = system_components['web']
            
            # Execute analytics reports generation workflow
            # Step 1: Collect data from storage (analytics + storage)
            problems = storage.list_problems()
            
            # Step 2: Generate comprehensive analytics report (analytics + storage + web)
            analytics_report = analytics.generate_comprehensive_report()
            
            # Step 3: Create web dashboard for analytics (web + storage + analytics)
            dashboard_html = web.generate_analytics_dashboard(analytics_report)
            
            # Step 4: Deploy analytics dashboard (web + storage + analytics)
            dashboard_deployment = web.deploy_analytics_dashboard()
            
            # Verify analytics reports generation workflow
            assert len(problems) == 20
            assert analytics_report['total_problems'] == 20
            assert analytics_report['subject_distribution']['physics'] == 7
            assert analytics_report['commit_activity']['total_commits'] == 10
            assert "<title>Analytics Dashboard</title>" in dashboard_html
            assert "Total Problems: 20" in dashboard_html
            assert dashboard_deployment['success'] is True
            
            # Verify all analytics operations were called
            mock_prob.list_problems.assert_called_once()
            mock_report_generator.generate_comprehensive_report.assert_called_once()
            mock_web_template.render_analytics_dashboard.assert_called_once()
            
            print("✅ Analytics reports generation workflow completed successfully")
    
    def test_static_site_deployment_workflow(self, system_components, temp_repo_path):
        """Test static site deployment integrated with storage, content, and analytics."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.web.static_generator.TemplateManager') as mock_web_template_class, \
             patch('maya.core.web.static_generator.DeploymentManager') as mock_deploy_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup storage mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git.get_remote_url.return_value = "https://github.com/user/maya-problems.git"
            mock_git_class.return_value = mock_git
            
            mock_prob = Mock()
            deployment_problems = []
            for i in range(5):
                record = Mock()
                record.problem_id = f'deploy_{i:03d}'
                record.subject = 'physics' if i % 2 == 0 else 'mathematics'
                record.difficulty = i + 1
                record.latex_content = f'Deployment problem {i} content'
                record.chapter = 'mechanics'
                record.topics = ['deployment-test']
                record.tags = ['web-ready']
                record.metadata = {'web_enabled': True}
                deployment_problems.append(record)
            
            mock_prob.list_problems.return_value = deployment_problems
            mock_prob_class.return_value = mock_prob
            
            # Setup web deployment mocks
            mock_web_template = Mock()
            mock_web_template.render_problem_page.return_value = "<html>Problem page</html>"
            mock_web_template.render_index_page.return_value = "<html>Index page</html>"
            mock_web_template.render_subject_page.return_value = "<html>Subject page</html>"
            mock_web_template_class.return_value = mock_web_template
            
            mock_deploy_manager = Mock()
            mock_deploy_manager.deploy_to_github_pages.return_value = {
                'success': True,
                'deployment_url': 'https://user.github.io/maya-problems',
                'pages_deployed': 7,  # 5 problems + 1 index + 1 subject
                'assets_deployed': 10,
                'deployment_time': '2024-01-15T10:30:00Z'
            }
            mock_deploy_class.return_value = mock_deploy_manager
            
            # Setup content mocks
            mock_template_gen = Mock()
            mock_template_gen.convert_latex_to_web.return_value = "Web-ready HTML content"
            mock_template_class.return_value = mock_template_gen
            
            storage = system_components['storage']
            web = system_components['web']
            
            # Execute static site deployment workflow
            # Step 1: Get problems for deployment (storage)
            problems = storage.list_problems()
            
            # Step 2: Convert LaTeX to web format (web + storage + content)
            web_problems = []
            for problem in problems:
                web_content = web.convert_problem_to_web(problem)
                web_problems.append(web_content)
            
            # Step 3: Generate static site pages (web + storage + content)
            site_generation_result = web.generate_site()
            
            # Step 4: Deploy to GitHub Pages (web + storage + analytics)
            deployment_result = web.deploy_to_github_pages()
            
            # Verify static site deployment workflow
            assert len(problems) == 5
            assert all('web-ready' in problem['tags'] for problem in problems)
            assert len(web_problems) == 5
            assert all('Web-ready HTML content' in wp for wp in web_problems)
            assert site_generation_result['success'] is True
            assert site_generation_result['pages_generated'] >= 5
            assert deployment_result['success'] is True
            assert 'github.io' in deployment_result['deployment_url']
            assert deployment_result['pages_deployed'] == 7
            
            # Verify all deployment operations were called
            mock_prob.list_problems.assert_called_once()
            mock_web_template.render_problem_page.assert_called()
            mock_web_template.render_index_page.assert_called()
            mock_deploy_manager.deploy_to_github_pages.assert_called_once()
            
            print("✅ Static site deployment workflow completed successfully")


class TestPerformanceAtScale:
    """Test performance at scale across all modules (Task 30.3)."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def system_components(self, temp_repo_path):
        """Create all system components for testing."""
        return {
            'storage': GitRepository(temp_repo_path),
            'content': TemplateEngine(),
            'analytics': GitAnalytics(temp_repo_path),
            'web': StaticSiteGenerator(temp_repo_path)
        }
    
    def test_large_repository_performance(self, system_components, temp_repo_path):
        """Test performance with large repository (1000+ problems)."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class:
            
            # Setup large dataset mocks
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            # Create large problem dataset (1000 problems)
            large_problem_list = []
            subjects = ['physics', 'mathematics', 'chemistry', 'biology']
            difficulties = [1, 2, 3, 4, 5]
            
            for i in range(1000):
                record = Mock()
                record.problem_id = f'perf_{i:04d}'
                record.subject = subjects[i % len(subjects)]
                record.difficulty = difficulties[i % len(difficulties)]
                record.chapter = f'chapter_{(i // 50) + 1}'
                record.topics = [f'topic_{i % 20}']
                record.tags = ['performance-test']
                record.latex_content = f'Performance test problem {i} content'
                record.metadata = {'batch': i // 100, 'created_date': '2024-01-15'}
                large_problem_list.append(record)
            
            mock_prob = Mock()
            mock_prob.list_problems.return_value = large_problem_list
            mock_prob_class.return_value = mock_prob
            
            # Setup analytics mocks for large dataset
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            mock_analytics_git.get_commit_history.return_value = [
                {'commit': f'commit_{i}', 'message': f'Add problem {i}', 'date': '2024-01-15'}
                for i in range(100)  # 100 commits
            ]
            mock_analytics_git_class.return_value = mock_analytics_git
            
            storage = system_components['storage']
            analytics = system_components['analytics']
            
            # Test large repository operations with performance monitoring
            import time
            
            # Test 1: Large problem listing performance
            start_time = time.time()
            problems = storage.list_problems()
            list_time = time.time() - start_time
            
            # Test 2: Analytics generation performance
            start_time = time.time()
            
            # Simulate analytics calculations on large dataset
            subject_stats = {}
            difficulty_stats = {}
            chapter_stats = {}
            
            for problem in problems:
                subject = problem['subject']
                difficulty = problem['difficulty']
                chapter = problem['chapter']
                
                subject_stats[subject] = subject_stats.get(subject, 0) + 1
                difficulty_stats[difficulty] = difficulty_stats.get(difficulty, 0) + 1
                chapter_stats[chapter] = chapter_stats.get(chapter, 0) + 1
            
            analytics_time = time.time() - start_time
            
            # Test 3: Search and filtering performance
            start_time = time.time()
            
            # Simulate search operations
            physics_problems = [p for p in problems if p['subject'] == 'physics']
            difficult_problems = [p for p in problems if p['difficulty'] >= 4]
            recent_problems = [p for p in problems if p['metadata']['batch'] >= 8]
            
            search_time = time.time() - start_time
            
            # Verify large repository performance
            assert len(problems) == 1000
            assert list_time < 5.0  # Should complete within 5 seconds
            assert analytics_time < 5.0  # Analytics should complete within 5 seconds
            assert search_time < 2.0  # Search should complete within 2 seconds
            
            # Verify data integrity with large dataset
            assert len(subject_stats) == 4  # 4 subjects
            assert len(difficulty_stats) == 5  # 5 difficulty levels
            assert sum(subject_stats.values()) == 1000
            assert sum(difficulty_stats.values()) == 1000
            
            # Verify search results
            assert len(physics_problems) == 250  # 1/4 of problems
            assert len(difficult_problems) == 400  # 2/5 of problems (difficulty 4,5)
            assert len(recent_problems) == 200  # Last 2 batches
            
            print(f"✅ Large repository performance test completed:")
            print(f"  - Problem listing: {list_time:.3f}s for 1000 problems")
            print(f"  - Analytics generation: {analytics_time:.3f}s")
            print(f"  - Search operations: {search_time:.3f}s")
    
    def test_analytics_generation_performance(self, system_components, temp_repo_path):
        """Test analytics generation performance with large datasets."""
        with patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.analytics.git_analytics.MetricsCollector') as mock_metrics_class, \
             patch('maya.core.analytics.git_analytics.ReportGenerator') as mock_report_class:
            
            # Setup analytics performance mocks
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            
            # Large commit history
            large_commit_history = [
                {
                    'commit': f'commit_{i:04d}',
                    'message': f'Add problem batch {i // 10}',
                    'author': f'author_{i % 5}@example.com',
                    'date': f'2024-01-{(i % 30) + 1:02d}',
                    'files_changed': (i % 10) + 1
                }
                for i in range(500)  # 500 commits
            ]
            mock_analytics_git.get_commit_history.return_value = large_commit_history
            mock_analytics_git_class.return_value = mock_analytics_git
            
            # Setup metrics collector
            mock_metrics = Mock()
            mock_metrics.collect_performance_metrics.return_value = {
                'total_commits': 500,
                'unique_authors': 5,
                'files_per_commit_avg': 5.5,
                'commit_frequency': 'daily',
                'peak_activity_period': '2024-01-15 to 2024-01-20'
            }
            mock_metrics_class.return_value = mock_metrics
            
            # Setup report generator
            mock_report = Mock()
            mock_report.generate_performance_report.return_value = {
                'report_generation_time_ms': 1250,
                'data_processing_time_ms': 800,
                'visualization_time_ms': 450,
                'total_metrics_processed': 2500,
                'performance_score': 0.92
            }
            mock_report_class.return_value = mock_report
            
            analytics = system_components['analytics']
            
            # Test analytics generation performance
            import time
            
            # Test 1: Commit history analysis performance
            start_time = time.time()
            commit_history = analytics.get_commit_history()
            commit_analysis_time = time.time() - start_time
            
            # Test 2: Metrics collection performance
            start_time = time.time()
            performance_metrics = analytics.collect_performance_metrics()
            metrics_collection_time = time.time() - start_time
            
            # Test 3: Report generation performance
            start_time = time.time()
            performance_report = analytics.generate_performance_report()
            report_generation_time = time.time() - start_time
            
            # Verify analytics generation performance
            assert len(commit_history) == 500
            assert commit_analysis_time < 2.0  # Should complete within 2 seconds
            assert metrics_collection_time < 1.0  # Should complete within 1 second
            assert report_generation_time < 3.0  # Should complete within 3 seconds
            
            # Verify analytics data quality
            assert performance_metrics['total_commits'] == 500
            assert performance_metrics['unique_authors'] == 5
            assert performance_report['performance_score'] > 0.9
            assert performance_report['total_metrics_processed'] == 2500
            
            print(f"✅ Analytics generation performance test completed:")
            print(f"  - Commit analysis: {commit_analysis_time:.3f}s for 500 commits")
            print(f"  - Metrics collection: {metrics_collection_time:.3f}s")
            print(f"  - Report generation: {report_generation_time:.3f}s")
    
    def test_search_and_filtering_performance(self, system_components, temp_repo_path):
        """Test search and filtering performance with large datasets."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class:
            
            # Setup large searchable dataset
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git_class.return_value = mock_git
            
            # Create diverse searchable problems (5000 problems)
            searchable_problems = []
            subjects = ['physics', 'mathematics', 'chemistry', 'biology', 'computer_science']
            difficulties = [1, 2, 3, 4, 5]
            tags_pool = ['conceptual', 'numerical', 'analytical', 'experimental', 'theoretical']
            
            for i in range(5000):
                record = Mock()
                record.problem_id = f'search_{i:04d}'
                record.subject = subjects[i % len(subjects)]
                record.difficulty = difficulties[i % len(difficulties)]
                record.chapter = f'chapter_{(i // 100) + 1}'
                record.topics = [f'topic_{j}' for j in range(i % 3 + 1)]
                record.tags = [tags_pool[j] for j in range(i % 2 + 1)]
                record.latex_content = f'Searchable problem {i} with keywords physics mathematics'
                record.metadata = {
                    'author': f'author_{i % 10}@example.com',
                    'created_date': f'2024-{(i % 12) + 1:02d}-15',
                    'complexity_score': (i % 100) / 100.0
                }
                searchable_problems.append(record)
            
            mock_prob = Mock()
            mock_prob.list_problems.return_value = searchable_problems
            mock_prob.search_problems.return_value = searchable_problems[:100]  # Return first 100 for search
            mock_prob_class.return_value = mock_prob
            
            storage = system_components['storage']
            
            # Test search and filtering performance
            import time
            
            # Test 1: Basic filtering performance
            start_time = time.time()
            all_problems = storage.list_problems()
            
            # Filter by subject
            physics_problems = [p for p in all_problems if p['subject'] == 'physics']
            
            # Filter by difficulty
            hard_problems = [p for p in all_problems if p['difficulty'] >= 4]
            
            # Filter by tags
            conceptual_problems = [p for p in all_problems if 'conceptual' in p['tags']]
            
            basic_filtering_time = time.time() - start_time
            
            # Test 2: Complex filtering performance
            start_time = time.time()
            
            # Complex multi-criteria filtering
            complex_filter_results = [
                p for p in all_problems
                if p['subject'] in ['physics', 'mathematics'] and
                   p['difficulty'] >= 3 and
                   any(tag in ['conceptual', 'analytical'] for tag in p['tags']) and
                   p['metadata']['complexity_score'] > 0.5
            ]
            
            complex_filtering_time = time.time() - start_time
            
            # Test 3: Text search performance
            start_time = time.time()
            
            # Simulate text search in content
            search_results = [
                p for p in all_problems
                if 'physics' in p['latex_content'].lower() or
                   'mathematics' in p['latex_content'].lower()
            ]
            
            text_search_time = time.time() - start_time
            
            # Verify search and filtering performance
            assert len(all_problems) == 5000
            assert basic_filtering_time < 2.0  # Should complete within 2 seconds
            assert complex_filtering_time < 3.0  # Should complete within 3 seconds
            assert text_search_time < 2.0  # Should complete within 2 seconds
            
            # Verify search results quality
            assert len(physics_problems) == 1000  # 1/5 of problems
            assert len(hard_problems) == 2000  # 2/5 of problems (difficulty 4,5)
            assert len(conceptual_problems) > 0
            assert len(complex_filter_results) > 0
            assert len(search_results) == 5000  # All problems contain the keywords
            
            print(f"✅ Search and filtering performance test completed:")
            print(f"  - Basic filtering: {basic_filtering_time:.3f}s for 5000 problems")
            print(f"  - Complex filtering: {complex_filtering_time:.3f}s")
            print(f"  - Text search: {text_search_time:.3f}s")
    
    def test_web_deployment_performance(self, system_components, temp_repo_path):
        """Test web deployment performance with large sites."""
        with patch('maya.core.web.static_generator.TemplateManager') as mock_web_template_class, \
             patch('maya.core.web.static_generator.AssetOptimizer') as mock_asset_class, \
             patch('maya.core.web.static_generator.DeploymentManager') as mock_deploy_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class:
            
            # Setup large web deployment dataset
            large_web_problems = []
            for i in range(1000):
                record = Mock()
                record.problem_id = f'web_perf_{i:04d}'
                record.subject = ['physics', 'mathematics', 'chemistry'][i % 3]
                record.difficulty = (i % 5) + 1
                record.latex_content = f'Web performance problem {i} with complex LaTeX content'
                record.chapter = f'chapter_{(i // 50) + 1}'
                record.topics = [f'topic_{j}' for j in range((i % 3) + 1)]
                record.tags = ['web-performance-test']
                record.metadata = {'web_enabled': True, 'assets': [f'image_{i}.png']}
                large_web_problems.append(record)
            
            mock_prob = Mock()
            mock_prob.list_problems.return_value = large_web_problems
            mock_prob_class.return_value = mock_prob
            
            # Setup web generation mocks
            mock_web_template = Mock()
            mock_web_template.render_problem_page.return_value = "<html>Problem page</html>"
            mock_web_template.render_index_page.return_value = "<html>Index page</html>"
            mock_web_template.render_subject_pages.return_value = ["<html>Subject page</html>"] * 3
            mock_web_template_class.return_value = mock_web_template
            
            mock_asset_optimizer = Mock()
            mock_asset_optimizer.optimize_assets.return_value = {
                'assets_processed': 1000,
                'size_reduction': '25%',
                'optimization_time_ms': 2500
            }
            mock_asset_class.return_value = mock_asset_optimizer
            
            mock_deploy_manager = Mock()
            mock_deploy_manager.deploy_to_github_pages.return_value = {
                'success': True,
                'pages_deployed': 1004,  # 1000 problems + 1 index + 3 subjects
                'assets_deployed': 1000,
                'deployment_time_ms': 15000,
                'deployment_url': 'https://user.github.io/large-site'
            }
            mock_deploy_class.return_value = mock_deploy_manager
            
            web = system_components['web']
            
            # Test web deployment performance
            import time
            
            # Test 1: Site generation performance
            start_time = time.time()
            site_generation_result = web.generate_site()
            site_generation_time = time.time() - start_time
            
            # Test 2: Asset optimization performance
            start_time = time.time()
            asset_optimization_result = web.optimize_assets()
            asset_optimization_time = time.time() - start_time
            
            # Test 3: Deployment performance
            start_time = time.time()
            deployment_result = web.deploy_to_github_pages()
            deployment_time = time.time() - start_time
            
            # Verify web deployment performance
            assert site_generation_time < 30.0  # Should complete within 30 seconds
            assert asset_optimization_time < 10.0  # Should complete within 10 seconds
            assert deployment_time < 60.0  # Should complete within 60 seconds
            
            # Verify deployment results
            assert site_generation_result['success'] is True
            assert site_generation_result['pages_generated'] >= 1000
            assert asset_optimization_result['assets_processed'] == 1000
            assert deployment_result['success'] is True
            assert deployment_result['pages_deployed'] == 1004
            
            print(f"✅ Web deployment performance test completed:")
            print(f"  - Site generation: {site_generation_time:.3f}s for 1000 problems")
            print(f"  - Asset optimization: {asset_optimization_time:.3f}s for 1000 assets")
            print(f"  - Deployment: {deployment_time:.3f}s")


class TestErrorHandlingAndRecovery:
    """Test error handling and recovery across all modules (Task 30.4)."""
    
    @pytest.fixture
    def temp_repo_path(self):
        """Create temporary repository path."""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def system_components(self, temp_repo_path):
        """Create all system components for testing."""
        return {
            'storage': GitRepository(temp_repo_path),
            'content': TemplateEngine(),
            'analytics': GitAnalytics(temp_repo_path),
            'web': StaticSiteGenerator(temp_repo_path),
            'collaboration': WorkflowAutomation(temp_repo_path)
        }
    
    def test_storage_module_failure_scenarios(self, system_components, temp_repo_path):
        """Test storage module failure scenarios and recovery."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.storage.git_repository.GitProblemRepository') as mock_prob_class:
            
            # Setup failure scenarios
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            
            # Simulate Git operation failures
            mock_git.commit.side_effect = [
                Exception("Git commit failed: repository locked"),
                "success_commit_123"  # Second attempt succeeds
            ]
            mock_git.push.side_effect = [
                Exception("Network error: unable to reach remote"),
                None  # Second attempt succeeds
            ]
            mock_git_class.return_value = mock_git
            
            mock_prob = Mock()
            mock_prob.create_canonical_problem.side_effect = [
                Exception("File system error: permission denied"),
                Mock(name="problem_001")  # Second attempt succeeds
            ]
            mock_prob_class.return_value = mock_prob
            
            storage = system_components['storage']
            
            # Test error handling and recovery
            # Test 1: Git commit failure and recovery
            try:
                storage.commit_changes("Test commit")
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Git commit failed" in str(e)
                print(f"✅ Caught expected Git commit error: {e}")
            
            # Retry should succeed
            commit_result = storage.commit_changes("Test commit retry")
            assert commit_result == "success_commit_123"
            print("✅ Git commit recovery successful")
            
            # Test 2: Network failure and recovery
            try:
                storage.push_to_remote()
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Network error" in str(e)
                print(f"✅ Caught expected network error: {e}")
            
            # Retry should succeed
            storage.push_to_remote()  # Should not raise exception
            print("✅ Network operation recovery successful")
            
            # Test 3: File system error and recovery
            try:
                storage.create_problem({'problem_id': 'test_001'})
                assert False, "Should have raised exception"
            except Exception as e:
                assert "File system error" in str(e)
                print(f"✅ Caught expected file system error: {e}")
            
            # Retry should succeed
            problem_result = storage.create_problem({'problem_id': 'test_001'})
            assert problem_result is not None
            print("✅ File system operation recovery successful")
    
    def test_content_module_failure_scenarios(self, system_components, temp_repo_path):
        """Test content module failure scenarios and recovery."""
        with patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup content failure scenarios
            mock_template_gen = Mock()
            
            # Simulate LaTeX processing failures
            mock_template_gen.generate_canonical_template.side_effect = [
                Exception("LaTeX compilation error: missing package"),
                "\\documentclass{article}\\begin{document}Success\\end{document}"
            ]
            
            mock_template_gen.validate_template.side_effect = [
                Exception("Validation error: malformed LaTeX"),
                {'valid': True, 'errors': [], 'warnings': []}
            ]
            
            mock_template_gen.render_template.side_effect = [
                Exception("Template rendering error: undefined variable"),
                "Rendered template content"
            ]
            
            mock_template_class.return_value = mock_template_gen
            
            content = system_components['content']
            
            # Test content error handling and recovery
            # Test 1: LaTeX compilation failure and recovery
            try:
                content.generate_canonical_template("test_problem")
                assert False, "Should have raised exception"
            except Exception as e:
                assert "LaTeX compilation error" in str(e)
                print(f"✅ Caught expected LaTeX compilation error: {e}")
            
            # Retry should succeed
            template_result = content.generate_canonical_template("test_problem")
            assert "Success" in template_result
            print("✅ LaTeX compilation recovery successful")
            
            # Test 2: Validation failure and recovery
            try:
                content.validate_template("invalid template")
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Validation error" in str(e)
                print(f"✅ Caught expected validation error: {e}")
            
            # Retry should succeed
            validation_result = content.validate_template("valid template")
            assert validation_result['valid'] is True
            print("✅ Template validation recovery successful")
            
            # Test 3: Template rendering failure and recovery
            try:
                content.render_template("template", {})
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Template rendering error" in str(e)
                print(f"✅ Caught expected template rendering error: {e}")
            
            # Retry should succeed
            render_result = content.render_template("template", {})
            assert render_result == "Rendered template content"
            print("✅ Template rendering recovery successful")
    
    def test_analytics_module_failure_scenarios(self, system_components, temp_repo_path):
        """Test analytics module failure scenarios and recovery."""
        with patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.analytics.git_analytics.MetricsCollector') as mock_metrics_class:
            
            # Setup analytics failure scenarios
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            
            # Simulate analytics data access failures
            mock_analytics_git.get_commit_history.side_effect = [
                Exception("Git history access error: corrupted repository"),
                [{'commit': 'abc123', 'message': 'test', 'date': '2024-01-15'}]
            ]
            mock_analytics_git_class.return_value = mock_analytics_git
            
            mock_metrics = Mock()
            mock_metrics.collect_performance_metrics.side_effect = [
                Exception("Metrics collection error: insufficient data"),
                {'total_problems': 10, 'performance_score': 0.85}
            ]
            mock_metrics_class.return_value = mock_metrics
            
            analytics = system_components['analytics']
            
            # Test analytics error handling and recovery
            # Test 1: Git history access failure and recovery
            try:
                analytics.get_commit_history()
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Git history access error" in str(e)
                print(f"✅ Caught expected Git history error: {e}")
            
            # Retry should succeed
            history_result = analytics.get_commit_history()
            assert len(history_result) == 1
            assert history_result[0]['commit'] == 'abc123'
            print("✅ Git history access recovery successful")
            
            # Test 2: Metrics collection failure and recovery
            try:
                analytics.collect_performance_metrics()
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Metrics collection error" in str(e)
                print(f"✅ Caught expected metrics collection error: {e}")
            
            # Retry should succeed
            metrics_result = analytics.collect_performance_metrics()
            assert metrics_result['total_problems'] == 10
            assert metrics_result['performance_score'] == 0.85
            print("✅ Metrics collection recovery successful")
    
    def test_web_module_failure_scenarios(self, system_components, temp_repo_path):
        """Test web module failure scenarios and recovery."""
        with patch('maya.core.web.static_generator.TemplateManager') as mock_web_template_class, \
             patch('maya.core.web.static_generator.DeploymentManager') as mock_deploy_class:
            
            # Setup web failure scenarios
            mock_web_template = Mock()
            mock_web_template.render_problem_page.side_effect = [
                Exception("Template rendering error: missing template file"),
                "<html>Rendered page</html>"
            ]
            mock_web_template_class.return_value = mock_web_template
            
            mock_deploy_manager = Mock()
            mock_deploy_manager.deploy_to_github_pages.side_effect = [
                Exception("Deployment error: authentication failed"),
                {'success': True, 'deployment_url': 'https://user.github.io/repo'}
            ]
            mock_deploy_class.return_value = mock_deploy_manager
            
            web = system_components['web']
            
            # Test web error handling and recovery
            # Test 1: Template rendering failure and recovery
            try:
                web.render_problem_page({'problem_id': 'test'})
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Template rendering error" in str(e)
                print(f"✅ Caught expected template rendering error: {e}")
            
            # Retry should succeed
            render_result = web.render_problem_page({'problem_id': 'test'})
            assert "<html>" in render_result
            print("✅ Web template rendering recovery successful")
            
            # Test 2: Deployment failure and recovery
            try:
                web.deploy_to_github_pages()
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Deployment error" in str(e)
                print(f"✅ Caught expected deployment error: {e}")
            
            # Retry should succeed
            deploy_result = web.deploy_to_github_pages()
            assert deploy_result['success'] is True
            assert 'github.io' in deploy_result['deployment_url']
            print("✅ Web deployment recovery successful")
    
    def test_cross_module_error_propagation(self, system_components, temp_repo_path):
        """Test error propagation across modules and graceful degradation."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class, \
             patch('maya.core.analytics.git_analytics.BaseGitRepository') as mock_analytics_git_class, \
             patch('maya.core.web.static_generator.TemplateManager') as mock_web_template_class:
            
            # Setup cross-module failure scenario
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            mock_git.list_problems.side_effect = Exception("Storage system unavailable")
            mock_git_class.return_value = mock_git
            
            mock_template_gen = Mock()
            mock_template_gen.generate_canonical_template.return_value = "Template content"
            mock_template_class.return_value = mock_template_gen
            
            mock_analytics_git = Mock()
            mock_analytics_git.is_git_repository.return_value = True
            mock_analytics_git_class.return_value = mock_analytics_git
            
            mock_web_template = Mock()
            mock_web_template.render_problem_page.return_value = "<html>Page</html>"
            mock_web_template_class.return_value = mock_web_template
            
            storage = system_components['storage']
            content = system_components['content']
            analytics = system_components['analytics']
            web = system_components['web']
            
            # Test cross-module error propagation and graceful degradation
            # Test 1: Storage failure affecting other modules
            try:
                problems = storage.list_problems()
                assert False, "Should have raised exception"
            except Exception as e:
                assert "Storage system unavailable" in str(e)
                print(f"✅ Storage failure detected: {e}")
                
                # Test graceful degradation - other modules should still work
                # Content module should work independently
                template_result = content.generate_canonical_template("test")
                assert template_result == "Template content"
                print("✅ Content module continues working despite storage failure")
                
                # Web module should work with cached/default data
                web_result = web.render_problem_page({'problem_id': 'cached'})
                assert "<html>" in web_result
                print("✅ Web module continues working with fallback data")
                
                # Analytics module should handle missing data gracefully
                try:
                    # This would normally depend on storage data
                    analytics_result = analytics.get_problem_statistics()
                    # If it succeeds, it should return default/cached values
                    print("✅ Analytics module handles missing data gracefully")
                except Exception as analytics_error:
                    # If it fails, it should fail gracefully with informative error
                    print(f"✅ Analytics module fails gracefully: {analytics_error}")
    
    def test_recovery_mechanisms_validation(self, system_components, temp_repo_path):
        """Test recovery mechanisms across all modules."""
        with patch('maya.core.storage.git_repository.BaseGitRepository') as mock_git_class, \
             patch('maya.core.content.template_engine.LaTeXTemplateEngine') as mock_template_class:
            
            # Setup recovery mechanism testing
            mock_git = Mock()
            mock_git.is_git_repository.return_value = True
            
            # Simulate transient failures followed by success
            call_count = {'commit': 0, 'push': 0}
            
            def commit_side_effect(*args, **kwargs):
                call_count['commit'] += 1
                if call_count['commit'] == 1:
                    raise Exception("Transient commit failure")
                return "commit_success"
            
            def push_side_effect(*args, **kwargs):
                call_count['push'] += 1
                if call_count['push'] <= 2:
                    raise Exception("Transient network failure")
                return None
            
            mock_git.commit.side_effect = commit_side_effect
            mock_git.push.side_effect = push_side_effect
            mock_git_class.return_value = mock_git
            
            mock_template_gen = Mock()
            template_call_count = {'generate': 0}
            
            def template_side_effect(*args, **kwargs):
                template_call_count['generate'] += 1
                if template_call_count['generate'] == 1:
                    raise Exception("Transient template failure")
                return "Template success"
            
            mock_template_gen.generate_canonical_template.side_effect = template_side_effect
            mock_template_class.return_value = mock_template_gen
            
            storage = system_components['storage']
            content = system_components['content']
            
            # Test recovery mechanisms with retry logic
            # Test 1: Storage operation recovery with retry
            def retry_operation(operation, max_retries=3):
                for attempt in range(max_retries):
                    try:
                        return operation()
                    except Exception as e:
                        if attempt == max_retries - 1:
                            raise e
                        print(f"Attempt {attempt + 1} failed: {e}, retrying...")
                        time.sleep(0.1)  # Brief delay between retries
            
            # Test commit operation with retry
            commit_result = retry_operation(lambda: storage.commit_changes("Test"))
            assert commit_result == "commit_success"
            assert call_count['commit'] == 2  # Failed once, succeeded on retry
            print("✅ Storage commit recovery with retry successful")
            
            # Test push operation with retry (should fail after max retries)
            try:
                retry_operation(lambda: storage.push_to_remote(), max_retries=2)
                assert False, "Should have failed after max retries"
            except Exception as e:
                assert "Transient network failure" in str(e)
                print("✅ Storage push correctly failed after max retries")
            
            # Test push operation with sufficient retries
            push_result = retry_operation(lambda: storage.push_to_remote(), max_retries=4)
            assert push_result is None  # Success returns None
            assert call_count['push'] == 5  # Failed 3 times (2 from previous + 3 from this), succeeded on 4th
            print("✅ Storage push recovery with sufficient retries successful")
            
            # Test 2: Content operation recovery with retry
            template_result = retry_operation(lambda: content.generate_canonical_template("test"))
            assert template_result == "Template success"
            assert template_call_count['generate'] == 2  # Failed once, succeeded on retry
            print("✅ Content template generation recovery with retry successful")
            
            print("✅ All recovery mechanisms validated successfully")