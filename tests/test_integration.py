"""End-to-end integration tests: send JSON-RPC through the full server."""

import io
import json
import sqlite3
from pathlib import Path

from mcpserve_py.config import Settings
from mcpserve_py.resources.database import DatabaseResourceProvider
from mcpserve_py.resources.documents import DocumentResourceProvider
from mcpserve_py.server import MCPServer
from mcpserve_py.tools.database import register_database_tools
from mcpserve_py.tools.documents import register_document_tools
from mcpserve_py.tools.system import register_system_tools
from mcpserve_py.transport import StdioTransport


def _build_server(tmp_path: Path) -> tuple[MCPServer, io.StringIO, io.StringIO]:
    """Build a fully wired server with in-memory transport."""
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")
    conn.execute("INSERT INTO users VALUES (1, 'Alice', 'alice@example.com')")
    conn.commit()
    conn.close()

    settings = Settings(data_dir=tmp_path, db_path=db_path)

    input_buf = io.StringIO()
    output_buf = io.StringIO()
    transport = StdioTransport(input_stream=input_buf, output_stream=output_buf)
    server = MCPServer(settings=settings, transport=transport)

    db_tools = register_database_tools(server.tools, db_path)
    doc_tools = register_document_tools(server.tools, tmp_path)
    register_system_tools(server.tools)

    server.resources.add_provider(DocumentResourceProvider(doc_tools))
    server.resources.add_provider(DatabaseResourceProvider(db_tools))

    return server, input_buf, output_buf


def _send(
    server: MCPServer,
    output: io.StringIO,
    method: str,
    msg_id: int,
    params: dict | None = None,
) -> dict:
    """Send a request and get the response."""
    from mcpserve_py.protocol import Request

    req = Request(method=method, id=msg_id, params=params or {})
    resp = server.handle_message(req)
    assert resp is not None
    return resp.to_dict()


class TestFullFlow:
    def test_initialize(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "initialize", 1, {"protocolVersion": "2024-11-05"})
        assert result["result"]["protocolVersion"] == "2024-11-05"
        assert result["result"]["serverInfo"]["name"] == "mcpserve-py"

    def test_ping(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "ping", 1)
        assert result["result"] == {}

    def test_tools_list_all(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "tools/list", 1)
        tools = result["result"]["tools"]
        names = [t["name"] for t in tools]
        assert "query_database" in names
        assert "list_tables" in names
        assert "describe_table" in names
        assert "create_document" in names
        assert "read_document" in names
        assert "list_documents" in names
        assert "search_documents" in names
        assert "get_datetime" in names
        assert len(names) == 8

    def test_database_query(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "tools/call", 1, {
            "name": "query_database",
            "arguments": {"sql": "SELECT * FROM users"},
        })
        content = result["result"]["content"][0]["text"]
        rows = json.loads(content)
        assert len(rows) == 1
        assert rows[0]["name"] == "Alice"

    def test_database_list_tables(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "tools/call", 1, {
            "name": "list_tables",
            "arguments": {},
        })
        content = result["result"]["content"][0]["text"]
        tables = json.loads(content)
        assert "users" in tables

    def test_database_sql_injection_protection(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "tools/call", 1, {
            "name": "query_database",
            "arguments": {"sql": "DROP TABLE users"},
        })
        assert result["result"]["isError"] is True
        assert "Only SELECT" in result["result"]["content"][0]["text"]

    def test_document_lifecycle(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)

        # Create
        result = _send(server, output, "tools/call", 1, {
            "name": "create_document",
            "arguments": {"title": "Test Doc", "content": "Hello MCP", "tags": ["test"]},
        })
        assert result["result"]["isError"] is False

        # Read
        result = _send(server, output, "tools/call", 2, {
            "name": "read_document",
            "arguments": {"title": "Test Doc"},
        })
        assert result["result"]["isError"] is False
        data = json.loads(result["result"]["content"][0]["text"])
        assert data["title"] == "Test Doc"
        assert data["content"] == "Hello MCP"

        # List
        result = _send(server, output, "tools/call", 3, {
            "name": "list_documents",
            "arguments": {},
        })
        docs = json.loads(result["result"]["content"][0]["text"])
        assert len(docs) == 1

        # Search
        result = _send(server, output, "tools/call", 4, {
            "name": "search_documents",
            "arguments": {"query": "MCP"},
        })
        results = json.loads(result["result"]["content"][0]["text"])
        assert len(results) == 1

    def test_get_datetime(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "tools/call", 1, {
            "name": "get_datetime",
            "arguments": {},
        })
        assert result["result"]["isError"] is False
        data = json.loads(result["result"]["content"][0]["text"])
        assert data["timezone"] == "UTC"

    def test_resources_list(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)

        # Create a document first
        _send(server, output, "tools/call", 1, {
            "name": "create_document",
            "arguments": {"title": "Resource Test", "content": "content"},
        })

        result = _send(server, output, "resources/list", 2)
        resources = result["result"]["resources"]
        uris = [r["uri"] for r in resources]
        assert "docs:///Resource Test" in uris
        assert "db:///schema" in uris
        assert "db:///tables/users" in uris

    def test_resources_read_document(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        _send(server, output, "tools/call", 1, {
            "name": "create_document",
            "arguments": {"title": "Read Test", "content": "Resource content"},
        })

        result = _send(server, output, "resources/read", 2, {"uri": "docs:///Read Test"})
        contents = result["result"]["contents"]
        assert len(contents) == 1
        assert "Resource content" in contents[0]["text"]

    def test_resources_read_schema(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "resources/read", 1, {"uri": "db:///schema"})
        assert "CREATE TABLE users" in result["result"]["contents"][0]["text"]

    def test_method_not_found(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "nonexistent/method", 1)
        assert result["error"]["code"] == -32601

    def test_unknown_tool(self, tmp_path: Path) -> None:
        server, _, output = _build_server(tmp_path)
        result = _send(server, output, "tools/call", 1, {"name": "fake_tool"})
        assert result["error"]["code"] == -32602


class TestStdioLoop:
    """Test the full stdio read/write loop."""

    def test_message_loop(self, tmp_path: Path) -> None:
        """Send multiple messages through the transport layer."""
        server, input_buf, output_buf = _build_server(tmp_path)

        messages = [
            '{"jsonrpc":"2.0","method":"initialize","id":1,"params":{"protocolVersion":"2024-11-05"}}',
            '{"jsonrpc":"2.0","method":"notifications/initialized"}',
            '{"jsonrpc":"2.0","method":"ping","id":2}',
            '{"jsonrpc":"2.0","method":"tools/list","id":3}',
        ]
        input_buf.write("\n".join(messages) + "\n")
        input_buf.seek(0)

        server.run()

        output_buf.seek(0)
        lines = [line.strip() for line in output_buf.readlines() if line.strip()]
        assert len(lines) == 3  # 3 requests (notification has no response)

        # Verify initialize response
        resp1 = json.loads(lines[0])
        assert resp1["id"] == 1
        assert resp1["result"]["protocolVersion"] == "2024-11-05"

        # Verify ping response
        resp2 = json.loads(lines[1])
        assert resp2["id"] == 2
        assert resp2["result"] == {}

        # Verify tools/list response
        resp3 = json.loads(lines[2])
        assert resp3["id"] == 3
        assert len(resp3["result"]["tools"]) == 8
