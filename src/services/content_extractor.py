"""Content extraction service for web pages."""

import re
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
import structlog
import trafilatura
from trafilatura.settings import use_config

from src.models.article import Article

logger = structlog.get_logger()

# Configure trafilatura for better extraction
TRAFILATURA_CONFIG = use_config()
TRAFILATURA_CONFIG.set("DEFAULT", "EXTRACTION_TIMEOUT", "30")


class ContentExtractor:
    """Service for extracting content from web pages."""

    USER_AGENT = "ReadLaterBot/1.0 (Telegram Bot; +https://github.com/mafazr/urlsavingbot)"
    TIMEOUT = 30.0

    def __init__(self) -> None:
        """Initialize the content extractor."""
        self._robot_parsers: dict[str, RobotFileParser | None] = {}

    async def extract(self, article: Article) -> Article:
        """Extract content from a URL and update the article.

        Args:
            article: Article with URL to extract.

        Returns:
            Updated article with extracted content, or with crawl error if failed.
        """
        url = article.url

        # Check robots.txt
        is_allowed, robot_error = await self._check_robots_txt(url)
        if not is_allowed:
            article.is_crawlable = False
            article.crawl_error = robot_error or "Blocked by robots.txt"
            logger.warning("URL blocked by robots.txt", url=url)
            return article

        # Fetch and extract content
        try:
            html = await self._fetch_html(url)
            if not html:
                article.is_crawlable = False
                article.crawl_error = "Failed to fetch page content"
                return article

            # Extract content using trafilatura
            extracted = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=True,
                no_fallback=False,
                config=TRAFILATURA_CONFIG,
            )

            if not extracted:
                article.is_crawlable = False
                article.crawl_error = "Could not extract content from page"
                return article

            article.content = extracted
            article.word_count = len(extracted.split())

            # Extract metadata
            metadata = trafilatura.extract_metadata(html)
            if metadata:
                article.title = metadata.title or article.title
                if metadata.tags:
                    article.tags = list(metadata.tags)[:5]  # Limit to 5 tags

            # Fallback title extraction
            if not article.title:
                article.title = self._extract_title_fallback(html) or article.url

            article.is_crawlable = True
            article.crawl_error = ""

            logger.info(
                "Extracted content",
                url=url,
                title=article.title,
                word_count=article.word_count,
            )

        except Exception as e:
            article.is_crawlable = False
            article.crawl_error = f"Extraction error: {str(e)[:200]}"
            logger.error("Content extraction failed", url=url, error=str(e))

        return article

    async def _fetch_html(self, url: str) -> str | None:
        """Fetch HTML content from a URL.

        Args:
            url: URL to fetch.

        Returns:
            HTML content or None if failed.
        """
        try:
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=self.TIMEOUT,
            ) as client:
                response = await client.get(
                    url,
                    headers={
                        "User-Agent": self.USER_AGENT,
                        "Accept": "text/html,application/xhtml+xml",
                        "Accept-Language": "en-US,en;q=0.9",
                    },
                )
                response.raise_for_status()
                return response.text
        except httpx.HTTPStatusError as e:
            logger.warning("HTTP error fetching URL", url=url, status=e.response.status_code)
            return None
        except httpx.RequestError as e:
            logger.warning("Request error fetching URL", url=url, error=str(e))
            return None

    async def _check_robots_txt(self, url: str) -> tuple[bool, str | None]:
        """Check if the URL is allowed by robots.txt.

        Args:
            url: URL to check.

        Returns:
            Tuple of (is_allowed, error_message).
        """
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        robots_url = f"{base_url}/robots.txt"

        # Check cache
        if base_url in self._robot_parsers:
            parser = self._robot_parsers[base_url]
            if parser is None:
                return True, None  # No robots.txt, allow
            return parser.can_fetch(self.USER_AGENT, url), None

        # Fetch robots.txt
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(robots_url)

                if response.status_code == 404:
                    self._robot_parsers[base_url] = None
                    return True, None

                if response.status_code != 200:
                    self._robot_parsers[base_url] = None
                    return True, None

                parser = RobotFileParser()
                parser.parse(response.text.splitlines())
                self._robot_parsers[base_url] = parser

                if not parser.can_fetch(self.USER_AGENT, url):
                    return False, "Disallowed by robots.txt"

                return True, None

        except Exception as e:
            logger.warning("Failed to fetch robots.txt", url=robots_url, error=str(e))
            self._robot_parsers[base_url] = None
            return True, None  # Allow on error (fail open)

    def _extract_title_fallback(self, html: str) -> str | None:
        """Extract title from HTML using regex fallback.

        Args:
            html: HTML content.

        Returns:
            Title or None if not found.
        """
        match = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
        if match:
            title = match.group(1).strip()
            # Clean up common suffixes
            for suffix in [" - ", " | ", " :: ", " — "]:
                if suffix in title:
                    title = title.split(suffix)[0].strip()
            return title[:200]  # Limit length
        return None
