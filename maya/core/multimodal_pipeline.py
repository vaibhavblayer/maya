"""
Multi-Modal Ingestion Pipeline for Maya.

This module handles different input types and converges them into a unified pipeline:
1. Image-only input: Vision LLM → LaTeX generation → Unified pipeline
2. LaTeX-only input: Direct processing → Unified pipeline
3. Image + LaTeX input: Cross-validation → Enhanced LaTeX → Unified pipeline
"""

import os
import base64
from pathlib import Path
from typing import Dict, Any, Optional, Union, Tuple
from enum import Enum
from dataclasses import dataclass

from maya.core.llm_service import get_llm_service, LLMTaskType, LLMResponse
from maya.core.latex_pipeline import EnhancedLaTeXPipeline, CanonicalProblemData
from maya.core.ingestion import IngestionWorkflow, ChatModeReporter
from maya.core import schemas

from rich.console import Console
from rich.panel import Panel


class InputType(str, Enum):
    """Types of input for multi-modal processing."""
    IMAGE_ONLY = "image_only"
    LATEX_ONLY = "latex_only"
    IMAGE_AND_LATEX = "image_and_latex"


@dataclass
class MultiModalInput:
    """Input data for multi-modal processing."""
    input_type: InputType
    image_path: Optional[Path] = None
    latex_content: Optional[str] = None
    latex_path: Optional[Path] = None
    
    def __post_init__(self):
        """Validate input consistency."""
        if self.input_type == InputType.IMAGE_ONLY and not self.image_path:
            raise ValueError("Image path required for image-only input")
        elif self.input_type == InputType.LATEX_ONLY and not (self.latex_content or self.latex_path):
            raise ValueError("LaTeX content or path required for LaTeX-only input")
        elif self.input_type == InputType.IMAGE_AND_LATEX and not (self.image_path and (self.latex_content or self.latex_path)):
            raise ValueError("Both image and LaTeX required for combined input")


