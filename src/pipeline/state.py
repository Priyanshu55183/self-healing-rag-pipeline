"""
Pipeline State - defines the data flowing through the LangGraph state machine.
"""

from typing import Optional
from dataclasses import dataclass, field

from langchain_core.documents import Document


@dataclass
class PipelineState:
    """
    State object that flows through every node in the pipeline graph.

    Each node reads from and writes to this state, enabling
    seamless data flow and conditional routing.
    """

    # Input
    original_question: str = ""
    current_question: str = ""  # May be rewritten

    # Query Enhancement
    hyde_document: str = ""
    sub_questions: list[str] = field(default_factory=list)

    # Retrieval
    retrieved_documents: list[Document] = field(default_factory=list)

    # Grading (CRAG)
    relevant_documents: list[Document] = field(default_factory=list)
    irrelevant_documents: list[Document] = field(default_factory=list)
    needs_web_search: bool = False
    doc_relevance_scores: list[float] = field(default_factory=list)

    # Web Search
    web_documents: list[Document] = field(default_factory=list)

    # Reranking
    reranked_documents: list[Document] = field(default_factory=list)
    rerank_scores: list[float] = field(default_factory=list)

    # Generation
    generated_answer: str = ""
    final_answer: str = ""

    # Healing
    hallucination_score: Optional[float] = None
    answer_relevancy_score: Optional[float] = None
    is_grounded: bool = False
    is_relevant: bool = False
    ungrounded_claims: list[str] = field(default_factory=list)
    healing_feedback: str = ""

    # Control Flow
    generation_retries: int = 0
    query_rewrites: int = 0
    max_generation_retries: int = 3
    max_query_rewrites: int = 2
    pipeline_complete: bool = False
    used_web_fallback: bool = False

    # Metadata
    healing_events: list[dict] = field(default_factory=list)
    step_timings: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert state to serializable dictionary."""
        return {
            "original_question": self.original_question,
            "current_question": self.current_question,
            "num_retrieved_docs": len(self.retrieved_documents),
            "num_relevant_docs": len(self.relevant_documents),
            "num_reranked_docs": len(self.reranked_documents),
            "needs_web_search": self.needs_web_search,
            "used_web_fallback": self.used_web_fallback,
            "hallucination_score": self.hallucination_score,
            "answer_relevancy_score": self.answer_relevancy_score,
            "is_grounded": self.is_grounded,
            "is_relevant": self.is_relevant,
            "generation_retries": self.generation_retries,
            "query_rewrites": self.query_rewrites,
            "healing_events": self.healing_events,
            "final_answer": self.final_answer[:200] + "..." if len(self.final_answer) > 200 else self.final_answer,
        }
