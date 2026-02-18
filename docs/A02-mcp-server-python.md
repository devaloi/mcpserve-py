# A02: mcpserve-py — MCP Server in Python

**Catalog ID:** A02 | **Size:** M | **Language:** Python
**Repo name:** `mcpserve-py`
**One-liner:** A Model Context Protocol server built with Python and FastMCP — exposes database query tools and document resources, showing AI tool integration from the Python ecosystem.

---

## Why This Stands Out

- **MCP from the Python side** — complements mcpserve (Go), shows multi-language MCP fluency
- **FastMCP SDK** — uses the official Python SDK properly, not reinventing the wheel
- **Real tools with real utility** — SQLite query tool + document manager, not toy examples
- **Type-safe** — Pydantic models everywhere, mypy strict
- **Async** — full asyncio, non-blocking tool execution
- **Well-tested** — pytest with async fixtures, mock clients
- **Installable** — proper pyproject.toml, pip install, entry point

---

## Architecture

```
mcpserve-py/
├── src/
│   └── mcpserve_py/
│       ├── __init__.py
│       ├── __main__.py           # Entry point: configure + run server
│       ├── server.py             # FastMCP server setup, register tools + resources
│       ├── config.py             # Pydantic settings (data dir, db path, log level)
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── database.py       # SQLite query tools (query, list_tables, describe)
│       │   ├── documents.py      # Document tools (create, read, list, search)
│       │   └── system.py         # System tools (date/time, env info)
│       ├── resources/
│       │   ├── __init__.py
│       │   ├── documents.py      # Document resource provider
│       │   └── database.py       # Database schema resource provider
│       └── storage/
│           ├── __init__.py
│           ├── db.py             # SQLite connection manager
│           └── documents.py      # File-based document storage with frontmatter
├── tests/
│   ├── conftest.py               # Shared fixtures (tmp dirs, test db, mock server)
│   ├── test_server.py            # Server initialization tests
│   ├── test_database_tools.py    # Database tool tests
│   ├── test_document_tools.py    # Document tool tests
│   ├── test_resources.py         # Resource provider tests
│   └── test_integration.py       # End-to-end MCP protocol tests
├── examples/
│   ├── client_demo.py            # Example MCP client calling tools
│   └── claude_config.json        # Example Claude Desktop MCP config
├── pyproject.toml
├── uv.lock
├── Makefile
├── .env.example
├── .gitignore
├── .python-version
├── LICENSE
└── README.md
```

---

## Tools Provided

| Tool | Description | Parameters |
|------|-------------|------------|
| `query_database` | Execute read-only SQL query | `{ sql: str, params?: list }` |
| `list_tables` | List all tables in database | `{}` |
| `describe_table` | Get table schema (columns, types) | `{ table: str }` |
| `create_document` | Create a markdown document | `{ title: str, content: str, tags?: list[str] }` |
| `read_document` | Read document by title | `{ title: str }` |
| `list_documents` | List all documents | `{ tag?: str }` |
| `search_documents` | Full-text search across documents | `{ query: str }` |
| `get_datetime` | Current date/time in any timezone | `{ timezone?: str }` |

## Resources Provided

| URI Pattern | Description |
|-------------|-------------|
| `docs:///{title}` | Document content as text |
| `db:///schema` | Full database schema as text |
| `db:///tables/{name}` | Single table schema |

---

## Tech Stack

| Component | Choice |
|-----------|--------|
| Language | Python 3.11+ |
| MCP SDK | FastMCP (mcp package) |
| Types | Pydantic v2 |
| Database | SQLite (aiosqlite for async) |
| Documents | Markdown files with YAML frontmatter |
| Package manager | uv |
| Testing | pytest + pytest-asyncio |
| Type checking | mypy (strict) |
| Linting | ruff |

---

## Phased Build Plan

### Phase 1: Foundation

**1.1 — Project setup**
- `uv init mcpserve-py`
- pyproject.toml with deps: mcp, pydantic, aiosqlite, pyyaml
- Dev deps: pytest, pytest-asyncio, mypy, ruff
- Makefile: test, lint, typecheck, run, clean
- Entry point: `mcpserve-py` command via pyproject.toml scripts

**1.2 — Config + server shell**
- Pydantic Settings: data_dir, db_path, log_level
- Load from env vars with `.env` support
- FastMCP server instantiation with name + version
- Test: server starts, responds to list_tools (empty)

### Phase 2: Database Tools

**2.1 — SQLite connection manager**
- Async connection via aiosqlite
- Auto-create DB file if missing
- Read-only mode for query tool (separate connection)
- Tests: connect, create table, query

**2.2 — Database tools**
- `query_database` — execute SELECT only (reject INSERT/UPDATE/DELETE/DROP)
- `list_tables` — `SELECT name FROM sqlite_master WHERE type='table'`
- `describe_table` — `PRAGMA table_info(name)`, return column names + types
- SQL injection protection: parameterized queries, statement validation
- Tests: valid query, reject mutations, list tables, describe, parameterized

### Phase 3: Document Tools

**3.1 — Document storage**
- Store as .md files in configurable directory
- YAML frontmatter: title, tags, created, updated
- Helper: parse frontmatter, write frontmatter
- Tests: create/read round-trip, frontmatter parsing

**3.2 — Document tools**
- `create_document` — write markdown file with frontmatter
- `read_document` — find by title (filename derived from title slug)
- `list_documents` — scan directory, optional tag filter
- `search_documents` — substring search across content + titles
- Tests: CRUD, tag filter, search matching

### Phase 4: Resources

**4.1 — Document resources**
- FastMCP resource decorator for `docs:///{title}` pattern
- List available documents as resources
- Read document content by URI
- Tests: list, read, not found

**4.2 — Database resources**
- `db:///schema` — full schema dump (all CREATE TABLE statements)
- `db:///tables/{name}` — single table schema
- Tests: schema resource, table resource

### Phase 5: System Tools + Polish

**5.1 — System tools**
- `get_datetime` — current time, optional timezone conversion
- Tests: default UTC, named timezone

**5.2 — Integration tests**
- Use FastMCP test client
- Full flow: list tools → call database tool → call document tool → read resource
- Error scenarios: bad SQL, missing document, invalid params

**5.3 — Example client**
- `client_demo.py` — shows how to connect and call tools programmatically
- `claude_config.json` — drop-in config for Claude Desktop

**5.4 — README**
- Badges, install (`uv pip install mcpserve-py` or from source)
- Quick start, Claude Desktop config
- Tool reference table
- Architecture overview
- Development setup

---

## Commit Plan

1. `chore: scaffold project with uv and pyproject.toml`
2. `feat: add config and FastMCP server shell`
3. `feat: add SQLite connection manager`
4. `feat: add database tools (query, list, describe)`
5. `feat: add document storage with frontmatter`
6. `feat: add document tools (CRUD + search)`
7. `feat: add resource providers (docs + db schema)`
8. `feat: add system tools`
9. `test: add integration tests with FastMCP client`
10. `feat: add example client and Claude config`
11. `docs: add README with tool reference`
