"""
Configuration loader - reads config.yaml and .env
"""

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field


# Load environment variables from .env
load_dotenv()

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class LLMConfig(BaseModel):
    provider: str = "groq"
    model: str = "llama-3.3-70b-versatile"
    temperature: float = 0.1
    max_tokens: int = 2048


class EmbeddingsConfig(BaseModel):
    provider: str = "huggingface"
    model: str = "all-MiniLM-L6-v2"


class IngestionConfig(BaseModel):
    chunk_size: int = 1000
    chunk_overlap: int = 200
    supported_extensions: list[str] = Field(
        default_factory=lambda: [".pdf", ".txt", ".docx", ".md"]
    )


class RetrievalConfig(BaseModel):
    top_k: int = 5
    rerank_top_k: int = 3
    similarity_threshold: float = 0.3


class RerankerConfig(BaseModel):
    model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    enabled: bool = True


class HealingConfig(BaseModel):
    doc_relevance_threshold: float = 0.7
    hallucination_threshold: float = 0.8
    answer_relevancy_threshold: float = 0.7
    max_healing_retries: int = 3
    max_query_rewrites: int = 2
    enable_web_fallback: bool = True
    enable_hyde: bool = True
    enable_query_decomposition: bool = True


class WebSearchConfig(BaseModel):
    provider: str = "tavily"
    max_results: int = 3


class VectorStoreConfig(BaseModel):
    provider: str = "chroma"
    collection_name: str = "knowledge_base"
    persist_directory: str = "./data/vectorstore"


class LoggingConfig(BaseModel):
    level: str = "INFO"
    format: str = "rich"


class EvaluationConfig(BaseModel):
    enabled: bool = True
    metrics: list[str] = Field(
        default_factory=lambda: [
            "faithfulness",
            "answer_relevancy",
            "context_precision",
            "context_recall",
        ]
    )


class PipelineConfig(BaseModel):
    """Master configuration for the entire pipeline."""

    llm: LLMConfig = Field(default_factory=LLMConfig)
    grading_llm: LLMConfig = Field(
        default_factory=lambda: LLMConfig(
            model="llama-3.1-8b-instant", temperature=0.0, max_tokens=256
        )
    )
    embeddings: EmbeddingsConfig = Field(default_factory=EmbeddingsConfig)
    ingestion: IngestionConfig = Field(default_factory=IngestionConfig)
    retrieval: RetrievalConfig = Field(default_factory=RetrievalConfig)
    reranker: RerankerConfig = Field(default_factory=RerankerConfig)
    healing: HealingConfig = Field(default_factory=HealingConfig)
    web_search: WebSearchConfig = Field(default_factory=WebSearchConfig)
    vectorstore: VectorStoreConfig = Field(default_factory=VectorStoreConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    evaluation: EvaluationConfig = Field(default_factory=EvaluationConfig)


def load_config(config_path: str | None = None) -> PipelineConfig:
    """Load pipeline configuration from YAML file."""
    if config_path is None:
        config_path = str(PROJECT_ROOT / "config.yaml")

    config_file = Path(config_path)
    if config_file.exists():
        with open(config_file, "r") as f:
            raw_config = yaml.safe_load(f) or {}
        return PipelineConfig(**raw_config)

    # Return defaults if no config file found
    return PipelineConfig()


def get_api_key(key_name: str) -> str:
    """Get an API key from environment variables."""
    value = os.getenv(key_name, "")
    if not value:
        raise ValueError(
            f"Missing API key: {key_name}. "
            f"Please set it in your .env file or environment variables."
        )
    return value


# Global config instance (lazy-loaded)
_config: PipelineConfig | None = None


def get_config() -> PipelineConfig:
    """Get the global pipeline configuration (singleton)."""
    global _config
    if _config is None:
        _config = load_config()
    return _config
