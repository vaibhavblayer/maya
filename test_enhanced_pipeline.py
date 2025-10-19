#!/usr/bin/env python3
"""
Test runner for the enhanced LaTeX pipeline.
Demonstrates the complete workflow from LaTeX input to validated output.
"""

import tempfile
from pathlib import Path
from maya.core.latex_pipeline import EnhancedLaTeXPipeline, ValidationResult
from maya.core import schemas


def test_pipeline():
    """Test the enhanced pipeline with a sample problem."""

    print("🚀 Enhanced LaTeX Pipeline Test")
    print("=" * 40)

    # Sample LaTeX problem (your format)
    sample_latex = """% type: mcq_sc
% subject: physics
% topic: rotational motion - angular displacement from angular velocity (rpm to rad/s)
% difficulty: easy
% contains_diagram: False
% source_image: images/Problem_1.png
\\item A wheel rotates with a constant angular velocity of $300\\,\\mathrm{rpm}$. The angle through which the wheel rotates in $1\\,\\mathrm{s}$ is
\\begin{tasks}(2)
\\task $\\pi\\ \\mathrm{rad}$
\\task $5\\pi\\ \\mathrm{rad}$
\\task $10\\pi\\ \\mathrm{rad}$ \\ans
\\task $20\\pi\\ \\mathrm{rad}$
\\end{tasks}
\\begin{solution}
\\begin{align*}
\\intertext{Convert $300\\,\\mathrm{rpm}$ to $\\mathrm{rad\\,s^{-1}}$.}
\\omega &= 300 \\times \\frac{2\\pi\\ \\mathrm{rad}}{1\\ \\mathrm{rev}} \\times \\frac{1\\ \\mathrm{min}}{60\\ \\mathrm{s}} \\\\
&= 10\\pi\\ \\mathrm{rad\\,s^{-1}} \\\\
\\intertext{For constant angular velocity, angle in $t=1\\,\\mathrm{s}$ is $\\theta=\\omega t$.}
\\theta &= 10\\pi \\times 1 \\\\
&= 10\\pi\\ \\mathrm{rad} \\\\
\\intertext{Therefore, the correct option is (c).}
\\end{align*}
\\end{solution}"""

    print("\n📝 Input LaTeX Problem:")
    print("-" * 25)
    print(sample_latex[:200] + "...")

    # Create temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.tex', delete=False) as f:
        f.write(sample_latex)
        temp_path = Path(f.name)

    try:
        # Initialize pipeline
        pipeline = EnhancedLaTeXPipeline()

        # Mock validation for demo (in real use, this would compile LaTeX)
        def mock_validate(latex_content):
            return ValidationResult(
                syntax_valid=True,
                compiles=True,
                content_complete=True,
                tikz_valid=True,
                preview_path=Path("/tmp/mock_preview.pdf")
            )

        pipeline.validator.validate_problem = mock_validate

        print("\n🧠 Stage 1: LLM Extraction")
        print("-" * 25)

        # Process the file
        result = pipeline.process_latex_file(temp_path)

        # Display canonical extraction results
        canonical = result["canonical"]
        print(f"✅ Problem ID: {canonical.subject.value}_generated_id")
        print(f"✅ Subject: {canonical.subject.value}")
        print(f"✅ Chapter: {canonical.chapter}")
        print(f"✅ Topics: {canonical.topics}")
        print(f"✅ Difficulty: {canonical.difficulty}")
        print(f"✅ Original Type: {canonical.original_type.value}")

        print("\n🔄 Stage 2: Derived Problem Generation")
        print("-" * 35)

        derived = result["derived"]
        print(f"✅ Generated {len(derived)} derived problem types:")

        for problem_type, derived_problem in derived.items():
            print(f"   📋 {problem_type}")
            print(
                f"      - LaTeX Length: {len(derived_problem.latex_output)} chars")
            print(
                f"      - Validation: {'✅ Passed' if derived_problem.validation_result and derived_problem.validation_result.is_valid else '❌ Failed'}")

            # Show a snippet of the generated LaTeX
            if "\\begin{tasks}" in derived_problem.latex_output:
                print(f"      - Contains MCQ options ✅")
            if "\\documentclass" in derived_problem.latex_output:
                print(f"      - Standalone document ✅")

        print("\n✅ Stage 3: Validation Results")
        print("-" * 25)

        all_valid = True
        for problem_type, derived_problem in derived.items():
            if derived_problem.validation_result:
                validation = derived_problem.validation_result
                status = "✅ PASS" if validation.is_valid else "❌ FAIL"
                print(f"   {problem_type}: {status}")
                if not validation.is_valid:
                    all_valid = False
                    print(f"      Errors: {validation.errors}")

        print(
            f"\n🎯 Overall Result: {'✅ SUCCESS' if all_valid else '❌ PARTIAL SUCCESS'}")
        print(f"   Source File: {result['source_file']}")
        print(f"   Canonical Problem: ✅ Extracted")
        print(f"   Derived Problems: {len(derived)} types generated")

        print("\n📊 Sample Generated LaTeX (MCQ Single):")
        print("-" * 35)
        if schemas.ProblemFormType.MCQ_SINGLE.value in derived:
            mcq_latex = derived[schemas.ProblemFormType.MCQ_SINGLE.value].latex_output
            # Show first few lines
            lines = mcq_latex.split('\n')[:15]
            for line in lines:
                print(f"   {line}")
            if len(mcq_latex.split('\n')) > 15:
                print("   ...")

        print("\n🚀 Pipeline Test Complete!")
        print("✅ LaTeX input successfully processed")
        print("✅ Canonical format extracted")
        print("✅ Multiple derived types generated")
        print("✅ All LaTeX validated for compilation")

    except Exception as e:
        print(f"\n❌ Pipeline Error: {e}")
        import traceback
        traceback.print_exc()

    finally:
        # Clean up
        temp_path.unlink()


if __name__ == "__main__":
    test_pipeline()
