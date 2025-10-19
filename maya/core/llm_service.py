"""
Unified LLM Service for Maya.

This module provides a centralized interface for all LLM operations including:
1. Model selection and configuration
2. Prompt management and templates
3. Response parsing and validation
4. Error handling and fallbacks
"""

import os
import json
from enum import Enum
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel


class LLMTaskType(str, Enum):
    """Types of LLM tasks with different model requirements."""
    EXTRACTION = "extraction"          # Extract structured data from text
    GENERATION = "generation"          # Generate new content
    CLASSIFICATION = "classification"  # Classify or categorize content
    REASONING = "reasoning"           # Complex reasoning tasks
    VALIDATION = "validation"         # Validate content quality


class ModelTier(str, Enum):
    """Model performance tiers."""
    PREMIUM = "premium"      # Best performance, highest cost (GPT-4, GPT-5)
    STANDARD = "standard"    # Good performance, moderate cost (GPT-4o)
    EFFICIENT = "efficient"  # Fast, cost-effective (GPT-4o-mini)


@dataclass
class LLMConfig:
    """Configuration for LLM models and tasks."""
    
    # Model mappings by tier
    models: Dict[ModelTier, str] = None
    
    # Task-specific model assignments
    task_models: Dict[LLMTaskType, ModelTier] = None
    
    # Reasoning effort settings for GPT-5
    reasoning_effort: Dict[LLMTaskType, str] = None
    
    # Response format preferences
    use_response_format: bool = True
    use_structured_outputs: bool = True
    
    # Retry and timeout settings
    max_retries: int = 3
    timeout_seconds: int = 60
    
    # Agent SDK integration
    use_agent_sdk: bool = True
    
    def __post_init__(self):
        if self.models is None:
            self.models = {
                ModelTier.PREMIUM: "gpt-5",           # Best reasoning for complex tasks
                ModelTier.STANDARD: "gpt-5-mini",     # Good performance, faster
                ModelTier.EFFICIENT: "gpt-5-mini"     # Fast classification/extraction
            }
        
        if self.task_models is None:
            self.task_models = {
                LLMTaskType.EXTRACTION: ModelTier.EFFICIENT,     # Fast extraction with gpt-5-mini
                LLMTaskType.GENERATION: ModelTier.PREMIUM,       # Quality generation with gpt-5 reasoning
                LLMTaskType.CLASSIFICATION: ModelTier.EFFICIENT, # Simple classification with gpt-5-mini
                LLMTaskType.REASONING: ModelTier.PREMIUM,        # Complex reasoning with gpt-5
                LLMTaskType.VALIDATION: ModelTier.STANDARD       # Validation with gpt-5-mini
            }
        
        if self.reasoning_effort is None:
            self.reasoning_effort = {
                LLMTaskType.EXTRACTION: "low",        # Simple extraction
                LLMTaskType.GENERATION: "low",        # Fast generation for testing
                LLMTaskType.CLASSIFICATION: "low",    # Simple classification
                LLMTaskType.REASONING: "low",         # Fast reasoning for testing
                LLMTaskType.VALIDATION: "low"         # Fast validation for testing
            }


class PromptTemplate(BaseModel):
    """Template for LLM prompts."""
    name: str
    task_type: LLMTaskType
    system_message: str
    user_template: str
    reasoning_effort: Optional[str] = None
    response_schema: Optional[Dict[str, Any]] = None
    
    def format(self, **kwargs) -> str:
        """Format the user template with provided variables."""
        return self.user_template.format(**kwargs)


class LLMResponse(BaseModel):
    """Standardized LLM response."""
    success: bool
    content: str
    parsed_data: Optional[Dict[str, Any]] = None
    model_used: str
    task_type: LLMTaskType
    usage: Optional[Dict[str, Any]] = None
    reasoning_tokens: Optional[int] = None
    error_message: Optional[str] = None
    retry_count: int = 0


