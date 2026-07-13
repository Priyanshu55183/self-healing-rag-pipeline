"""
Hallucination Detector - catches claims not grounded in source documents.

The most critical self-healing component: verifies that EVERY claim in
the generated answer can be traced back to the source documents.
"""

import json

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser

from src.generation.llm_manager import LLMManager
from src.generation.prompts import HALLUCINATION_CHECK_PROMPT
from src.utils.logger import get_logger, log_healing_event
from src.utils.config import get_config

logger = get_logger(__name__)


class HallucinationResult:
    """Result of hallucination check."""

    def __init__(
        self,
        is_grounded: bool,
        confidence: float,
        ungrounded_claims: list[str],
        reason: str,
    ):
        self.is_grounded = is_grounded
        self.confidence = confidence
        self.ungrounded_claims = ungrounded_claims
        self.reason = reason

    @property
    def passed(self) -> bool:
        """Whether the answer passed the hallucination check."""
        return self.is_grounded

    def get_feedback(self) -> str:
        """Generate feedback for self-healing re-generation."""
        if self.passed:
            return "Answer is well-grounded in source documents."

        feedback_parts = [
            "Your answer contains claims not supported by the source documents.",
            f"Reason: {self.reason}",
        ]
        if self.ungrounded_claims:
            feedback_parts.append("Ungrounded claims that must be removed or corrected:")
            for claim in self.ungrounded_claims:
                feedback_parts.append(f"  - {claim}")

        return "\n".join(feedback_parts)


class HallucinationDetector:
    """
    Detects hallucinated (ungrounded) claims in generated answers.

    Uses an LLM-as-Judge approach: a separate LLM call verifies that
    each claim in the answer is supported by the source documents.
    """

    def __init__(self, llm_manager: LLMManager | None = None):
        self.llm_manager = llm_manager or LLMManager()
        self.config = get_config()

    def _format_sources(self, documents: list[Document]) -> str:
        """Format source documents for the checker."""
        parts = []
        for i, doc in enumerate(documents, 1):
            source = doc.metadata.get("source", "Unknown")
            parts.append(f"[Source {i}: {source}]\n{doc.page_content}")
        return "\n\n---\n\n".join(parts)

    def check(self, answer: str, documents: list[Document]) -> HallucinationResult:
        """
        Check if the answer is grounded in the source documents.

        Args:
            answer: The generated answer to check.
            documents: Source documents that should support the answer.

        Returns:
            HallucinationResult with grounding assessment.
        """
        if not documents:
            return HallucinationResult(
                is_grounded=False,
                confidence=0.0,
                ungrounded_claims=["No source documents provided"],
                reason="Cannot verify without source documents",
            )

        sources = self._format_sources(documents)
        chain = (
            HALLUCINATION_CHECK_PROMPT
            | self.llm_manager.grading_llm
            | StrOutputParser()
        )

        try:
            result = chain.invoke({"sources": sources, "answer": answer})
            parsed = json.loads(result.strip())

            hallucination_result = HallucinationResult(
                is_grounded=parsed.get("is_grounded", False),
                confidence=parsed.get("confidence", 0.0),
                ungrounded_claims=parsed.get("ungrounded_claims", []),
                reason=parsed.get("reason", ""),
            )

            if hallucination_result.passed:
                logger.info(
                    f"  Hallucination check [bold green]PASSED[/bold green] "
                    f"(confidence={hallucination_result.confidence:.2f})"
                )
            else:
                log_healing_event(
                    logger,
                    "hallucination_fix",
                    f"Found {len(hallucination_result.ungrounded_claims)} ungrounded claim(s): "
                    f"{hallucination_result.reason}",
                    attempt=0,
                )

            return hallucination_result

        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f" Hallucination check parse error: {e}")
            # Conservative: flag as potential hallucination on error
            return HallucinationResult(
                is_grounded=False,
                confidence=0.3,
                ungrounded_claims=[],
                reason=f"Check failed due to parsing error: {e}",
            )
