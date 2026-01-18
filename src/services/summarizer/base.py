"""Abstract base class for AI summarizers."""

from abc import ABC, abstractmethod


class BaseSummarizer(ABC):
    """Abstract interface for AI summarization providers."""

    SYSTEM_PROMPT = """You are a helpful assistant that summarizes articles concisely.
Your summaries should:
- Be 2-3 sentences long
- Capture the main point and key takeaways
- Be written in a neutral, informative tone
- Not include phrases like "This article discusses..." - just state the content directly"""

    @abstractmethod
    async def summarize(self, content: str, title: str = "") -> str:
        """Generate a summary of the given content.

        Args:
            content: The article content to summarize.
            title: Optional article title for context.

        Returns:
            A 2-3 sentence summary of the content.
        """
        pass

    @abstractmethod
    async def check_health(self) -> bool:
        """Check if the summarization service is available.

        Returns:
            True if the service is healthy and ready, False otherwise.
        """
        pass

    def _truncate_content(self, content: str, max_chars: int = 8000) -> str:
        """Truncate content to fit within token limits.

        Args:
            content: The content to truncate.
            max_chars: Maximum number of characters.

        Returns:
            Truncated content.
        """
        if len(content) <= max_chars:
            return content
        return content[:max_chars] + "..."
