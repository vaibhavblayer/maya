#!/bin/bash
# LaTeX compilation script for DPP

echo "Compiling main DPP document..."
pdflatex main.tex
pdflatex main.tex  # Second pass for references

echo "Compiling answer key..."
pdflatex answer_key.tex

echo "Cleaning up auxiliary files..."
rm -f *.aux *.log *.out *.toc

echo "Compilation complete!"
echo "Generated files:"
echo "  - main.pdf (Main DPP document)"
echo "  - answer_key.pdf (Answer key)"
