#!/bin/bash
# Build both CVs and refresh cv/main.pdf and cv/main_ch.pdf.
set -e
cd "$(dirname "$0")"
(cd cv_en && latexmk -xelatex -interaction=nonstopmode main.tex)
(cd cv_ch && latexmk -xelatex -interaction=nonstopmode main.tex)