class MultiModalProcessor:
    """Multi-modal processor that handles different input types."""
    
    def __init__(self, chat_mode: bool = False):
        self.chat_mode = chat_mode
        self.console = Console() if chat_mode else None
        self.reporter = ChatModeReporter(self.console, chat_mode) if chat_mode else None
        
        # Initialize services
        self.llm_service = get_llm_service()
        self.latex_pipeline = EnhancedLaTeXPipeline()
        
        # Setup chat mode hooks if enabled
        if chat_mode:
            self._setup_chat_mode_hooks()
    
    def _setup_chat_mode_hooks(self):
        """Setup chat mode hooks for LLM visibility."""
        if not self.reporter:
            return
        
        # Hook into LLM service calls
        original_call_llm = self.llm_service.call_llm
        
        def chat_aware_call_llm(*args, **kwargs):
            prompt_name = args[0] if args else "unknown"
            task_type = args[1] if len(args) > 1 else LLMTaskType.GENERATION
            
            # Report call start
            model = self.llm_service.get_model_for_task(task_type)
            reasoning_effort = self.llm_service.config.reasoning_effort.get(task_type, "medium")
            
            self.reporter.report_llm_call(prompt_name, model, reasoning_effort)
            
            # Make the call
            response = original_call_llm(*args, **kwargs)
            
            # Report response
            self.reporter.report_llm_response(response, show_content=True)
            
            return response
        
        self.llm_service.call_llm = chat_aware_call_llm
    
    def process_multimodal_input(self, input_data: MultiModalInput) -> Dict[str, Any]:
        """Process multi-modal input and return unified results."""
        
        if self.chat_mode:
            self.console.print(f"🎯 [bold cyan]Multi-Modal Processing Started[/bold cyan]")
            self.console.print(f"📋 Input Type: [yellow]{input_data.input_type.value}[/yellow]")
        
        # Step 1: Generate or validate LaTeX based on input type
        latex_content = self._process_input_stage(input_data)
        
        if not latex_content:
            return {"success": False, "error": "Failed to generate/validate LaTeX content"}
        
        # Step 2: Process through unified pipeline
        if self.chat_mode:
            self.console.print(f"\n🔄 [cyan]Entering Unified Pipeline[/cyan]")
        
        unified_results = self._process_unified_pipeline(latex_content, input_data)
        
        return unified_results
    
    def _process_input_stage(self, input_data: MultiModalInput) -> Optional[str]:
        """Process input based on type to generate LaTeX content."""
        
        if input_data.input_type == InputType.IMAGE_ONLY:
            return self._process_image_only(input_data.image_path)
        
        elif input_data.input_type == InputType.LATEX_ONLY:
            return self._process_latex_only(input_data)
        
        elif input_data.input_type == InputType.IMAGE_AND_LATEX:
            return self._process_image_and_latex(input_data)
        
        return None
    
    def _process_image_only(self, image_path: Path) -> Optional[str]:
        """Process image-only input using vision LLM."""
        
        if self.chat_mode:
            self.console.print(f"\n📷 [magenta]Image-Only Processing[/magenta]")
            self.console.print(f"📁 Image: [blue]{image_path}[/blue]")
        
        try:
            # Encode image for vision LLM
            image_base64 = self._encode_image(image_path)
            
            if self.chat_mode:
                self.console.print(f"🔍 [yellow]Analyzing image with Vision LLM...[/yellow]")
            
            # Generate LaTeX from image
            latex_content = self._image_to_latex(image_base64, image_path)
            
            if latex_content and self.chat_mode:
                self.console.print(f"✅ [green]LaTeX generated from image[/green]")
                self.console.print(f"📄 Length: {len(latex_content)} characters")
                
                # Show preview
                preview = latex_content[:200] + "..." if len(latex_content) > 200 else latex_content
                preview_panel = Panel(
                    preview,
                    title="Generated LaTeX Preview",
                    border_style="green"
                )
                self.console.print(preview_panel)
            
            return latex_content
            
        except Exception as e:
            if self.chat_mode:
                self.console.print(f"❌ [red]Image processing failed: {e}[/red]")
            return None
    
    def _process_latex_only(self, input_data: MultiModalInput) -> Optional[str]:
        """Process LaTeX-only input."""
        
        if self.chat_mode:
            self.console.print(f"\n📄 [blue]LaTeX-Only Processing[/blue]")
        
        try:
            # Get LaTeX content
            if input_data.latex_content:
                latex_content = input_data.latex_content
            elif input_data.latex_path:
                latex_content = input_data.latex_path.read_text()
                if self.chat_mode:
                    self.console.print(f"📁 File: [blue]{input_data.latex_path}[/blue]")
            else:
                return None
            
            if self.chat_mode:
                self.console.print(f"✅ [green]LaTeX content loaded[/green]")
                self.console.print(f"📄 Length: {len(latex_content)} characters")
            
            return latex_content
            
        except Exception as e:
            if self.chat_mode:
                self.console.print(f"❌ [red]LaTeX processing failed: {e}[/red]")
            return None
    
    def _process_image_and_latex(self, input_data: MultiModalInput) -> Optional[str]:
        """Process combined image and LaTeX input with cross-validation."""
        
        if self.chat_mode:
            self.console.print(f"\n🔗 [magenta]Image + LaTeX Cross-Validation[/magenta]")
            self.console.print(f"📷 Image: [blue]{input_data.image_path}[/blue]")
            if input_data.latex_path:
                self.console.print(f"📄 LaTeX: [blue]{input_data.latex_path}[/blue]")
        
        try:
            # Get LaTeX content
            if input_data.latex_content:
                latex_content = input_data.latex_content
            else:
                latex_content = input_data.latex_path.read_text()
            
            # Encode image
            image_base64 = self._encode_image(input_data.image_path)
            
            if self.chat_mode:
                self.console.print(f"🔍 [yellow]Cross-validating image and LaTeX...[/yellow]")
            
            # Cross-validate and enhance
            enhanced_latex = self._cross_validate_and_enhance(image_base64, latex_content, input_data.image_path)
            
            if enhanced_latex and self.chat_mode:
                self.console.print(f"✅ [green]Cross-validation complete[/green]")
                self.console.print(f"📄 Enhanced LaTeX: {len(enhanced_latex)} characters")
                
                # Show what was enhanced
                if len(enhanced_latex) > len(latex_content):
                    self.console.print(f"📈 [cyan]Content enhanced: +{len(enhanced_latex) - len(latex_content)} characters[/cyan]")
            
            return enhanced_latex or latex_content
            
        except Exception as e:
            if self.chat_mode:
                self.console.print(f"❌ [red]Cross-validation failed: {e}[/red]")
            # Fallback to LaTeX-only processing
            return self._process_latex_only(input_data)
    
    def _encode_image(self, image_path: Path) -> str:
        """Encode image to base64 for vision LLM."""
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    
    def _image_to_latex(self, image_base64: str, image_path: Path) -> Optional[str]:
        """Convert image to LaTeX using vision LLM."""
        
        try:
            # Use unified LLM service for vision call
            response = self.llm_service.call_vision_llm(
                prompt_name="image_to_latex",
                task_type=LLMTaskType.GENERATION,
                image_base64=image_base64,
                variables={}
            )
            
            if not response.success:
                if self.chat_mode:
                    self.console.print(f"❌ [red]Vision LLM error: {response.error_message}[/red]")
                return None
            
            latex_content = response.content.strip()
            
            # Clean up the response
            if latex_content.startswith("```latex"):
                latex_content = latex_content[8:]
            if latex_content.startswith("```"):
                latex_content = latex_content[3:]
            if latex_content.endswith("```"):
                latex_content = latex_content[:-3]
            
            return latex_content.strip()
            
        except Exception as e:
            if self.chat_mode:
                self.console.print(f"❌ [red]Vision LLM error: {e}[/red]")
            return None
    
    def _cross_validate_and_enhance(self, image_base64: str, latex_content: str, image_path: Path) -> Optional[str]:
        """Cross-validate image and LaTeX, then enhance the LaTeX."""
        
        try:
            # Use unified LLM service for vision validation
            response = self.llm_service.call_vision_llm(
                prompt_name="image_latex_validation",
                task_type=LLMTaskType.VALIDATION,
                image_base64=image_base64,
                variables={"latex_content": latex_content}
            )
            
            if not response.success:
                if self.chat_mode:
                    self.console.print(f"❌ [red]Cross-validation error: {response.error_message}[/red]")
                return None
            
            enhanced_content = response.content.strip()
            
            # Clean up the response
            if enhanced_content.startswith("```latex"):
                enhanced_content = enhanced_content[8:]
            if enhanced_content.startswith("```"):
                enhanced_content = enhanced_content[3:]
            if enhanced_content.endswith("```"):
                enhanced_content = enhanced_content[:-3]
            
            return enhanced_content.strip()
            
        except Exception as e:
            if self.chat_mode:
                self.console.print(f"❌ [red]Cross-validation error: {e}[/red]")
            return None
    
    def _process_unified_pipeline(self, latex_content: str, input_data: MultiModalInput) -> Dict[str, Any]:
        """Process through the unified LaTeX pipeline."""
        
        try:
            # Create temporary file for pipeline processing
            import tempfile
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.tex', delete=False) as temp_file:
                temp_file.write(latex_content)
                temp_path = Path(temp_file.name)
            
            if self.chat_mode:
                self.console.print(f"🔄 [cyan]Processing through unified pipeline...[/cyan]")
            
            # Process through enhanced pipeline
            result = self.latex_pipeline.process_latex_file(temp_path)
            
            # Clean up temp file
            temp_path.unlink()
            
            if self.chat_mode:
                canonical = result["canonical"]
                derived = result["derived"]
                
                self.console.print(f"✅ [green]Unified pipeline complete[/green]")
                self.console.print(f"📊 Results:")
                self.console.print(f"   Subject: {canonical.subject.value}")
                self.console.print(f"   Chapter: {canonical.chapter}")
                self.console.print(f"   Topics: {canonical.topics[:2]}...")
                self.console.print(f"   Derived formats: {len(derived)}")
                
                # Show derived problem types
                valid_derived = sum(1 for d in derived.values() 
                                  if d.validation_result and d.validation_result.is_valid)
                self.console.print(f"   Valid derived: {valid_derived}/{len(derived)}")
            
            # Add input metadata to results
            result["input_metadata"] = {
                "input_type": input_data.input_type.value,
                "image_path": str(input_data.image_path) if input_data.image_path else None,
                "latex_path": str(input_data.latex_path) if input_data.latex_path else None,
                "processing_method": self._get_processing_method(input_data.input_type)
            }
            
            return {
                "success": True,
                "results": result,
                "latex_content": latex_content
            }
            
        except Exception as e:
            if self.chat_mode:
                self.console.print(f"❌ [red]Unified pipeline error: {e}[/red]")
            
            return {
                "success": False,
                "error": str(e),
                "latex_content": latex_content
            }
    
    def _get_processing_method(self, input_type: InputType) -> str:
        """Get description of processing method used."""
        methods = {
            InputType.IMAGE_ONLY: "Vision LLM → LaTeX Generation → Unified Pipeline",
            InputType.LATEX_ONLY: "Direct LaTeX → Unified Pipeline",
            InputType.IMAGE_AND_LATEX: "Cross-Validation → Enhanced LaTeX → Unified Pipeline"
        }
        return methods.get(input_type, "Unknown")


