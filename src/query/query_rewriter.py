"""
Query Rewriter - rewrites failed queries for better retrieval.

Triggered when the initial retrieval returns irrelevant documents,
suggesting the original query didn't match well against the knowledge base.
"""

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.utils.logger import get_logger
from src.utils.config import get_config, get_api_key

logger = get_logger(__name__)

REWRITE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a search query optimizer. The user's original question failed "
            "to retrieve relevant documents from a knowledge base.\n\n"
            "Your job is to rewrite the question to be:\n"
            "1. More specific and searchable\n"
            "2. Using different terminology/synonyms\n"
            "3. Focused on key concepts\n\n"
            "Return ONLY the rewritten question, nothing else.",
        ),
        (
            "human",
            "Original question that failed retrieval:\n{question}\n\n"
            "Rewrite this question for better search results:",
        ),
    ]
)


class QueryRewriter:
    """
    Rewrites queries that failed to retrieve relevant documents.

    This is a key self-healing mechanism: when the retriever can't find
    good matches, we don't give up - we reformulate and try again.
    """

    def __init__(self):
        config = get_config()
        self.llm = ChatGroq(
            api_key=get_api_key("GROQ_API_KEY"),
            model=config.grading_llm.model,
            temperature=0.3,  # Slightly creative for diverse rewrites
        )
        self.chain = REWRITE_PROMPT | self.llm | StrOutputParser()

    def rewrite(self, question: str) -> str:
        """
        Rewrite a query for better retrieval.

        Args:
            question: The original query that failed retrieval.

        Returns:
            Rewritten query string.
        """
        try:
            rewritten = self.chain.invoke({"question": question})
            rewritten = rewritten.strip().strip('"')

            logger.info(
                f" Query rewritten:\n"
                f"   Original: '{question[:80]}'\n"
                f"   Rewritten: '{rewritten[:80]}'"
            )
            return rewritten

        except Exception as e:
            logger.warning(f" Query rewrite failed: {e}. Using original.")
            return question
