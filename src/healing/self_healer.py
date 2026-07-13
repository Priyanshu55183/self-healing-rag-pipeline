"""
Self-Healer - orchestrates the healing loop.

This is the brain of the self-healing system. It coordinates:
1. Hallucination detection
2. Answer validation
3. Re-generation with corrective feedback
4. Retry management with max limits
"""

from langchain_core.documents import Document

from src.generation.generator import ResponseGenerator
from src.generation.llm_manager import LLMManager
from src.healing.hallucination_detector import HallucinationDetector, HallucinationResult
from src.healing.answer_validator import AnswerValidator, ValidationResult
from src.utils.logger import get_logger, log_healing_event
from src.utils.config import get_config
from src.utils.metrics import HealingEvent

logger = get_logger(__name__)


class HealingResult:
    """Result of the self-healing process."""

    def __init__(
        self,
        final_answer: str,
        hallucination_result: HallucinationResult | None,
        validation_result: ValidationResult | None,
        healing_attempts: int,
        healed: bool,
        events: list[HealingEvent],
    ):
        self.final_answer = final_answer
        self.hallucination_result = hallucination_result
        self.validation_result = validation_result
        self.healing_attempts = healing_attempts
        self.healed = healed
        self.events = events


class SelfHealer:
    """
    Orchestrates the self-healing loop for answer generation.

    Workflow:
    1. Generate initial answer
    2. Check for hallucinations
    3. If hallucinated -> re-generate with corrective feedback
    4. Validate answer relevancy
    5. Repeat up to max_retries
    """

    def __init__(self, llm_manager: LLMManager | None = None):
        self.llm_manager = llm_manager or LLMManager()
        self.config = get_config()
        self.generator = ResponseGenerator(self.llm_manager)
        self.hallucination_detector = HallucinationDetector(self.llm_manager)
        self.answer_validator = AnswerValidator(self.llm_manager)

    def heal(
        self,
        question: str,
        documents: list[Document],
        initial_answer: str,
    ) -> HealingResult:
        """
        Run the self-healing loop on a generated answer.

        Args:
            question: The user's question.
            documents: Source documents used for generation.
            initial_answer: The initial generated answer to validate/heal.

        Returns:
            HealingResult with the final (possibly healed) answer.
        """
        max_retries = self.config.healing.max_healing_retries
        current_answer = initial_answer
        events: list[HealingEvent] = []
        healed = False

        for attempt in range(1, max_retries + 1):
            # Step 1: Check for hallucinations
            hallucination_result = self.hallucination_detector.check(
                current_answer, documents
            )

            if not hallucination_result.passed:
                # Hallucination detected - regenerate with feedback
                log_healing_event(
                    logger,
                    "hallucination_fix",
                    f"Attempt {attempt}: {hallucination_result.reason}",
                    attempt=attempt,
                )

                events.append(
                    HealingEvent(
                        event_type="hallucination_fix",
                        reason=hallucination_result.reason,
                        attempt=attempt,
                        success=False,
                        details={
                            "ungrounded_claims": hallucination_result.ungrounded_claims,
                            "confidence": hallucination_result.confidence,
                        },
                    )
                )

                # Re-generate with feedback
                feedback = hallucination_result.get_feedback()
                current_answer = self.generator.regenerate_with_feedback(
                    question=question,
                    documents=documents,
                    previous_answer=current_answer,
                    feedback=feedback,
                )
                healed = True
                continue

            # Step 2: Validate answer relevancy
            validation_result = self.answer_validator.validate(
                question, current_answer
            )

            if not validation_result.passed:
                log_healing_event(
                    logger,
                    "answer_retry",
                    f"Attempt {attempt}: {validation_result.reason}",
                    attempt=attempt,
                )

                events.append(
                    HealingEvent(
                        event_type="answer_retry",
                        reason=validation_result.reason,
                        attempt=attempt,
                        success=False,
                        details={"confidence": validation_result.confidence},
                    )
                )

                # Re-generate with relevancy feedback
                feedback = (
                    f"Your answer does not address the user's question.\n"
                    f"Reason: {validation_result.reason}\n"
                    f"Please focus on directly answering: {question}"
                )
                current_answer = self.generator.regenerate_with_feedback(
                    question=question,
                    documents=documents,
                    previous_answer=current_answer,
                    feedback=feedback,
                )
                healed = True
                continue

            # Both checks passed!
            logger.info(
                f" Answer passed all checks on attempt {attempt} "
                f"(hallucination={hallucination_result.confidence:.2f}, "
                f"relevancy={validation_result.confidence:.2f})"
            )

            return HealingResult(
                final_answer=current_answer,
                hallucination_result=hallucination_result,
                validation_result=validation_result,
                healing_attempts=attempt,
                healed=healed,
                events=events,
            )

        # Max retries reached
        log_healing_event(
            logger,
            "max_retries",
            f"Max healing retries ({max_retries}) reached",
            attempt=max_retries,
        )

        events.append(
            HealingEvent(
                event_type="max_retries",
                reason=f"Exhausted {max_retries} healing attempts",
                attempt=max_retries,
                success=False,
            )
        )

        # Do a final hallucination check on the latest answer
        final_hallucination = self.hallucination_detector.check(
            current_answer, documents
        )
        final_validation = self.answer_validator.validate(question, current_answer)

        return HealingResult(
            final_answer=current_answer,
            hallucination_result=final_hallucination,
            validation_result=final_validation,
            healing_attempts=max_retries,
            healed=healed,
            events=events,
        )
