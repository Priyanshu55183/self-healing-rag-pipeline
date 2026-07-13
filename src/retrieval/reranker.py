"""
Cross-Encoder Reranker - precision ranking of retrieved documents.

After initial vector retrieval (recall-oriented), we use a cross-encoder
to precisely score each document's relevance to the query. This dramatically
improves precision by filtering out noise.
"""

from sentence_transformers import CrossEncoder
from langchain_core.documents import Document

from src.utils.logger import get_logger
from src.utils.config import get_config

logger = get_logger(__name__)

# Module-level cache for the cross-encoder model
_reranker_model: CrossEncoder | None = None


def get_reranker_model() -> CrossEncoder:
    """Load the cross-encoder model (singleton)."""
    global _reranker_model
    if _reranker_model is None:
        config = get_config()
        model_name = config.reranker.model
        logger.info(f" Loading reranker model: [bold]{model_name}[/bold]...")
        _reranker_model = CrossEncoder(model_name)
        logger.info(" Reranker model loaded")
    return _reranker_model


class CrossEncoderReranker:
    """
    Reranks documents using a cross-encoder model for precise relevance scoring.

    Cross-encoders jointly encode (query, document) pairs, producing much
    more accurate relevance scores than bi-encoder similarity search alone.
    """

    def __init__(self):
        self.config = get_config()

    def rerank(
        self,
        query: str,
        documents: list[Document],
        top_k: int | None = None,
    ) -> list[tuple[Document, float]]:
        """
        Rerank documents by relevance to the query.

        Args:
            query: The user's query.
            documents: Retrieved documents to rerank.
            top_k: Number of top results to keep.

        Returns:
            List of (Document, score) tuples, sorted by relevance.
        """
        if not documents:
            return []

        if not self.config.reranker.enabled:
            logger.info("  Reranker disabled, skipping")
            return [(doc, 0.0) for doc in documents]

        top_k = top_k or self.config.retrieval.rerank_top_k
        model = get_reranker_model()

        # Create query-document pairs for the cross-encoder
        pairs = [(query, doc.page_content) for doc in documents]

        # Score all pairs
        scores = model.predict(pairs)

        # Pair documents with scores and sort
        doc_scores = list(zip(documents, scores.tolist()))
        doc_scores.sort(key=lambda x: x[1], reverse=True)

        # Keep top-K
        top_results = doc_scores[:top_k]

        logger.info(
            f" Reranked {len(documents)} docs -> top {len(top_results)} "
            f"(best score: {top_results[0][1]:.3f})"
        )
        return top_results
