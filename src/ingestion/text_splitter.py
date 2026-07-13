"""
Text splitter - chunks documents intelligently for embedding.
"""

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from src.utils.logger import get_logger
from src.utils.config import get_config

logger = get_logger(__name__)


class TextSplitter:
    """
    Splits documents into smaller chunks for embedding and retrieval.

    Uses RecursiveCharacterTextSplitter for intelligent splitting
    that respects document structure (paragraphs, sentences, words).
    """

    def __init__(
        self,
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        config = get_config()
        self.chunk_size = chunk_size or config.ingestion.chunk_size
        self.chunk_overlap = chunk_overlap or config.ingestion.chunk_overlap

        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
            is_separator_regex=False,
        )

    def split_documents(self, documents: list[Document]) -> list[Document]:
        """
        Split a list of documents into chunks.

        Args:
            documents: List of Document objects to split.

        Returns:
            List of chunked Document objects with preserved metadata.
        """
        chunks = self.splitter.split_documents(documents)

        # Add chunk index to metadata
        for i, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = i
            chunk.metadata["chunk_size"] = len(chunk.page_content)

        logger.info(
            f"Split {len(documents)} document(s) into "
            f"[bold]{len(chunks)}[/bold] chunks "
            f"(size={self.chunk_size}, overlap={self.chunk_overlap})"
        )
        return chunks

    def split_text(self, text: str) -> list[str]:
        """
        Split raw text into chunks (returns strings, not Documents).

        Args:
            text: Raw text to split.

        Returns:
            List of text chunks.
        """
        return self.splitter.split_text(text)
