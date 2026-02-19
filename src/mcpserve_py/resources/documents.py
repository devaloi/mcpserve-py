"""Document resource provider."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from mcpserve_py.tools.documents import DocumentTools


class DocumentResourceProvider:
    """Provides document resources via docs:/// URIs."""

    def __init__(self, doc_tools: DocumentTools) -> None:
        self._docs = doc_tools

    def list_resources(self) -> list[dict[str, Any]]:
        """List all document resources."""
        titles = self._docs.get_all_titles()
        return [
            {
                "uri": f"docs:///{title}",
                "name": title,
                "description": f"Document: {title}",
                "mimeType": "text/markdown",
            }
            for title in titles
        ]

    def read_resource(self, uri: str) -> dict[str, Any] | None:
        """Read a document resource by URI."""
        prefix = "docs:///"
        if not uri.startswith(prefix):
            return None

        title = uri[len(prefix):]
        content = self._docs.get_document_content(title)
        if content is None:
            return None

        return {
            "uri": uri,
            "mimeType": "text/markdown",
            "text": content,
        }
