"""URL processing handler."""

import re
from datetime import datetime

import structlog
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from src.models.article import Article, ProcessingStatus
from src.services.notion_service import NotionService
from src.services.content_extractor import ContentExtractor
from src.services.summarizer.base import BaseSummarizer

logger = structlog.get_logger()

# URL regex pattern
URL_PATTERN = re.compile(
    r"https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+[^\s]*",
    re.IGNORECASE,
)


def extract_url(text: str) -> str | None:
    """Extract the first URL from text.

    Args:
        text: Text to search for URLs.

    Returns:
        First URL found or None.
    """
    match = URL_PATTERN.search(text)
    return match.group(0) if match else None


async def url_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle messages containing URLs.

    Args:
        update: Telegram update.
        context: Callback context.
    """
    if not update.effective_user or not update.message or not update.message.text:
        return

    user_id = str(update.effective_user.id)
    chat_id = update.effective_chat.id if update.effective_chat else 0

    # Check if user is allowed
    allowed_users = context.bot_data.get("allowed_user_ids", [])
    if allowed_users and int(user_id) not in allowed_users:
        logger.warning("Unauthorized user attempted to save URL", user_id=user_id)
        return

    # Extract URL from message
    url = extract_url(update.message.text)
    if not url:
        return  # Not a URL message, ignore

    logger.info("Processing URL", url=url, user_id=user_id)

    # Get services from context
    notion: NotionService = context.bot_data["notion"]
    extractor: ContentExtractor = context.bot_data["extractor"]
    summarizer: BaseSummarizer = context.bot_data["summarizer"]

    # Check if URL already exists
    existing = await notion.get_article_by_url(url, user_id)
    if existing:
        await update.message.reply_text(
            f"This URL is already saved!\n\n"
            f"*{existing.title}*\n"
            f"Status: {existing.status.value}",
            parse_mode="Markdown",
        )
        return

    # Send initial response
    status_msg = await update.message.reply_text("Saving article...")

    # Create article
    article = Article(
        url=url,
        user_id=user_id,
        chat_id=chat_id,
        saved_date=datetime.now(),
    )

    # Save to Notion immediately
    try:
        article = await notion.create_article(article)
    except Exception as e:
        logger.error("Failed to save article to Notion", error=str(e))
        await status_msg.edit_text("Failed to save article. Please try again.")
        return

    await status_msg.edit_text("Extracting content...")

    # Extract content
    article = await extractor.extract(article)

    if not article.is_crawlable:
        # Update Notion with crawl error
        article.processing_status = ProcessingStatus.FAILED
        await notion.update_article(article)

        await status_msg.edit_text(
            f"Saved URL but couldn't extract content.\n\n"
            f"*{article.title or 'Untitled'}*\n"
            f"Error: {article.crawl_error}\n\n"
            f"You can still access the original link.",
            parse_mode="Markdown",
        )
        return

    await status_msg.edit_text("Generating summary...")

    # Generate summary
    if article.content:
        summary = await summarizer.summarize(article.content, article.title)
        if summary:
            article.summary = summary

    # Mark as processed and update
    article.processing_status = ProcessingStatus.PROCESSED
    await notion.update_article(article)

    # Format success message
    reading_time = (
        f" ({article.reading_time_minutes} min read)"
        if article.reading_time_minutes
        else ""
    )

    message_lines = [
        f"Saved!{reading_time}",
        f"",
        f"*{article.title}*",
    ]

    if article.summary:
        message_lines.extend(["", article.summary])

    if article.tags:
        tags = " ".join(f"#{tag}" for tag in article.tags[:3])
        message_lines.extend(["", tags])

    # Create mark as read button
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Mark as read", callback_data=f"read:{article.notion_page_id}")]
    ])

    await status_msg.edit_text(
        "\n".join(message_lines),
        parse_mode="Markdown",
        reply_markup=keyboard,
    )

    logger.info(
        "Article saved successfully",
        url=url,
        title=article.title,
        word_count=article.word_count,
    )


async def mark_read_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle mark as read callback.

    Args:
        update: Telegram update.
        context: Callback context.
    """
    query = update.callback_query
    if not query or not query.data:
        return

    await query.answer()

    # Parse callback data
    if not query.data.startswith("read:"):
        return

    page_id = query.data[5:]  # Remove "read:" prefix

    notion: NotionService = context.bot_data["notion"]
    success = await notion.mark_as_read(page_id)

    if success:
        # Update the message to show it's been marked as read
        if query.message:
            try:
                # Remove the inline keyboard
                await query.message.edit_reply_markup(reply_markup=None)
                await query.answer("Marked as read!")
            except Exception:
                await query.answer("Marked as read!")
    else:
        await query.answer("Failed to mark as read", show_alert=True)
