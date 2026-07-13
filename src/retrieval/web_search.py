"""
Tavily Web Search - fallback when local documents fail.

When the document grader determines that retrieved docs are irrelevant,
we fall back to web search to find relevant information.
"""

from langchain_core.documents import Document
from tavily import TavilyClient

from src.utils.logger import get_logger
from src.utils.config import get_config, get_api_key

logger = get_logger(__name__)


class TavilyWebSearch:
    """
    Web search fallback using Tavily API.

    Tavily is specifically designed for LLM-optimized search,
    returning clean, structured content ideal for RAG pipelines.
    """

    def __init__(self):
        self.config = get_config()
        self.client = TavilyClient(api_key=get_api_key("TAVILY_API_KEY"))

    def search(self, query: str, max_results: int | None = None) -> list[Document]:
        """
        Perform a web search and return results as Documents.

        Args:
            query: Search query string.
            max_results: Maximum number of results.

        Returns:
            List of Document objects from web search results.
        """
        max_results = max_results or self.config.web_search.max_results

        try:
            results = self.client.search(
                query=query,
                max_results=max_results,
                search_depth="advanced",
                include_raw_content=False,
            )

            documents = []
            for result in results.get("results", []):
                doc = Document(
                    page_content=result.get("content", ""),
                    metadata={
                        "source": result.get("url", ""),
                        "title": result.get("title", ""),
                        "search_score": result.get("score", 0.0),
                        "source_type": "web_search",
                    },
                )
                documents.append(doc)

            logger.info(
                f" Web search returned {len(documents)} result(s) for: '{query[:50]}...'"
            )
            return documents

        except Exception as e:
            logger.error(f" Web search failed: {e}")
            return []
