"""Tests for MCP server dispatch."""


from mcpserve_py.config import Settings
from mcpserve_py.protocol import (
    Notification,
    Request,
)
from mcpserve_py.server import MCPServer


def _make_server() -> MCPServer:
    settings = Settings(data_dir="/tmp/test-mcpserve", db_path="/tmp/test-mcpserve/test.db")
    return MCPServer(settings=settings, transport=None)


class TestInitialize:
    def test_initialize_response(self) -> None:
        server = _make_server()
        req = Request(method="initialize", id=1, params={"protocolVersion": "2024-11-05"})
        resp = server.handle_message(req)
        assert resp is not None
        d = resp.to_dict()
        assert d["result"]["protocolVersion"] == "2024-11-05"
        assert "serverInfo" in d["result"]
        assert d["result"]["serverInfo"]["name"] == "mcpserve-py"


class TestPing:
    def test_ping(self) -> None:
        server = _make_server()
        req = Request(method="ping", id=2)
        resp = server.handle_message(req)
        assert resp is not None
        assert resp.to_dict()["result"] == {}


class TestToolsList:
    def test_empty_tools(self) -> None:
        server = _make_server()
        req = Request(method="tools/list", id=3)
        resp = server.handle_message(req)
        assert resp is not None
        assert resp.to_dict()["result"]["tools"] == []

    def test_registered_tool(self) -> None:
        server = _make_server()
        server.tools.register(
            name="test_tool",
            description="A test tool",
            input_schema={"type": "object", "properties": {}},
            handler=lambda: "hello",
        )
        req = Request(method="tools/list", id=4)
        resp = server.handle_message(req)
        assert resp is not None
        tools = resp.to_dict()["result"]["tools"]
        assert len(tools) == 1
        assert tools[0]["name"] == "test_tool"


class TestToolsCall:
    def test_call_tool(self) -> None:
        server = _make_server()
        server.tools.register(
            name="echo",
            description="Echo",
            input_schema={"type": "object", "properties": {"msg": {"type": "string"}}},
            handler=lambda msg="": f"Echo: {msg}",
        )
        req = Request(
            method="tools/call", id=5,
            params={"name": "echo", "arguments": {"msg": "hi"}},
        )
        resp = server.handle_message(req)
        assert resp is not None
        result = resp.to_dict()["result"]
        assert result["isError"] is False
        assert "Echo: hi" in result["content"][0]["text"]

    def test_call_missing_tool(self) -> None:
        server = _make_server()
        req = Request(method="tools/call", id=6, params={"name": "nonexistent"})
        resp = server.handle_message(req)
        assert resp is not None
        assert resp.to_dict()["error"]["code"] == -32602

    def test_call_tool_error(self) -> None:
        server = _make_server()

        def failing_tool() -> str:
            raise RuntimeError("boom")

        server.tools.register(
            name="fail",
            description="Fails",
            input_schema={"type": "object", "properties": {}},
            handler=failing_tool,
        )
        req = Request(method="tools/call", id=7, params={"name": "fail", "arguments": {}})
        resp = server.handle_message(req)
        assert resp is not None
        result = resp.to_dict()["result"]
        assert result["isError"] is True
        assert "boom" in result["content"][0]["text"]

    def test_call_missing_name(self) -> None:
        server = _make_server()
        req = Request(method="tools/call", id=8, params={})
        resp = server.handle_message(req)
        assert resp is not None
        assert resp.to_dict()["error"]["code"] == -32602


class TestMethodNotFound:
    def test_unknown_method(self) -> None:
        server = _make_server()
        req = Request(method="unknown/method", id=9)
        resp = server.handle_message(req)
        assert resp is not None
        assert resp.to_dict()["error"]["code"] == -32601


class TestNotifications:
    def test_initialized_notification(self) -> None:
        server = _make_server()
        notif = Notification(method="notifications/initialized")
        resp = server.handle_message(notif)
        assert resp is None
        assert server._initialized is True

    def test_unknown_notification(self) -> None:
        server = _make_server()
        notif = Notification(method="notifications/unknown")
        resp = server.handle_message(notif)
        assert resp is None


class TestResourcesList:
    def test_empty_resources(self) -> None:
        server = _make_server()
        req = Request(method="resources/list", id=10)
        resp = server.handle_message(req)
        assert resp is not None
        assert resp.to_dict()["result"]["resources"] == []


class TestResourcesRead:
    def test_missing_uri(self) -> None:
        server = _make_server()
        req = Request(method="resources/read", id=11, params={})
        resp = server.handle_message(req)
        assert resp is not None
        assert resp.to_dict()["error"]["code"] == -32602

    def test_not_found(self) -> None:
        server = _make_server()
        req = Request(method="resources/read", id=12, params={"uri": "docs:///nonexistent"})
        resp = server.handle_message(req)
        assert resp is not None
        assert resp.to_dict()["error"]["code"] == -32602
