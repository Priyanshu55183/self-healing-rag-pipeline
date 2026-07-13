"""
Query Decomposition - breaks complex multi-part questions into atomic sub-queries.

Example:
  "What is machine learning and how does it differ from deep learning?"
  ->  ["What is machine learning?", "How does machine learning differ from deep learning?"]
"""

import json

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.utils.logger import get_logger
from src.utils.config import get_config, get_api_key

logger = get_logger(__name__)

DECOMPOSITION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a query analysis expert. Your job is to break down complex, "
            "multi-part questions into simpler, atomic sub-questions.\n\n"
            "Rules:\n"
            "- If the question is already simple and atomic, return it as-is in a list.\n"
            "- If the question has multiple parts, break it into 2-4 sub-questions.\n"
            "- Each sub-question should be self-contained and searchable.\n"
            "- Return ONLY a JSON array of strings, nothing else.\n\n"
            "Examples:\n"
            'Input: "What is RAG and how does it reduce hallucinations?"\n'
            'Output: ["What is RAG (Retrieval-Augmented Generation)?", '
            '"How does RAG reduce LLM hallucinations?"]\n\n'
            'Input: "What is Python?"\n'
            'Output: ["What is Python?"]',
        ),
        (
            "human",
            "Break down this question into atomic sub-questions:\n\n{question}",
        ),
    ]
)


class QueryDecomposer:
    """
    Decomposes complex queries into atomic sub-queries for better retrieval.

    Complex questions often fail in retrieval because they match
    multiple topics poorly. Decomposition ensures each aspect
    gets its own focused retrieval pass.
    """

    def __init__(self):
        config = get_config()
        self.llm = ChatGroq(
            api_key=get_api_key("GROQ_API_KEY"),
            model=config.grading_llm.model,
            temperature=0.0,
        )
        self.chain = DECOMPOSITION_PROMPT | self.llm | StrOutputParser()

    def decompose(self, question: str) -> list[str]:
        """
        Decompose a question into atomic sub-questions.

        Args:
            question: The user's original query.

        Returns:
            List of sub-questions (may be a single-item list if already simple).
        """
        try:
            result = self.chain.invoke({"question": question})
            # Parse JSON array from response
            sub_questions = json.loads(result.strip())

            if isinstance(sub_questions, list) and all(
                isinstance(q, str) for q in sub_questions
            ):
                logger.info(
                    f" Decomposed query into {len(sub_questions)} sub-question(s)"
                )
                return sub_questions
            else:
                logger.warning(" Unexpected decomposition format, using original")
                return [question]

        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f" Query decomposition failed: {e}. Using original query.")
            return [question]

    def is_complex(self, question: str) -> bool:
        """
        Heuristic check if a question might be complex/multi-part.

        Args:
            question: The user's query.

        Returns:
            True if the question appears to be multi-part.
        """
        # Simple heuristics
        indicators = [" and ", " also ", " additionally ", " versus ", " vs ",
                      " compare ", " difference between ", " as well as "]
        question_lower = question.lower()
        return any(ind in question_lower for ind in indicators) or question.count("?") > 1
