"""List command handlers."""

import structlog
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from src.models.article import Article, ArticleStatus
from src.services.notion_service import NotionService

logger = structlog.get_logger()


def _format_article(article: Article, index: int) -> str:
    """Format an article for display.

    Args:
        article: Article to format.
        index: Display index (1-based).

    Returns:
        Formatted article string.
    """
    status_emoji = {
        ArticleStatus.UNREAD: "",
        ArticleStatus.READ: "",
        ArticleStatus.ARCHIVED: "",
    }
    emoji = status_emoji.get(article.status, "")

    title = article.title[:50] + "..." if len(article.title) > 50 else article.title
    reading_time = f" ({article.reading_time_minutes} min)" if article.word_count else ""

    lines = [f"{index}. {emoji} [{title}]({article.url}){reading_time}"]

    if article.summary:
        summary = article.summary[:100] + "..." if len(article.summary) > 100 else article.summary
        lines.append(f"   {summary}")

    return "\n".join(lines)


def _create_mark_read_keyboard(articles: list[Article]) -> InlineKeyboardMarkup | None:
    """Create inline keyboard for marking articles as read.

    Args:
        articles: List of articles.

    Returns:
        Inline keyboard or None if no unread articles.
    """
    unread = [a for a in articles if a.status == ArticleStatus.UNREAD and a.notion_page_id]
    if not unread:
        return None

    buttons = []
    for i, article in enumerate(unread[:5], 1):  # Limit to 5 buttons
        buttons.append(
            InlineKeyboardButton(
                f"Mark #{i} as read",
                callback_data=f"read:{article.notion_page_id}",
            )
        )

    # Arrange in rows of 2
    keyboard = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    return InlineKeyboardMarkup(keyboard)


async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /list command - show recent articles.

    Args:
        update: Telegram update.
        context: Callback context.
    """
    if not update.effective_user or not update.message:
        return

    user_id = str(update.effective_user.id)
    notion: NotionService = context.bot_data["notion"]

    await update.message.reply_text("Fetching your articles...")

    articles = await notion.get_recent_articles(user_id, limit=10)

    if not articles:
        await update.message.reply_text(
            "You don't have any saved articles yet. Send me a URL to get started!"
        )
        return

    lines = ["*Your Recent Articles*\n"]
    for i, article in enumerate(articles, 1):
        lines.append(_format_article(article, i))

    message = "\n\n".join(lines)
    keyboard = _create_mark_read_keyboard(articles)

    await update.message.reply_text(
        message,
        parse_mode="Markdown",
        disable_web_page_preview=True,
        reply_markup=keyboard,
    )


async def unread_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /unread command - show unread articles.

    Args:
        update: Telegram update.
        context: Callback context.
    """
    if not update.effective_user or not update.message:
        return

    user_id = str(update.effective_user.id)
    notion: NotionService = context.bot_data["notion"]

    await update.message.reply_text("Fetching unread articles...")

    articles = await notion.get_unread_articles(user_id, limit=20)

    if not articles:
        await update.message.reply_text(
            "You're all caught up! No unread articles."
        )
        return

    total = len(articles)
    shown = min(total, 10)

    lines = [f"*Unread Articles ({total} total)*\n"]
    for i, article in enumerate(articles[:shown], 1):
        lines.append(_format_article(article, i))

    if total > shown:
        lines.append(f"\n_...and {total - shown} more_")

    message = "\n\n".join(lines)
    keyboard = _create_mark_read_keyboard(articles[:shown])

    await update.message.reply_text(
        message,
        parse_mode="Markdown",
        disable_web_page_preview=True,
        reply_markup=keyboard,
    )
