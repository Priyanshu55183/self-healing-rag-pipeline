"""
Document loader - loads PDFs, DOCX, TXT, and Markdown files.
"""

from pathlib import Path
from typing import Optional

from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    UnstructuredWordDocumentLoader,
    DirectoryLoader,
)

from src.utils.logger import get_logger
from src.utils.config import get_config

logger = get_logger(__name__)


class DocumentLoader:
    """
    Loads documents from various file formats.

    Supports: PDF, TXT, DOCX, MD
    """

    def __init__(self):
        self.config = get_config()
        self._loader_map = {
            ".pdf": PyPDFLoader,
            ".txt": TextLoader,
            ".md": TextLoader,
            ".docx": UnstructuredWordDocumentLoader,
        }

    def load_file(self, file_path: str) -> list[Document]:
        """
        Load a single file and return documents.

        Args:
            file_path: Path to the file to load.

        Returns:
            List of Document objects.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = path.suffix.lower()
        if ext not in self._loader_map:
            raise ValueError(
                f"Unsupported file type: {ext}. "
                f"Supported: {list(self._loader_map.keys())}"
            )

        loader_class = self._loader_map[ext]
        loader = loader_class(str(path))

        try:
            docs = loader.load()
            # Add source metadata
            for doc in docs:
                doc.metadata["source"] = str(path.name)
                doc.metadata["file_path"] = str(path)
                doc.metadata["file_type"] = ext

            logger.info(
                f"Loaded [bold]{path.name}[/bold] - {len(docs)} page(s)"
            )
            return docs

        except Exception as e:
            logger.error(f"Failed to load {path.name}: {e}")
            raise

    def load_directory(
        self, directory_path: str, glob_pattern: str = "**/*"
    ) -> list[Document]:
        """
        Load all supported files from a directory.

        Args:
            directory_path: Path to directory containing documents.
            glob_pattern: Glob pattern for file discovery.

        Returns:
            List of Document objects from all files.
        """
        dir_path = Path(directory_path)
        if not dir_path.is_dir():
            raise NotADirectoryError(f"Not a directory: {directory_path}")

        all_docs = []
        supported = set(self.config.ingestion.supported_extensions)

        for file_path in dir_path.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in supported:
                try:
                    docs = self.load_file(str(file_path))
                    all_docs.extend(docs)
                except Exception as e:
                    logger.warning(f"Skipping {file_path.name}: {e}")

        logger.info(
            f"Loaded {len(all_docs)} document(s) from {directory_path}"
        )
        return all_docs

    def load_text(self, text: str, metadata: Optional[dict] = None) -> Document:
        """
        Create a Document from raw text (useful for web search results).

        Args:
            text: Raw text content.
            metadata: Optional metadata dict.

        Returns:
            A single Document object.
        """
        return Document(
            page_content=text,
            metadata=metadata or {"source": "raw_text"},
        )
