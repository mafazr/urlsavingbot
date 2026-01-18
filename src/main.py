"""Main entry point for the Read Later Bot."""

import asyncio
import sys

import structlog

from src.config.settings import get_settings
from src.bot.application import create_application

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


async def check_ai_health(application) -> bool:
    """Check if AI summarizer is healthy.

    Args:
        application: Telegram application.

    Returns:
        True if healthy, False otherwise.
    """
    summarizer = application.bot_data.get("summarizer")
    if summarizer:
        is_healthy = await summarizer.check_health()
        if not is_healthy:
            logger.warning("AI summarizer is not available, summaries will be empty")
        return is_healthy
    return False


def main() -> None:
    """Run the bot."""
    logger.info("Starting Read Later Bot")

    try:
        settings = get_settings()
    except Exception as e:
        logger.error("Failed to load settings", error=str(e))
        logger.error("Make sure you have a .env file with required settings")
        sys.exit(1)

    logger.info(
        "Configuration loaded",
        hosting_mode=settings.hosting_mode,
        ai_provider=settings.ai_provider,
        timezone=settings.timezone,
    )

    # Create application
    application = create_application(settings)

    # Check AI health on startup
    asyncio.get_event_loop().run_until_complete(check_ai_health(application))

    if settings.hosting_mode == "local":
        # Run with polling (local development)
        logger.info("Starting bot in polling mode")
        application.run_polling(
            allowed_updates=["message", "callback_query"],
            drop_pending_updates=True,
        )
    else:
        # Serverless mode - this file isn't used directly
        # See vercel.json and api/ directory for serverless setup
        logger.error("Serverless mode requires webhook setup, not direct execution")
        sys.exit(1)


if __name__ == "__main__":
    main()
