"""
Pipeline metrics tracking - captures scores, timings, and healing events.
"""

import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class StepMetric:
    """Metrics for a single pipeline step."""

    step_name: str
    duration_ms: float = 0.0
    score: Optional[float] = None
    details: dict = field(default_factory=dict)


@dataclass
class HealingEvent:
    """Record of a single healing event."""

    event_type: str  # query_rewrite, doc_filter, hallucination_fix, etc.
    reason: str
    attempt: int
    success: bool
    details: dict = field(default_factory=dict)


@dataclass
class PipelineMetrics:
    """Aggregated metrics for a full pipeline run."""

    query: str = ""
    total_duration_ms: float = 0.0
    steps: list[StepMetric] = field(default_factory=list)
    healing_events: list[HealingEvent] = field(default_factory=list)

    # Scores
    doc_relevance_scores: list[float] = field(default_factory=list)
    rerank_scores: list[float] = field(default_factory=list)
    hallucination_score: Optional[float] = None
    answer_relevancy_score: Optional[float] = None

    # Counts
    docs_retrieved: int = 0
    docs_after_grading: int = 0
    docs_after_reranking: int = 0
    total_healing_attempts: int = 0
    query_rewrites: int = 0
    web_searches: int = 0
    generation_retries: int = 0

    # Outcome
    final_answer: str = ""
    used_web_fallback: bool = False
    healing_was_needed: bool = False
    pipeline_succeeded: bool = True

    def add_step(self, step: StepMetric):
        """Add a step metric."""
        self.steps.append(step)

    def add_healing_event(self, event: HealingEvent):
        """Add a healing event."""
        self.healing_events.append(event)
        self.total_healing_attempts += 1
        self.healing_was_needed = True

    def to_dict(self) -> dict:
        """Convert metrics to a dictionary for display/logging."""
        return {
            "query": self.query,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "docs_retrieved": self.docs_retrieved,
            "docs_after_grading": self.docs_after_grading,
            "docs_after_reranking": self.docs_after_reranking,
            "hallucination_score": self.hallucination_score,
            "answer_relevancy_score": self.answer_relevancy_score,
            "total_healing_attempts": self.total_healing_attempts,
            "query_rewrites": self.query_rewrites,
            "web_searches": self.web_searches,
            "generation_retries": self.generation_retries,
            "used_web_fallback": self.used_web_fallback,
            "healing_was_needed": self.healing_was_needed,
            "pipeline_succeeded": self.pipeline_succeeded,
            "steps": [
                {
                    "name": s.step_name,
                    "duration_ms": round(s.duration_ms, 2),
                    "score": s.score,
                }
                for s in self.steps
            ],
            "healing_events": [
                {
                    "type": e.event_type,
                    "reason": e.reason,
                    "attempt": e.attempt,
                    "success": e.success,
                }
                for e in self.healing_events
            ],
        }

    def summary(self) -> str:
        """Get a human-readable summary."""
        lines = [
            f" Pipeline Metrics for: '{self.query[:50]}...'",
            f"     Total time: {self.total_duration_ms:.0f}ms",
            f"    Docs: {self.docs_retrieved} retrieved -> {self.docs_after_grading} graded -> {self.docs_after_reranking} reranked",
            f"     Hallucination score: {self.hallucination_score or 'N/A'}",
            f"    Answer relevancy: {self.answer_relevancy_score or 'N/A'}",
            f"    Healing attempts: {self.total_healing_attempts}",
        ]
        if self.healing_was_needed:
            lines.append(f"    Rewrites: {self.query_rewrites} | Web: {self.web_searches} | Retries: {self.generation_retries}")
        return "\n".join(lines)


class Timer:
    """Simple context manager for timing pipeline steps."""

    def __init__(self):
        self._start: float = 0.0
        self.elapsed_ms: float = 0.0

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
