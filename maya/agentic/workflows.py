"""High-level workflow utilities for Maya agents.

This module provides common workflow patterns and utilities for agent-based
problem generation and management tasks.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Tuple

from maya.agentic.agent import invoke_agent_tool, AgentError
from maya.agentic.curriculum import validate_selection, suggest_topics_for_chapter

logger = logging.getLogger(__name__)


class WorkflowError(Exception):
    """Base exception for workflow-related errors."""
    pass


class ProblemGenerationWorkflow:
    """Workflow for generating problems and their variants."""
    
    def __init__(self, model: str = "gpt-5-mini"):
        self.model = model
        
    def create_problem_set(
        self,
        subject: str = "physics",
        chapter: Optional[str] = None,
        topics: Optional[List[str]] = None,
        count: int = 5,
        difficulty_max: Optional[int] = None,
        include_variants: bool = False,
        variant_types: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create a comprehensive problem set with optional variants.
        
        Args:
            subject: Subject area (physics, math, biology)
            chapter: Specific chapter to focus on
            topics: List of topics to include
            count: Number of base problems to fetch
            difficulty_max: Maximum difficulty level
            include_variants: Whether to generate variants
            variant_types: Types of variants to generate
            
        Returns:
            Dictionary containing problem set information and results
            
        Raises:
            WorkflowError: If workflow execution fails
        """
        try:
            # Validate curriculum selection if provided
            if chapter and topics:
                is_valid, missing = validate_selection(chapter, topics)
                if not is_valid:
                    logger.warning(f"Invalid curriculum selection: {missing}")
                    
            # Fetch base problems
            get_args = {
                "subject": subject,
                "limit": count,
            }
            
            if topics:
                get_args["topics"] = topics
            if difficulty_max:
                get_args["difficulty_max"] = difficulty_max
                
            problems_result = invoke_agent_tool("get_problems", get_args)
            base_problems = problems_result.get("rows", [])
            
            if not base_problems:
                raise WorkflowError("No problems found matching criteria")
                
            result = {
                "base_problems": base_problems,
                "base_count": len(base_problems),
                "variants": {},
                "total_generated": 0,
            }
            
            # Generate variants if requested
            if include_variants and variant_types:
                for problem in base_problems[:3]:  # Limit to first 3 for variants
                    problem_id = problem["problem_id"]
                    problem_variants = {}
                    
                    for variant_type in variant_types:
                        try:
                            variant_result = invoke_agent_tool("generate_derived", {
                                "problem_id": problem_id,
                                "to_type": variant_type,
                                "use_llm": True,
                                "model": self.model,
                            })
                            problem_variants[variant_type] = variant_result
                            result["total_generated"] += 1
                            
                        except Exception as e:
                            logger.error(f"Failed to generate {variant_type} for {problem_id}: {e}")
                            problem_variants[variant_type] = {"error": str(e)}
                            
                    result["variants"][problem_id] = problem_variants
                    
            return result
            
        except Exception as e:
            logger.error(f"Problem set creation failed: {e}")
            raise WorkflowError(f"Failed to create problem set: {e}") from e
            
    def generate_dpp_with_variants(
        self,
        topics: Optional[List[str]] = None,
        count: int = 10,
        output_path: Optional[str] = None,
        include_mcq: bool = True,
        include_integer: bool = True,
        title: Optional[str] = None,
        structured: bool = True,
    ) -> Dict[str, Any]:
        """Generate a DPP with mixed problem types.
        
        Args:
            topics: Topics to include
            count: Total number of problems
            output_path: Output directory path (for structured) or file path
            include_mcq: Whether to include MCQ variants
            include_integer: Whether to include integer-type variants
            title: Custom title for the DPP
            structured: Whether to use structured format (recommended)
            
        Returns:
            Dictionary with DPP creation results
        """
        try:
            # Create base DPP with enhanced options
            dpp_args = {
                "count": count // 2,  # Half original, half variants
                "format": "structured" if structured else "simple",
                "include_solutions": True,
                "include_answer_key": True,
                "title": title or f"DPP with Variants - {', '.join(topics) if topics else 'Mixed Topics'}",
            }
            
            if topics:
                dpp_args["topics"] = topics
            if output_path:
                dpp_args["output"] = output_path
                
            dpp_result = invoke_agent_tool("create_dpp", dpp_args)
            
            # Get some problems for variant generation
            problems_result = invoke_agent_tool("get_problems", {
                "topics": topics,
                "limit": count // 2,
            })
            
            variant_results = []
            for problem in problems_result.get("rows", [])[:3]:
                problem_id = problem["problem_id"]
                
                if include_mcq:
                    try:
                        mcq_result = invoke_agent_tool("generate_derived", {
                            "problem_id": problem_id,
                            "to_type": "mcq_single",
                            "model": self.model,
                        })
                        variant_results.append(("mcq_single", mcq_result))
                    except Exception as e:
                        logger.error(f"MCQ generation failed for {problem_id}: {e}")
                        
                if include_integer:
                    try:
                        int_result = invoke_agent_tool("generate_derived", {
                            "problem_id": problem_id,
                            "to_type": "integer_type",
                            "model": self.model,
                        })
                        variant_results.append(("integer_type", int_result))
                    except Exception as e:
                        logger.error(f"Integer generation failed for {problem_id}: {e}")
                        
            result = {
                "dpp_result": dpp_result,
                "variants_generated": len(variant_results),
                "variant_details": variant_results,
            }
            
            # Add structured format specific information
            if structured and dpp_result.get("status") == "success":
                result.update({
                    "dpp_directory": dpp_result.get("output_path"),
                    "main_file": dpp_result.get("main_file"),
                    "answer_key_file": dpp_result.get("answer_key_file"),
                    "files_created": dpp_result.get("files_created"),
                })
                
            return result
            
        except Exception as e:
            logger.error(f"DPP with variants creation failed: {e}")
            raise WorkflowError(f"Failed to create DPP with variants: {e}") from e


