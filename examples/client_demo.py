#!/usr/bin/env python3
"""Example MCP client demonstrating programmatic interaction.

Usage:
    python examples/client_demo.py

This script spawns the MCP server as a subprocess and communicates
via JSON-RPC 2.0 over stdio, showing how tools are called.
"""

from __future__ import annotations

import json
import subprocess
import sys


def send_and_receive(proc: subprocess.Popen[str], request: dict) -> dict:
    """Send a JSON-RPC request and read the response."""
    line = json.dumps(request, separators=(",", ":")) + "\n"
    assert proc.stdin is not None
    assert proc.stdout is not None
    proc.stdin.write(line)
    proc.stdin.flush()
    response_line = proc.stdout.readline()
    return json.loads(response_line)


def main() -> None:
    """Run the demo client."""
    proc = subprocess.Popen(
        [sys.executable, "-m", "mcpserve_py"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={
            "MCPSERVE_DATA_DIR": "/tmp/mcpserve-demo",
            "MCPSERVE_DB_PATH": "/tmp/mcpserve-demo/demo.db",
            "MCPSERVE_LOG_LEVEL": "WARNING",
            "PATH": "",
        },
    )

    try:
        # 1. Initialize
        print("=== Initialize ===")
        resp = send_and_receive(proc, {
            "jsonrpc": "2.0",
            "method": "initialize",
            "id": 1,
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "demo-client", "version": "1.0.0"},
            },
        })
        print(json.dumps(resp["result"]["serverInfo"], indent=2))

        # Send initialized notification
        assert proc.stdin is not None
        proc.stdin.write(
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"
        )
        proc.stdin.flush()

        # 2. List tools
        print("\n=== Tools ===")
        resp = send_and_receive(proc, {
            "jsonrpc": "2.0",
            "method": "tools/list",
            "id": 2,
        })
        for tool in resp["result"]["tools"]:
            print(f"  • {tool['name']}: {tool['description'][:60]}")

        # 3. Get current time
        print("\n=== Get DateTime ===")
        resp = send_and_receive(proc, {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "id": 3,
            "params": {
                "name": "get_datetime",
                "arguments": {"timezone": "America/New_York"},
            },
        })
        print(resp["result"]["content"][0]["text"])

        # 4. Create a document
        print("\n=== Create Document ===")
        resp = send_and_receive(proc, {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "id": 4,
            "params": {
                "name": "create_document",
                "arguments": {
                    "title": "Demo Note",
                    "content": "This document was created by the MCP client demo.",
                    "tags": ["demo", "example"],
                },
            },
        })
        print(resp["result"]["content"][0]["text"])

        # 5. List resources
        print("\n=== Resources ===")
        resp = send_and_receive(proc, {
            "jsonrpc": "2.0",
            "method": "resources/list",
            "id": 5,
        })
        for resource in resp["result"]["resources"]:
            print(f"  • {resource['uri']}: {resource['name']}")

        print("\n✅ Demo complete!")

    finally:
        assert proc.stdin is not None
        proc.stdin.close()
        proc.wait(timeout=5)


if __name__ == "__main__":
    main()
