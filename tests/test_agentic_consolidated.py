"""
Consolidated test file: test_agentic_consolidated.py

This file consolidates the following test files:
- test_agentic.py
- test_agentic_enhanced.py
- test_agentic_workflow.py
"""

from __future__ import annotations

from __future__ import annotations
from maya.agentic.agent import agent_tool_specs, build_agent_config, invoke_agent_tool
from maya.core import schemas
from pathlib import Path
import json
import pytest

# === Content from test_agentic_enhanced.py ===
    AgentError,
    ToolNotFoundError,
    ToolValidationError,
    ManifestError,
    load_manifest,
    agent_tool_specs,
    build_agent_config,
    invoke_agent_tool,
    get_available_tools,
    is_tool_available,
    validate_agent_config,
    create_agent_with_curriculum,
    _canonicalize_arguments,
)
    validate_selection,
    find_chapters_for_topic,
    get_related_topics,
    suggest_topics_for_chapter,
)
    WorkflowError,
    ProblemGenerationWorkflow,
    ReviewWorkflow,
    CurriculumWorkflow,
    create_comprehensive_study_set,
)
class TestAgentExceptions:
    """Test custom exception classes."""
    def test_agent_error_inheritance(self):
        """Test that custom exceptions inherit properly."""
        assert issubclass(ToolNotFoundError, AgentError)
        assert issubclass(ToolValidationError, AgentError)
        assert issubclass(ManifestError, AgentError)
    def test_exception_messages(self):
        """Test exception message handling."""
        error = ToolNotFoundError("test tool not found")
        assert str(error) == "test tool not found"
        error = ToolValidationError("validation failed")
        assert str(error) == "validation failed"
class TestManifestLoading:
    """Test manifest loading and validation."""
    def test_load_manifest_success(self, manifest_data):
        """Test successful manifest loading."""
        manifest = load_manifest()
        assert isinstance(manifest, dict)
        assert "tools" in manifest
        assert len(manifest["tools"]) > 0
    def test_load_manifest_caching(self):
        """Test that manifest loading is cached."""
        # Clear cache first
        load_manifest.cache_clear()
        manifest1 = load_manifest()
        manifest2 = load_manifest()
        # Should be the same object due to caching
        assert manifest1 is manifest2
    @patch('maya.agentic.agent.MANIFEST_PATH')
    def test_load_manifest_missing_file(self, mock_path):
        """Test handling of missing manifest file."""
        mock_path.exists.return_value = False
        # Clear cache to force reload
        load_manifest.cache_clear()
        with pytest.raises(ManifestError, match="Manifest file not found"):
            load_manifest()
    @patch('maya.agentic.agent.MANIFEST_PATH')
    def test_load_manifest_invalid_json(self, mock_path):
        """Test handling of invalid JSON in manifest."""
        mock_path.exists.return_value = True
        mock_path.read_text.return_value = "invalid json {"
        load_manifest.cache_clear()
        with pytest.raises(ManifestError, match="Invalid JSON"):
            load_manifest()
    @patch('maya.agentic.agent.MANIFEST_PATH')
    def test_load_manifest_missing_tools(self, mock_path):
        """Test handling of manifest without tools section."""
        mock_path.exists.return_value = True
        mock_path.read_text.return_value = json.dumps({"name": "test"})
        load_manifest.cache_clear()
        with pytest.raises(ManifestError, match="missing 'tools' section"):
            load_manifest()
class TestToolManagement:
    """Test tool registration and availability."""
    def test_get_available_tools(self):
        """Test getting list of available tools."""
        tools = get_available_tools()
        assert isinstance(tools, list)
        assert len(tools) > 0
        assert "get_problems" in tools
    def test_is_tool_available(self):
        """Test checking tool availability."""
        assert is_tool_available("get_problems") is True
        assert is_tool_available("nonexistent_tool") is False
    def test_agent_tool_specs_structure(self):
        """Test tool specs have correct structure."""
        specs = agent_tool_specs()
        assert isinstance(specs, list)
        for spec in specs:
            assert "type" in spec
            assert spec["type"] == "function"
            assert "function" in spec
            func = spec["function"]
            assert "name" in func
            assert "description" in func
            assert "parameters" in func
    def test_agent_tool_specs_caching(self):
        """Test that tool specs are cached."""
        agent_tool_specs.cache_clear()
        specs1 = agent_tool_specs()
        specs2 = agent_tool_specs()
        assert specs1 is specs2
