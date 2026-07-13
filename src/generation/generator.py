"""
Response Generator - generates answers from retrieved context.
"""

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser

from src.generation.llm_manager import LLMManager
from src.generation.prompts import (
    RAG_GENERATION_PROMPT,
    RAG_GENERATION_WITH_FEEDBACK_PROMPT,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ResponseGenerator:
    """
    Generates answers using retrieved context and LLM.

    Supports both:
    - First-pass generation (from context)
    - Self-healing re-generation (with feedback on previous failures)
    """

    def __init__(self, llm_manager: LLMManager | None = None):
        self.llm_manager = llm_manager or LLMManager()

    def _format_context(self, documents: list[Document]) -> str:
        """Format documents into a context string for the LLM."""
        context_parts = []
        for i, doc in enumerate(documents, 1):
            source = doc.metadata.get("source", "Unknown")
            context_parts.append(
                f"[Source {i}: {source}]\n{doc.page_content}"
            )
        return "\n\n---\n\n".join(context_parts)

    def generate(self, question: str, documents: list[Document]) -> str:
        """
        Generate an answer from context documents.

        Args:
            question: The user's question.
            documents: Retrieved and filtered documents.

        Returns:
            Generated answer string.
        """
        if not documents:
            return (
                "I couldn't find any relevant information to answer your question. "
                "Please try rephrasing or providing more context."
            )

        context = self._format_context(documents)
        chain = RAG_GENERATION_PROMPT | self.llm_manager.generation_llm | StrOutputParser()

        try:
            answer = chain.invoke({"context": context, "question": question})
            logger.info(f" Generated answer ({len(answer)} chars)")
            return answer

        except Exception as e:
            logger.error(f" Generation failed: {e}")
            return f"An error occurred during answer generation: {e}"

    def regenerate_with_feedback(
        self,
        question: str,
        documents: list[Document],
        previous_answer: str,
        feedback: str,
    ) -> str:
        """
        Re-generate an answer incorporating feedback from validation.

        This is the core of the self-healing generation loop:
        when the hallucination detector or answer validator flags issues,
        we regenerate with explicit corrective feedback.

        Args:
            question: The user's question.
            documents: Source documents.
            previous_answer: The previous (flagged) answer.
            feedback: Specific feedback about what was wrong.

        Returns:
            Improved answer string.
        """
        context = self._format_context(documents)
        chain = (
            RAG_GENERATION_WITH_FEEDBACK_PROMPT
            | self.llm_manager.generation_llm
            | StrOutputParser()
        )

        try:
            answer = chain.invoke(
                {
                    "context": context,
                    "question": question,
                    "previous_answer": previous_answer,
                    "feedback": feedback,
                }
            )
            logger.info(f" Re-generated answer with feedback ({len(answer)} chars)")
            return answer

        except Exception as e:
            logger.error(f" Re-generation failed: {e}")
            return previous_answer  # Fall back to previous answer
