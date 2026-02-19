"""MCP server: receive JSON-RPC messages, dispatch, respond."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from mcpserve_py.protocol import (
    ErrorCode,
    Notification,
    Request,
    Response,
    make_error_response,
    make_success_response,
)
from mcpserve_py.resources.provider import ResourceRegistry
from mcpserve_py.tools.registry import ToolRegistry
from mcpserve_py.transport import StdioTransport

if TYPE_CHECKING:
    from mcpserve_py.config import Settings

logger = logging.getLogger(__name__)

MCP_PROTOCOL_VERSION = "2024-11-05"


class MCPServer:
    """MCP server that dispatches JSON-RPC methods."""

    def __init__(
        self,
        settings: Settings,
        transport: StdioTransport | None = None,
    ) -> None:
        self.settings = settings
        self.transport = transport or StdioTransport()
        self.tools = ToolRegistry()
        self.resources = ResourceRegistry()
        self._initialized = False

    def handle_message(self, msg: Request | Notification) -> Response | None:
        """Dispatch a message and return a response (or None for notifications)."""
        if isinstance(msg, Notification):
            self._handle_notification(msg)
            return None
        return self._handle_request(msg)

    def _handle_notification(self, msg: Notification) -> None:
        """Handle a notification (no response)."""
        match msg.method:
            case "notifications/initialized":
                self._initialized = True
                logger.info("Client initialized")
            case "notifications/cancelled":
                logger.info("Request cancelled: %s", msg.params)
            case _:
                logger.debug("Unknown notification: %s", msg.method)

    def _handle_request(self, req: Request) -> Response:
        """Dispatch a request to the appropriate handler."""
        match req.method:
            case "initialize":
                return self._handle_initialize(req)
            case "ping":
                return make_success_response(req.id, {})
            case "tools/list":
                return self._handle_tools_list(req)
            case "tools/call":
                return self._handle_tools_call(req)
            case "resources/list":
                return self._handle_resources_list(req)
            case "resources/read":
                return self._handle_resources_read(req)
            case _:
                return make_error_response(
                    req.id,
                    ErrorCode.METHOD_NOT_FOUND,
                    f"Method not found: {req.method}",
                )

    def _handle_initialize(self, req: Request) -> Response:
        """Handle the initialize handshake."""
        return make_success_response(
            req.id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False, "listChanged": False},
                },
                "serverInfo": {
                    "name": self.settings.server_name,
                    "version": self.settings.server_version,
                },
            },
        )

    def _handle_tools_list(self, req: Request) -> Response:
        """List all registered tools."""
        return make_success_response(req.id, {"tools": self.tools.list_tools()})

    def _handle_tools_call(self, req: Request) -> Response:
        """Call a tool by name."""
        name = req.params.get("name")
        if not isinstance(name, str):
            return make_error_response(
                req.id, ErrorCode.INVALID_PARAMS, "Missing tool name"
            )

        tool = self.tools.get(name)
        if tool is None:
            return make_error_response(
                req.id, ErrorCode.INVALID_PARAMS, f"Unknown tool: {name}"
            )

        arguments: dict[str, Any] = req.params.get("arguments", {})
        try:
            result = tool.handler(**arguments)
            return make_success_response(
                req.id,
                {"content": [{"type": "text", "text": str(result)}], "isError": False},
            )
        except (ValueError, KeyError, RuntimeError, TypeError, OSError) as exc:
            logger.exception("Tool %s failed", name)
            return make_success_response(
                req.id,
                {"content": [{"type": "text", "text": str(exc)}], "isError": True},
            )

    def _handle_resources_list(self, req: Request) -> Response:
        """List all resources."""
        return make_success_response(
            req.id, {"resources": self.resources.list_resources()}
        )

    def _handle_resources_read(self, req: Request) -> Response:
        """Read a resource by URI."""
        uri = req.params.get("uri")
        if not isinstance(uri, str):
            return make_error_response(
                req.id, ErrorCode.INVALID_PARAMS, "Missing resource URI"
            )

        result = self.resources.read_resource(uri)
        if result is None:
            return make_error_response(
                req.id, ErrorCode.INVALID_PARAMS, f"Resource not found: {uri}"
            )

        return make_success_response(req.id, {"contents": [result]})

    def run(self) -> None:
        """Main server loop: read messages, dispatch, respond."""
        logger.info("MCP server starting on stdio")
        while True:
            msg = self.transport.read_message()
            if msg is None:
                logger.info("EOF on stdin, shutting down")
                break

            response = self.handle_message(msg)
            if response is not None:
                self.transport.write_message(response)
