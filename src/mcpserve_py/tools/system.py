"""System tools for MCP."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

if TYPE_CHECKING:
    from mcpserve_py.tools.registry import ToolRegistry


def get_datetime(tz_name: str | None = None) -> str:
    """Get the current date and time, optionally in a specific timezone."""
    if tz_name:
        try:
            tz = ZoneInfo(tz_name)
        except (KeyError, ValueError) as exc:
            raise ValueError(f"Unknown timezone: {tz_name}") from exc
        now = datetime.now(tz)
    else:
        now = datetime.now(UTC)

    return json.dumps({
        "datetime": now.isoformat(),
        "timezone": tz_name or "UTC",
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "unix_timestamp": int(now.timestamp()),
    })


def register_system_tools(registry: ToolRegistry) -> None:
    """Register system tools with the registry."""
    registry.register(
        name="get_datetime",
        description="Get the current date and time, optionally in a specific timezone.",
        input_schema={
            "type": "object",
            "properties": {
                "timezone": {
                    "type": "string",
                    "description": (
                        "IANA timezone name (e.g. 'America/New_York',"
                        " 'Europe/London'). Defaults to UTC."
                    ),
                },
            },
        },
        handler=lambda timezone=None: get_datetime(timezone),
    )