class UnifiedLLMService:
    """Centralized LLM service for all Maya operations."""
    
    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or LLMConfig()
        self.client = None
        self.agent_client = None
        self.prompts: Dict[str, PromptTemplate] = {}
        self._setup_clients()
        self._load_prompts()
    
    def _setup_clients(self):
        """Setup OpenAI clients with error handling."""
        try:
            from openai import OpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                print("⚠️  Warning: OPENAI_API_KEY not set. LLM features disabled.")
                return
            
            # Standard OpenAI client
            self.client = OpenAI(api_key=api_key)
            
            # Try to setup Agent SDK client if enabled
            if self.config.use_agent_sdk:
                try:
                    # Check if we're already using Agent SDK in the project
                    from maya.cli.chat_integration import get_chat_client
                    self.agent_client = get_chat_client()
                    print(f"✅ LLM Service initialized with Agent SDK integration")
                except ImportError:
                    print(f"✅ LLM Service initialized (Agent SDK not available)")
            else:
                print(f"✅ LLM Service initialized")
            
        except ImportError:
            print("❌ OpenAI library not installed. Install with: pip install openai")
        except Exception as e:
            print(f"❌ LLM client setup failed: {e}")
    
    def _load_prompts(self):
        """Load predefined prompt templates."""
        
        # LaTeX Extraction Prompt with structured schema
        self.prompts["latex_extraction"] = PromptTemplate(
            name="latex_extraction",
            task_type=LLMTaskType.EXTRACTION,
            system_message="You are an expert LaTeX and physics problem analyzer. Extract structured information accurately.",
            user_template="""
Analyze this LaTeX physics problem and extract structured information.

INPUT LaTeX:
{latex_content}

RULES:
1. Extract actual content from LaTeX, don't make up new content
2. For difficulty: Easy=1, Medium=2, Hard=3 (infer from complexity)
3. Extract topics from metadata comments (% topic:) if present
4. Find correct answer by looking for \\ans marker
5. Keep original LaTeX formatting in solution_latex
6. Use lowercase for subject
7. Escape backslashes in LaTeX content for JSON (use \\\\)
            """,
            reasoning_effort="low",
            response_schema={
                "type": "object",
                "properties": {
                    "subject": {"type": "string", "enum": ["physics", "math", "biology"]},
                    "chapter": {"type": "string"},
                    "topics": {"type": "array", "items": {"type": "string"}},
                    "difficulty": {"type": "integer", "minimum": 1, "maximum": 3},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "concepts": {"type": "array", "items": {"type": "string"}},
                    "statement_text": {"type": "string"},
                    "statement_latex": {"type": "string"},
                    "original_type": {"type": "string", "enum": ["mcq_single", "mcq_multi", "subjective", "integer_type", "assertion_reason", "match_type"]},
                    "has_diagram": {"type": "boolean"},
                    "solution_approach": {"type": "string"},
                    "solution_steps": {"type": "array", "items": {"type": "string"}},
                    "solution_latex": {"type": "string"},
                    "answer_data": {"type": "object"}
                },
                "required": ["subject", "chapter", "topics", "difficulty", "statement_text", "statement_latex", "original_type", "solution_approach", "solution_latex", "answer_data"]
            }
        )
        
        # Problem Generation Prompt
        self.prompts["problem_generation"] = PromptTemplate(
            name="problem_generation", 
            task_type=LLMTaskType.GENERATION,
            system_message="You are an expert physics problem creator. Generate high-quality problems following exact specifications. Always return valid JSON.",
            user_template="""
Convert this problem to {target_format} format and return as JSON.

ORIGINAL PROBLEM:
Subject: {subject}
Chapter: {chapter}
Topics: {topics}
Statement: {statement}
Solution: {solution}
Answer: {answer_data}

IMPORTANT: Keep the EXACT SAME physics content, concepts, and numerical values. Only change HOW the question is asked.

FORMAT REQUIREMENTS for {target_format}:
{format_spec}

OUTPUT: Return a JSON object with these fields:
{{
  "problem_statement": "LaTeX formatted problem statement",
  "options": {{"A": "option1", "B": "option2", "C": "option3", "D": "option4"}},
  "correct_answer": "A" or ["A", "C"] for multiple choice,
  "solution": "Complete LaTeX solution",
  "concept_explanation": "Brief explanation",
  "latex_output": "Complete standalone LaTeX document"
}}

CRITICAL RULES:
- DO NOT change the physics content or concepts
- DO NOT change numerical values or calculations
- ONLY change the question format/style
- Return ONLY valid JSON, no additional text
- Use proper LaTeX formatting with escaped backslashes (\\\\)
            """,
            reasoning_effort="high"
        )
        
        # Classification Prompt
        self.prompts["content_classification"] = PromptTemplate(
            name="content_classification",
            task_type=LLMTaskType.CLASSIFICATION,
            system_message="You are an expert content classifier. Analyze content and return structured classifications.",
            user_template="""
Classify this educational content:

CONTENT:
{content}

Return JSON with:
{{
  "subject": "physics|math|biology|chemistry",
  "difficulty": 1-3,
  "topics": ["topic1", "topic2"],
  "content_type": "problem|solution|explanation|example",
  "quality_score": 0.0-1.0,
  "confidence": 0.0-1.0
}}
            """,
            temperature=0.1,
            max_tokens=500
        )
        
        # Validation Prompt
        self.prompts["content_validation"] = PromptTemplate(
            name="content_validation",
            task_type=LLMTaskType.VALIDATION,
            system_message="You are an expert content validator. Check content quality and correctness.",
            user_template="""
Validate this educational content for quality and correctness:

CONTENT:
{content}

Check for:
1. Scientific accuracy
2. Mathematical correctness
3. Clarity and completeness
4. Appropriate difficulty level

Return JSON:
{{
  "is_valid": true/false,
  "quality_score": 0.0-1.0,
  "issues": ["issue1", "issue2"],
  "suggestions": ["suggestion1", "suggestion2"]
}}
            """,
            reasoning_effort="low"
        )
        
        # Match Type Generation Prompt
        self.prompts["match_type_generation"] = PromptTemplate(
            name="match_type_generation",
            task_type=LLMTaskType.GENERATION,
            system_message="You are an expert at creating table-based matching problems. Generate proper LaTeX table format.",
            user_template="""
Create a match type problem with proper table formatting.

ORIGINAL PROBLEM:
{original_content}

Generate a match type problem with:
1. Proper LaTeX table structure using \\begin{{table}}[h]\\centering\\begin{{tabular}}
2. Column I with items (A), (B), (C), (D)
3. Column II with items (P), (Q), (R)
4. Options showing matching combinations like (A)→Q, (B)→P, (C)→R, (D)→P,R
5. Proper table formatting with \\hline and column specifications
6. Use tasks package for options

Return JSON:
{{
  "problem_statement": "LaTeX problem statement",
  "column_i_items": {{"A": "item1", "B": "item2", "C": "item3", "D": "item4"}},
  "column_ii_items": {{"P": "match1", "Q": "match2", "R": "match3"}},
  "options": {{"A": "matching option A", "B": "matching option B", "C": "matching option C", "D": "matching option D"}},
  "correct_answer": "A/B/C/D",
  "solution": "Complete LaTeX solution explaining matches",
  "latex_output": "Complete LaTeX with proper table formatting"
}}
            """,
            reasoning_effort="high"
        )
        
        # Comprehension Generation Prompt
        self.prompts["comprehension_generation"] = PromptTemplate(
            name="comprehension_generation",
            task_type=LLMTaskType.GENERATION,
            system_message="You are an expert at creating comprehension passages with multiple related problems.",
            user_template="""
Create a comprehension passage with multiple related problems.

ORIGINAL PROBLEM:
{original_content}

Generate a comprehension format with:
1. Descriptive passage or situation (Passage I, II, etc.)
2. TikZ diagram if appropriate (graphs, figures)
3. 2-4 related MCQ single correct problems
4. Each sub-problem numbered with tasks package
5. Detailed solutions for each sub-problem
6. Coherent narrative throughout

Return JSON:
{{
  "passage_title": "Passage I",
  "passage_content": "Descriptive situation or context",
  "tikz_diagram": "TikZ code for diagram (optional)",
  "sub_problems": [
    {{
      "problem_text": "Question 1",
      "options": {{"A": "option1", "B": "option2", "C": "option3", "D": "option4"}},
      "correct_answer": "A/B/C/D"
    }}
  ],
  "solutions": ["Solution 1", "Solution 2"],
  "latex_output": "Complete LaTeX with passage and problems"
}}
            """,
            reasoning_effort="high"
        )
        
        # Vision: Image to LaTeX Conversion
        self.prompts["image_to_latex"] = PromptTemplate(
            name="image_to_latex",
            task_type=LLMTaskType.GENERATION,
            system_message="You are an expert at converting physics/math problem images to LaTeX. Generate clean, compilable LaTeX code.",
            user_template="""
Analyze this physics/math problem image and convert it to clean LaTeX format.

Include:
1. Problem statement with proper LaTeX formatting
2. Multiple choice options if present (use tasks package)
3. Diagrams as TikZ code if possible
4. Solution if visible
5. Proper mathematical notation

Return only the LaTeX content, no explanations.
            """,
            reasoning_effort="high"
        )
        
        # Vision: Cross-validation and Enhancement
        self.prompts["image_latex_validation"] = PromptTemplate(
            name="image_latex_validation",
            task_type=LLMTaskType.VALIDATION,
            system_message="You are an expert at validating and enhancing LaTeX content against source images. Ensure accuracy and completeness.",
            user_template="""
Compare this LaTeX content with the source image and enhance it:

EXISTING LATEX:
{latex_content}

Tasks:
1. Verify the LaTeX matches the image content
2. Add any missing elements (diagrams, options, solutions)
3. Improve mathematical notation and formatting
4. Ensure completeness and accuracy
5. Add TikZ diagrams if the image contains figures

Return the enhanced LaTeX content, or the original if no improvements needed.
            """,
            reasoning_effort="high"
        )
    
    def call_llm(
        self,
        prompt_name: str,
        task_type: LLMTaskType,
        variables: Dict[str, Any],
        custom_system: Optional[str] = None,
        custom_reasoning_effort: Optional[str] = None,
        use_structured_output: Optional[bool] = None
    ) -> LLMResponse:
        """
        Make a unified LLM call with standardized error handling.
        
        Args:
            prompt_name: Name of the prompt template to use
            task_type: Type of task for model selection
            variables: Variables to substitute in the prompt
            custom_system: Override system message
            custom_temperature: Override temperature
            custom_max_tokens: Override max tokens
        """
        
        if not self.client:
            return LLMResponse(
                success=False,
                content="",
                model_used="none",
                task_type=task_type,
                error_message="LLM client not available"
            )
        
        # Get prompt template
        if prompt_name not in self.prompts:
            return LLMResponse(
                success=False,
                content="",
                model_used="none", 
                task_type=task_type,
                error_message=f"Prompt template '{prompt_name}' not found"
            )
        
        prompt = self.prompts[prompt_name]
        
        # Select model based on task type
        model_tier = self.config.task_models.get(task_type, ModelTier.STANDARD)
        model_name = self.config.models[model_tier]
        
        # Prepare parameters
        system_message = custom_system or prompt.system_message
        reasoning_effort = custom_reasoning_effort or prompt.reasoning_effort or self.config.reasoning_effort.get(task_type, "medium")
        use_structured = use_structured_output if use_structured_output is not None else self.config.use_structured_outputs
        
        # Format user message
        try:
            user_message = prompt.format(**variables)
        except KeyError as e:
            return LLMResponse(
                success=False,
                content="",
                model_used=model_name,
                task_type=task_type,
                error_message=f"Missing template variable: {e}"
            )
        
        # Make LLM call with retries
        for attempt in range(self.config.max_retries):
            try:
                # Prepare call parameters using modern OpenAI API
                call_params = {
                    "model": model_name,
                    "messages": [
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": user_message}
                    ]
                }
                
                # Add GPT-5 specific parameters
                if model_name.startswith("gpt-5"):
                    call_params["reasoning_effort"] = reasoning_effort
                    print(f"🧠 LLM Call: {prompt_name} using {model_name} (reasoning: {reasoning_effort}, attempt {attempt + 1})")
                    
                    # Use structured outputs for JSON tasks
                    if (use_structured and 
                        task_type in [LLMTaskType.EXTRACTION, LLMTaskType.CLASSIFICATION, LLMTaskType.VALIDATION] and
                        prompt.response_schema):
                        call_params["response_format"] = {
                            "type": "json_schema",
                            "json_schema": {
                                "name": f"{task_type.value}_response",
                                "schema": prompt.response_schema
                            }
                        }
                    elif task_type in [LLMTaskType.EXTRACTION, LLMTaskType.CLASSIFICATION, LLMTaskType.VALIDATION, LLMTaskType.GENERATION]:
                        call_params["response_format"] = {"type": "json_object"}
                else:
                    print(f"🧠 LLM Call: {prompt_name} using {model_name} (attempt {attempt + 1})")
                
                response = self.client.chat.completions.create(**call_params)
                
                content = response.choices[0].message.content.strip()
                
                # Extract usage information
                usage_info = {}
                reasoning_tokens = None
                if response.usage:
                    usage_info = {
                        "prompt_tokens": getattr(response.usage, "prompt_tokens", 0),
                        "completion_tokens": getattr(response.usage, "completion_tokens", 0),
                        "total_tokens": getattr(response.usage, "total_tokens", 0)
                    }
                    # GPT-5 specific reasoning tokens
                    if hasattr(response.usage, "reasoning_tokens"):
                        reasoning_tokens = response.usage.reasoning_tokens
                        usage_info["reasoning_tokens"] = reasoning_tokens
                
                # Try to parse JSON if expected
                parsed_data = None
                if task_type in [LLMTaskType.EXTRACTION, LLMTaskType.CLASSIFICATION, LLMTaskType.VALIDATION, LLMTaskType.GENERATION]:
                    parsed_data = self._parse_json_response(content)
                
                total_tokens = usage_info.get("total_tokens", 0)
                reasoning_info = f" (reasoning: {reasoning_tokens})" if reasoning_tokens else ""
                print(f"✅ LLM Success: {total_tokens} tokens used{reasoning_info}")
                
                return LLMResponse(
                    success=True,
                    content=content,
                    parsed_data=parsed_data,
                    model_used=model_name,
                    task_type=task_type,
                    usage=usage_info,
                    reasoning_tokens=reasoning_tokens,
                    retry_count=attempt
                )
                
            except json.JSONDecodeError as e:
                print(f"❌ JSON parsing error (attempt {attempt + 1}): {e}")
                if attempt == self.config.max_retries - 1:
                    return LLMResponse(
                        success=False,
                        content=content if 'content' in locals() else "",
                        model_used=model_name,
                        task_type=task_type,
                        error_message=f"JSON parsing failed: {e}",
                        retry_count=attempt + 1
                    )
            
            except Exception as e:
                print(f"❌ LLM error (attempt {attempt + 1}): {e}")
                if attempt == self.config.max_retries - 1:
                    return LLMResponse(
                        success=False,
                        content="",
                        model_used=model_name,
                        task_type=task_type,
                        error_message=str(e),
                        retry_count=attempt + 1
                    )
        
        # Should not reach here
        return LLMResponse(
            success=False,
            content="",
            model_used=model_name,
            task_type=task_type,
            error_message="Max retries exceeded",
            retry_count=self.config.max_retries
        )
    
    def _parse_json_response(self, content: str) -> Optional[Dict[str, Any]]:
        """Parse JSON response with cleanup."""
        try:
            # Clean up markdown code blocks
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            
            return json.loads(content.strip())
            
        except json.JSONDecodeError:
            return None
    
    def extract_canonical_data(self, latex_content: str) -> LLMResponse:
        """Extract canonical problem data from LaTeX."""
        return self.call_llm(
            prompt_name="latex_extraction",
            task_type=LLMTaskType.EXTRACTION,
            variables={"latex_content": latex_content},
            use_structured_output=True
        )
    
    def generate_derived_problem(
        self,
        subject: str,
        chapter: str,
        topics: List[str],
        statement: str,
        solution: str,
        answer_data: Dict[str, Any],
        target_format: str,
        format_spec: str,
        output_format: str
    ) -> LLMResponse:
        """Generate a derived problem in specified format."""
        return self.call_llm(
            prompt_name="problem_generation",
            task_type=LLMTaskType.GENERATION,
            variables={
                "subject": subject,
                "chapter": chapter,
                "topics": topics,
                "statement": statement,
                "solution": solution,
                "answer_data": answer_data,
                "target_format": target_format,
                "format_spec": format_spec,
                "output_format": output_format
            },
            custom_reasoning_effort="high"
        )
    
    def classify_content(self, content: str) -> LLMResponse:
        """Classify educational content."""
        return self.call_llm(
            prompt_name="content_classification",
            task_type=LLMTaskType.CLASSIFICATION,
            variables={"content": content}
        )
    
    def validate_content(self, content: str) -> LLMResponse:
        """Validate content quality and correctness."""
        return self.call_llm(
            prompt_name="content_validation",
            task_type=LLMTaskType.VALIDATION,
            variables={"content": content}
        )
    
    def get_model_for_task(self, task_type: LLMTaskType) -> str:
        """Get the model name for a specific task type."""
        tier = self.config.task_models.get(task_type, ModelTier.STANDARD)
        return self.config.models[tier]
    
    def update_config(self, **kwargs):
        """Update configuration parameters."""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
    
    def add_prompt_template(self, template: PromptTemplate):
        """Add a new prompt template."""
        self.prompts[template.name] = template
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get usage statistics (placeholder for future implementation)."""
        return {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "tokens_used": 0,
            "models_used": list(self.config.models.values())
        }
    
    def should_use_agentic_workflow(self, task_type: LLMTaskType, complexity_score: float = 0.5) -> bool:
        """Determine if a task should use agentic workflow instead of direct LLM."""
        
        # Use agentic workflow for complex reasoning tasks
        agentic_tasks = {
            LLMTaskType.REASONING: 0.3,    # Use agents for moderate+ reasoning
            LLMTaskType.GENERATION: 0.7,   # Use agents for complex generation
            LLMTaskType.VALIDATION: 0.8    # Use agents for complex validation
        }
        
        threshold = agentic_tasks.get(task_type, 1.0)  # Default to direct LLM
        return complexity_score >= threshold
    
    def call_with_agent_sdk(
        self,
        task_description: str,
        context: Dict[str, Any],
        tools: Optional[List[str]] = None
    ) -> LLMResponse:
        """Use OpenAI Agent SDK for complex multi-step tasks."""
        
        if not self.agent_client:
            return LLMResponse(
                success=False,
                content="",
                model_used="none",
                task_type=LLMTaskType.REASONING,
                error_message="Agent SDK not available"
            )
        
        try:
            # Use the existing chat integration for agent-based tasks
            # This would integrate with the existing Maya agent tools
            print(f"🤖 Agent SDK Call: {task_description}")
            
            # For now, return a placeholder - this would be implemented
            # to use the actual Agent SDK with Maya's tool ecosystem
            return LLMResponse(
                success=True,
                content="Agent SDK integration placeholder",
                model_used="agent-sdk",
                task_type=LLMTaskType.REASONING,
                usage={"agent_steps": 1}
            )
            
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model_used="agent-sdk",
                task_type=LLMTaskType.REASONING,
                error_message=f"Agent SDK error: {e}"
            )
    
    def call_vision_llm(
        self,
        prompt_name: str,
        task_type: LLMTaskType,
        image_base64: str,
        variables: Dict[str, Any],
        custom_system: Optional[str] = None,
        custom_reasoning_effort: Optional[str] = None
    ) -> LLMResponse:
        """
        Make a vision LLM call with image input using the unified service.
        
        Args:
            prompt_name: Name of the prompt template to use
            task_type: Type of task for model selection
            image_base64: Base64 encoded image
            variables: Variables to substitute in the prompt
            custom_system: Override system message
            custom_reasoning_effort: Override reasoning effort
        """
        
        if not self.client:
            return LLMResponse(
                success=False,
                content="",
                model_used="none",
                task_type=task_type,
                error_message="LLM client not available"
            )
        
        # Get prompt template
        if prompt_name not in self.prompts:
            return LLMResponse(
                success=False,
                content="",
                model_used="none", 
                task_type=task_type,
                error_message=f"Prompt template '{prompt_name}' not found"
            )
        
        prompt = self.prompts[prompt_name]
        
        # Use vision-capable model (GPT-4o)
        model_name = "gpt-4o"
        
        # Prepare parameters
        system_message = custom_system or prompt.system_message
        reasoning_effort = custom_reasoning_effort or prompt.reasoning_effort or self.config.reasoning_effort.get(task_type, "medium")
        
        # Format user message
        try:
            user_text = prompt.format(**variables)
        except KeyError as e:
            return LLMResponse(
                success=False,
                content="",
                model_used=model_name,
                task_type=task_type,
                error_message=f"Missing variable in prompt: {e}"
            )
        
        # Prepare messages with image
        messages = [
            {
                "role": "system",
                "content": system_message
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": user_text
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}"
                        }
                    }
                ]
            }
        ]
        
        # Make the API call
        try:
            # Check if model supports reasoning effort (only o1 models do)
            call_params = {
                "model": model_name,
                "messages": messages
            }
            
            # Only add reasoning_effort for o1 models
            if model_name.startswith("o1") and reasoning_effort:
                call_params["reasoning_effort"] = reasoning_effort
            
            response = self.client.chat.completions.create(**call_params)
            
            content = response.choices[0].message.content
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
            
            # Add reasoning tokens if available
            reasoning_tokens = getattr(response.usage, 'reasoning_tokens', None)
            
            return LLMResponse(
                success=True,
                content=content,
                model_used=model_name,
                task_type=task_type,
                usage=usage,
                reasoning_tokens=reasoning_tokens
            )
            
        except Exception as e:
            return LLMResponse(
                success=False,
                content="",
                model_used=model_name,
                task_type=task_type,
                error_message=str(e)
            )


# Global LLM service instance
_llm_service = None

def get_llm_service(config: Optional[LLMConfig] = None) -> UnifiedLLMService:
    """Get the global LLM service instance."""
    global _llm_service
    if _llm_service is None:
        _llm_service = UnifiedLLMService(config)
    return _llm_service


# Convenience functions for common operations
def extract_from_latex(latex_content: str) -> LLMResponse:
    """Convenience function for LaTeX extraction."""
    service = get_llm_service()
    return service.extract_canonical_data(latex_content)


def generate_problem_variant(
    canonical_data: Dict[str, Any],
    target_format: str,
    format_spec: str,
    output_format: str
) -> LLMResponse:
    """Convenience function for problem generation."""
    service = get_llm_service()
    return service.generate_derived_problem(
        subject=canonical_data.get("subject", ""),
        chapter=canonical_data.get("chapter", ""),
        topics=canonical_data.get("topics", []),
        statement=canonical_data.get("statement_text", ""),
        solution=canonical_data.get("solution_latex", ""),
        answer_data=canonical_data.get("answer_data", {}),
        target_format=target_format,
        format_spec=format_spec,
        output_format=output_format
    )


if __name__ == "__main__":
    # Test the unified LLM service
    service = UnifiedLLMService()
    
    print("🧪 Testing Unified LLM Service")
    print("=" * 40)
    
    # Test extraction
    sample_latex = r"""
    % chapter: Rotational Motion
    % topics: [Angular momentum]
    \item Kepler's second law is based on
    \begin{tasks}(2)
    \task Newton's first law
    \task Conservation of angular momentum \ans
    \end{tasks}
    """
    
    response = service.extract_canonical_data(sample_latex)
    
    if response.success:
        print("✅ Extraction successful")
        print(f"   Model: {response.model_used}")
        print(f"   Tokens: {response.tokens_used}")
        if response.parsed_data:
            print(f"   Subject: {response.parsed_data.get('subject')}")
            print(f"   Chapter: {response.parsed_data.get('chapter')}")
    else:
        print(f"❌ Extraction failed: {response.error_message}")
    
    print(f"\n📊 Service Stats: {service.get_usage_stats()}")