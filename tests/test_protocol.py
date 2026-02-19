"""Tests for JSON-RPC 2.0 protocol module."""

from mcpserve_py.protocol import (
    ErrorCode,
    Notification,
    Request,
    Response,
    RPCError,
    decode,
    encode,
    make_error_response,
    make_success_response,
)


class TestRequest:
    def test_to_dict_basic(self) -> None:
        req = Request(method="ping", id=1)
        d = req.to_dict()
        assert d == {"jsonrpc": "2.0", "method": "ping", "id": 1}

    def test_to_dict_with_params(self) -> None:
        req = Request(method="tools/call", id="abc", params={"name": "test"})
        d = req.to_dict()
        assert d["params"] == {"name": "test"}
        assert d["id"] == "abc"


class TestNotification:
    def test_to_dict(self) -> None:
        notif = Notification(method="notifications/initialized")
        d = notif.to_dict()
        assert d == {"jsonrpc": "2.0", "method": "notifications/initialized"}


class TestResponse:
    def test_success_response(self) -> None:
        resp = Response(id=1, result={"status": "ok"})
        d = resp.to_dict()
        assert d["result"] == {"status": "ok"}
        assert "error" not in d

    def test_error_response(self) -> None:
        err = RPCError(code=-32600, message="Invalid request")
        resp = Response(id=1, error=err)
        d = resp.to_dict()
        assert d["error"]["code"] == -32600
        assert "result" not in d


class TestEncode:
    def test_encode_response(self) -> None:
        resp = make_success_response(1, {"key": "value"})
        raw = encode(resp)
        assert '"jsonrpc":"2.0"' in raw
        assert '"id":1' in raw


class TestDecode:
    def test_decode_request(self) -> None:
        raw = '{"jsonrpc":"2.0","method":"ping","id":1}'
        msg = decode(raw)
        assert isinstance(msg, Request)
        assert msg.method == "ping"
        assert msg.id == 1

    def test_decode_notification(self) -> None:
        raw = '{"jsonrpc":"2.0","method":"notifications/initialized"}'
        msg = decode(raw)
        assert isinstance(msg, Notification)
        assert msg.method == "notifications/initialized"

    def test_decode_with_params(self) -> None:
        raw = '{"jsonrpc":"2.0","method":"tools/call","id":2,"params":{"name":"test"}}'
        msg = decode(raw)
        assert isinstance(msg, Request)
        assert msg.params == {"name": "test"}

    def test_decode_invalid_json(self) -> None:
        try:
            decode("not json")
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass

    def test_decode_missing_jsonrpc(self) -> None:
        try:
            decode('{"method":"ping","id":1}')
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass

    def test_decode_missing_method(self) -> None:
        try:
            decode('{"jsonrpc":"2.0","id":1}')
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass


class TestHelpers:
    def test_make_error_response(self) -> None:
        resp = make_error_response(1, ErrorCode.PARSE_ERROR, "Parse error")
        assert resp.error is not None
        assert resp.error.code == -32700

    def test_make_success_response(self) -> None:
        resp = make_success_response(1, [1, 2, 3])
        assert resp.result == [1, 2, 3]
        assert resp.error is None

    def test_error_code_values(self) -> None:
        assert ErrorCode.PARSE_ERROR == -32700
        assert ErrorCode.INVALID_REQUEST == -32600
        assert ErrorCode.METHOD_NOT_FOUND == -32601
        assert ErrorCode.INVALID_PARAMS == -32602
        assert ErrorCode.INTERNAL_ERROR == -32603
