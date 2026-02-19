"""Database schema resource provider."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from mcpserve_py.tools.database import DatabaseTools


class DatabaseResourceProvider:
    """Provides database schema resources via db:/// URIs."""

    def __init__(self, db_tools: DatabaseTools) -> None:
        self._db = db_tools

    def list_resources(self) -> list[dict[str, Any]]:
        """List database schema resources."""
        resources: list[dict[str, Any]] = [
            {
                "uri": "db:///schema",
                "name": "Database Schema",
                "description": "Full database schema (all CREATE TABLE statements)",
                "mimeType": "text/plain",
            },
        ]

        tables = json.loads(self._db.list_tables())
        for table in tables:
            resources.append({
                "uri": f"db:///tables/{table}",
                "name": f"Table: {table}",
                "description": f"Schema for table '{table}'",
                "mimeType": "text/plain",
            })

        return resources

    def read_resource(self, uri: str) -> dict[str, Any] | None:
        """Read a database schema resource."""
        if uri == "db:///schema":
            schema = self._db.get_schema()
            return {"uri": uri, "mimeType": "text/plain", "text": schema}

        match = re.match(r"^db:///tables/([a-zA-Z_][a-zA-Z0-9_]*)$", uri)
        if match:
            table = match.group(1)
            try:
                schema = self._db.get_table_schema(table)
                return {"uri": uri, "mimeType": "text/plain", "text": schema}
            except ValueError:
                return None

        return None
