"""Daily digest scheduler service."""

from datetime import time
from zoneinfo import ZoneInfo

import structlog
from telegram import Bot
from telegram.ext import Application

from src.config.settings import Settings
from src.models.article import Article
from src.services.notion_service import NotionService

logger = structlog.get_logger()


class DailyDigestScheduler:
    """Scheduler for sending daily digest messages."""

    def __init__(self, settings: Settings, notion: NotionService) -> None:
        """Initialize scheduler.

        Args:
            settings: Application settings.
            notion: Notion service instance.
        """
        self.settings = settings
        self.notion = notion
        self.timezone = ZoneInfo(settings.timezone)

    def schedule(self, application: Application) -> None:
        """Schedule the daily digest job.

        Args:
            application: Telegram application instance.
        """
        job_queue = application.job_queue
        if not job_queue:
            logger.warning("Job queue not available, skipping daily digest scheduling")
            return

        # Schedule daily at configured hour
        digest_time = time(
            hour=self.settings.daily_summary_hour,
            minute=0,
            tzinfo=self.timezone,
        )

        job_queue.run_daily(
            self._send_daily_digest,
            time=digest_time,
            name="daily_digest",
        )

        logger.info(
            "Scheduled daily digest",
            hour=self.settings.daily_summary_hour,
            timezone=self.settings.timezone,
        )

    async def _send_daily_digest(self, context) -> None:
        """Send daily digest to all users with unread articles.

        Args:
            context: Job context.
        """
        logger.info("Running daily digest job")

        # Get all users with unread articles
        users = await self.notion.get_users_with_unread()

        if not users:
            logger.info("No users with unread articles")
            return

        bot: Bot = context.bot

        for user_id, chat_id in users:
            try:
                await self._send_user_digest(bot, user_id, chat_id)
            except Exception as e:
                logger.error(
                    "Failed to send digest to user",
                    user_id=user_id,
                    chat_id=chat_id,
                    error=str(e),
                )

    async def _send_user_digest(self, bot: Bot, user_id: str, chat_id: int) -> None:
        """Send digest to a specific user.

        Args:
            bot: Telegram bot instance.
            user_id: User ID.
            chat_id: Chat ID to send message to.
        """
        articles = await self.notion.get_unread_articles(user_id, limit=10)

        if not articles:
            return

        message = self._format_digest(articles)

        await bot.send_message(
            chat_id=chat_id,
            text=message,
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )

        logger.info("Sent daily digest", user_id=user_id, article_count=len(articles))

    def _format_digest(self, articles: list[Article]) -> str:
        """Format the daily digest message.

        Args:
            articles: List of unread articles.

        Returns:
            Formatted digest message.
        """
        total_time = sum(a.reading_time_minutes for a in articles)

        lines = [
            "Good morning! Here's your reading list:",
            f"*{len(articles)} unread articles* (~{total_time} min total)",
            "",
        ]

        for i, article in enumerate(articles, 1):
            title = article.title[:40] + "..." if len(article.title) > 40 else article.title
            time_str = f" ({article.reading_time_minutes}m)" if article.reading_time_minutes else ""
            lines.append(f"{i}. [{title}]({article.url}){time_str}")

            if article.summary:
                summary = article.summary[:80] + "..." if len(article.summary) > 80 else article.summary
                lines.append(f"   _{summary}_")
            lines.append("")

        lines.append("Use /unread to see more options.")

        return "\n".join(lines)


async def send_test_digest(bot: Bot, chat_id: int, notion: NotionService, user_id: str) -> None:
    """Send a test digest to a user (for debugging).

    Args:
        bot: Telegram bot instance.
        chat_id: Chat ID.
        notion: Notion service.
        user_id: User ID.
    """
    articles = await notion.get_unread_articles(user_id, limit=10)

    if not articles:
        await bot.send_message(chat_id=chat_id, text="No unread articles for digest.")
        return

    scheduler = DailyDigestScheduler.__new__(DailyDigestScheduler)
    message = scheduler._format_digest(articles)

    await bot.send_message(
        chat_id=chat_id,
        text=message,
        parse_mode="Markdown",
        disable_web_page_preview=True,
    )
