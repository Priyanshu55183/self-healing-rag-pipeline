"""
Tests for the ingestion pipeline.
"""

import sys
from pathlib import Path

import pytest

# Add project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingestion.text_splitter import TextSplitter


class TestTextSplitter:
    """Tests for the TextSplitter class."""

    def test_split_text_basic(self):
        """Test basic text splitting."""
        splitter = TextSplitter(chunk_size=100, chunk_overlap=20)
        text = "This is a test sentence. " * 20  # ~500 chars
        chunks = splitter.split_text(text)
        assert len(chunks) > 1
        assert all(len(chunk) <= 110 for chunk in chunks)  # Allow small overflow

    def test_split_text_short(self):
        """Test that short text returns single chunk."""
        splitter = TextSplitter(chunk_size=1000, chunk_overlap=200)
        text = "Short text."
        chunks = splitter.split_text(text)
        assert len(chunks) == 1
        assert chunks[0] == "Short text."

    def test_split_documents_metadata(self):
        """Test that chunk metadata is preserved and augmented."""
        from langchain_core.documents import Document

        splitter = TextSplitter(chunk_size=50, chunk_overlap=10)
        docs = [
            Document(
                page_content="A " * 100,
                metadata={"source": "test.txt"},
            )
        ]
        chunks = splitter.split_documents(docs)
        assert len(chunks) > 1
        for chunk in chunks:
            assert chunk.metadata["source"] == "test.txt"
            assert "chunk_index" in chunk.metadata
            assert "chunk_size" in chunk.metadata


class TestDocumentLoader:
    """Tests for the DocumentLoader class."""

    def test_load_text_from_string(self):
        """Test creating a document from raw text."""
        from src.ingestion.document_loader import DocumentLoader

        loader = DocumentLoader()
        doc = loader.load_text("Hello world", metadata={"source": "test"})
        assert doc.page_content == "Hello world"
        assert doc.metadata["source"] == "test"

    def test_load_nonexistent_file(self):
        """Test that loading a nonexistent file raises an error."""
        from src.ingestion.document_loader import DocumentLoader

        loader = DocumentLoader()
        with pytest.raises(FileNotFoundError):
            loader.load_file("nonexistent_file.pdf")

    def test_unsupported_extension(self):
        """Test that unsupported file types raise an error."""
        from src.ingestion.document_loader import DocumentLoader

        loader = DocumentLoader()
        # Create a temp file with unsupported extension
        temp = Path(__file__).parent / "test_file.xyz"
        temp.write_text("test")
        try:
            with pytest.raises(ValueError, match="Unsupported file type"):
                loader.load_file(str(temp))
        finally:
            temp.unlink()
