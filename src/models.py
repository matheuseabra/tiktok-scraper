"""Data models for TikTok posts."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TikTokPost(BaseModel):
    """TikTok post data model."""

    id: str
    url: str
    username: str
    description: str = ""
    create_time: datetime

    # Engagement metrics
    like_count: int = 0
    comment_count: int = 0
    share_count: int = 0
    view_count: int = 0
    save_count: int = 0

    # Video info
    duration: int = 0
    width: int = 0
    height: int = 0

    # Additional metadata
    music_id: Optional[str] = None
    hashtags: list[str] = Field(default_factory=list)
    mentions: list[str] = Field(default_factory=list)

    # Source tracking
    scraped_at: datetime = Field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            **self.model_dump(),
            "create_time": self.create_time.isoformat(),
            "scraped_at": self.scraped_at.isoformat(),
        }


class ScrapeResult(BaseModel):
    """Result of a scrape operation."""

    username: str
    posts: list[TikTokPost]
    success: bool
    error_message: Optional[str] = None
    requests_made: int = 0
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "username": self.username,
            "posts": [p.to_dict() for p in self.posts],
            "success": self.success,
            "error_message": self.error_message,
            "requests_made": self.requests_made,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
