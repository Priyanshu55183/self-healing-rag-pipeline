"""
Pipeline Nodes - individual processing steps in the LangGraph state machine.

Each node is a function that:
1. Reads from the pipeline state
2. Performs its task
3. Updates the state
4. Returns the updated state
"""

import time

from src.pipeline.state import PipelineState
from src.query.hyde import HyDEGenerator
from src.query.query_decomposition import QueryDecomposer
from src.query.query_rewriter import QueryRewriter
from src.retrieval.retriever import DocumentRetriever
from src.retrieval.reranker import CrossEncoderReranker
from src.retrieval.web_search import TavilyWebSearch
from src.generation.generator import ResponseGenerator
from src.generation.llm_manager import LLMManager
from src.healing.document_grader import DocumentGrader
from src.healing.hallucination_detector import HallucinationDetector
from src.healing.answer_validator import AnswerValidator
from src.vectorstore.chroma_store import ChromaStore
from src.utils.logger import get_logger, log_pipeline_step
from src.utils.config import get_config

logger = get_logger(__name__)


class PipelineNodes:
    """
    All processing nodes for the self-healing RAG pipeline.

    Each method corresponds to a node in the LangGraph state graph.
    """

    def __init__(self, store: ChromaStore | None = None):
        self.config = get_config()
        self.llm_manager = LLMManager()
        self.store = store or ChromaStore()

        # Initialize components
        self.hyde = HyDEGenerator()
        self.decomposer = QueryDecomposer()
        self.rewriter = QueryRewriter()
        self.retriever = DocumentRetriever(self.store)
        self.reranker = CrossEncoderReranker()
        self.web_search = TavilyWebSearch()
        self.generator = ResponseGenerator(self.llm_manager)
        self.doc_grader = DocumentGrader(self.llm_manager)
        self.hallucination_detector = HallucinationDetector(self.llm_manager)
        self.answer_validator = AnswerValidator(self.llm_manager)

    # ─────────────────────────────────────────
    # Node: Query Enhancement
    # ─────────────────────────────────────────
    def enhance_query(self, state: PipelineState) -> PipelineState:
        """Enhance the user's query using HyDE and/or decomposition."""
        start = time.perf_counter()
        log_pipeline_step(logger, "Query Enhancement", {"query": state.current_question[:80]})

        # HyDE: Generate hypothetical document
        if self.config.healing.enable_hyde:
            state.hyde_document = self.hyde.generate_hypothetical_document(
                state.current_question
            )

        # Query Decomposition: Break complex queries
        if (
            self.config.healing.enable_query_decomposition
            and self.decomposer.is_complex(state.current_question)
        ):
            state.sub_questions = self.decomposer.decompose(state.current_question)
        else:
            state.sub_questions = [state.current_question]

        state.step_timings["enhance_query"] = (time.perf_counter() - start) * 1000
        return state

    # ─────────────────────────────────────────
    # Node: Retrieve Documents
    # ─────────────────────────────────────────
    def retrieve(self, state: PipelineState) -> PipelineState:
        """Retrieve documents from the vector store."""
        start = time.perf_counter()
        log_pipeline_step(logger, "Retrieval", {"sub_queries": len(state.sub_questions)})

        # Use HyDE-enhanced query if available
        search_query = state.hyde_document or state.current_question

        if len(state.sub_questions) > 1:
            # Multi-query retrieval for decomposed questions
            state.retrieved_documents = self.retriever.retrieve_for_sub_queries(
                state.sub_questions
            )
        else:
            # Standard retrieval
            state.retrieved_documents = self.retriever.retrieve(search_query)

        state.step_timings["retrieve"] = (time.perf_counter() - start) * 1000
        return state

    # ─────────────────────────────────────────
    # Node: Grade Documents (CRAG)
    # ─────────────────────────────────────────
    def grade_documents(self, state: PipelineState) -> PipelineState:
        """Grade retrieved documents for relevance."""
        start = time.perf_counter()
        log_pipeline_step(
            logger, "Document Grading (CRAG)",
            {"docs_to_grade": len(state.retrieved_documents)}
        )

        grading_result = self.doc_grader.grade_documents(
            state.current_question, state.retrieved_documents
        )

        state.relevant_documents = grading_result["relevant_docs"]
        state.irrelevant_documents = grading_result["irrelevant_docs"]
        state.needs_web_search = grading_result["needs_web_search"]
        state.doc_relevance_scores = grading_result["scores"]

        state.step_timings["grade_documents"] = (time.perf_counter() - start) * 1000
        return state

    # ─────────────────────────────────────────
    # Node: Web Search Fallback
    # ─────────────────────────────────────────
    def web_search_fallback(self, state: PipelineState) -> PipelineState:
        """Fall back to web search when local docs are insufficient."""
        start = time.perf_counter()
        log_pipeline_step(logger, "Web Search Fallback", {"query": state.current_question[:60]})

        web_docs = self.web_search.search(state.current_question)
        state.web_documents = web_docs
        state.used_web_fallback = True

        # Combine web docs with any relevant local docs
        state.relevant_documents = state.relevant_documents + web_docs

        state.healing_events.append({
            "type": "web_fallback",
            "reason": "Local documents insufficient",
            "web_results": len(web_docs),
        })

        state.step_timings["web_search"] = (time.perf_counter() - start) * 1000
        return state

    # ─────────────────────────────────────────
    # Node: Rerank Documents
    # ─────────────────────────────────────────
    def rerank(self, state: PipelineState) -> PipelineState:
        """Rerank documents using cross-encoder."""
        start = time.perf_counter()
        log_pipeline_step(
            logger, "Reranking",
            {"docs_to_rerank": len(state.relevant_documents)}
        )

        reranked = self.reranker.rerank(
            state.current_question, state.relevant_documents
        )

        state.reranked_documents = [doc for doc, _ in reranked]
        state.rerank_scores = [score for _, score in reranked]

        state.step_timings["rerank"] = (time.perf_counter() - start) * 1000
        return state

    # ─────────────────────────────────────────
    # Node: Generate Answer
    # ─────────────────────────────────────────
    def generate(self, state: PipelineState) -> PipelineState:
        """Generate answer from context documents."""
        start = time.perf_counter()

        # Use reranked docs if available, otherwise relevant docs
        context_docs = state.reranked_documents or state.relevant_documents

        if state.generation_retries > 0 and state.healing_feedback:
            log_pipeline_step(
                logger, "Re-Generation",
                {"attempt": state.generation_retries + 1, "feedback": "yes"}
            )
            state.generated_answer = self.generator.regenerate_with_feedback(
                question=state.current_question,
                documents=context_docs,
                previous_answer=state.generated_answer,
                feedback=state.healing_feedback,
            )
        else:
            log_pipeline_step(logger, "Generation", {"docs": len(context_docs)})
            state.generated_answer = self.generator.generate(
                question=state.current_question,
                documents=context_docs,
            )

        state.step_timings[f"generate_{state.generation_retries}"] = (
            (time.perf_counter() - start) * 1000
        )
        return state

    # ─────────────────────────────────────────
    # Node: Check Hallucination
    # ─────────────────────────────────────────
    def check_hallucination(self, state: PipelineState) -> PipelineState:
        """Check if the answer is grounded in source documents."""
        start = time.perf_counter()
        log_pipeline_step(logger, "Hallucination Check", {"attempt": state.generation_retries + 1})

        context_docs = state.reranked_documents or state.relevant_documents
        result = self.hallucination_detector.check(
            state.generated_answer, context_docs
        )

        state.is_grounded = result.is_grounded
        state.hallucination_score = result.confidence
        state.ungrounded_claims = result.ungrounded_claims

        if not result.passed:
            state.healing_feedback = result.get_feedback()
            state.healing_events.append({
                "type": "hallucination_detected",
                "confidence": result.confidence,
                "claims": result.ungrounded_claims,
                "attempt": state.generation_retries,
            })

        state.step_timings[f"hallucination_check_{state.generation_retries}"] = (
            (time.perf_counter() - start) * 1000
        )
        return state

    # ─────────────────────────────────────────
    # Node: Validate Answer
    # ─────────────────────────────────────────
    def validate_answer(self, state: PipelineState) -> PipelineState:
        """Validate that the answer addresses the question."""
        start = time.perf_counter()
        log_pipeline_step(logger, "Answer Validation", {})

        result = self.answer_validator.validate(
            state.current_question, state.generated_answer
        )

        state.is_relevant = result.is_relevant
        state.answer_relevancy_score = result.confidence

        if not result.passed:
            state.healing_events.append({
                "type": "answer_not_relevant",
                "confidence": result.confidence,
                "reason": result.reason,
            })

        state.step_timings["validate_answer"] = (time.perf_counter() - start) * 1000
        return state

    # ─────────────────────────────────────────
    # Node: Rewrite Query
    # ─────────────────────────────────────────
    def rewrite_query(self, state: PipelineState) -> PipelineState:
        """Rewrite the query when answer validation fails."""
        start = time.perf_counter()
        log_pipeline_step(
            logger, "Query Rewrite",
            {"attempt": state.query_rewrites + 1}
        )

        state.current_question = self.rewriter.rewrite(state.current_question)
        state.query_rewrites += 1

        state.healing_events.append({
            "type": "query_rewrite",
            "new_query": state.current_question[:100],
            "attempt": state.query_rewrites,
        })

        state.step_timings[f"rewrite_{state.query_rewrites}"] = (
            (time.perf_counter() - start) * 1000
        )
        return state

    # ─────────────────────────────────────────
    # Node: Finalize
    # ─────────────────────────────────────────
    def finalize(self, state: PipelineState) -> PipelineState:
        """Finalize the pipeline output."""
        state.final_answer = state.generated_answer
        state.pipeline_complete = True
        log_pipeline_step(
            logger, "Pipeline Complete",
            {
                "healed": len(state.healing_events) > 0,
                "retries": state.generation_retries,
                "rewrites": state.query_rewrites,
            }
        )
        return state
