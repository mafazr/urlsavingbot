# Read Later Telegram Bot

A Telegram bot that saves URLs to Notion, extracts content, generates AI summaries, and sends daily digest messages.

## Features

- Save URLs instantly via Telegram
- Automatic content extraction
- AI-powered summaries (Ollama or Claude)
- Daily digest of unread articles
- Mark articles as read from Telegram

## Setup

### Prerequisites

- Python 3.11+
- [Poetry](https://python-poetry.org/)
- Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- Notion Integration (from [Notion Developers](https://developers.notion.com/))
- Ollama (for local AI) or Anthropic API key (for Claude)

### Installation

```bash
# Clone the repository
git clone https://github.com/mafazr/urlsavingbot
cd urlsavingbot

# Install dependencies
poetry install

# Copy environment file
cp .env.example .env
# Edit .env with your configuration

# Run the bot
poetry run python -m src.main
```

### Notion Database Setup

Create a Notion database with these properties:
- Title (title)
- URL (url)
- Status (select: Unread, Read, Archived)
- Summary (rich_text)
- Tags (multi_select)
- Source (select)
- Saved Date (date)
- User ID (rich_text)
- Chat ID (number)
- Word Count (number)
- Processing Status (select: Pending, Processed, Failed)
- Is Crawlable (checkbox)
- Crawl Error (rich_text)

Share the database with your Notion integration.

## Configuration

See `.env.example` for all configuration options.

## Commands

- `/start` - Welcome message
- `/help` - Show available commands
- `/list` - Show recent articles
- `/unread` - Show unread articles

## Architecture

```
src/
├── main.py                 # Entry point
├── config/settings.py      # Pydantic settings
├── models/article.py       # Data models
├── bot/
│   ├── application.py      # Bot factory
│   └── handlers/           # Command handlers
└── services/
    ├── notion_service.py   # Notion CRUD
    ├── content_extractor.py
    ├── summarizer/         # AI abstraction
    └── scheduler.py        # Daily digest
```

## License

MIT