# Convenience functions for different input types
def process_image_only(image_path: Path, chat_mode: bool = False) -> Dict[str, Any]:
    """Process image-only input."""
    processor = MultiModalProcessor(chat_mode=chat_mode)
    input_data = MultiModalInput(
        input_type=InputType.IMAGE_ONLY,
        image_path=image_path
    )
    return processor.process_multimodal_input(input_data)


def process_latex_only(latex_path: Path, chat_mode: bool = False) -> Dict[str, Any]:
    """Process LaTeX-only input."""
    processor = MultiModalProcessor(chat_mode=chat_mode)
    input_data = MultiModalInput(
        input_type=InputType.LATEX_ONLY,
        latex_path=latex_path
    )
    return processor.process_multimodal_input(input_data)


def process_image_and_latex(image_path: Path, latex_path: Path, chat_mode: bool = False) -> Dict[str, Any]:
    """Process combined image and LaTeX input."""
    processor = MultiModalProcessor(chat_mode=chat_mode)
    input_data = MultiModalInput(
        input_type=InputType.IMAGE_AND_LATEX,
        image_path=image_path,
        latex_path=latex_path
    )
    return processor.process_multimodal_input(input_data)


if __name__ == "__main__":
    # Test the multi-modal processor
    print("🎯 Maya Multi-Modal Pipeline Test")
    print("=" * 50)
    
    # Test with demo content if available
    demo_path = Path("demo_content/src/src_tex")
    if demo_path.exists():
        latex_files = list(demo_path.glob("*.tex"))
        if latex_files:
            print(f"📄 Testing LaTeX-only processing...")
            result = process_latex_only(latex_files[0], chat_mode=True)
            
            if result["success"]:
                print(f"✅ Multi-modal processing successful!")
            else:
                print(f"❌ Processing failed: {result.get('error')}")
    
    print(f"\n🚀 Multi-modal pipeline ready!")
    print(f"   📷 Image-only: Vision LLM → LaTeX → Pipeline")
    print(f"   📄 LaTeX-only: Direct → Pipeline")
    print(f"   🔗 Both: Cross-validation → Enhanced → Pipeline")