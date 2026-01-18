"""Summarizer module with provider abstraction."""

from src.services.summarizer.base import BaseSummarizer
from src.services.summarizer.ollama import OllamaSummarizer
from src.services.summarizer.claude import ClaudeSummarizer
from src.services.summarizer.factory import get_summarizer

__all__ = ["BaseSummarizer", "OllamaSummarizer", "ClaudeSummarizer", "get_summarizer"]
