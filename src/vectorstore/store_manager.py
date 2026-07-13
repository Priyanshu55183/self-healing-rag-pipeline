"""
Vector Store Manager - high-level interface for document ingestion and retrieval.
"""

from pathlib import Path

from langchain_core.documents import Document

from src.ingestion.document_loader import DocumentLoader
from src.ingestion.text_splitter import TextSplitter
from src.vectorstore.chroma_store import ChromaStore
from src.utils.logger import get_logger

logger = get_logger(__name__)


class VectorStoreManager:
    """
    High-level manager that orchestrates the full ingestion pipeline:
    Load -> Split -> Embed -> Store

    Also provides retrieval access.
    """

    def __init__(self):
        self.loader = DocumentLoader()
        self.splitter = TextSplitter()
        self.store = ChromaStore()

    def ingest_file(self, file_path: str) -> int:
        """
        Ingest a single file into the vector store.

        Args:
            file_path: Path to file.

        Returns:
            Number of chunks stored.
        """
        docs = self.loader.load_file(file_path)
        chunks = self.splitter.split_documents(docs)
        self.store.add_documents(chunks)
        logger.info(
            f"Ingested [bold]{Path(file_path).name}[/bold] -> {len(chunks)} chunks"
        )
        return len(chunks)

    def ingest_directory(self, directory_path: str) -> int:
        """
        Ingest all supported files from a directory.

        Args:
            directory_path: Path to directory.

        Returns:
            Total number of chunks stored.
        """
        docs = self.loader.load_directory(directory_path)
        if not docs:
            logger.warning(f"No supported documents found in {directory_path}")
            return 0

        chunks = self.splitter.split_documents(docs)
        self.store.add_documents(chunks)
        logger.info(
            f"Ingested directory [bold]{directory_path}[/bold] -> {len(chunks)} chunks"
        )
        return len(chunks)

    def ingest_text(self, text: str, source: str = "manual_input") -> int:
        """
        Ingest raw text into the vector store.

        Args:
            text: Raw text to ingest.
            source: Source label for metadata.

        Returns:
            Number of chunks stored.
        """
        doc = self.loader.load_text(text, metadata={"source": source})
        chunks = self.splitter.split_documents([doc])
        self.store.add_documents(chunks)
        return len(chunks)

    def search(self, query: str, k: int | None = None) -> list[Document]:
        """Search the vector store."""
        return self.store.similarity_search(query, k=k)

    def search_with_scores(
        self, query: str, k: int | None = None
    ) -> list[tuple[Document, float]]:
        """Search with relevance scores."""
        return self.store.similarity_search_with_scores(query, k=k)

    def get_stats(self) -> dict:
        """Get vector store statistics."""
        return {
            "total_documents": self.store.get_document_count(),
            "collection_name": self.store.collection_name,
            "persist_directory": self.store.persist_directory,
        }

    def reset(self):
        """Reset the entire vector store."""
        self.store.reset()
