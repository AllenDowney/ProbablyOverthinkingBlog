#!/bin/bash
# pip install jupyter-book
# pip install ghp-import

# Build the Jupyter Book version of Probably Overthinking Blog.

set -euo pipefail

# The steps live in the repo's Makefile.
cd "$(dirname "$0")/.."
make deploy
