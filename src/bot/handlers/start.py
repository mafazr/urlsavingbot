"""Start and help command handlers."""

import structlog
from telegram import Update
from telegram.ext import ContextTypes

logger = structlog.get_logger()

WELCOME_MESSAGE = """Welcome to Read Later Bot!

I help you save articles to read later. Here's how to use me:

1. Send me any URL and I'll save it to your Notion database
2. I'll extract the article content and generate an AI summary
3. You'll receive a daily digest of your unread articles

Commands:
/help - Show this help message
/list - Show your recent articles
/unread - Show your unread articles

Just paste a URL to get started!"""

HELP_MESSAGE = """Read Later Bot - Commands

/start - Welcome message
/help - Show this help
/list - Show 10 most recent articles
/unread - Show unread articles

Usage:
Simply send me a URL and I'll:
- Save it to your Notion database
- Extract the article title and content
- Generate an AI summary
- Track your reading progress

You'll also receive a daily digest of unread articles!"""


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command.

    Args:
        update: Telegram update.
        context: Callback context.
    """
    if not update.effective_user or not update.message:
        return

    user_id = update.effective_user.id
    logger.info("Start command received", user_id=user_id)

    # Check if user is allowed
    allowed_users = context.bot_data.get("allowed_user_ids", [])
    if allowed_users and user_id not in allowed_users:
        await update.message.reply_text(
            "Sorry, this bot is private. Contact the owner for access."
        )
        logger.warning("Unauthorized user attempted access", user_id=user_id)
        return

    await update.message.reply_text(WELCOME_MESSAGE)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help command.

    Args:
        update: Telegram update.
        context: Callback context.
    """
    if not update.message:
        return

    await update.message.reply_text(HELP_MESSAGE)
