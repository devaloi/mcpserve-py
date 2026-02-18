.PHONY: install test lint typecheck format run clean all

all: lint typecheck test

install:
	pip install -e ".[dev]"

test:
	python -m pytest -v

lint:
	ruff check src/ tests/

typecheck:
	mypy src/

format:
	ruff format src/ tests/
	ruff check --fix src/ tests/

run:
	python -m mcpserve_py

clean:
	rm -rf __pycache__ .mypy_cache .ruff_cache .pytest_cache
	rm -rf src/*.egg-info dist build
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
