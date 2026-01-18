# Read Later Telegram Bot - Product Requirements Document

## 1. Product Overview

A Telegram bot that allows users to save URLs for later reading. The bot saves articles to a Notion database, extracts content from web pages, generates AI-powered summaries, and sends daily digest messages for unread articles.

## 2. Problem Statement

Information overload makes it difficult to keep track of interesting articles found throughout the day. Users need a simple way to:
- Save URLs instantly from their phone via Telegram
- Get AI summaries to decide what's worth reading
- Receive daily reminders of their reading backlog
- Track reading progress

## 3. User Stories

### Core Stories
1. **As a user**, I want to send a URL to the bot and have it saved to my Notion database
2. **As a user**, I want the bot to automatically extract the article title and content
3. **As a user**, I want an AI-generated summary of each article
4. **As a user**, I want to receive a daily digest of my unread articles
5. **As a user**, I want to mark articles as read directly from Telegram
6. **As a user**, I want to list my recent unread articles

### Edge Cases
7. **As a user**, I want to know if a URL couldn't be crawled (paywall, robots.txt)
8. **As a user**, I want to see crawl errors so I can manually review the article

## 4. Core Features

### 4.1 URL Saving
- User sends a URL to the bot
- Bot validates the URL
- Bot extracts content using Trafilatura
- Bot checks robots.txt compliance
- Bot saves to Notion with metadata

### 4.2 AI Summarization
- Configurable AI provider (Ollama local / Claude API)
- Generates 2-3 sentence summary
- Estimates reading time based on word count
- Graceful degradation if AI unavailable

### 4.3 Daily Digest
- Scheduled message at configurable time
- Lists unread articles with summaries
- Inline buttons to mark as read
- Respects user timezone

### 4.4 Commands
- `/start` - Welcome message and instructions
- `/help` - List available commands
- `/list` - Show recent articles
- `/unread` - Show unread articles only

## 5. Technical Requirements

### 5.1 Language & Framework
- Python 3.11+
- python-telegram-bot v21+ (async)
- Pydantic for configuration

### 5.2 External Services
- Telegram Bot API
- Notion API
- Ollama (local AI) / Anthropic API (Claude)

### 5.3 Performance
- URL processing < 30 seconds
- Daily digest for up to 50 unread articles

## 6. Notion Database Schema

| Property          | Type         | Description                           |
|-------------------|--------------|---------------------------------------|
| Title             | Title        | Article title                         |
| URL               | URL          | Original URL                          |
| Status            | Select       | Unread / Read / Archived              |
| Summary           | Rich Text    | AI-generated summary                  |
| Tags              | Multi-select | Auto or user tags                     |
| Source            | Select       | Domain name                           |
| Saved Date        | Date         | When saved                            |
| User ID           | Rich Text    | Telegram user ID (multi-user)         |
| Chat ID           | Number       | For sending messages                  |
| Word Count        | Number       | For reading time estimate             |
| Processing Status | Select       | Pending / Processed / Failed          |
| Is Crawlable      | Checkbox     | False if blocked by robots.txt/policy |
| Crawl Error       | Rich Text    | Error message if not crawlable        |

## 7. AI Provider Strategy

### Current: Ollama (Local)
- Free, private, no API limits
- Requires local GPU or CPU inference
- Model: llama3.1:8b or similar

### Future: Claude API
- Higher quality summaries
- No local compute required
- Pay-per-use pricing

### Implementation
- Abstract `BaseSummarizer` interface
- Factory pattern for provider selection
- Switch via `AI_PROVIDER` environment variable

## 8. Hosting Strategy

### Current: Local
- Long-running Python process
- Polling-based Telegram updates
- Built-in job scheduler

### Future: Vercel Serverless
- Webhook-based updates
- Cron jobs for daily digest
- Stateless execution

### Implementation
- `HOSTING_MODE` environment variable
- Conditional setup in main.py

## 9. Success Metrics

1. **Reliability**: 99% uptime for bot responses
2. **Speed**: URL processed within 30 seconds
3. **Accuracy**: AI summaries are helpful (subjective)
4. **Engagement**: Daily digest click-through rate

## 10. Future Roadmap

1. **v1.1**: Tags and categories
2. **v1.2**: Search functionality
3. **v1.3**: Multiple AI providers
4. **v2.0**: Web interface for reading
5. **v2.1**: Browser extension for saving
