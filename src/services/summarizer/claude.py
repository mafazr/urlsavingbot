"""Claude API-based summarizer implementation."""

import structlog
from anthropic import AsyncAnthropic

from src.config.settings import Settings
from src.services.summarizer.base import BaseSummarizer

logger = structlog.get_logger()


class ClaudeSummarizer(BaseSummarizer):
    """Summarizer using Anthropic's Claude API."""

    def __init__(self, settings: Settings) -> None:
        """Initialize Claude client.

        Args:
            settings: Application settings.

        Raises:
            ValueError: If Anthropic API key is not configured.
        """
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for Claude summarizer")

        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key.get_secret_value())
        self.model = settings.claude_model

    async def summarize(self, content: str, title: str = "") -> str:
        """Generate a summary using Claude.

        Args:
            content: The article content to summarize.
            title: Optional article title for context.

        Returns:
            A 2-3 sentence summary of the content.
        """
        truncated = self._truncate_content(content)

        prompt = f"Summarize the following article"
        if title:
            prompt += f' titled "{title}"'
        prompt += f":\n\n{truncated}"

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=200,
                system=self.SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            summary = response.content[0].text.strip()
            logger.info("Generated summary with Claude", model=self.model, length=len(summary))
            return summary
        except Exception as e:
            logger.error("Claude summarization failed", error=str(e), model=self.model)
            return ""

    async def check_health(self) -> bool:
        """Check if Claude API is accessible.

        Returns:
            True if the API is accessible.
        """
        try:
            # Make a minimal API call to verify credentials
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[{"role": "user", "content": "Hi"}],
            )
            logger.info("Claude health check passed", model=self.model)
            return True
        except Exception as e:
            logger.error("Claude health check failed", error=str(e))
            return False
