"""
ChromaDB vector store - persistent local vector database.
"""

import shutil
from pathlib import Path

import chromadb
from langchain_core.documents import Document

from src.ingestion.embeddings import get_embedding_model
from src.utils.logger import get_logger
from src.utils.config import get_config, PROJECT_ROOT

logger = get_logger(__name__)


class ChromaStore:
    """
    ChromaDB-backed vector store for document storage and retrieval.

    Uses the ChromaDB Python client directly (not langchain_chroma)
    to avoid Rust binding issues on certain platforms.
    """

    def __init__(self, collection_name: str | None = None):
        config = get_config()
        self.collection_name = collection_name or config.vectorstore.collection_name
        self.persist_directory = str(
            (PROJECT_ROOT / config.vectorstore.persist_directory).resolve()
        )

        # Ensure persist directory exists
        Path(self.persist_directory).mkdir(parents=True, exist_ok=True)

        self.embedding_model = get_embedding_model()
        self._client: chromadb.ClientAPI | None = None
        self._collection = None

    @property
    def client(self) -> chromadb.ClientAPI:
        """Lazy-load the ChromaDB client."""
        if self._client is None:
            self._client = chromadb.PersistentClient(path=self.persist_directory)
            logger.info(
                f"ChromaDB client initialized at: {self.persist_directory}"
            )
        return self._client

    @property
    def collection(self):
        """Get or create the collection."""
        if self._collection is None:
            self._collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(
                f"ChromaDB collection '{self.collection_name}' ready "
                f"({self._collection.count()} existing docs)"
            )
        return self._collection

    def add_documents(self, documents: list[Document]) -> list[str]:
        """
        Add documents to the vector store.

        Args:
            documents: List of Document objects to add.

        Returns:
            List of document IDs.
        """
        if not documents:
            return []

        # Generate embeddings
        texts = [doc.page_content for doc in documents]
        embeddings = self.embedding_model.embed_documents(texts)

        # Generate unique IDs
        import hashlib
        ids = []
        for i, doc in enumerate(documents):
            content_hash = hashlib.md5(doc.page_content[:200].encode()).hexdigest()[:12]
            ids.append(f"doc_{content_hash}_{i}")

        # Prepare metadata (ChromaDB only accepts str, int, float, bool)
        metadatas = []
        for doc in documents:
            clean_meta = {}
            for k, v in doc.metadata.items():
                if isinstance(v, (str, int, float, bool)):
                    clean_meta[k] = v
                else:
                    clean_meta[k] = str(v)
            metadatas.append(clean_meta)

        # Add to collection
        self.collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        logger.info(f"Added {len(documents)} document(s) to vector store")
        return ids

    def similarity_search(
        self, query: str, k: int | None = None
    ) -> list[Document]:
        """
        Search for similar documents.

        Args:
            query: Search query string.
            k: Number of results to return.

        Returns:
            List of relevant Document objects.
        """
        config = get_config()
        k = k or config.retrieval.top_k

        # Embed the query
        query_embedding = self.embedding_model.embed_query(query)

        # Search
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, self.collection.count()) if self.collection.count() > 0 else k,
        )

        # Convert to LangChain Documents
        documents = []
        if results and results["documents"]:
            for i, doc_text in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                documents.append(
                    Document(page_content=doc_text, metadata=metadata)
                )

        logger.info(f"Retrieved {len(documents)} document(s) for query")
        return documents

    def similarity_search_with_scores(
        self, query: str, k: int | None = None
    ) -> list[tuple[Document, float]]:
        """
        Search for similar documents with relevance scores.

        Args:
            query: Search query string.
            k: Number of results to return.

        Returns:
            List of (Document, score) tuples.
        """
        config = get_config()
        k = k or config.retrieval.top_k

        query_embedding = self.embedding_model.embed_query(query)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, self.collection.count()) if self.collection.count() > 0 else k,
            include=["documents", "metadatas", "distances"],
        )

        doc_scores = []
        if results and results["documents"]:
            for i, doc_text in enumerate(results["documents"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                distance = results["distances"][0][i] if results["distances"] else 0.0
                # Convert distance to similarity (cosine: similarity = 1 - distance)
                score = 1.0 - distance
                doc_scores.append(
                    (Document(page_content=doc_text, metadata=metadata), score)
                )

        return doc_scores

    def get_document_count(self) -> int:
        """Get the total number of documents in the store."""
        return self.collection.count()

    def delete_collection(self):
        """Delete the entire collection (use with caution!)."""
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception:
            pass
        self._collection = None
        logger.warning("Deleted vector store collection")

    def reset(self):
        """Reset the store by deleting and recreating the collection."""
        self.delete_collection()
        # Also remove persisted data
        persist_path = Path(self.persist_directory)
        if persist_path.exists():
            shutil.rmtree(persist_path, ignore_errors=True)
            persist_path.mkdir(parents=True, exist_ok=True)
        self._client = None
        self._collection = None
        logger.info("Vector store reset complete")
