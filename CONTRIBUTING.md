# Contributing to mcpserve-py

Thank you for your interest in contributing!

## Development Setup

```bash
git clone https://github.com/devaloi/mcpserve-py.git
cd mcpserve-py
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Running Tests

```bash
make test         # Run all tests (no real LLM calls)
make lint         # Run ruff + mypy
make all          # Lint, type-check, test
```

## Project Structure

```
src/mcpserve/
  server.py       # MCP server — JSON-RPC 2.0 over stdio
  tools/          # Tool implementations
  resources/      # Resource handlers
tests/            # Unit tests (pytest)
```

## Adding a New Tool

1. Implement the handler in `src/mcpserve/tools/`
2. Register it in `server.py` tool list
3. Add tests in `tests/`
4. Update README tool reference table

## Pull Request Guidelines

- One feature or fix per PR
- Run `make all` before submitting
- Add tests for new tools

## Reporting Issues

Open a GitHub issue with Python version, steps to reproduce, and expected vs actual behavior.
