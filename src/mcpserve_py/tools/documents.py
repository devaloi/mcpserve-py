"""Document tools with YAML frontmatter storage."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

import yaml

if TYPE_CHECKING:
    from pathlib import Path

    from mcpserve_py.tools.registry import ToolRegistry

SNIPPET_CONTEXT_CHARS = 50
FRONTMATTER_DELIMITER = "---"


def _slugify(title: str) -> str:
    """Convert a title to a filename-safe slug."""
    slug = title.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug.strip("-")


def _parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter from markdown text.

    Returns (metadata, content) tuple.
    """
    if not text.startswith(FRONTMATTER_DELIMITER):
        return {}, text

    parts = text.split(FRONTMATTER_DELIMITER, 2)
    if len(parts) < 3:
        return {}, text

    try:
        meta = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return {}, text
    content = parts[2].strip()
    return meta, content


def _render_frontmatter(meta: dict[str, Any], content: str) -> str:
    """Render metadata and content as markdown with YAML frontmatter."""
    front = yaml.dump(meta, default_flow_style=False, sort_keys=False).strip()
    return f"{FRONTMATTER_DELIMITER}\n{front}\n{FRONTMATTER_DELIMITER}\n\n{content}\n"


class DocumentTools:
    """Document CRUD and search tools backed by markdown files."""

    def __init__(self, data_dir: Path) -> None:
        self._dir = data_dir / "documents"
        self._dir.mkdir(parents=True, exist_ok=True)

    def create_document(
        self,
        title: str,
        content: str,
        tags: list[str] | None = None,
    ) -> str:
        """Create a new document with YAML frontmatter."""
        slug = _slugify(title)
        if not slug:
            raise ValueError("Title must produce a valid filename")

        path = self._dir / f"{slug}.md"
        if path.exists():
            raise ValueError(f"Document already exists: {title}")

        now = datetime.now(UTC).isoformat()
        meta: dict[str, Any] = {
            "title": title,
            "created": now,
            "updated": now,
        }
        if tags:
            meta["tags"] = tags

        try:
            path.write_text(_render_frontmatter(meta, content), encoding="utf-8")
        except (OSError, PermissionError) as exc:
            raise OSError(f"Failed to write document '{title}': {exc}") from exc
        return json.dumps({"status": "created", "title": title, "slug": slug})

    def read_document(self, title: str) -> str:
        """Read a document by title."""
        slug = _slugify(title)
        path = self._dir / f"{slug}.md"

        if not path.exists():
            raise ValueError(f"Document not found: {title}")

        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, PermissionError) as exc:
            raise OSError(f"Failed to read document '{title}': {exc}") from exc
        meta, content = _parse_frontmatter(text)
        return json.dumps({"title": meta.get("title", title), "content": content, **meta})

    def list_documents(self, tag: str | None = None) -> str:
        """List all documents, optionally filtered by tag."""
        docs: list[dict[str, Any]] = []
        for path in sorted(self._dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            meta, _ = _parse_frontmatter(text)
            if tag and tag not in meta.get("tags", []):
                continue
            docs.append({
                "title": meta.get("title", path.stem),
                "slug": path.stem,
                "tags": meta.get("tags", []),
                "created": meta.get("created", ""),
            })
        return json.dumps(docs, indent=2)

    def search_documents(self, query: str) -> str:
        """Search documents by content and title."""
        query_lower = query.lower()
        results: list[dict[str, Any]] = []
        for path in sorted(self._dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            if query_lower in text.lower():
                meta, content = _parse_frontmatter(text)
                # Find matching snippet
                idx = content.lower().find(query_lower)
                snippet = ""
                if idx >= 0:
                    start = max(0, idx - SNIPPET_CONTEXT_CHARS)
                    end = min(len(content), idx + len(query) + SNIPPET_CONTEXT_CHARS)
                    snippet = content[start:end]
                results.append({
                    "title": meta.get("title", path.stem),
                    "slug": path.stem,
                    "snippet": snippet,
                })
        return json.dumps(results, indent=2)

    def get_document_content(self, title: str) -> str | None:
        """Get raw document content for resource provider."""
        slug = _slugify(title)
        path = self._dir / f"{slug}.md"
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    def get_all_titles(self) -> list[str]:
        """Get all document titles for resource listing."""
        titles: list[str] = []
        for path in sorted(self._dir.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            meta, _ = _parse_frontmatter(text)
            titles.append(meta.get("title", path.stem))
        return titles


def register_document_tools(registry: ToolRegistry, data_dir: Path) -> DocumentTools:
    """Register all document tools with the registry."""
    tools = DocumentTools(data_dir)

    registry.register(
        name="create_document",
        description="Create a new markdown document with optional tags.",
        input_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Document title"},
                "content": {"type": "string", "description": "Markdown content"},
                "tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional tags for categorization",
                },
            },
            "required": ["title", "content"],
        },
        handler=tools.create_document,
    )

    registry.register(
        name="read_document",
        description="Read a document by its title.",
        input_schema={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Document title to read"},
            },
            "required": ["title"],
        },
        handler=tools.read_document,
    )

    registry.register(
        name="list_documents",
        description="List all documents, optionally filtered by tag.",
        input_schema={
            "type": "object",
            "properties": {
                "tag": {"type": "string", "description": "Optional tag to filter by"},
            },
        },
        handler=tools.list_documents,
    )

    registry.register(
        name="search_documents",
        description="Search documents by content and title.",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query string"},
            },
            "required": ["query"],
        },
        handler=tools.search_documents,
    )

    return tools
