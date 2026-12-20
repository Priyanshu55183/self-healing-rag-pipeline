"""
Self-Healing RAG Pipeline - Procedural Orchestrator.

This is the main orchestrator that wires all components together
with explicit control flow and self-healing loops.

Flow:
  Query -> Enhance -> Retrieve -> Grade (CRAG) -> [Web Search?] -> Rerank ->
  Generate -> Hallucination Check -> [Heal?] -> Validate -> [Rewrite?] -> Done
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
from src.utils.logger import get_logger
from src.utils.config import get_config

logger = get_logger(__name__)


class SelfHealingRAGPipeline:
    """
    The complete Self-Healing RAG Pipeline.

    Uses explicit procedural control flow with healing loops.
    Much more reliable and debuggable than a graph-based approach.
    """

    def __init__(self, store: ChromaStore | None = None):
        self.config = get_config()
        self.store = store or ChromaStore()
        self.llm_manager = LLMManager()

        # Initialize all components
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

    def run(self, question: str) -> dict:
        """
        Run the full self-healing RAG pipeline.

        Args:
            question: The user's question.

        Returns:
            Dict with final_answer, sources, and metrics.
        """
        start_time = time.perf_counter()
        max_retries = self.config.healing.max_healing_retries
        max_rewrites = self.config.healing.max_query_rewrites

        logger.info(f"\n{'='*60}")
        logger.info(f"[bold]Self-Healing RAG Pipeline[/bold]")
        logger.info(f"   Question: {question}")
        logger.info(f"{'='*60}\n")

        # Initialize tracking state
        state = PipelineState(
            original_question=question,
            current_question=question,
            max_generation_retries=max_retries,
            max_query_rewrites=max_rewrites,
        )

        # === OUTER LOOP: Query Rewrite Loop ===
        for rewrite_attempt in range(max_rewrites + 1):

            # ---- Step 1: Query Enhancement ----
            logger.info(f"[bold cyan]Step 1: Query Enhancement[/bold cyan]")
            t0 = time.perf_counter()

            if self.config.healing.enable_hyde:
                state.hyde_document = self.hyde.generate_hypothetical_document(
                    state.current_question
                )

            if (
                self.config.healing.enable_query_decomposition
                and self.decomposer.is_complex(state.current_question)
            ):
                state.sub_questions = self.decomposer.decompose(state.current_question)
            else:
                state.sub_questions = [state.current_question]

            state.step_timings["enhance_query"] = (time.perf_counter() - t0) * 1000

            # ---- Step 2: Retrieve Documents ----
            logger.info(f"[bold cyan]Step 2: Retrieval[/bold cyan] ({len(state.sub_questions)} sub-queries)")
            t0 = time.perf_counter()

            search_query = state.hyde_document or state.current_question
            if len(state.sub_questions) > 1:
                state.retrieved_documents = self.retriever.retrieve_for_sub_queries(
                    state.sub_questions
                )
            else:
                state.retrieved_documents = self.retriever.retrieve(search_query)

            state.step_timings["retrieve"] = (time.perf_counter() - t0) * 1000

            if not state.retrieved_documents:
                logger.warning("No documents retrieved. Trying web search...")
                state.needs_web_search = True

            # ---- Step 3: Grade Documents (CRAG) ----
            logger.info(f"[bold cyan]Step 3: Document Grading (CRAG)[/bold cyan] ({len(state.retrieved_documents)} docs)")
            t0 = time.perf_counter()

            if state.retrieved_documents:
                grading_result = self.doc_grader.grade_documents(
                    state.current_question, state.retrieved_documents
                )
                state.relevant_documents = grading_result["relevant_docs"]
                state.needs_web_search = grading_result["needs_web_search"]
                state.doc_relevance_scores = grading_result["scores"]
            else:
                state.relevant_documents = []
                state.needs_web_search = True

            state.step_timings["grade_documents"] = (time.perf_counter() - t0) * 1000

            # ---- Step 3b: Web Search Fallback (if needed) ----
            if state.needs_web_search and self.config.healing.enable_web_fallback:
                logger.info(f"[bold yellow]Step 3b: Web Search Fallback[/bold yellow]")
                t0 = time.perf_counter()

                try:
                    web_docs = self.web_search.search(state.current_question)
                    state.web_documents = web_docs
                    state.relevant_documents = state.relevant_documents + web_docs
                    state.used_web_fallback = True
                    state.healing_events.append({
                        "type": "web_fallback",
                        "reason": "Local documents insufficient",
                        "web_results": len(web_docs),
                    })
                except Exception as e:
                    logger.warning(f"Web search failed: {e}")

                state.step_timings["web_search"] = (time.perf_counter() - t0) * 1000

            # ---- Step 4: Rerank Documents ----
            logger.info(f"[bold cyan]Step 4: Reranking[/bold cyan] ({len(state.relevant_documents)} docs)")
            t0 = time.perf_counter()

            if state.relevant_documents:
                reranked = self.reranker.rerank(
                    state.current_question, state.relevant_documents
                )
                state.reranked_documents = [doc for doc, _ in reranked]
                state.rerank_scores = [score for _, score in reranked]
            else:
                state.reranked_documents = []

            state.step_timings["rerank"] = (time.perf_counter() - t0) * 1000

            # Get the context docs for generation
            context_docs = state.reranked_documents or state.relevant_documents

            # ---- Step 5: Generate + Healing Loop ----
            # === INNER LOOP: Hallucination Healing ===
            for gen_attempt in range(max_retries + 1):
                # ---- Generate Answer ----
                logger.info(f"[bold cyan]Step 5: Generation[/bold cyan] (attempt {gen_attempt + 1}/{max_retries + 1})")
                t0 = time.perf_counter()

                if gen_attempt == 0:
                    # First generation
                    state.generated_answer = self.generator.generate(
                        question=state.current_question,
                        documents=context_docs,
                    )
                else:
                    # Re-generation with healing feedback
                    state.generated_answer = self.generator.regenerate_with_feedback(
                        question=state.current_question,
                        documents=context_docs,
                        previous_answer=state.generated_answer,
                        feedback=state.healing_feedback,
                    )
                    state.generation_retries = gen_attempt

                state.step_timings[f"generate_{gen_attempt}"] = (time.perf_counter() - t0) * 1000

                # ---- Hallucination Check ----
                logger.info(f"[bold cyan]Step 6: Hallucination Check[/bold cyan]")
                t0 = time.perf_counter()

                h_result = self.hallucination_detector.check(
                    state.generated_answer, context_docs
                )
                state.is_grounded = h_result.is_grounded
                state.hallucination_score = h_result.confidence

                state.step_timings[f"hallucination_check_{gen_attempt}"] = (time.perf_counter() - t0) * 1000

                if h_result.passed:
                    logger.info("[bold green]Hallucination check PASSED[/bold green]")
                    break  # Exit inner healing loop
                else:
                    # Hallucination detected
                    state.healing_feedback = h_result.get_feedback()
                    state.ungrounded_claims = h_result.ungrounded_claims
                    state.healing_events.append({
                        "type": "hallucination_detected",
                        "confidence": h_result.confidence,
                        "claims": h_result.ungrounded_claims,
                        "attempt": gen_attempt + 1,
                    })
                    logger.warning(
                        f"[bold yellow]Hallucination detected[/bold yellow] "
                        f"(attempt {gen_attempt + 1}/{max_retries + 1})"
                    )

                    if gen_attempt >= max_retries:
                        logger.warning("Max healing retries reached, using best available answer")
                        break

            # ---- Step 7: Answer Validation ----
            logger.info(f"[bold cyan]Step 7: Answer Validation[/bold cyan]")
            t0 = time.perf_counter()

            v_result = self.answer_validator.validate(
                state.current_question, state.generated_answer
            )
            state.is_relevant = v_result.is_relevant
            state.answer_relevancy_score = v_result.confidence

            state.step_timings["validate_answer"] = (time.perf_counter() - t0) * 1000

            if v_result.passed:
                logger.info("[bold green]Answer validation PASSED[/bold green]")
                break  # Exit outer rewrite loop - we're done!
            else:
                # Answer is off-topic
                state.healing_events.append({
                    "type": "answer_not_relevant",
                    "confidence": v_result.confidence,
                    "reason": v_result.reason,
                })

                if rewrite_attempt < max_rewrites:
                    # Rewrite query and retry
                    logger.warning(
                        f"[bold yellow]Answer off-topic, rewriting query[/bold yellow] "
                        f"(rewrite {rewrite_attempt + 1}/{max_rewrites})"
                    )
                    state.current_question = self.rewriter.rewrite(state.current_question)
                    state.query_rewrites = rewrite_attempt + 1
                    state.healing_events.append({
                        "type": "query_rewrite",
                        "new_query": state.current_question[:100],
                        "attempt": rewrite_attempt + 1,
                    })
                else:
                    logger.warning("Max query rewrites reached, using best available answer")
                    break

        # ---- Finalize ----
        state.final_answer = state.generated_answer
        state.pipeline_complete = True
        total_time = (time.perf_counter() - start_time) * 1000

        # Build result
        source_docs = state.reranked_documents or state.relevant_documents
        source_scores = (
            state.rerank_scores
            if state.reranked_documents and len(state.rerank_scores) == len(state.reranked_documents)
            else state.doc_relevance_scores
        )
        sources = []
        for idx, doc in enumerate(source_docs):
            score = source_scores[idx] if idx < len(source_scores) else None
            sources.append({
                "content": doc.page_content[:500],
                "source": doc.metadata.get("source", "Unknown"),
                "score": round(float(score), 4) if score is not None else None,
            })

        result = {
            "answer": state.final_answer,
            "question": question,
            "total_time_ms": round(total_time, 2),
            "sources": sources,
            "metrics": {
                "docs_retrieved": len(state.retrieved_documents),
                "docs_relevant": len(state.relevant_documents),
                "docs_reranked": len(state.reranked_documents),
                "hallucination_score": state.hallucination_score,
                "answer_relevancy_score": state.answer_relevancy_score,
                "is_grounded": state.is_grounded,
                "is_relevant": state.is_relevant,
                "generation_retries": state.generation_retries,
                "query_rewrites": state.query_rewrites,
                "used_web_fallback": state.used_web_fallback,
                "healing_events": state.healing_events,
                "step_timings": state.step_timings,
            },
            "state": state.to_dict(),
        }

        logger.info(f"\n{'='*60}")
        logger.info(
            f"[bold green]Pipeline completed in {total_time:.0f}ms[/bold green]"
        )
        logger.info(
            f"   Healed: {len(state.healing_events) > 0} | "
            f"Retries: {state.generation_retries} | "
            f"Rewrites: {state.query_rewrites}"
        )
        logger.info(f"{'='*60}\n")

        return result