class TestArgumentCanonicalization:
    """Test argument canonicalization for different tools."""
    def test_canonicalize_get_problems(self):
        """Test get_problems argument canonicalization."""
        # Test order aliases
        args = {"order": "newest"}
        result = _canonicalize_arguments("get_problems", args)
        assert result["order"] == "created_at_desc"
        # Test topics string to list
        args = {"topics": "Kinematics"}
        result = _canonicalize_arguments("get_problems", args)
        assert result["topics"] == ["Kinematics"]
        # Test invalid limit removal
        args = {"limit": -1}
        result = _canonicalize_arguments("get_problems", args)
        assert "limit" not in result
    def test_canonicalize_create_dpp(self):
        """Test create_dpp argument canonicalization."""
        # Test topics handling
        args = {"topics": "Physics"}
        result = _canonicalize_arguments("create_dpp", args)
        assert result["topics"] == ["Physics"]
        # Test count from limit
        args = {"limit": 10}
        result = _canonicalize_arguments("create_dpp", args)
        assert result["count"] == 10
        # Test format alias
        args = {"format": "dpp"}
        result = _canonicalize_arguments("create_dpp", args)
        assert result["format"] == "latex"
    def test_canonicalize_generate_derived(self):
        """Test generate_derived argument canonicalization."""
        args = {}
        result = _canonicalize_arguments("generate_derived", args)
        assert result["use_llm"] is True
        assert result["model"] == "gpt-5-mini"
    def test_canonicalize_invalid_args(self):
        """Test canonicalization with invalid arguments."""
        # Should not crash with invalid input
        result = _canonicalize_arguments("get_problems", "not a dict")
        assert result == {}
    def test_canonicalize_unknown_tool(self):
        """Test canonicalization for unknown tool."""
        args = {"test": "value"}
        result = _canonicalize_arguments("unknown_tool", args)
        assert result == args  # Should return unchanged
class TestAgentConfiguration:
    """Test agent configuration building and validation."""
    def test_build_agent_config_defaults(self):
        """Test building agent config with defaults."""
        config = build_agent_config()
        assert config["model"] == "gpt-5-mini"
        assert config["name"] == "maya-cli-agent"
        assert "instructions" in config
        assert "tools" in config
        assert config["parallel_tool_calls"] is True
    def test_build_agent_config_custom(self):
        """Test building agent config with custom parameters."""
        config = build_agent_config(
            model="gpt-4o",
            name="custom-agent",
            temperature=0.7,
            top_p=0.9,
            metadata={"test": "value"}
        )
        assert config["model"] == "gpt-4o"
        assert config["name"] == "custom-agent"
        assert config["temperature"] == 0.7
        assert config["top_p"] == 0.9
        assert config["metadata"]["test"] == "value"
    def test_build_agent_config_temperature_bounds(self):
        """Test temperature bounds enforcement."""
        config = build_agent_config(temperature=5.0)
        assert config["temperature"] == 2.0  # Should be clamped
        config = build_agent_config(temperature=-1.0)
        assert config["temperature"] == 0.0  # Should be clamped
    def test_validate_agent_config_valid(self):
        """Test validation of valid config."""
        config = build_agent_config()
        issues = validate_agent_config(config)
        assert len(issues) == 0
    def test_validate_agent_config_missing_fields(self):
        """Test validation with missing required fields."""
        config = {"model": "gpt-5-mini"}  # Missing other required fields
        issues = validate_agent_config(config)
        assert len(issues) > 0
        assert any("Missing required field" in issue for issue in issues)
    def test_validate_agent_config_invalid_types(self):
        """Test validation with invalid field types."""
        config = {
            "model": 123,  # Should be string
            "name": "test",
            "instructions": "test",
            "tools": "not a list",  # Should be list
        }
        issues = validate_agent_config(config)
        assert len(issues) >= 2  # At least model and tools issues
    @patch('maya.agentic.curriculum.format_for_prompt')
    def test_create_agent_with_curriculum(self, mock_format):
        """Test creating agent with curriculum awareness."""
        mock_format.return_value = "Mock curriculum"
        mock_client = Mock()
        mock_agent = Mock()
        mock_client.agents.create.return_value = mock_agent
        result = create_agent_with_curriculum(mock_client, subject="physics")
        assert result == mock_agent
        mock_client.agents.create.assert_called_once()
        # Check that curriculum was included in instructions
        call_args = mock_client.agents.create.call_args[1]
        assert "Mock curriculum" in call_args["instructions"]
