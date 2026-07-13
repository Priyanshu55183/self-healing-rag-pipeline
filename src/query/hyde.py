"""
HyDE - Hypothetical Document Embeddings.

Instead of embedding the user's short query directly, we ask the LLM to
generate a hypothetical answer, then use THAT as the search query.
This bridges the modality gap between short queries and long document chunks.
"""

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.utils.logger import get_logger
from src.utils.config import get_config, get_api_key

logger = get_logger(__name__)

HYDE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a knowledgeable assistant. Given a question, write a detailed, "
            "factual paragraph that would answer it. Write as if this paragraph is "
            "from a reference document. Do NOT say 'I think' or 'In my opinion'. "
            "Just write the informative content directly.",
        ),
        (
            "human",
            "Question: {question}\n\nWrite a hypothetical document paragraph that answers this question:",
        ),
    ]
)


class HyDEGenerator:
    """
    Generates hypothetical documents for improved semantic retrieval.

    How it works:
    1. User asks: "What is photosynthesis?"
    2. HyDE generates: "Photosynthesis is the process by which green plants..."
    3. This hypothetical doc is embedded and used for similarity search
    4. Result: Much better retrieval because the query now looks like a document
    """

    def __init__(self):
        config = get_config()
        self.llm = ChatGroq(
            api_key=get_api_key("GROQ_API_KEY"),
            model=config.grading_llm.model,
            temperature=config.grading_llm.temperature,
        )
        self.chain = HYDE_PROMPT | self.llm | StrOutputParser()

    def generate_hypothetical_document(self, question: str) -> str:
        """
        Generate a hypothetical document that would answer the question.

        Args:
            question: The user's query.

        Returns:
            A hypothetical document paragraph.
        """
        try:
            hypothetical_doc = self.chain.invoke({"question": question})
            logger.info(
                f" HyDE generated hypothetical doc ({len(hypothetical_doc)} chars)"
            )
            return hypothetical_doc
        except Exception as e:
            logger.warning(f" HyDE generation failed: {e}. Using original query.")
            return question

    def get_enhanced_query(self, question: str) -> str:
        """
        Get an enhanced query by combining original + hypothetical.

        Args:
            question: The user's original query.

        Returns:
            Enhanced query string for retrieval.
        """
        hypothetical = self.generate_hypothetical_document(question)
        # Combine both for broader retrieval
        enhanced = f"{question}\n\n{hypothetical}"
        return enhanced
