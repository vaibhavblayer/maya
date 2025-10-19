"""
Enhanced Agentic Workflows for LLM-based Problem Generation.

This module provides sophisticated agentic workflows that use GPT-5 reasoning
for complex problem generation, validation, and transformation tasks.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass

from maya.core.llm_service import get_llm_service, LLMTaskType, LLMResponse
from maya.core import schemas
from maya.agentic.agent import invoke_agent_tool, AgentError

logger = logging.getLogger(__name__)


class WorkflowComplexity(str, Enum):
    """Complexity levels for workflow tasks."""
    SIMPLE = "simple"      # Direct LLM call sufficient
    MODERATE = "moderate"  # Multi-step reasoning needed
    COMPLEX = "complex"    # Full agentic workflow required


@dataclass
class WorkflowTask:
    """Individual task within an agentic workflow."""
    name: str
    task_type: LLMTaskType
    complexity: WorkflowComplexity
    dependencies: List[str] = None
    reasoning_effort: str = "medium"
    
    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []


class AgenticProblemGenerator:
    """Advanced agentic workflow for problem generation using GPT-5 reasoning."""
    
    def __init__(self, use_reasoning: bool = True):
        self.llm_service = get_llm_service()
        self.use_reasoning = use_reasoning
        self.workflow_history: List[Dict[str, Any]] = []
    
    def generate_problem_variants_agentic(
        self,
        canonical_data: Dict[str, Any],
        target_formats: List[str],
        quality_threshold: float = 0.8
    ) -> Dict[str, Any]:
        """
        Generate problem variants using sophisticated agentic workflow.
        
        This uses multi-step reasoning with GPT-5 to:
        1. Analyze the canonical problem deeply
        2. Plan optimal transformations for each format
        3. Generate variants with quality validation
        4. Refine based on validation feedback
        """
        
        workflow_id = f"variant_gen_{hash(str(canonical_data))}"
        
        print(f"🤖 Starting Agentic Problem Generation Workflow: {workflow_id}")
        print(f"   Target Formats: {target_formats}")
        print(f"   Quality Threshold: {quality_threshold}")
        
        # Step 1: Deep Analysis of Canonical Problem
        analysis_result = self._analyze_canonical_problem(canonical_data)
        
        if not analysis_result.success:
            return {"success": False, "error": "Failed to analyze canonical problem"}
        
        problem_analysis = analysis_result.parsed_data
        
        # Step 2: Generate Transformation Plan
        plan_result = self._create_transformation_plan(
            canonical_data, target_formats, problem_analysis
        )
        
        if not plan_result.success:
            return {"success": False, "error": "Failed to create transformation plan"}
        
        transformation_plan = plan_result.parsed_data
        
        # Step 3: Execute Transformations with Quality Control
        variants = {}
        for format_type in target_formats:
            variant_result = self._generate_single_variant_agentic(
                canonical_data, format_type, transformation_plan, quality_threshold
            )
            
            if variant_result["success"]:
                variants[format_type] = variant_result["variant"]
            else:
                print(f"⚠️  Failed to generate {format_type}: {variant_result.get('error')}")
        
        # Step 4: Cross-Validation and Consistency Check
        consistency_result = self._validate_variant_consistency(canonical_data, variants)
        
        workflow_result = {
            "workflow_id": workflow_id,
            "success": True,
            "canonical_analysis": problem_analysis,
            "transformation_plan": transformation_plan,
            "variants": variants,
            "consistency_check": consistency_result.parsed_data if consistency_result.success else None,
            "quality_scores": {fmt: var.get("quality_score", 0.0) for fmt, var in variants.items()},
            "total_variants": len(variants)
        }
        
        self.workflow_history.append(workflow_result)
        
        print(f"✅ Agentic Workflow Complete: {len(variants)}/{len(target_formats)} variants generated")
        
        return workflow_result
    
    def _analyze_canonical_problem(self, canonical_data: Dict[str, Any]) -> LLMResponse:
        """Deep analysis of canonical problem using GPT-5 reasoning."""
        
        analysis_prompt = f"""
        Perform a deep analysis of this physics problem for optimal variant generation.
        
        CANONICAL PROBLEM:
        {canonical_data}
        
        Analyze and return JSON with:
        {{
          "physics_concepts": ["primary concepts", "secondary concepts"],
          "mathematical_complexity": 1-5,
          "transformation_difficulty": {{
            "mcq_single": 1-5,
            "mcq_multi": 1-5,
            "integer_type": 1-5,
            "assertion_reason": 1-5,
            "subjective": 1-5,
            "match_type": 1-5
          }},
          "key_elements": {{
            "numerical_values": ["value1", "value2"],
            "formulas": ["formula1", "formula2"],
            "concepts_to_preserve": ["concept1", "concept2"]
          }},
          "transformation_strategies": {{
            "mcq_single": "strategy for single choice",
            "mcq_multi": "strategy for multiple choice",
            "integer_type": "strategy for numerical answer",
            "assertion_reason": "strategy for A-R format",
            "subjective": "strategy for open-ended",
            "match_type": "strategy for matching"
          }},
          "quality_indicators": ["indicator1", "indicator2"],
          "potential_challenges": ["challenge1", "challenge2"]
        }}
        
        Use deep reasoning to ensure optimal transformation strategies.
        """
        
        # Use the LLM service with a custom system message for analysis
        from maya.core.llm_service import LLMResponse, LLMTaskType
        
        try:
            # Make direct LLM call for analysis
            response = self.llm_service.client.chat.completions.create(
                model=self.llm_service.get_model_for_task(LLMTaskType.REASONING),
                messages=[
                    {"role": "system", "content": "You are an expert physics educator. Analyze problems and return valid JSON."},
                    {"role": "user", "content": analysis_prompt}
                ],
                reasoning_effort="low",  # Fast for testing
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON
            import json
            parsed_data = json.loads(content)
            
            return LLMResponse(
                success=True,
                content=content,
                parsed_data=parsed_data,
                model_used=self.llm_service.get_model_for_task(LLMTaskType.REASONING),
                task_type=LLMTaskType.REASONING,
                usage={"total_tokens": response.usage.total_tokens if response.usage else 0}
            )
            
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model_used="gpt-5",
                task_type=LLMTaskType.REASONING,
                error_message=str(e)
            )
    
    def _create_transformation_plan(
        self, 
        canonical_data: Dict[str, Any], 
        target_formats: List[str],
        analysis: Dict[str, Any]
    ) -> LLMResponse:
        """Create detailed transformation plan using GPT-5 reasoning."""
        
        plan_prompt = f"""
        Create a detailed transformation plan for generating problem variants.
        
        CANONICAL PROBLEM:
        {canonical_data}
        
        ANALYSIS RESULTS:
        {analysis}
        
        TARGET FORMATS: {target_formats}
        
        Create a comprehensive plan with JSON structure:
        {{
          "transformation_order": ["format1", "format2", "format3"],
          "format_specifications": {{
            "format1": {{
              "approach": "detailed approach",
              "key_modifications": ["mod1", "mod2"],
              "preservation_requirements": ["req1", "req2"],
              "quality_checks": ["check1", "check2"],
              "expected_difficulty": 1-5,
              "reasoning_steps": ["step1", "step2", "step3"]
            }}
          }},
          "cross_format_consistency": {{
            "shared_elements": ["element1", "element2"],
            "validation_criteria": ["criteria1", "criteria2"]
          }},
          "quality_assurance": {{
            "validation_sequence": ["validation1", "validation2"],
            "refinement_triggers": ["trigger1", "trigger2"]
          }}
        }}
        
        Use sophisticated reasoning to optimize the transformation sequence.
        """
        
        # Use direct LLM call for planning
        try:
            response = self.llm_service.client.chat.completions.create(
                model=self.llm_service.get_model_for_task(LLMTaskType.REASONING),
                messages=[
                    {"role": "system", "content": "You are an expert educational content strategist. Create transformation plans and return valid JSON."},
                    {"role": "user", "content": plan_prompt}
                ],
                reasoning_effort="low",
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content.strip()
            parsed_data = json.loads(content)
            
            return LLMResponse(
                success=True,
                content=content,
                parsed_data=parsed_data,
                model_used=self.llm_service.get_model_for_task(LLMTaskType.REASONING),
                task_type=LLMTaskType.REASONING,
                usage={"total_tokens": response.usage.total_tokens if response.usage else 0}
            )
            
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model_used="gpt-5",
                task_type=LLMTaskType.REASONING,
                error_message=str(e)
            )
    
    def _generate_single_variant_agentic(
        self,
        canonical_data: Dict[str, Any],
        format_type: str,
        transformation_plan: Dict[str, Any],
        quality_threshold: float
    ) -> Dict[str, Any]:
        """Generate a single variant using agentic workflow with quality control."""
        
        format_spec = transformation_plan.get("format_specifications", {}).get(format_type, {})
        
        # Initial generation
        generation_result = self._generate_variant_with_plan(
            canonical_data, format_type, format_spec
        )
        
        if not generation_result.success:
            return {"success": False, "error": f"Generation failed: {generation_result.error_message}"}
        
        variant_data = generation_result.parsed_data
        
        # Quality validation
        quality_result = self._validate_variant_quality(variant_data, canonical_data, format_type)
        
        if not quality_result.success:
            return {"success": False, "error": "Quality validation failed"}
        
        quality_score = quality_result.parsed_data.get("quality_score", 0.0)
        
        # Refinement if needed
        if quality_score < quality_threshold:
            print(f"🔄 Refining {format_type} (quality: {quality_score:.2f} < {quality_threshold})")
            
            refinement_result = self._refine_variant(
                variant_data, canonical_data, format_type, quality_result.parsed_data
            )
            
            if refinement_result.success and refinement_result.parsed_data:
                variant_data = refinement_result.parsed_data
                quality_score = self._validate_variant_quality(variant_data, canonical_data, format_type).parsed_data.get("quality_score", quality_score)
        
        return {
            "success": True,
            "variant": variant_data,
            "quality_score": quality_score,
            "refinement_applied": quality_score < quality_threshold
        }
    
    def _generate_variant_with_plan(
        self, 
        canonical_data: Dict[str, Any], 
        format_type: str, 
        format_spec: Dict[str, Any]
    ) -> LLMResponse:
        """Generate variant following the transformation plan."""
        
        generation_prompt = f"""
        Generate a {format_type} variant following this detailed plan.
        
        CANONICAL PROBLEM:
        {canonical_data}
        
        TRANSFORMATION SPECIFICATION:
        {format_spec}
        
        Follow the reasoning steps and generate a high-quality variant that:
        1. Preserves all physics concepts and numerical values
        2. Applies the specified approach and modifications
        3. Meets all preservation requirements
        4. Follows the format-specific guidelines
        
        Return JSON with complete variant data including LaTeX output.
        """
        
        return self.llm_service.call_llm(
            prompt_name="custom_generation",
            task_type=LLMTaskType.GENERATION,
            variables={"generation_prompt": generation_prompt},
            custom_system="You are an expert problem creator. Generate high-quality educational content following detailed specifications."
        )
    
    def _validate_variant_quality(
        self, 
        variant_data: Dict[str, Any], 
        canonical_data: Dict[str, Any], 
        format_type: str
    ) -> LLMResponse:
        """Validate variant quality using GPT-5 reasoning."""
        
        validation_prompt = f"""
        Validate the quality of this generated problem variant.
        
        ORIGINAL PROBLEM:
        {canonical_data}
        
        GENERATED VARIANT ({format_type}):
        {variant_data}
        
        Evaluate and return JSON:
        {{
          "quality_score": 0.0-1.0,
          "physics_accuracy": 0.0-1.0,
          "format_compliance": 0.0-1.0,
          "educational_value": 0.0-1.0,
          "content_preservation": 0.0-1.0,
          "issues_found": ["issue1", "issue2"],
          "strengths": ["strength1", "strength2"],
          "improvement_suggestions": ["suggestion1", "suggestion2"],
          "overall_assessment": "detailed assessment"
        }}
        
        Use rigorous reasoning to assess quality across all dimensions.
        """
        
        return self.llm_service.call_llm(
            prompt_name="custom_validation",
            task_type=LLMTaskType.VALIDATION,
            variables={"validation_prompt": validation_prompt},
            custom_system="You are an expert educational content validator. Assess quality rigorously using deep reasoning."
        )
    
    def _refine_variant(
        self,
        variant_data: Dict[str, Any],
        canonical_data: Dict[str, Any],
        format_type: str,
        quality_feedback: Dict[str, Any]
    ) -> LLMResponse:
        """Refine variant based on quality feedback."""
        
        refinement_prompt = f"""
        Refine this problem variant based on quality feedback.
        
        ORIGINAL PROBLEM:
        {canonical_data}
        
        CURRENT VARIANT:
        {variant_data}
        
        QUALITY FEEDBACK:
        {quality_feedback}
        
        Apply the improvement suggestions while maintaining format compliance.
        Return the refined variant as JSON with all required fields.
        """
        
        return self.llm_service.call_llm(
            prompt_name="custom_refinement",
            task_type=LLMTaskType.GENERATION,
            variables={"refinement_prompt": refinement_prompt},
            custom_system="You are an expert content refiner. Improve educational content based on detailed feedback."
        )
    
    def _validate_variant_consistency(
        self, 
        canonical_data: Dict[str, Any], 
        variants: Dict[str, Any]
    ) -> LLMResponse:
        """Validate consistency across all generated variants."""
        
        consistency_prompt = f"""
        Validate consistency across all generated problem variants.
        
        ORIGINAL PROBLEM:
        {canonical_data}
        
        GENERATED VARIANTS:
        {variants}
        
        Check for consistency and return JSON:
        {{
          "overall_consistency": 0.0-1.0,
          "physics_consistency": 0.0-1.0,
          "numerical_consistency": 0.0-1.0,
          "concept_consistency": 0.0-1.0,
          "inconsistencies_found": ["inconsistency1", "inconsistency2"],
          "consistency_strengths": ["strength1", "strength2"],
          "recommendations": ["rec1", "rec2"]
        }}
        """
        
        return self.llm_service.call_llm(
            prompt_name="custom_consistency",
            task_type=LLMTaskType.VALIDATION,
            variables={"consistency_prompt": consistency_prompt},
            custom_system="You are an expert content consistency validator. Ensure coherence across problem variants."
        )
    
    def get_workflow_history(self) -> List[Dict[str, Any]]:
        """Get history of workflow executions."""
        return self.workflow_history
    
    def analyze_workflow_performance(self) -> Dict[str, Any]:
        """Analyze performance across workflow executions."""
        if not self.workflow_history:
            return {"message": "No workflow history available"}
        
        total_workflows = len(self.workflow_history)
        successful_workflows = sum(1 for w in self.workflow_history if w["success"])
        
        avg_variants_per_workflow = sum(w["total_variants"] for w in self.workflow_history) / total_workflows
        avg_quality_scores = {}
        
        for workflow in self.workflow_history:
            for format_type, score in workflow.get("quality_scores", {}).items():
                if format_type not in avg_quality_scores:
                    avg_quality_scores[format_type] = []
                avg_quality_scores[format_type].append(score)
        
        for format_type in avg_quality_scores:
            scores = avg_quality_scores[format_type]
            avg_quality_scores[format_type] = sum(scores) / len(scores)
        
        return {
            "total_workflows": total_workflows,
            "success_rate": successful_workflows / total_workflows,
            "avg_variants_per_workflow": avg_variants_per_workflow,
            "avg_quality_by_format": avg_quality_scores,
            "workflow_efficiency": "high" if successful_workflows / total_workflows > 0.8 else "moderate"
        }


# Integration with existing workflow
class EnhancedProblemGenerationWorkflow:
    """Enhanced workflow that chooses between direct LLM and agentic approaches."""
    
    def __init__(self, model: str = "gpt-5"):
        self.model = model
        self.llm_service = get_llm_service()
        self.agentic_generator = AgenticProblemGenerator()
    
    def generate_problem_variants(
        self,
        canonical_data: Dict[str, Any],
        target_formats: List[str],
        use_agentic: Optional[bool] = None,
        quality_threshold: float = 0.8
    ) -> Dict[str, Any]:
        """
        Generate problem variants using optimal approach.
        
        Automatically chooses between direct LLM calls and agentic workflow
        based on complexity and requirements.
        """
        
        # Determine complexity
        complexity_score = self._assess_complexity(canonical_data, target_formats)
        
        # Choose approach
        if use_agentic is None:
            use_agentic = complexity_score > 0.6 or len(target_formats) > 3
        
        print(f"📊 Complexity Score: {complexity_score:.2f}")
        print(f"🎯 Using {'Agentic Workflow' if use_agentic else 'Direct LLM'}")
        
        if use_agentic:
            return self.agentic_generator.generate_problem_variants_agentic(
                canonical_data, target_formats, quality_threshold
            )
        else:
            return self._generate_variants_direct(canonical_data, target_formats)
    
    def _assess_complexity(self, canonical_data: Dict[str, Any], target_formats: List[str]) -> float:
        """Assess complexity to determine optimal generation approach."""
        
        complexity_factors = {
            "num_formats": min(len(target_formats) / 6.0, 1.0),  # More formats = more complex
            "has_diagrams": 0.3 if canonical_data.get("has_diagram", False) else 0.0,
            "difficulty": canonical_data.get("difficulty", 1) / 3.0,
            "topic_count": min(len(canonical_data.get("topics", [])) / 5.0, 1.0),
            "solution_complexity": 0.5 if len(canonical_data.get("solution_latex", "")) > 200 else 0.2
        }
        
        return sum(complexity_factors.values()) / len(complexity_factors)
    
    def _generate_variants_direct(self, canonical_data: Dict[str, Any], target_formats: List[str]) -> Dict[str, Any]:
        """Generate variants using direct LLM calls for simpler cases."""
        
        variants = {}
        
        for format_type in target_formats:
            try:
                # Use unified LLM service for direct generation
                response = self.llm_service.generate_derived_problem(
                    subject=canonical_data.get("subject", "physics"),
                    chapter=canonical_data.get("chapter", ""),
                    topics=canonical_data.get("topics", []),
                    statement=canonical_data.get("statement_text", ""),
                    solution=canonical_data.get("solution_latex", ""),
                    answer_data=canonical_data.get("answer_data", {}),
                    target_format=format_type,
                    format_spec=f"Generate {format_type} format",
                    output_format="Standard JSON format"
                )
                
                if response.success and response.parsed_data:
                    variants[format_type] = response.parsed_data
                
            except Exception as e:
                print(f"❌ Direct generation failed for {format_type}: {e}")
        
        return {
            "success": True,
            "approach": "direct_llm",
            "variants": variants,
            "total_variants": len(variants)
        }


if __name__ == "__main__":
    # Test the enhanced agentic workflow
    print("🤖 Testing Enhanced Agentic Problem Generation")
    print("=" * 50)
    
    # Sample canonical data
    canonical = {
        "subject": "physics",
        "chapter": "Rotational Motion",
        "topics": ["angular momentum", "conservation laws"],
        "difficulty": 2,
        "statement_text": "A wheel rotates at 300 rpm. Find the angle rotated in 1 second.",
        "solution_latex": r"\omega = 10\pi \text{ rad/s}, \theta = 10\pi \text{ rad}",
        "answer_data": {"value": "10π rad"}
    }
    
    # Test enhanced workflow
    workflow = EnhancedProblemGenerationWorkflow()
    
    result = workflow.generate_problem_variants(
        canonical_data=canonical,
        target_formats=["mcq_single", "integer_type", "assertion_reason"],
        quality_threshold=0.7
    )
    
    print(f"\n✅ Workflow Result:")
    print(f"   Approach: {result.get('approach', 'agentic')}")
    print(f"   Variants Generated: {result.get('total_variants', 0)}")
    print(f"   Success: {result.get('success', False)}")