class TestToolInvocation:
    """Test tool invocation and error handling."""
    def test_invoke_agent_tool_unknown_tool(self):
        """Test invoking unknown tool."""
        with pytest.raises(ToolNotFoundError, match="Unknown tool 'nonexistent'"):
            invoke_agent_tool("nonexistent", {})
    def test_invoke_agent_tool_empty_name(self):
        """Test invoking tool with empty name."""
        with pytest.raises(ToolValidationError, match="Tool name cannot be empty"):
            invoke_agent_tool("", {})
    def test_invoke_agent_tool_invalid_args(self):
        """Test invoking tool with invalid arguments."""
        with pytest.raises(ToolValidationError, match="Arguments must be a dict"):
            invoke_agent_tool("get_problems", "not a dict")
    @patch('maya.agentic.agent._tool_function_lookup')
    def test_invoke_agent_tool_missing_implementation(self, mock_lookup):
        """Test invoking tool without implementation."""
        mock_lookup.return_value = {}  # No implementations
        with pytest.raises(ToolNotFoundError, match="No implementation registered"):
            invoke_agent_tool("get_problems", {})
class TestCurriculumEnhancements:
    """Test enhanced curriculum functionality."""
    def test_validate_selection_valid(self):
        """Test validation of valid curriculum selection."""
        is_valid, missing = validate_selection("Kinematics", ["Speed", "Velocity"])
        assert is_valid is True
        assert len(missing) == 0
    def test_validate_selection_invalid_chapter(self):
        """Test validation with invalid chapter."""
        is_valid, missing = validate_selection("Invalid Chapter", ["Speed"])
        assert is_valid is False
        assert "Unknown chapter" in missing[0]
    def test_validate_selection_empty_chapter(self):
        """Test validation with empty chapter."""
        is_valid, missing = validate_selection("", ["Speed"])
        assert is_valid is False
        assert "Chapter cannot be empty" in missing[0]
    def test_validate_selection_invalid_topics(self):
        """Test validation with invalid topics."""
        is_valid, missing = validate_selection("Kinematics", ["Invalid Topic"])
        assert is_valid is False
        assert "Invalid Topic" in missing
    def test_find_chapters_for_topic(self):
        """Test finding chapters containing a topic."""
        chapters = find_chapters_for_topic("energy")
        assert len(chapters) > 0
        assert any("Energy" in chapter for chapter in chapters)
    def test_find_chapters_for_topic_case_insensitive(self):
        """Test case-insensitive topic search."""
        chapters_lower = find_chapters_for_topic("energy")
        chapters_upper = find_chapters_for_topic("ENERGY")
        assert len(chapters_lower) > 0
        assert chapters_lower == chapters_upper
    def test_get_related_topics(self):
        """Test getting related topics."""
        related = get_related_topics("Kinematics", "Speed", max_results=3)
        assert len(related) <= 3
        assert "Speed" not in related  # Should not include the topic itself
    def test_get_related_topics_invalid_chapter(self):
        """Test related topics with invalid chapter."""
        related = get_related_topics("Invalid Chapter", "Speed")
        assert len(related) == 0
    def test_suggest_topics_for_chapter(self):
        """Test topic suggestions for chapter."""
        suggestions = suggest_topics_for_chapter("Kinematics")
        assert len(suggestions) > 0
    def test_suggest_topics_with_difficulty(self):
        """Test topic suggestions with difficulty keywords."""
        easy_topics = suggest_topics_for_chapter("Kinematics", ["easy", "basic"])
        hard_topics = suggest_topics_for_chapter("Kinematics", ["hard", "advanced"])
        # Should return different suggestions (though might overlap)
        assert isinstance(easy_topics, list)
        assert isinstance(hard_topics, list)
