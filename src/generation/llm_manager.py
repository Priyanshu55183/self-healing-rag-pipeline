"""
LLM Manager - abstraction over Groq LLM provider.
"""

from langchain_groq import ChatGroq

from src.utils.logger import get_logger
from src.utils.config import get_config, get_api_key

logger = get_logger(__name__)


class LLMManager:
    """
    Manages LLM instances for different pipeline stages.

    Provides separate LLMs for:
    - Generation: More powerful model for answer generation
    - Grading: Faster/cheaper model for document grading & validation
    """

    def __init__(self):
        self.config = get_config()
        self._generation_llm: ChatGroq | None = None
        self._grading_llm: ChatGroq | None = None

    @property
    def generation_llm(self) -> ChatGroq:
        """Get the generation LLM (more powerful, used for final answers)."""
        if self._generation_llm is None:
            self._generation_llm = ChatGroq(
                api_key=get_api_key("GROQ_API_KEY"),
                model=self.config.llm.model,
                temperature=self.config.llm.temperature,
                max_tokens=self.config.llm.max_tokens,
            )
            logger.info(
                f" Generation LLM initialized: {self.config.llm.model}"
            )
        return self._generation_llm

    @property
    def grading_llm(self) -> ChatGroq:
        """Get the grading LLM (faster, used for doc grading & validation)."""
        if self._grading_llm is None:
            self._grading_llm = ChatGroq(
                api_key=get_api_key("GROQ_API_KEY"),
                model=self.config.grading_llm.model,
                temperature=self.config.grading_llm.temperature,
                max_tokens=self.config.grading_llm.max_tokens,
            )
            logger.info(
                f" Grading LLM initialized: {self.config.grading_llm.model}"
            )
        return self._grading_llm
