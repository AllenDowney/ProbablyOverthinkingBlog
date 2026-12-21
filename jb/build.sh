#!/bin/bash
# pip install jupyter-book
# pip install ghp-import

# Build the Jupyter Book version of Probably Overthinking Blog.

set -euo pipefail

# Copy notebooks for this build (see PROJECT_BOARD.md Task 2)
cp ../notebooks/tuesday.ipynb .
cp ../notebooks/bertrand.ipynb .
cp ../notebooks/migration.ipynb .
cp ../notebooks/sampling_the_cauchy.ipynb .

jupyter-book build .

# Replace MathJax math with plain HTML, so it pastes into WordPress
python3 ../scripts/plain_math.py _build/html

# Push to GitHub Pages
ghp-import -n -p -f _build/html