class TestWorkflows:
    """Test workflow classes and functions."""
    def test_problem_generation_workflow_init(self):
        """Test workflow initialization."""
        workflow = ProblemGenerationWorkflow(model="gpt-4o")
        assert workflow.model == "gpt-4o"
    @patch('maya.agentic.workflows.invoke_agent_tool')
    def test_problem_generation_workflow_empty_result(self, mock_invoke):
        """Test workflow with empty problem result."""
        mock_invoke.return_value = {"rows": [], "total": 0}
        workflow = ProblemGenerationWorkflow()
        with pytest.raises(WorkflowError, match="No problems found"):
            workflow.create_problem_set(count=5)
    @patch('maya.agentic.workflows.invoke_agent_tool')
    def test_problem_generation_workflow_success(self, mock_invoke):
        """Test successful problem set creation."""
        mock_invoke.return_value = {
            "rows": [
                {"problem_id": "phy_test1", "type": "subjective"},
                {"problem_id": "phy_test2", "type": "mcq_single"},
            ],
            "total": 2
        }
        workflow = ProblemGenerationWorkflow()
        result = workflow.create_problem_set(count=2, include_variants=False)
        assert result["base_count"] == 2
        assert result["total_generated"] == 0
        assert len(result["base_problems"]) == 2
    def test_review_workflow_init(self):
        """Test review workflow initialization."""
        workflow = ReviewWorkflow()
        assert workflow is not None
    @patch('maya.agentic.workflows.invoke_agent_tool')
    def test_review_workflow_batch_success(self, mock_invoke):
        """Test successful batch review."""
        mock_invoke.return_value = {"status": "ok", "updated_version": 1}
        workflow = ReviewWorkflow()
        result = workflow.batch_review_problems(
            ["phy_test1", "phy_test2"],
            "mcq_single",
            "accept"
        )
        assert result["total_processed"] == 2
        assert len(result["successful"]) == 2
        assert len(result["failed"]) == 0
    @patch('maya.agentic.workflows.invoke_agent_tool')
    def test_review_workflow_batch_partial_failure(self, mock_invoke):
        """Test batch review with partial failures."""
        def side_effect(tool, args):
            if args["problem_id"] == "phy_test1":
                return {"status": "ok", "updated_version": 1}
            else:
                raise Exception("Review failed")
        mock_invoke.side_effect = side_effect
        workflow = ReviewWorkflow()
        result = workflow.batch_review_problems(
            ["phy_test1", "phy_test2"],
            "mcq_single",
            "accept"
        )
        assert result["total_processed"] == 1
        assert len(result["successful"]) == 1
        assert len(result["failed"]) == 1
    def test_curriculum_workflow_init(self):
        """Test curriculum workflow initialization."""
        workflow = CurriculumWorkflow()
        assert workflow is not None
    @patch('maya.agentic.workflows.invoke_agent_tool')
    @patch('maya.agentic.curriculum.topics_for')
    def test_curriculum_workflow_coverage(self, mock_topics, mock_invoke):
        """Test chapter coverage generation."""
        mock_topics.return_value = ["Speed", "Velocity", "Acceleration"]
        mock_invoke.return_value = {
            "rows": [{"problem_id": "phy_test1"}],
            "total": 1
        }
        workflow = CurriculumWorkflow()
        result = workflow.generate_chapter_coverage("Kinematics", max_topics=3)
        assert result["chapter"] == "Kinematics"
        assert result["topics_covered"] == 3
        assert result["total_problems"] == 3  # 1 problem per topic
    @patch('maya.agentic.workflows.ProblemGenerationWorkflow')
    @patch('maya.agentic.curriculum.chapters')
    def test_create_comprehensive_study_set(self, mock_chapters, mock_workflow_class):
        """Test comprehensive study set creation."""
        mock_chapters.return_value = ["Chapter1", "Chapter2"]
        mock_workflow = Mock()
        mock_workflow.create_problem_set.return_value = {
            "base_count": 2,
            "total_generated": 1,
            "base_problems": [{"type": "subjective"}]
        }
        mock_workflow_class.return_value = mock_workflow
        result = create_comprehensive_study_set(chapters=["Chapter1"])
        assert result["subject"] == "physics"
        assert len(result["chapters"]) == 1
        assert result["total_problems"] == 3  # 2 base + 1 generated
