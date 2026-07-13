"""
Answer Validator - checks if the answer actually addresses the user's question.

Even a grounded answer can be off-topic. This validator ensures the response
is relevant to what was actually asked.
"""

import json

from langchain_core.output_parsers import StrOutputParser

from src.generation.llm_manager import LLMManager
from src.generation.prompts import ANSWER_RELEVANCY_PROMPT
from src.utils.logger import get_logger, log_healing_event
from src.utils.config import get_config

logger = get_logger(__name__)


class ValidationResult:
    """Result of answer validation."""

    def __init__(self, is_relevant: bool, confidence: float, reason: str):
        self.is_relevant = is_relevant
        self.confidence = confidence
        self.reason = reason

    @property
    def passed(self) -> bool:
        """Whether the answer passed validation."""
        return self.is_relevant


class AnswerValidator:
    """
    Validates that the generated answer addresses the user's question.

    A separate check from hallucination detection:
    - Hallucination: "Is the answer factually supported?"
    - Validation: "Does the answer actually address the question?"

    An answer can be grounded but still off-topic.
    """

    def __init__(self, llm_manager: LLMManager | None = None):
        self.llm_manager = llm_manager or LLMManager()
        self.config = get_config()

    def validate(self, question: str, answer: str) -> ValidationResult:
        """
        Validate that the answer addresses the question.

        Args:
            question: The user's original question.
            answer: The generated answer to validate.

        Returns:
            ValidationResult with relevancy assessment.
        """
        chain = (
            ANSWER_RELEVANCY_PROMPT
            | self.llm_manager.grading_llm
            | StrOutputParser()
        )

        try:
            result = chain.invoke({"question": question, "answer": answer})
            parsed = json.loads(result.strip())

            validation_result = ValidationResult(
                is_relevant=parsed.get("is_relevant", False),
                confidence=parsed.get("confidence", 0.0),
                reason=parsed.get("reason", ""),
            )

            if validation_result.passed:
                logger.info(
                    f" Answer validation [bold green]PASSED[/bold green] "
                    f"(confidence={validation_result.confidence:.2f})"
                )
            else:
                log_healing_event(
                    logger,
                    "answer_retry",
                    f"Answer off-topic: {validation_result.reason}",
                    attempt=0,
                )

            return validation_result

        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f" Answer validation parse error: {e}")
            # Default to valid on error (conservative)
            return ValidationResult(
                is_relevant=True,
                confidence=0.5,
                reason=f"Validation failed due to parsing error: {e}",
            )
