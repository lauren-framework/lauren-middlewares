# Makefile for lauren-middlewares.

.PHONY: help install test test-unit test-integration test-verbose \
        clean lint typecheck coverage \
        build build-check release release-test

help:  ## Show this help message
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / \
		{printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install:  ## Install the package in editable mode with dev extras
	pip install -e ".[dev]"

test:  ## Run the full test suite quietly
	pytest -q

test-unit:  ## Run only unit tests
	pytest tests/unit/ -q

test-integration:  ## Run only integration tests
	pytest tests/integration/ -q

test-verbose:  ## Run the full test suite with verbose output
	pytest -v

coverage:  ## Run tests and print a coverage summary
	pytest --cov=lauren_middlewares --cov-report=term-missing -q

lint:  ## Run ruff if available
	@command -v ruff >/dev/null 2>&1 && ruff check lauren_middlewares tests \
		|| echo "ruff not installed; skipping"

typecheck:  ## Run mypy if available
	@command -v mypy >/dev/null 2>&1 && mypy lauren_middlewares \
		|| echo "mypy not installed; skipping"

clean:  ## Remove build artefacts and caches
	rm -rf build/ dist/ *.egg-info .pytest_cache .mypy_cache \
		.ruff_cache .coverage htmlcov/
	find . -type d -name __pycache__ -exec rm -rf {} +

# ---------------------------------------------------------------------------
# Build & release
# ---------------------------------------------------------------------------

build:  ## Build wheel + sdist into ./dist
	python3 -m pip install --quiet --upgrade build
	rm -rf build/ dist/ *.egg-info
	python3 -m build
	@echo ""
	@echo "Built artefacts:"
	@ls -lh dist/

build-check:  ## Validate the built distributions with twine check
	python3 -m pip install --quiet --upgrade twine
	python3 -m twine check dist/*

release-test: build build-check  ## Upload wheel + sdist to TestPyPI
	python3 -m pip install --quiet --upgrade twine
	@echo "Uploading to TestPyPI..."
	python3 -m twine upload --repository testpypi dist/*
	@echo ""
	@echo "Verify with:"
	@echo "  pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ lauren-middlewares"

release: build build-check  ## Upload wheel + sdist to the real PyPI
	python3 -m pip install --quiet --upgrade twine
	@echo ""
	@echo "⚠  About to publish to https://pypi.org/project/lauren-middlewares/"
	@echo "   Press Enter to continue, Ctrl-C to abort."
	@read _
	python3 -m twine upload dist/*
	@echo ""
	@echo "Released. Verify with:"
	@echo "  pip install lauren-middlewares"
