"""
Document Grader - Corrective RAG (CRAG) implementation.

Grades each retrieved document for relevance to the query.
If documents are irrelevant, triggers web search fallback.

This is the first line of defense against bad retrieval.
"""

import json

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser

from src.generation.llm_manager import LLMManager
from src.generation.prompts import DOCUMENT_GRADING_PROMPT
from src.utils.logger import get_logger, log_healing_event
from src.utils.config import get_config

logger = get_logger(__name__)


class GradingResult:
    """Result of grading a single document."""

    def __init__(self, document: Document, relevant: bool, confidence: float, reason: str):
        self.document = document
        self.relevant = relevant
        self.confidence = confidence
        self.reason = reason


class DocumentGrader:
    """
    CRAG - Corrective Retrieval-Augmented Generation.

    Grades each retrieved document for relevance:
    - RELEVANT: Document contains useful info for the query
    - IRRELEVANT: Document is noise and should be filtered out

    If too many documents are irrelevant, signals the need for
    web search fallback or query rewriting.
    """

    def __init__(self, llm_manager: LLMManager | None = None):
        self.llm_manager = llm_manager or LLMManager()
        self.config = get_config()

    def grade_document(self, question: str, document: Document) -> GradingResult:
        """
        Grade a single document for relevance.

        Args:
            question: The user's query.
            document: Document to grade.

        Returns:
            GradingResult with relevance assessment.
        """
        chain = (
            DOCUMENT_GRADING_PROMPT
            | self.llm_manager.grading_llm
            | StrOutputParser()
        )

        try:
            result = chain.invoke(
                {
                    "document": document.page_content[:1500],  # Truncate for efficiency
                    "question": question,
                }
            )

            # Parse JSON response
            parsed = json.loads(result.strip())
            return GradingResult(
                document=document,
                relevant=parsed.get("relevant", False),
                confidence=parsed.get("confidence", 0.0),
                reason=parsed.get("reason", ""),
            )

        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f" Document grading parse error: {e}")
            # Default to relevant on error (conservative)
            return GradingResult(
                document=document,
                relevant=True,
                confidence=0.5,
                reason="Grading failed, defaulting to relevant",
            )

    def grade_documents(
        self, question: str, documents: list[Document]
    ) -> dict:
        """
        Grade all retrieved documents and separate into relevant/irrelevant.

        Args:
            question: The user's query.
            documents: List of retrieved documents.

        Returns:
            Dict with 'relevant_docs', 'irrelevant_docs', 'needs_web_search', 'scores'.
        """
        relevant_docs = []
        irrelevant_docs = []
        scores = []

        for doc in documents:
            result = self.grade_document(question, doc)
            scores.append(result.confidence)

            if result.relevant:
                relevant_docs.append(doc)
                logger.info(
                    f"    Relevant (conf={result.confidence:.2f}): "
                    f"{doc.metadata.get('source', 'unknown')}"
                )
            else:
                irrelevant_docs.append(doc)
                log_healing_event(
                    logger,
                    "doc_filter",
                    f"Filtered: {result.reason}",
                    attempt=0,
                )

        # Determine if we need web search
        relevance_ratio = len(relevant_docs) / max(len(documents), 1)
        needs_web_search = (
            relevance_ratio < 0.5
            and self.config.healing.enable_web_fallback
        )

        logger.info(
            f" Document grading: {len(relevant_docs)}/{len(documents)} relevant "
            f"(ratio={relevance_ratio:.2f}) | Web search needed: {needs_web_search}"
        )

        return {
            "relevant_docs": relevant_docs,
            "irrelevant_docs": irrelevant_docs,
            "needs_web_search": needs_web_search,
            "scores": scores,
            "relevance_ratio": relevance_ratio,
        }
