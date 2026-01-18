"""Article data model."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from urllib.parse import urlparse


class ArticleStatus(StrEnum):
    """Reading status of an article."""

    UNREAD = "Unread"
    READ = "Read"
    ARCHIVED = "Archived"


class ProcessingStatus(StrEnum):
    """Processing status of an article."""

    PENDING = "Pending"
    PROCESSED = "Processed"
    FAILED = "Failed"


@dataclass
class Article:
    """Represents a saved article."""

    url: str
    title: str = ""
    summary: str = ""
    content: str = ""
    status: ArticleStatus = ArticleStatus.UNREAD
    processing_status: ProcessingStatus = ProcessingStatus.PENDING
    tags: list[str] = field(default_factory=list)
    source: str = ""
    saved_date: datetime = field(default_factory=datetime.now)
    user_id: str = ""
    chat_id: int = 0
    word_count: int = 0
    is_crawlable: bool = True
    crawl_error: str = ""
    notion_page_id: str | None = None

    def __post_init__(self) -> None:
        """Extract source domain from URL if not provided."""
        if not self.source and self.url:
            parsed = urlparse(self.url)
            self.source = parsed.netloc.removeprefix("www.")

    @property
    def reading_time_minutes(self) -> int:
        """Estimate reading time based on word count (200 WPM average)."""
        if self.word_count <= 0:
            return 0
        return max(1, self.word_count // 200)

    def to_notion_properties(self) -> dict:
        """Convert article to Notion page properties."""
        return {
            "Title": {"title": [{"text": {"content": self.title or self.url}}]},
            "URL": {"url": self.url},
            "Status": {"select": {"name": self.status.value}},
            "Summary": {"rich_text": [{"text": {"content": self.summary[:2000]}}]}
            if self.summary
            else {"rich_text": []},
            "Tags": {"multi_select": [{"name": tag} for tag in self.tags]},
            "Source": {"select": {"name": self.source}} if self.source else {"select": None},
            "Saved Date": {"date": {"start": self.saved_date.isoformat()}},
            "User ID": {"rich_text": [{"text": {"content": self.user_id}}]},
            "Chat ID": {"number": self.chat_id},
            "Word Count": {"number": self.word_count},
            "Processing Status": {"select": {"name": self.processing_status.value}},
            "Is Crawlable": {"checkbox": self.is_crawlable},
            "Crawl Error": {"rich_text": [{"text": {"content": self.crawl_error[:2000]}}]}
            if self.crawl_error
            else {"rich_text": []},
        }

    @classmethod
    def from_notion_page(cls, page: dict) -> "Article":
        """Create Article from Notion page data."""
        props = page.get("properties", {})

        def get_title(prop: dict) -> str:
            title_list = prop.get("title", [])
            return title_list[0].get("text", {}).get("content", "") if title_list else ""

        def get_rich_text(prop: dict) -> str:
            rt_list = prop.get("rich_text", [])
            return rt_list[0].get("text", {}).get("content", "") if rt_list else ""

        def get_select(prop: dict) -> str:
            select = prop.get("select")
            return select.get("name", "") if select else ""

        def get_multi_select(prop: dict) -> list[str]:
            return [item.get("name", "") for item in prop.get("multi_select", [])]

        def get_date(prop: dict) -> datetime:
            date = prop.get("date")
            if date and date.get("start"):
                return datetime.fromisoformat(date["start"].replace("Z", "+00:00"))
            return datetime.now()

        return cls(
            url=props.get("URL", {}).get("url", ""),
            title=get_title(props.get("Title", {})),
            summary=get_rich_text(props.get("Summary", {})),
            status=ArticleStatus(get_select(props.get("Status", {})) or "Unread"),
            processing_status=ProcessingStatus(
                get_select(props.get("Processing Status", {})) or "Pending"
            ),
            tags=get_multi_select(props.get("Tags", {})),
            source=get_select(props.get("Source", {})),
            saved_date=get_date(props.get("Saved Date", {})),
            user_id=get_rich_text(props.get("User ID", {})),
            chat_id=props.get("Chat ID", {}).get("number", 0) or 0,
            word_count=props.get("Word Count", {}).get("number", 0) or 0,
            is_crawlable=props.get("Is Crawlable", {}).get("checkbox", True),
            crawl_error=get_rich_text(props.get("Crawl Error", {})),
            notion_page_id=page.get("id"),
        )
