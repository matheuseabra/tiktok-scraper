"""Base extractor interface."""

from abc import ABC, abstractmethod
from typing import Optional

from ..models import TikTokPost


class BaseExtractor(ABC):
    """Base class for TikTok data extractors."""

    @abstractmethod
    async def extract_user_posts(
        self, username: str, max_posts: Optional[int] = None
    ) -> list[TikTokPost]:
        """Extract posts from a user's profile."""
        pass

    @abstractmethod
    async def extract_post(self, post_url: str) -> Optional[TikTokPost]:
        """Extract a single post by URL."""
        pass
