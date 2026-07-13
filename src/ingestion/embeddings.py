"""
Embedding manager - generates embeddings using HuggingFace models.
"""

from langchain_huggingface import HuggingFaceEmbeddings

from src.utils.logger import get_logger
from src.utils.config import get_config

logger = get_logger(__name__)

# Module-level cache for embedding model (expensive to load)
_embedding_model: HuggingFaceEmbeddings | None = None


def get_embedding_model() -> HuggingFaceEmbeddings:
    """
    Get the embedding model (singleton - loaded once, reused).

    Returns:
        HuggingFaceEmbeddings instance.
    """
    global _embedding_model
    if _embedding_model is None:
        config = get_config()
        model_name = config.embeddings.model

        logger.info(f"Loading embedding model: [bold]{model_name}[/bold]...")
        _embedding_model = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        logger.info("Embedding model loaded successfully")

    return _embedding_model


class EmbeddingManager:
    """Convenience wrapper around the embedding model."""

    def __init__(self):
        self.model = get_embedding_model()

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text string."""
        return self.model.embed_query(text)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple text strings."""
        return self.model.embed_documents(texts)
