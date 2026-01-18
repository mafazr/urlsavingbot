"""Ollama-based summarizer implementation."""

import structlog
from ollama import AsyncClient

from src.config.settings import Settings
from src.services.summarizer.base import BaseSummarizer

logger = structlog.get_logger()


class OllamaSummarizer(BaseSummarizer):
    """Summarizer using local Ollama instance."""

    def __init__(self, settings: Settings) -> None:
        """Initialize Ollama client.

        Args:
            settings: Application settings.
        """
        self.client = AsyncClient(host=settings.ollama_base_url)
        self.model = settings.ollama_model

    async def summarize(self, content: str, title: str = "") -> str:
        """Generate a summary using Ollama.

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
            response = await self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                options={
                    "temperature": 0.3,
                    "num_predict": 200,
                },
            )
            summary = response["message"]["content"].strip()
            logger.info("Generated summary with Ollama", model=self.model, length=len(summary))
            return summary
        except Exception as e:
            logger.error("Ollama summarization failed", error=str(e), model=self.model)
            return ""

    async def check_health(self) -> bool:
        """Check if Ollama is available.

        Returns:
            True if Ollama is running and the model is available.
        """
        try:
            # List models to check connection
            models = await self.client.list()
            model_names = [m["name"] for m in models.get("models", [])]

            # Check if our model is available (handle version suffixes)
            base_model = self.model.split(":")[0]
            for name in model_names:
                if name.startswith(base_model):
                    logger.info("Ollama health check passed", model=self.model)
                    return True

            logger.warning("Ollama model not found", model=self.model, available=model_names)
            return False
        except Exception as e:
            logger.error("Ollama health check failed", error=str(e))
            return False
