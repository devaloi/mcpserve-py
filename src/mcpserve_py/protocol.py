"""JSON-RPC 2.0 protocol types and encoding for MCP."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any


class ErrorCode(IntEnum):
    """Standard JSON-RPC 2.0 error codes."""

    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603


@dataclass(frozen=True, slots=True)
class RPCError:
    """JSON-RPC 2.0 error object."""

    code: int
    message: str
    data: Any = None

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.data is not None:
            result["data"] = self.data
        return result


@dataclass(frozen=True, slots=True)
class Request:
    """JSON-RPC 2.0 request."""

    method: str
    id: int | str
    params: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"jsonrpc": "2.0", "method": self.method, "id": self.id}
        if self.params:
            data["params"] = self.params
        return data


@dataclass(frozen=True, slots=True)
class Notification:
    """JSON-RPC 2.0 notification (no id, no response expected)."""

    method: str
    params: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"jsonrpc": "2.0", "method": self.method}
        if self.params:
            data["params"] = self.params
        return data


@dataclass(frozen=True, slots=True)
class Response:
    """JSON-RPC 2.0 response."""

    id: int | str | None
    result: Any = None
    error: RPCError | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"jsonrpc": "2.0", "id": self.id}
        if self.error is not None:
            data["error"] = self.error.to_dict()
        else:
            data["result"] = self.result
        return data


def encode(msg: Response | Request | Notification) -> str:
    """Encode a protocol message to a JSON string."""
    return json.dumps(msg.to_dict(), separators=(",", ":"))


def decode(raw: str) -> Request | Notification:
    """Decode a JSON string into a Request or Notification.

    Raises ValueError on invalid JSON-RPC 2.0 messages.
    """
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValueError("Message must be a JSON object")

    if parsed.get("jsonrpc") != "2.0":
        raise ValueError("Missing or invalid jsonrpc version")

    method = parsed.get("method")
    if not isinstance(method, str):
        raise ValueError("Missing or invalid method")

    params = parsed.get("params", {})
    if not isinstance(params, dict):
        raise ValueError("Params must be an object")

    msg_id = parsed.get("id")
    if msg_id is not None:
        if not isinstance(msg_id, (int, str)):
            raise ValueError("Invalid id type")
        return Request(method=method, id=msg_id, params=params)

    return Notification(method=method, params=params)


def make_error_response(
    msg_id: int | str | None,
    code: ErrorCode | int,
    message: str,
    data: Any = None,
) -> Response:
    """Create an error response."""
    return Response(id=msg_id, error=RPCError(code=int(code), message=message, data=data))


def make_success_response(msg_id: int | str, result: Any) -> Response:
    """Create a success response."""
    return Response(id=msg_id, result=result)
