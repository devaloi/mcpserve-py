"""Stdio transport for line-delimited JSON-RPC 2.0."""

from __future__ import annotations

import logging
import sys

from mcpserve_py.protocol import (
    Notification,
    Request,
    Response,
    decode,
    encode,
)

logger = logging.getLogger(__name__)


class StdioTransport:
    """Synchronous line-delimited JSON transport over stdin/stdout."""

    def __init__(
        self,
        input_stream: object | None = None,
        output_stream: object | None = None,
    ) -> None:
        self._input = input_stream or sys.stdin
        self._output = output_stream or sys.stdout

    def read_message(self) -> Request | Notification | None:
        """Read one JSON-RPC message from stdin. Returns None on EOF."""
        try:
            line = self._input.readline()  # type: ignore[union-attr]
        except (OSError, KeyboardInterrupt):
            return None

        if not line:
            return None

        line = line.strip()
        if not line:
            return None

        try:
            return decode(line)
        except ValueError:
            logger.warning("Failed to decode message: %s", line[:200])
            return None

    def write_message(self, msg: Response) -> None:
        """Write a JSON-RPC response to stdout."""
        raw = encode(msg)
        try:
            self._output.write(raw + "\n")  # type: ignore[union-attr]
            self._output.flush()  # type: ignore[union-attr]
        except (OSError, BrokenPipeError):
            logger.warning("Failed to write message")
