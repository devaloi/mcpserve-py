"""Tests for SQLite database tools."""

import json
import sqlite3
from pathlib import Path

import pytest

from mcpserve_py.tools.database import DatabaseTools, _is_read_only


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    """Create a test database with sample data."""
    path = tmp_path / "test.db"
    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
    conn.execute("INSERT INTO users VALUES (1, 'Alice', 'alice@example.com')")
    conn.execute("INSERT INTO users VALUES (2, 'Bob', 'bob@example.com')")
    conn.execute("CREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT, user_id INTEGER)")
    conn.execute("INSERT INTO posts VALUES (1, 'Hello World', 1)")
    conn.commit()
    conn.close()
    return path


@pytest.fixture()
def db_tools(db_path: Path) -> DatabaseTools:
    return DatabaseTools(db_path)


class TestIsReadOnly:
    def test_select_allowed(self) -> None:
        assert _is_read_only("SELECT * FROM users") is True

    def test_select_with_join(self) -> None:
        assert _is_read_only("SELECT u.name FROM users u JOIN posts p ON u.id = p.user_id") is True

    def test_insert_rejected(self) -> None:
        assert _is_read_only("INSERT INTO users VALUES (3, 'Eve', 'eve@test.com')") is False

    def test_update_rejected(self) -> None:
        assert _is_read_only("UPDATE users SET name = 'Evil'") is False

    def test_delete_rejected(self) -> None:
        assert _is_read_only("DELETE FROM users") is False

    def test_drop_rejected(self) -> None:
        assert _is_read_only("DROP TABLE users") is False

    def test_alter_rejected(self) -> None:
        assert _is_read_only("ALTER TABLE users ADD COLUMN age INTEGER") is False

    def test_create_rejected(self) -> None:
        assert _is_read_only("CREATE TABLE evil (id INTEGER)") is False

    def test_case_insensitive(self) -> None:
        assert _is_read_only("insert into users values (3, 'x', 'x')") is False

    def test_with_leading_whitespace(self) -> None:
        assert _is_read_only("  \n  DELETE FROM users") is False

    def test_comment_hiding_mutation(self) -> None:
        # The actual statement after comments is a DELETE
        assert _is_read_only("-- innocent\nDELETE FROM users") is False


class TestQueryDatabase:
    def test_basic_select(self, db_tools: DatabaseTools) -> None:
        result = json.loads(db_tools.query_database("SELECT * FROM users"))
        assert len(result) == 2
        assert result[0]["name"] == "Alice"

    def test_parameterized_query(self, db_tools: DatabaseTools) -> None:
        result = json.loads(db_tools.query_database("SELECT * FROM users WHERE id = ?", [1]))
        assert len(result) == 1
        assert result[0]["name"] == "Alice"

    def test_reject_insert(self, db_tools: DatabaseTools) -> None:
        with pytest.raises(ValueError, match="Only SELECT"):
            db_tools.query_database("INSERT INTO users VALUES (3, 'Eve', 'eve@test.com')")

    def test_reject_drop(self, db_tools: DatabaseTools) -> None:
        with pytest.raises(ValueError, match="Only SELECT"):
            db_tools.query_database("DROP TABLE users")

    def test_empty_result(self, db_tools: DatabaseTools) -> None:
        result = json.loads(db_tools.query_database("SELECT * FROM users WHERE id = 999"))
        assert result == []

    def test_join_query(self, db_tools: DatabaseTools) -> None:
        result = json.loads(
            db_tools.query_database(
                "SELECT u.name, p.title FROM users u JOIN posts p ON u.id = p.user_id"
            )
        )
        assert len(result) == 1
        assert result[0]["name"] == "Alice"
        assert result[0]["title"] == "Hello World"


class TestListTables:
    def test_list_tables(self, db_tools: DatabaseTools) -> None:
        result = json.loads(db_tools.list_tables())
        assert "users" in result
        assert "posts" in result

    def test_empty_database(self, tmp_path: Path) -> None:
        path = tmp_path / "empty.db"
        sqlite3.connect(str(path)).close()
        tools = DatabaseTools(path)
        result = json.loads(tools.list_tables())
        assert result == []


class TestDescribeTable:
    def test_describe_users(self, db_tools: DatabaseTools) -> None:
        result = json.loads(db_tools.describe_table("users"))
        names = [col["name"] for col in result]
        assert "id" in names
        assert "name" in names
        assert "email" in names

    def test_column_types(self, db_tools: DatabaseTools) -> None:
        result = json.loads(db_tools.describe_table("users"))
        id_col = next(c for c in result if c["name"] == "id")
        assert id_col["type"] == "INTEGER"
        assert id_col["pk"] is True

    def test_nonexistent_table(self, db_tools: DatabaseTools) -> None:
        with pytest.raises(ValueError, match="Table not found"):
            db_tools.describe_table("nonexistent")

    def test_invalid_table_name(self, db_tools: DatabaseTools) -> None:
        with pytest.raises(ValueError, match="Invalid table name"):
            db_tools.describe_table("users; DROP TABLE users")


class TestGetSchema:
    def test_full_schema(self, db_tools: DatabaseTools) -> None:
        schema = db_tools.get_schema()
        assert "CREATE TABLE users" in schema
        assert "CREATE TABLE posts" in schema

    def test_single_table_schema(self, db_tools: DatabaseTools) -> None:
        schema = db_tools.get_table_schema("users")
        assert "CREATE TABLE users" in schema

    def test_single_table_not_found(self, db_tools: DatabaseTools) -> None:
        with pytest.raises(ValueError, match="Table not found"):
            db_tools.get_table_schema("nonexistent")
