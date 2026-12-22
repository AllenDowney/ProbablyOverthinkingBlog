PROJECT_NAME = ProbablyOverthinkingBlog
PYTHON_VERSION = 3.11
PYTHON_INTERPRETER = python

# Site build: run tools from this repo's environment
ENV_BIN = $(HOME)/miniconda3/envs/$(PROJECT_NAME)/bin
NOTEBOOKS = tuesday bertrand migration sampling_the_cauchy
PORT = 8000

.PHONY: create_environment delete_environment install clean test help site serve deploy

# Default target
help:
	@echo "Available targets:"
	@echo "  create_environment  - Create conda environment with mamba"
	@echo "  delete_environment  - Remove conda environment"
	@echo "  install             - Update environment from environment.yml"
	@echo "  clean               - Remove temporary files and caches"
	@echo "  test                - Run tests (if available)"
	@echo "  site                - Build the Jupyter Book site in jb/_build/html"
	@echo "  serve               - Build the site and serve it at http://localhost:$(PORT)"
	@echo "  deploy              - Build the site and push it to GitHub Pages"
	@echo "  help                - Show this help message"

# Create conda environment using mamba
create_environment:
	mamba env create -f environment.yml
	@echo ">>> mamba env created. Activate with:\nconda activate $(PROJECT_NAME)"

# Delete conda environment
delete_environment:
	mamba env remove --name $(PROJECT_NAME)

# Update environment from environment.yml
install:
	mamba env update -f environment.yml --name $(PROJECT_NAME)

# Clean temporary files
clean:
	-find . -type f -name '*.pyc' -delete
	-find . -type d -name '__pycache__' -delete
	-find . -type d -name '.pytest_cache' -delete
	-find . -type d -name '.ipynb_checkpoints' -delete
	-rm -rf .ruff_cache/
	-rm -rf build/
	-rm -rf dist/
	-rm -rf *.egg-info

# Run tests
test:
	@echo "No tests configured yet"

# Build the Jupyter Book site; math becomes plain HTML so it pastes into WordPress
site:
	for nb in $(NOTEBOOKS); do cp notebooks/$$nb.ipynb jb/; done
	cd jb && $(ENV_BIN)/jupyter-book build .
	$(ENV_BIN)/python scripts/plain_math.py jb/_build/html

# Build, then serve the site locally (Ctrl-C to stop)
serve: site
	@echo ">>> Serving at http://localhost:$(PORT)"
	$(ENV_BIN)/python -m http.server $(PORT) --directory jb/_build/html

# Build, then push to GitHub Pages
deploy: site
	cd jb && $(ENV_BIN)/ghp-import -n -p -f _build/html
