"""Tests for resource providers."""

import json
import sqlite3
from pathlib import Path

import pytest

from mcpserve_py.resources.database import DatabaseResourceProvider
from mcpserve_py.resources.documents import DocumentResourceProvider
from mcpserve_py.tools.database import DatabaseTools
from mcpserve_py.tools.documents import DocumentTools


@pytest.fixture()
def doc_tools(tmp_path: Path) -> DocumentTools:
    tools = DocumentTools(tmp_path)
    tools.create_document("Hello", "Hello content")
    tools.create_document("World", "World content")
    return tools


@pytest.fixture()
def db_tools(tmp_path: Path) -> DatabaseTools:
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    conn.execute("CREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT)")
    conn.commit()
    conn.close()
    return DatabaseTools(db_path)


class TestDocumentResourceProvider:
    def test_list_resources(self, doc_tools: DocumentTools) -> None:
        provider = DocumentResourceProvider(doc_tools)
        resources = provider.list_resources()
        assert len(resources) == 2
        uris = [r["uri"] for r in resources]
        assert "docs:///Hello" in uris
        assert "docs:///World" in uris

    def test_read_resource(self, doc_tools: DocumentTools) -> None:
        provider = DocumentResourceProvider(doc_tools)
        result = provider.read_resource("docs:///Hello")
        assert result is not None
        assert result["mimeType"] == "text/markdown"
        assert "Hello content" in result["text"]

    def test_read_not_found(self, doc_tools: DocumentTools) -> None:
        provider = DocumentResourceProvider(doc_tools)
        result = provider.read_resource("docs:///Nonexistent")
        assert result is None

    def test_read_wrong_scheme(self, doc_tools: DocumentTools) -> None:
        provider = DocumentResourceProvider(doc_tools)
        result = provider.read_resource("db:///schema")
        assert result is None


class TestDatabaseResourceProvider:
    def test_list_resources(self, db_tools: DatabaseTools) -> None:
        provider = DatabaseResourceProvider(db_tools)
        resources = provider.list_resources()
        # schema + 2 tables
        assert len(resources) == 3
        uris = [r["uri"] for r in resources]
        assert "db:///schema" in uris
        assert "db:///tables/users" in uris
        assert "db:///tables/posts" in uris

    def test_read_full_schema(self, db_tools: DatabaseTools) -> None:
        provider = DatabaseResourceProvider(db_tools)
        result = provider.read_resource("db:///schema")
        assert result is not None
        assert "CREATE TABLE users" in result["text"]
        assert "CREATE TABLE posts" in result["text"]

    def test_read_table_schema(self, db_tools: DatabaseTools) -> None:
        provider = DatabaseResourceProvider(db_tools)
        result = provider.read_resource("db:///tables/users")
        assert result is not None
        assert "CREATE TABLE users" in result["text"]

    def test_read_nonexistent_table(self, db_tools: DatabaseTools) -> None:
        provider = DatabaseResourceProvider(db_tools)
        result = provider.read_resource("db:///tables/nonexistent")
        assert result is None

    def test_read_wrong_scheme(self, db_tools: DatabaseTools) -> None:
        provider = DatabaseResourceProvider(db_tools)
        result = provider.read_resource("docs:///Hello")
        assert result is None

    def test_read_invalid_uri(self, db_tools: DatabaseTools) -> None:
        provider = DatabaseResourceProvider(db_tools)
        result = provider.read_resource("db:///invalid/path/here")
        assert result is None