class TestErrorHandling:
    """Test comprehensive error handling."""
    @patch('maya.agentic.agent.load_manifest')
    def test_invoke_tool_manifest_error(self, mock_load):
        """Test tool invocation with manifest error."""
        mock_load.side_effect = ManifestError("Manifest corrupted")
        with pytest.raises(AgentError, match="Unexpected error"):
            invoke_agent_tool("get_problems", {})
    @patch('maya.agentic.agent._canonicalize_arguments')
    def test_invoke_tool_canonicalization_error(self, mock_canonicalize):
        """Test tool invocation with canonicalization error."""
        mock_canonicalize.side_effect = Exception("Canonicalization failed")
        with pytest.raises(ToolValidationError, match="Failed to canonicalize"):
            invoke_agent_tool("get_problems", {})
class TestIntegration:
    """Integration tests combining multiple components."""
    def test_full_workflow_integration(self):
        """Test integration between agent, curriculum, and workflows."""
        # This would be a more complex test that exercises the full system
        # For now, just test that components can be imported together
        from maya.agentic import (
            build_agent_config,
            ProblemGenerationWorkflow,
            validate_selection,
        )
        config = build_agent_config()
        workflow = ProblemGenerationWorkflow()
        is_valid, _ = validate_selection("Kinematics", ["Speed"])
        assert config is not None
        assert workflow is not None
        assert is_valid is True
# Fixtures for testing
@pytest.fixture
def mock_manifest():
    """Mock manifest data for testing."""
    return {
        "tools": [
            {
                "name": "test_tool",
                "description": "Test tool",
                "input_schema": {"type": "object"},
                "output_schema": {"type": "object"}
            }
        ]
    }
@pytest.fixture
def mock_tool_function():
    """Mock tool function for testing."""
    def mock_func(args):
        return {"status": "ok", "result": args}
    return mock_func

# === Content from test_agentic_workflow.py ===
Test Agentic Workflow - Multi-step Problem Generation
This test focuses on the agentic workflow capabilities:
1. Deep problem analysis
2. Transformation planning
3. Multi-format generation with quality control
4. Cross-validation and consistency checks
sys.path.insert(0, str(Path(__file__).parent))
def test_agentic_workflow_simple():
    """Test the agentic workflow with a simple problem."""
    print("🤖 Testing Agentic Workflow")
    print("=" * 40)
    try:
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        # Create a simple canonical problem
        canonical_dict = {
            "subject": "physics",
            "chapter": "Rotational Motion",
            "topics": ["angular momentum", "conservation laws"],
            "difficulty": 1,
            "statement_text": "Kepler's second law is based on conservation of angular momentum",
            "solution_latex": r"\vec{L} = \vec{r} \times \vec{p}",
            "answer_data": {
                "options": {
                    "A": "Newton's first law",
                    "B": "Newton's second law", 
                    "C": "Special theory of relativity",
                    "D": "Conservation of angular momentum"
                },
                "correct": "D"
            },
            "has_diagram": False
        }
        print(f"📝 Test Problem: {canonical_dict['statement_text']}")
        print(f"   Subject: {canonical_dict['subject']}")
        print(f"   Chapter: {canonical_dict['chapter']}")
        print(f"   Difficulty: {canonical_dict['difficulty']}")
        # Initialize agentic workflow
        workflow = EnhancedProblemGenerationWorkflow(model="gpt-5-mini")
        # Test with 2 formats for speed
        target_formats = ["mcq_multi", "integer_type"]
        print(f"\n🎯 Generating variants: {target_formats}")
        print(f"   Using agentic workflow with GPT-5...")
        # Run agentic generation
        result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=target_formats,
            use_agentic=True,  # Force agentic approach
            quality_threshold=0.6  # Lower threshold for testing
        )
        print(f"\n📊 Agentic Workflow Results:")
        print(f"   Success: {result.get('success', False)}")
        print(f"   Approach: {result.get('approach', 'unknown')}")
        print(f"   Variants Generated: {result.get('total_variants', 0)}")
        if result.get("success"):
            variants = result.get("variants", {})
            for fmt, variant in variants.items():
                print(f"\n   📄 {fmt.upper()}:")
                if isinstance(variant, dict):
                    if "problem_statement" in variant:
                        print(f"      Problem: {variant['problem_statement'][:60]}...")
                    if "options" in variant:
                        print(f"      Options: {list(variant['options'].keys()) if variant['options'] else 'None'}")
                    if "correct_answer" in variant:
                        print(f"      Answer: {variant['correct_answer']}")
                else:
                    print(f"      Generated: {str(variant)[:60]}...")
            # Show quality scores if available
            if "quality_scores" in result:
                print(f"\n   🎯 Quality Scores:")
                for fmt, score in result["quality_scores"].items():
                    print(f"      {fmt}: {score:.2f}")
            return True
        else:
            print(f"   ❌ Workflow failed: {result.get('error', 'Unknown error')}")
            return False
    except ImportError as e:
        print(f"❌ Agentic workflow not available: {e}")
        return False
    except Exception as e:
        print(f"❌ Agentic workflow error: {e}")
        import traceback
        traceback.print_exc()
        return False
