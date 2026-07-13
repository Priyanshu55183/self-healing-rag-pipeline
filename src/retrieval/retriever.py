"""
Document Retriever - core vector retrieval logic.
"""

from langchain_core.documents import Document

from src.vectorstore.chroma_store import ChromaStore
from src.utils.logger import get_logger
from src.utils.config import get_config

logger = get_logger(__name__)


class DocumentRetriever:
    """
    Retrieves relevant documents from the vector store.

    Provides both simple and scored retrieval methods.
    """

    def __init__(self, store: ChromaStore | None = None):
        self.config = get_config()
        self.store = store or ChromaStore()

    def retrieve(self, query: str, k: int | None = None) -> list[Document]:
        """
        Retrieve top-K documents for a query.

        Args:
            query: Search query.
            k: Number of documents to retrieve (default from config).

        Returns:
            List of relevant documents.
        """
        k = k or self.config.retrieval.top_k
        docs = self.store.similarity_search(query, k=k)
        logger.info(f" Retrieved {len(docs)} document(s)")
        return docs

    def retrieve_with_scores(
        self, query: str, k: int | None = None
    ) -> list[tuple[Document, float]]:
        """
        Retrieve documents with relevance scores.

        Args:
            query: Search query.
            k: Number of documents to retrieve.

        Returns:
            List of (Document, score) tuples, sorted by relevance.
        """
        k = k or self.config.retrieval.top_k
        results = self.store.similarity_search_with_scores(query, k=k)
        # Sort by score (higher is better for relevance scores)
        results.sort(key=lambda x: x[1], reverse=True)
        return results

    def retrieve_for_sub_queries(
        self, sub_queries: list[str], k: int | None = None
    ) -> list[Document]:
        """
        Retrieve documents for multiple sub-queries and deduplicate.

        Used with query decomposition to handle complex questions.

        Args:
            sub_queries: List of atomic sub-queries.
            k: Number of docs per sub-query.

        Returns:
            Deduplicated list of documents.
        """
        k = k or self.config.retrieval.top_k
        seen_contents = set()
        all_docs = []

        for sub_q in sub_queries:
            docs = self.store.similarity_search(sub_q, k=k)
            for doc in docs:
                # Deduplicate by content hash
                content_hash = hash(doc.page_content[:200])
                if content_hash not in seen_contents:
                    seen_contents.add(content_hash)
                    all_docs.append(doc)

        logger.info(
            f" Retrieved {len(all_docs)} unique document(s) "
            f"across {len(sub_queries)} sub-queries"
        )
        return all_docs
