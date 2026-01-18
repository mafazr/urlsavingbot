"""Telegram bot application factory."""

import structlog
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

from src.config.settings import Settings
from src.bot.handlers import (
    start_command,
    help_command,
    list_command,
    unread_command,
    url_handler,
    mark_read_callback,
)
from src.services.notion_service import NotionService
from src.services.content_extractor import ContentExtractor
from src.services.summarizer import get_summarizer
from src.services.scheduler import DailyDigestScheduler

logger = structlog.get_logger()


def create_application(settings: Settings) -> Application:
    """Create and configure the Telegram bot application.

    Args:
        settings: Application settings.

    Returns:
        Configured Telegram application.
    """
    # Create application with job queue
    application = (
        Application.builder()
        .token(settings.telegram_bot_token.get_secret_value())
        .build()
    )

    # Initialize services
    notion = NotionService(settings)
    extractor = ContentExtractor()
    summarizer = get_summarizer(settings)

    # Store services and settings in bot_data for handlers
    application.bot_data["settings"] = settings
    application.bot_data["notion"] = notion
    application.bot_data["extractor"] = extractor
    application.bot_data["summarizer"] = summarizer
    application.bot_data["allowed_user_ids"] = settings.allowed_user_ids

    # Register command handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("list", list_command))
    application.add_handler(CommandHandler("unread", unread_command))

    # Register URL handler (matches any message with a URL)
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.Entity("url"),
            url_handler,
        )
    )

    # Also handle messages that might contain URLs but aren't detected as entities
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.Regex(r"https?://"),
            url_handler,
        )
    )

    # Register callback handler for inline buttons
    application.add_handler(
        CallbackQueryHandler(mark_read_callback, pattern=r"^read:")
    )

    # Schedule daily digest (only in local mode)
    if settings.hosting_mode == "local":
        scheduler = DailyDigestScheduler(settings, notion)
        scheduler.schedule(application)

    logger.info(
        "Application created",
        hosting_mode=settings.hosting_mode,
        ai_provider=settings.ai_provider,
    )

    return application
