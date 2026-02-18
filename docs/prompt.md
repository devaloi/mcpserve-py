# Build mcpserve-py — MCP Server in Python

You are building a **portfolio project** for a Senior AI Engineer's public GitHub. It must be impressive, clean, and production-grade. Read these docs before writing any code:

1. **`A02-mcp-server-python.md`** — Complete project spec: architecture, phases, tool design, resource pattern, commit plan. This is your primary blueprint. Follow it phase by phase.
2. **`github-portfolio.md`** — Portfolio goals and Definition of Done (Level 1 + Level 2). Understand the quality bar.
3. **`github-portfolio-checklist.md`** — Pre-publish checklist. Every item must pass before you're done.

---

## Instructions

### Read first, build second
Read all three docs completely before writing a single line of code. Understand the FastMCP SDK, the async database tools, the Pydantic models, and the resource system.

### Follow the phases in order
The project spec has 5 phases. Do them in order:
1. **Foundation** — project setup (pyproject.toml, uv/pip), FastMCP server skeleton, Pydantic models, config
2. **Database Tools** — SQLite tools: query, insert, schema inspection, table listing. All async via aiosqlite.
3. **Document Tools** — markdown document tools: read, write, list, search. YAML frontmatter parsing.
4. **Resources** — MCP resources: database schema as resource, document listing, system info
5. **System Tools + Polish** — system inspection tools, comprehensive pytest suite, refactor, README

### Commit frequently
Follow the commit plan in the spec. Use **conventional commits**. Each commit should be a logical unit.

### Quality non-negotiables
- **FastMCP SDK.** Use the official Python MCP SDK. Don't hand-roll the protocol — that's what the Go version is for. This project shows you know the ecosystem.
- **Fully async.** All I/O operations use async/await. aiosqlite for database. aiofiles for file operations.
- **Pydantic v2 models.** All tool inputs and outputs are Pydantic models. Strict validation. Type safety.
- **Type hints everywhere.** Full type annotations. `mypy --strict` should pass (or close to it).
- **Real tools.** Database queries execute against real SQLite. Document operations read/write real files. Not stubs.
- **Comprehensive pytest.** Async tests with pytest-asyncio. Tool tests, resource tests, integration tests.
- **pyproject.toml.** Modern Python packaging. No setup.py, no requirements.txt as primary. Use pyproject.toml with dependencies.
- **Lint clean.** Ruff for linting + formatting. Zero warnings.
- **No Docker.** Just `pip install` / `uv sync` and run.

### What NOT to do
- Don't implement JSON-RPC yourself. Use FastMCP.
- Don't use synchronous I/O. Everything async.
- Don't skip Pydantic models. No raw dicts for tool inputs/outputs.
- Don't use `requirements.txt` as the primary dependency spec. Use pyproject.toml.
- Don't commit `.venv/`, `__pycache__/`, or `.env` files.
- Don't leave `# TODO` or `# FIXME` comments anywhere.

---

## GitHub Username

The GitHub username is **devaloi**. For any GitHub URLs, use `github.com/devaloi/mcpserve-py`.

## Start

Read the three docs. Then begin Phase 1 from `A02-mcp-server-python.md`.
