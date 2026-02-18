"""Tests for document tools."""

import json
from pathlib import Path

import pytest

from mcpserve_py.tools.documents import DocumentTools, _parse_frontmatter, _slugify


class TestSlugify:
    def test_basic(self) -> None:
        assert _slugify("Hello World") == "hello-world"

    def test_special_chars(self) -> None:
        assert _slugify("Hello, World!") == "hello-world"

    def test_multiple_spaces(self) -> None:
        assert _slugify("hello   world") == "hello-world"

    def test_already_slug(self) -> None:
        assert _slugify("hello-world") == "hello-world"


class TestParseFrontmatter:
    def test_with_frontmatter(self) -> None:
        text = "---\ntitle: Test\ntags:\n- foo\n---\n\nContent here"
        meta, content = _parse_frontmatter(text)
        assert meta["title"] == "Test"
        assert meta["tags"] == ["foo"]
        assert content == "Content here"

    def test_without_frontmatter(self) -> None:
        text = "Just content"
        meta, content = _parse_frontmatter(text)
        assert meta == {}
        assert content == "Just content"


@pytest.fixture()
def doc_tools(tmp_path: Path) -> DocumentTools:
    return DocumentTools(tmp_path)


class TestCreateDocument:
    def test_create(self, doc_tools: DocumentTools) -> None:
        result = json.loads(doc_tools.create_document("My Doc", "Some content"))
        assert result["status"] == "created"
        assert result["title"] == "My Doc"
        assert result["slug"] == "my-doc"

    def test_create_with_tags(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Tagged Doc", "Content", tags=["python", "mcp"])
        result = json.loads(doc_tools.read_document("Tagged Doc"))
        assert result["tags"] == ["python", "mcp"]

    def test_create_duplicate(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Dup", "First")
        with pytest.raises(ValueError, match="already exists"):
            doc_tools.create_document("Dup", "Second")

    def test_create_empty_title(self, doc_tools: DocumentTools) -> None:
        with pytest.raises(ValueError, match="valid filename"):
            doc_tools.create_document("!!!", "Content")


class TestReadDocument:
    def test_read(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Read Me", "Hello world")
        result = json.loads(doc_tools.read_document("Read Me"))
        assert result["title"] == "Read Me"
        assert result["content"] == "Hello world"

    def test_read_not_found(self, doc_tools: DocumentTools) -> None:
        with pytest.raises(ValueError, match="not found"):
            doc_tools.read_document("Nonexistent")


class TestListDocuments:
    def test_list_empty(self, doc_tools: DocumentTools) -> None:
        result = json.loads(doc_tools.list_documents())
        assert result == []

    def test_list_multiple(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Doc A", "Content A")
        doc_tools.create_document("Doc B", "Content B")
        result = json.loads(doc_tools.list_documents())
        assert len(result) == 2

    def test_list_filter_by_tag(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Python Doc", "Content", tags=["python"])
        doc_tools.create_document("Go Doc", "Content", tags=["go"])
        result = json.loads(doc_tools.list_documents(tag="python"))
        assert len(result) == 1
        assert result[0]["title"] == "Python Doc"


class TestSearchDocuments:
    def test_search_by_content(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Doc A", "The quick brown fox")
        doc_tools.create_document("Doc B", "The lazy dog")
        result = json.loads(doc_tools.search_documents("brown fox"))
        assert len(result) == 1
        assert result[0]["title"] == "Doc A"

    def test_search_case_insensitive(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Doc A", "Hello World")
        result = json.loads(doc_tools.search_documents("hello"))
        assert len(result) == 1

    def test_search_no_results(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Doc A", "Some content")
        result = json.loads(doc_tools.search_documents("nonexistent"))
        assert result == []

    def test_search_by_title(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Python Tutorial", "Learn Python basics")
        result = json.loads(doc_tools.search_documents("Python"))
        assert len(result) == 1


class TestGetDocumentContent:
    def test_get_content(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Test", "Content")
        content = doc_tools.get_document_content("Test")
        assert content is not None
        assert "Content" in content

    def test_get_content_not_found(self, doc_tools: DocumentTools) -> None:
        assert doc_tools.get_document_content("Nonexistent") is None


class TestGetAllTitles:
    def test_get_titles(self, doc_tools: DocumentTools) -> None:
        doc_tools.create_document("Alpha", "A")
        doc_tools.create_document("Beta", "B")
        titles = doc_tools.get_all_titles()
        assert "Alpha" in titles
        assert "Beta" in titles
