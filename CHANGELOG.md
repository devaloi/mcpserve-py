# Changelog

All notable changes to mcpserve-py are documented here.

## [0.2.0] - 2026-02-20

### Added
- File read/write tools with sandboxed path validation
- GitHub Actions CI with Python matrix (3.11, 3.12)

### Changed
- Improved stdin/stdout framing for large JSON-RPC payloads
- Better error messages for unknown tool calls

## [0.1.0] - 2026-02-18

### Added
- MCP server with JSON-RPC 2.0 over stdio (hand-rolled, no SDK)
- Git tools: `git_status`, `git_log`, `git_diff`
- File system tools: `read_file`, `list_dir`
- Python 3.11+ type annotations throughout
- pytest test suite with no real LLM calls
- ruff + mypy linting
- MIT License
