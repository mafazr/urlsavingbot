"""Notion database service for article CRUD operations."""

import structlog
from notion_client import AsyncClient
from notion_client.errors import APIResponseError

from src.config.settings import Settings
from src.models.article import Article, ArticleStatus, ProcessingStatus

logger = structlog.get_logger()


class NotionService:
    """Service for interacting with Notion database."""

    def __init__(self, settings: Settings) -> None:
        """Initialize Notion client."""
        self.client = AsyncClient(auth=settings.notion_api_key.get_secret_value())
        self.database_id = settings.notion_database_id

    async def create_article(self, article: Article) -> Article:
        """Create a new article in Notion.

        Args:
            article: Article to create.

        Returns:
            Article with notion_page_id set.

        Raises:
            APIResponseError: If Notion API request fails.
        """
        try:
            response = await self.client.pages.create(
                parent={"database_id": self.database_id},
                properties=article.to_notion_properties(),
            )
            article.notion_page_id = response["id"]
            logger.info("Created article in Notion", page_id=article.notion_page_id, url=article.url)
            return article
        except APIResponseError as e:
            logger.error("Failed to create article in Notion", error=str(e), url=article.url)
            raise

    async def update_article(self, article: Article) -> Article:
        """Update an existing article in Notion.

        Args:
            article: Article to update (must have notion_page_id).

        Returns:
            Updated article.

        Raises:
            ValueError: If article has no notion_page_id.
            APIResponseError: If Notion API request fails.
        """
        if not article.notion_page_id:
            raise ValueError("Cannot update article without notion_page_id")

        try:
            await self.client.pages.update(
                page_id=article.notion_page_id,
                properties=article.to_notion_properties(),
            )
            logger.info("Updated article in Notion", page_id=article.notion_page_id)
            return article
        except APIResponseError as e:
            logger.error(
                "Failed to update article in Notion",
                error=str(e),
                page_id=article.notion_page_id,
            )
            raise

    async def get_article_by_url(self, url: str, user_id: str) -> Article | None:
        """Find an article by URL and user ID.

        Args:
            url: Article URL.
            user_id: Telegram user ID.

        Returns:
            Article if found, None otherwise.
        """
        try:
            response = await self.client.databases.query(
                database_id=self.database_id,
                filter={
                    "and": [
                        {"property": "URL", "url": {"equals": url}},
                        {"property": "User ID", "rich_text": {"equals": user_id}},
                    ]
                },
                page_size=1,
            )
            if response["results"]:
                return Article.from_notion_page(response["results"][0])
            return None
        except APIResponseError as e:
            logger.error("Failed to query article by URL", error=str(e), url=url)
            return None

    async def get_unread_articles(
        self, user_id: str, limit: int = 50
    ) -> list[Article]:
        """Get unread articles for a user.

        Args:
            user_id: Telegram user ID.
            limit: Maximum number of articles to return.

        Returns:
            List of unread articles.
        """
        try:
            response = await self.client.databases.query(
                database_id=self.database_id,
                filter={
                    "and": [
                        {"property": "User ID", "rich_text": {"equals": user_id}},
                        {"property": "Status", "select": {"equals": ArticleStatus.UNREAD.value}},
                    ]
                },
                sorts=[{"property": "Saved Date", "direction": "descending"}],
                page_size=limit,
            )
            return [Article.from_notion_page(page) for page in response["results"]]
        except APIResponseError as e:
            logger.error("Failed to get unread articles", error=str(e), user_id=user_id)
            return []

    async def get_recent_articles(
        self, user_id: str, limit: int = 10
    ) -> list[Article]:
        """Get recent articles for a user.

        Args:
            user_id: Telegram user ID.
            limit: Maximum number of articles to return.

        Returns:
            List of recent articles.
        """
        try:
            response = await self.client.databases.query(
                database_id=self.database_id,
                filter={"property": "User ID", "rich_text": {"equals": user_id}},
                sorts=[{"property": "Saved Date", "direction": "descending"}],
                page_size=limit,
            )
            return [Article.from_notion_page(page) for page in response["results"]]
        except APIResponseError as e:
            logger.error("Failed to get recent articles", error=str(e), user_id=user_id)
            return []

    async def mark_as_read(self, page_id: str) -> bool:
        """Mark an article as read.

        Args:
            page_id: Notion page ID.

        Returns:
            True if successful, False otherwise.
        """
        try:
            await self.client.pages.update(
                page_id=page_id,
                properties={"Status": {"select": {"name": ArticleStatus.READ.value}}},
            )
            logger.info("Marked article as read", page_id=page_id)
            return True
        except APIResponseError as e:
            logger.error("Failed to mark article as read", error=str(e), page_id=page_id)
            return False

    async def get_pending_articles(self, limit: int = 10) -> list[Article]:
        """Get articles pending processing.

        Args:
            limit: Maximum number of articles to return.

        Returns:
            List of pending articles.
        """
        try:
            response = await self.client.databases.query(
                database_id=self.database_id,
                filter={
                    "property": "Processing Status",
                    "select": {"equals": ProcessingStatus.PENDING.value},
                },
                sorts=[{"property": "Saved Date", "direction": "ascending"}],
                page_size=limit,
            )
            return [Article.from_notion_page(page) for page in response["results"]]
        except APIResponseError as e:
            logger.error("Failed to get pending articles", error=str(e))
            return []

    async def get_users_with_unread(self) -> list[tuple[str, int]]:
        """Get all users who have unread articles.

        Returns:
            List of (user_id, chat_id) tuples.
        """
        try:
            response = await self.client.databases.query(
                database_id=self.database_id,
                filter={
                    "property": "Status",
                    "select": {"equals": ArticleStatus.UNREAD.value},
                },
                page_size=100,
            )

            # Extract unique user/chat combinations
            users: dict[str, int] = {}
            for page in response["results"]:
                article = Article.from_notion_page(page)
                if article.user_id and article.chat_id:
                    users[article.user_id] = article.chat_id

            return list(users.items())
        except APIResponseError as e:
            logger.error("Failed to get users with unread articles", error=str(e))
            return []