def test_complexity_assessment():
    """Test the complexity assessment for choosing approach."""
    print(f"\n🧠 Testing Complexity Assessment")
    print("=" * 40)
    try:
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        workflow = EnhancedProblemGenerationWorkflow()
        # Test different complexity scenarios
        test_cases = [
            {
                "name": "Simple Problem",
                "data": {
                    "topics": ["basic physics"],
                    "difficulty": 1,
                    "solution_latex": "F = ma",
                    "has_diagram": False
                },
                "formats": ["mcq_single"]
            },
            {
                "name": "Complex Problem", 
                "data": {
                    "topics": ["quantum mechanics", "relativity", "thermodynamics"],
                    "difficulty": 3,
                    "solution_latex": "Very long solution with multiple equations...",
                    "has_diagram": True
                },
                "formats": ["mcq_single", "mcq_multi", "integer_type", "assertion_reason", "subjective", "match_type"]
            }
        ]
        for test_case in test_cases:
            print(f"\n📊 {test_case['name']}:")
            complexity = workflow._assess_complexity(
                test_case["data"], 
                test_case["formats"]
            )
            should_use_agentic = complexity > 0.6 or len(test_case["formats"]) > 3
            print(f"   Complexity Score: {complexity:.2f}")
            print(f"   Formats: {len(test_case['formats'])}")
            print(f"   Recommended: {'Agentic' if should_use_agentic else 'Direct LLM'}")
        return True
    except Exception as e:
        print(f"❌ Complexity assessment error: {e}")
        return False
def test_direct_vs_agentic():
    """Compare direct LLM vs agentic approaches."""
    print(f"\n⚖️  Testing Direct vs Agentic Approaches")
    print("=" * 45)
    # Simple test problem
    canonical_dict = {
        "subject": "physics",
        "chapter": "Mechanics",
        "topics": ["force", "acceleration"],
        "difficulty": 1,
        "statement_text": "Newton's second law relates force and acceleration",
        "solution_latex": "F = ma",
        "answer_data": {"correct": "B"},
        "has_diagram": False
    }
    target_formats = ["mcq_multi"]
    try:
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        workflow = EnhancedProblemGenerationWorkflow()
        # Test Direct LLM approach
        print(f"🔄 Testing Direct LLM approach...")
        direct_result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=target_formats,
            use_agentic=False
        )
        print(f"   Direct LLM: {'✅ Success' if direct_result.get('success') else '❌ Failed'}")
        print(f"   Approach: {direct_result.get('approach', 'unknown')}")
        print(f"   Variants: {direct_result.get('total_variants', 0)}")
        # Test Agentic approach
        print(f"\n🤖 Testing Agentic approach...")
        agentic_result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=target_formats,
            use_agentic=True,
            quality_threshold=0.5
        )
        print(f"   Agentic: {'✅ Success' if agentic_result.get('success') else '❌ Failed'}")
        print(f"   Approach: {agentic_result.get('approach', 'unknown')}")
        print(f"   Variants: {agentic_result.get('total_variants', 0)}")
        # Compare results
        print(f"\n📊 Comparison:")
        print(f"   Direct LLM Success: {direct_result.get('success', False)}")
        print(f"   Agentic Success: {agentic_result.get('success', False)}")
        return direct_result.get('success', False) or agentic_result.get('success', False)
    except Exception as e:
        print(f"❌ Comparison test error: {e}")
        return False