class ReviewWorkflow:
    """Workflow for reviewing and managing generated content."""
    
    def batch_review_problems(
        self,
        problem_ids: List[str],
        derived_type: str,
        decision: str = "accept",
    ) -> Dict[str, Any]:
        """Review multiple problems in batch.
        
        Args:
            problem_ids: List of problem IDs to review
            derived_type: Type of derived problem to review
            decision: Review decision (accept/reject)
            
        Returns:
            Dictionary with batch review results
        """
        results = {
            "successful": [],
            "failed": [],
            "total_processed": 0,
        }
        
        for problem_id in problem_ids:
            try:
                review_result = invoke_agent_tool("review_problem", {
                    "problem_id": problem_id,
                    "derived_type": derived_type,
                    "decision": decision,
                })
                results["successful"].append({
                    "problem_id": problem_id,
                    "result": review_result,
                })
                results["total_processed"] += 1
                
            except Exception as e:
                logger.error(f"Review failed for {problem_id}: {e}")
                results["failed"].append({
                    "problem_id": problem_id,
                    "error": str(e),
                })
                
        return results


class CurriculumWorkflow:
    """Workflow for curriculum-based problem generation."""
    
    def generate_chapter_coverage(
        self,
        chapter: str,
        problems_per_topic: int = 2,
        max_topics: int = 10,
    ) -> Dict[str, Any]:
        """Generate problems to cover all topics in a chapter.
        
        Args:
            chapter: Chapter name
            problems_per_topic: Number of problems per topic
            max_topics: Maximum number of topics to cover
            
        Returns:
            Dictionary with coverage results
        """
        try:
            from maya.agentic.curriculum import topics_for
            
            chapter_topics = topics_for(chapter)[:max_topics]
            if not chapter_topics:
                raise WorkflowError(f"No topics found for chapter: {chapter}")
                
            coverage_results = {}
            total_problems = 0
            
            for topic in chapter_topics:
                try:
                    problems_result = invoke_agent_tool("get_problems", {
                        "topics": [topic],
                        "limit": problems_per_topic,
                    })
                    
                    topic_problems = problems_result.get("rows", [])
                    coverage_results[topic] = {
                        "problems_found": len(topic_problems),
                        "problems": topic_problems,
                    }
                    total_problems += len(topic_problems)
                    
                except Exception as e:
                    logger.error(f"Failed to get problems for topic {topic}: {e}")
                    coverage_results[topic] = {
                        "problems_found": 0,
                        "error": str(e),
                    }
                    
            return {
                "chapter": chapter,
                "topics_covered": len(coverage_results),
                "total_problems": total_problems,
                "coverage": coverage_results,
            }
            
        except Exception as e:
            logger.error(f"Chapter coverage generation failed: {e}")
            raise WorkflowError(f"Failed to generate chapter coverage: {e}") from e


def create_comprehensive_study_set(
    subject: str = "physics",
    chapters: Optional[List[str]] = None,
    difficulty_progression: bool = True,
    include_all_types: bool = True,
) -> Dict[str, Any]:
    """Create a comprehensive study set across multiple chapters.
    
    Args:
        subject: Subject area
        chapters: List of chapters to include (None for all)
        difficulty_progression: Whether to order by difficulty
        include_all_types: Whether to include all problem types
        
    Returns:
        Comprehensive study set information
    """
    workflow = ProblemGenerationWorkflow()
    curriculum_workflow = CurriculumWorkflow()
    
    try:
        if not chapters:
            from maya.agentic.curriculum import chapters as get_chapters
            chapters = get_chapters()[:5]  # Limit to first 5 chapters
            
        study_set = {
            "subject": subject,
            "chapters": [],
            "total_problems": 0,
            "problem_types": set(),
        }
        
        variant_types = ["mcq_single", "integer_type"] if include_all_types else []
        
        for chapter in chapters:
            chapter_result = workflow.create_problem_set(
                subject=subject,
                chapter=chapter,
                count=5,
                include_variants=include_all_types,
                variant_types=variant_types,
            )
            
            study_set["chapters"].append({
                "name": chapter,
                "problems": chapter_result["base_count"],
                "variants": chapter_result["total_generated"],
            })
            
            study_set["total_problems"] += chapter_result["base_count"]
            study_set["total_problems"] += chapter_result["total_generated"]
            
            # Track problem types
            for problem in chapter_result["base_problems"]:
                study_set["problem_types"].add(problem["type"])
                
        study_set["problem_types"] = list(study_set["problem_types"])
        
        return study_set
        
    except Exception as e:
        logger.error(f"Comprehensive study set creation failed: {e}")
        raise WorkflowError(f"Failed to create study set: {e}") from e