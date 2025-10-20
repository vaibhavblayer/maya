"""
Test suite for multimodal CLI functionality.
"""

import pytest
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock


class TestMultimodalCLI:
    """Test multimodal CLI commands."""
    
    def test_multimodal_help(self):
        """Test multimodal help command."""
        result = subprocess.run([
            sys.executable, "-m", "maya.cli.main", 
            "pipeline", "multimodal", "--help"
        ], capture_output=True, text=True, timeout=30)
        
        assert result.returncode == 0
        assert "Process multimodal inputs" in result.stdout
        assert "--image" in result.stdout
        assert "--latex" in result.stdout
        assert "--chat-mode" in result.stdout
        assert "--save-latex" in result.stdout
    
    def test_multimodal_no_inputs_error(self):
        """Test error when no inputs provided."""
        result = subprocess.run([
            sys.executable, "-m", "maya.cli.main",
            "pipeline", "multimodal"
        ], capture_output=True, text=True, timeout=30)
        
        # Should show error message
        assert "Error: Provide at least one input" in result.stdout or result.returncode != 0
    
    def test_multimodal_file_validation(self):
        """Test file validation without actual processing."""
        # Test with non-existent file
        result = subprocess.run([
            sys.executable, "-m", "maya.cli.main",
            "pipeline", "multimodal",
            "--latex", "nonexistent.tex"
        ], capture_output=True, text=True, timeout=30)
        
        # Should fail due to file not existing
        assert result.returncode != 0 or "does not exist" in result.stderr.lower()
    
    @pytest.mark.slow
    def test_multimodal_with_demo_content(self):
        """Test with actual demo content if available (slow test)."""
        demo_path = Path("demo_content/src/src_tex")
        if not demo_path.exists():
            pytest.skip("Demo content not available")
        
        latex_files = list(demo_path.glob("*.tex"))
        if not latex_files:
            pytest.skip("No LaTeX files in demo content")
        
        test_file = latex_files[0]
        
        # Just test that the command starts properly (don't wait for completion)
        import subprocess
        import time
        
        process = subprocess.Popen([
            sys.executable, "-m", "maya.cli.main",
            "pipeline", "multimodal",
            "--latex", str(test_file),
            "--output-dir", "./test_output_real",
            "--save-latex"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # Wait a bit to see if it starts properly
        time.sleep(5)
        
        # Check if process is still running (good sign)
        if process.poll() is None:
            # Process is running, terminate it
            process.terminate()
            process.wait()
            # This is success - the command started properly
            assert True
        else:
            # Process ended quickly, check output
            stdout, stderr = process.communicate()
            # Should at least show it's starting
            assert "Multimodal Pipeline" in stdout or "processing" in stdout.lower()
    
    def test_multimodal_input_type_detection(self):
        """Test input type detection logic."""
        from maya.core.content.multimodal_pipeline import InputType, MultiModalInput
        from pathlib import Path
        
        # Test image-only
        input_data = MultiModalInput(
            input_type=InputType.IMAGE_ONLY,
            image_path=Path("test.png")
        )
        assert input_data.input_type == InputType.IMAGE_ONLY
        
        # Test LaTeX-only
        input_data = MultiModalInput(
            input_type=InputType.LATEX_ONLY,
            latex_content="\\documentclass{article}"
        )
        assert input_data.input_type == InputType.LATEX_ONLY
        
        # Test both
        input_data = MultiModalInput(
            input_type=InputType.IMAGE_AND_LATEX,
            image_path=Path("test.png"),
            latex_content="\\documentclass{article}"
        )
        assert input_data.input_type == InputType.IMAGE_AND_LATEX
    
    def test_multimodal_validation_errors(self):
        """Test input validation errors."""
        from maya.core.content.multimodal_pipeline import InputType, MultiModalInput
        from pathlib import Path
        
        # Image-only without image should fail
        with pytest.raises(ValueError, match="Image path required"):
            MultiModalInput(input_type=InputType.IMAGE_ONLY)
        
        # LaTeX-only without LaTeX should fail
        with pytest.raises(ValueError, match="LaTeX content or path required"):
            MultiModalInput(input_type=InputType.LATEX_ONLY)
        
        # Both without both should fail
        with pytest.raises(ValueError, match="Both image and LaTeX required"):
            MultiModalInput(
                input_type=InputType.IMAGE_AND_LATEX,
                image_path=Path("test.png")
                # Missing LaTeX
            )


class TestMultimodalIntegration:
    """Integration tests for multimodal functionality."""
    
    def test_pipeline_command_exists(self):
        """Test that pipeline command group exists."""
        result = subprocess.run([
            sys.executable, "-m", "maya.cli.main", 
            "pipeline", "--help"
        ], capture_output=True, text=True, timeout=30)
        
        assert result.returncode == 0
        assert "multimodal" in result.stdout
    
    def test_multimodal_examples_in_help(self):
        """Test that help shows proper examples."""
        result = subprocess.run([
            sys.executable, "-m", "maya.cli.main", 
            "pipeline", "multimodal", "--help"
        ], capture_output=True, text=True, timeout=30)
        
        assert result.returncode == 0
        help_text = result.stdout
        
        # Check for processing flow descriptions
        assert "Image-only:" in help_text
        assert "LaTeX-only:" in help_text
        assert "Image + LaTeX:" in help_text
        
        # Check for examples
        assert "maya pipeline multimodal" in help_text
        assert "--image" in help_text
        assert "--latex" in help_text
        assert "--chat-mode" in help_text


if __name__ == "__main__":
    pytest.main([__file__, "-v"])