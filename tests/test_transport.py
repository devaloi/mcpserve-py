"""Tests for stdio transport."""

import io

from mcpserve_py.protocol import Notification, Request, Response, make_success_response
from mcpserve_py.transport import StdioTransport


class TestStdioTransport:
    def test_read_request(self) -> None:
        line = '{"jsonrpc":"2.0","method":"ping","id":1}\n'
        transport = StdioTransport(input_stream=io.StringIO(line))
        msg = transport.read_message()
        assert isinstance(msg, Request)
        assert msg.method == "ping"

    def test_read_notification(self) -> None:
        line = '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
        transport = StdioTransport(input_stream=io.StringIO(line))
        msg = transport.read_message()
        assert isinstance(msg, Notification)

    def test_read_eof(self) -> None:
        transport = StdioTransport(input_stream=io.StringIO(""))
        msg = transport.read_message()
        assert msg is None

    def test_read_invalid_json(self) -> None:
        transport = StdioTransport(input_stream=io.StringIO("not json\n"))
        msg = transport.read_message()
        assert msg is None

    def test_read_blank_line(self) -> None:
        transport = StdioTransport(input_stream=io.StringIO("\n"))
        msg = transport.read_message()
        assert msg is None

    def test_write_message(self) -> None:
        output = io.StringIO()
        transport = StdioTransport(output_stream=output)
        resp = make_success_response(1, {"status": "ok"})
        transport.write_message(resp)
        written = output.getvalue()
        assert '"jsonrpc":"2.0"' in written
        assert written.endswith("\n")

    def test_roundtrip(self) -> None:
        """Write a response and verify it can be parsed."""
        output = io.StringIO()
        transport = StdioTransport(output_stream=output)
        resp = make_success_response(42, {"tools": []})
        transport.write_message(resp)

        import json

        data = json.loads(output.getvalue())
        assert data["id"] == 42
        assert data["result"] == {"tools": []}