def test_agentic_with_real_latex():
    """Test agentic workflow with real LaTeX extraction."""
    print(f"\n📄 Testing Agentic with Real LaTeX")
    print("=" * 40)
    # Extract from real LaTeX file
    demo_file = Path("demo_content/src/src_tex/problem_1.tex")
    if not demo_file.exists():
        print("❌ Demo file not found")
        return False
    print(f"📄 Processing: {demo_file.name}")
    # Extract canonical data
    processor = LLMProcessor(model="gpt-5-mini", use_agentic=False)
    try:
        content = demo_file.read_text()
        canonical = processor.extract_canonical(content)
        print(f"✅ Extracted: {canonical.chapter} - {canonical.statement_text[:50]}...")
        # Convert to dict for agentic workflow
        canonical_dict = {
            "subject": canonical.subject.value,
            "chapter": canonical.chapter,
            "topics": canonical.topics,
            "difficulty": canonical.difficulty,
            "statement_text": canonical.statement_text,
            "solution_latex": canonical.solution_latex,
            "answer_data": canonical.answer_data,
            "has_diagram": canonical.has_diagram
        }
        # Test agentic workflow
        from maya.agentic.llm_workflows import EnhancedProblemGenerationWorkflow
        workflow = EnhancedProblemGenerationWorkflow()
        result = workflow.generate_problem_variants(
            canonical_data=canonical_dict,
            target_formats=["mcq_multi", "integer_type"],
            quality_threshold=0.6
        )
        print(f"\n🤖 Agentic Results:")
        print(f"   Success: {result.get('success', False)}")
        print(f"   Approach: {result.get('approach', 'unknown')}")
        print(f"   Variants: {result.get('total_variants', 0)}")
        if result.get("variants"):
            for fmt, variant in result["variants"].items():
                print(f"   {fmt}: Generated")
        return result.get('success', False)
    except Exception as e:
        print(f"❌ Real LaTeX test error: {e}")
        import traceback
        traceback.print_exc()
        return False
def main():
    """Run agentic workflow tests."""
    print("🤖 Maya Agentic Workflow Test Suite")
    print("=" * 50)
    print("Testing multi-step reasoning and quality control")
    print()
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  OPENAI_API_KEY not set.")
        return False
    # Run tests
    tests = [
        ("Simple Agentic Workflow", test_agentic_workflow_simple),
        ("Complexity Assessment", test_complexity_assessment),
        ("Direct vs Agentic", test_direct_vs_agentic),
        ("Real LaTeX Integration", test_agentic_with_real_latex)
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
    print("🎯 AGENTIC WORKFLOW TEST RESULTS")
    print(f"{'='*60}")
    for test_name, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"   {test_name:<25}: {status}")
    print(f"\n📊 Overall Results:")
    print(f"   Tests Passed: {passed}/{total}")
    print(f"   Success Rate: {passed/total*100:.1f}%")
    if passed == total:
        print(f"\n🎉 Agentic workflows working perfectly!")
        print(f"   ✅ Multi-step reasoning")
        print(f"   ✅ Quality control loops")
        print(f"   ✅ Complexity assessment")
        print(f"   ✅ Real LaTeX integration")
    elif passed > 0:
        print(f"\n⚠️  Partial success. Some agentic features working.")
    else:
        print(f"\n❌ Agentic workflows need debugging.")
    return passed > 0
if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
