"""SQLite database tools for MCP."""

from __future__ import annotations

import json
import re
import sqlite3
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

    from mcpserve_py.tools.registry import ToolRegistry

# Pattern to detect mutation statements
_MUTATION_PATTERN = re.compile(
    r"^\s*(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE|MERGE)\b",
    re.IGNORECASE,
)


def _is_read_only(sql: str) -> bool:
    """Check if a SQL statement is read-only."""
    # Strip comments
    cleaned = re.sub(r"--.*$", "", sql, flags=re.MULTILINE)
    cleaned = re.sub(r"/\*.*?\*/", "", cleaned, flags=re.DOTALL)
    return _MUTATION_PATTERN.search(cleaned) is None


MAX_QUERY_ROWS = 1000


class DatabaseTools:
    """SQLite database tools."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        """Create a connection to the database."""
        conn = sqlite3.connect(str(self._db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def query_database(self, sql: str, params: list[Any] | None = None) -> str:
        """Execute a read-only SQL query and return results as JSON."""
        if not sql.strip():
            raise ValueError("Empty SQL query")

        if not _is_read_only(sql):
            raise ValueError("Only SELECT queries are allowed. Mutations are rejected.")

        conn = self._connect()
        try:
            cursor = conn.execute(sql, params or [])
            rows = [dict(row) for row in cursor.fetchmany(MAX_QUERY_ROWS)]
            return json.dumps(rows, indent=2, default=str)
        finally:
            conn.close()

    def list_tables(self) -> str:
        """List all tables in the database."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            )
            tables = [row["name"] for row in cursor.fetchall()]
            return json.dumps(tables, indent=2)
        finally:
            conn.close()

    def describe_table(self, table: str) -> str:
        """Describe a table's schema."""
        # Validate table name to prevent injection
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", table):
            raise ValueError(f"Invalid table name: {table}")

        conn = self._connect()
        try:
            cursor = conn.execute(f"PRAGMA table_info({table})")  # noqa: S608
            columns = [
                {
                    "name": row["name"],
                    "type": row["type"],
                    "notnull": bool(row["notnull"]),
                    "default": row["dflt_value"],
                    "pk": bool(row["pk"]),
                }
                for row in cursor.fetchall()
            ]
            if not columns:
                raise ValueError(f"Table not found: {table}")
            return json.dumps(columns, indent=2)
        finally:
            conn.close()

    def get_schema(self) -> str:
        """Get the full database schema."""
        conn = self._connect()
        try:
            cursor = conn.execute(
                "SELECT sql FROM sqlite_master"
                " WHERE type='table' AND sql IS NOT NULL ORDER BY name"
            )
            statements = [row["sql"] for row in cursor.fetchall()]
            return "\n\n".join(statements) if statements else "No tables found."
        finally:
            conn.close()

    def get_table_schema(self, table: str) -> str:
        """Get schema for a single table."""
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", table):
            raise ValueError(f"Invalid table name: {table}")

        conn = self._connect()
        try:
            cursor = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError(f"Table not found: {table}")
            return str(row["sql"])
        finally:
            conn.close()


def register_database_tools(registry: ToolRegistry, db_path: Path) -> DatabaseTools:
    """Register all database tools with the registry."""
    tools = DatabaseTools(db_path)

    registry.register(
        name="query_database",
        description=(
            "Execute a read-only SQL query against the SQLite database."
            " Only SELECT statements are allowed."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "sql": {"type": "string", "description": "SQL SELECT query to execute"},
                "params": {
                    "type": "array",
                    "items": {},
                    "description": "Optional query parameters for parameterized queries",
                },
            },
            "required": ["sql"],
        },
        handler=tools.query_database,
    )

    registry.register(
        name="list_tables",
        description="List all tables in the SQLite database.",
        input_schema={"type": "object", "properties": {}},
        handler=tools.list_tables,
    )

    registry.register(
        name="describe_table",
        description=(
            "Get the schema of a specific table including column names,"
            " types, and constraints."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "table": {"type": "string", "description": "Name of the table to describe"},
            },
            "required": ["table"],
        },
        handler=tools.describe_table,
    )

    return tools
