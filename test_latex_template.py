#!/usr/bin/env python3
"""
Test the LaTeX template and validation system.
"""

from maya.core.latex_pipeline import LaTeXValidator
import tempfile
from pathlib import Path

def test_latex_template():
    """Test the LaTeX template with simple content."""
    
    print("🧪 Testing LaTeX Template System")
    print("=" * 35)
    
    validator = LaTeXValidator()
    
    # Test 1: Simple content without custom environments
    simple_content = r"""A wheel rotates with constant angular velocity of 300 rpm.

The angle through which the wheel rotates in 1 second is:

\begin{enumerate}[label=(\alph*)]
\item $\pi$ rad
\item $5\pi$ rad  
\item $10\pi$ rad \ans
\item $20\pi$ rad
\end{enumerate}

\begin{solution}
\begin{align*}
\omega &= 300 \times \frac{2\pi}{60} = 10\pi \text{ rad/s} \\
\theta &= \omega t = 10\pi \times 1 = 10\pi \text{ rad}
\end{align*}
\end{solution}"""

    print("\n📝 Test 1: Simple LaTeX Content")
    print("-" * 30)
    
    result = validator.validate_problem(simple_content)
    
    print(f"✅ Syntax Valid: {result.syntax_valid}")
    print(f"✅ Compiles: {result.compiles}")
    print(f"✅ Content Complete: {result.content_complete}")
    print(f"✅ Overall Valid: {result.is_valid}")
    
    if result.errors:
        print(f"❌ Errors: {result.errors}")
    
    if result.preview_path and result.preview_path.exists():
        print(f"📄 Preview generated: {result.preview_path}")
        print(f"   Size: {result.preview_path.stat().st_size} bytes")
    
    # Test 2: Content with tasks environment
    tasks_content = r"""A wheel rotates with constant angular velocity.

\begin{tasks}(2)
\task Option A
\task Option B \ans
\task Option C  
\task Option D
\end{tasks}

\begin{solution}
Simple solution here.
\end{solution}"""

    print("\n📝 Test 2: Tasks Environment")
    print("-" * 25)
    
    result2 = validator.validate_problem(tasks_content)
    
    print(f"✅ Syntax Valid: {result2.syntax_valid}")
    print(f"✅ Compiles: {result2.compiles}")
    print(f"✅ Content Complete: {result2.content_complete}")
    print(f"✅ Overall Valid: {result2.is_valid}")
    
    if result2.errors:
        print(f"❌ Errors: {result2.errors}")
    
    # Test 3: Check the wrapped template
    print("\n📝 Test 3: Template Wrapping")
    print("-" * 25)
    
    wrapped = validator._wrap_with_template("Simple test content")
    print("✅ Template wrapping successful")
    print(f"   Length: {len(wrapped)} characters")
    print(f"   Has documentclass: {'\\documentclass' in wrapped}")
    print(f"   Has begin document: {'\\begin{document}' in wrapped}")
    print(f"   Has end document: {'\\end{document}' in wrapped}")
    
    # Show template preview
    lines = wrapped.split('\n')[:15]
    print("\n📄 Template Preview:")
    for line in lines:
        print(f"   {line}")
    print("   ...")
    
    return result.is_valid or result2.is_valid

if __name__ == "__main__":
    success = test_latex_template()
    
    if success:
        print("\n🎉 LaTeX template system working!")
    else:
        print("\n❌ LaTeX template needs debugging.")
    
    exit(0 if success else 1)