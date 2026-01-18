"""Factory for creating summarizer instances."""

import structlog

from src.config.settings import Settings
from src.services.summarizer.base import BaseSummarizer
from src.services.summarizer.ollama import OllamaSummarizer
from src.services.summarizer.claude import ClaudeSummarizer

logger = structlog.get_logger()


def get_summarizer(settings: Settings) -> BaseSummarizer:
    """Create a summarizer based on configuration.

    Args:
        settings: Application settings.

    Returns:
        Configured summarizer instance.

    Raises:
        ValueError: If the configured provider is unknown.
    """
    provider = settings.ai_provider

    if provider == "ollama":
        logger.info("Using Ollama summarizer", model=settings.ollama_model)
        return OllamaSummarizer(settings)
    elif provider == "claude":
        logger.info("Using Claude summarizer", model=settings.claude_model)
        return ClaudeSummarizer(settings)
    else:
        raise ValueError(f"Unknown AI provider: {provider}")
