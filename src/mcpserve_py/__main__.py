"""Entry point: python -m mcpserve_py"""

from __future__ import annotations

import logging
import sys

from mcpserve_py.config import Settings
from mcpserve_py.resources.database import DatabaseResourceProvider
from mcpserve_py.resources.documents import DocumentResourceProvider
from mcpserve_py.server import MCPServer
from mcpserve_py.tools.database import register_database_tools
from mcpserve_py.tools.documents import register_document_tools
from mcpserve_py.tools.system import register_system_tools
from mcpserve_py.transport import StdioTransport


def main() -> None:
    """Start the MCP server."""
    settings = Settings()

    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stderr,
    )

    settings.ensure_dirs()

    transport = StdioTransport()
    server = MCPServer(settings=settings, transport=transport)

    # Register tools
    db_tools = register_database_tools(server.tools, settings.db_path)
    doc_tools = register_document_tools(server.tools, settings.data_dir)
    register_system_tools(server.tools)

    # Register resource providers
    server.resources.add_provider(DocumentResourceProvider(doc_tools))
    server.resources.add_provider(DatabaseResourceProvider(db_tools))

    server.run()


if __name__ == "__main__":
    main()
