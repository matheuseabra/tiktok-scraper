"""HTTP-based TikTok extractor using direct API calls."""

import json
import re
from datetime import datetime
from typing import Optional

import httpx
from loguru import logger

from .base import BaseExtractor
from ..models import TikTokPost
from ..rate_limiter import get_rate_limiter
from ..user_agent import get_user_agent_rotator
from ..proxy_manager import get_proxy_manager


class HttpExtractor(BaseExtractor):
    """Extractor using direct HTTP requests."""

    def __init__(self):
        self.ua_rotator = get_user_agent_rotator()
        self.proxy_manager = get_proxy_manager()
        self.rate_limiter = get_rate_limiter()

    def _parse_next_data(self, html: str, username: str) -> list[dict]:
        """Parse __NEXT_DATA__ from TikTok HTML."""
        try:
            # Find the script tag with id="__NEXT_DATA__"
            match = re.search(
                r'<script id="__NEXT_DATA__"[^>]*>([^<]+)</script>', html
            )
            if not match:
                return []

            data = json.loads(match.group(1))
            # Navigate to the posts
            items = data.get("props", {}).get("pageProps", {}).get("itemList", {})
            posts = items.get("items", []) or items.get("data", []) or []
            return posts
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to parse __NEXT_DATA__: {e}")
            return []

    def _extract_hashtags_mentions(self, description: str) -> tuple[list[str], list[str]]:
        """Extract hashtags and mentions from description."""
        hashtags = re.findall(r"#(\w+)", description)
        mentions = re.findall(r"@(\w+)", description)
        return hashtags, mentions

    async def extract_user_posts(
        self, username: str, max_posts: Optional[int] = None
    ) -> list[TikTokPost]:
        """Extract posts via HTTP request."""
        await self.rate_limiter.acquire(username)

        headers = self.ua_rotator.get_headers()
        headers["Referer"] = "https://www.tiktok.com/"

        proxy = self.proxy_manager.get_proxy() if self.proxy_manager.is_enabled() else None

        try:
            async with httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,
            ) as client:
                response = await client.get(
                    f"https://www.tiktok.com/@{username}",
                    headers=headers,
                    proxy=proxy,
                )

                if response.status_code == 429:
                    logger.warning(f"Rate limited for @{username}")
                    if proxy:
                        self.proxy_manager.mark_failed(proxy)
                    return []
                elif response.status_code != 200:
                    logger.error(f"HTTP {response.status_code} for @{username}")
                    return []

                if proxy:
                    self.proxy_manager.mark_success(proxy)

                items = self._parse_next_data(response.text, username)
                posts = []

                for item in items[:max_posts or len(items)]:
                    try:
                        desc = item.get("desc", "") or item.get("description", "")
                        hashtags, mentions = self._extract_hashtags_mentions(desc)

                        # TikTok uses different field names
                        create_time = datetime.fromtimestamp(
                            item.get("createTime", item.get("create_time", 0))
                        )

                        stats = item.get("stats", {})

                        post = TikTokPost(
                            id=item.get("id", ""),
                            url=f"https://www.tiktok.com/@username/video/{item.get('id', '')}",
                            username=username,
                            description=desc,
                            create_time=create_time,
                            like_count=stats.get("diggCount", 0),
                            comment_count=stats.get("commentCount", 0),
                            share_count=stats.get("shareCount", 0),
                            view_count=stats.get("playCount", 0),
                            save_count=stats.get("collectCount", 0),
                            duration=item.get("video", {}).get("duration", 0),
                            width=item.get("video", {}).get("width", 0),
                            height=item.get("video", {}).get("height", 0),
                            music_id=item.get("music", {}).get("id"),
                            hashtags=hashtags,
                            mentions=mentions,
                        )
                        posts.append(post)
                    except (KeyError, ValueError) as e:
                        logger.warning(f"Failed to parse post: {e}")
                        continue

                logger.info(f"Extracted {len(posts)} posts from @{username}")
                return posts

        except httpx.TimeoutException:
            logger.error(f"Timeout for @{username}")
            return []
        except Exception as e:
            logger.error(f"HTTP extraction failed: {e}")
            return []

    async def extract_post(self, post_url: str) -> Optional[TikTokPost]:
        """Extract a single post via HTTP."""
        await self.rate_limiter.acquire("single_post")

        headers = self.ua_rotator.get_headers()
        headers["Referer"] = "https://www.tiktok.com/"

        proxy = self.proxy_manager.get_proxy() if self.proxy_manager.is_enabled() else None

        try:
            async with httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,
            ) as client:
                response = await client.get(
                    post_url,
                    headers=headers,
                    proxy=proxy,
                )

                if response.status_code != 200:
                    return None

                # Extract video ID from URL
                match = re.search(r"/video/(\d+)", post_url)
                if not match:
                    return None

                video_id = match.group(1)

                # Parse the page data
                items = self._parse_next_data(response.text, "")
                for item in items:
                    if item.get("id") == video_id:
                        desc = item.get("desc", "")
                        hashtags, mentions = self._extract_hashtags_mentions(desc)
                        stats = item.get("stats", {})

                        return TikTokPost(
                            id=video_id,
                            url=post_url,
                            username=item.get("author", {}).get("uniqueId", ""),
                            description=desc,
                            create_time=datetime.fromtimestamp(
                                item.get("createTime", 0)
                            ),
                            like_count=stats.get("diggCount", 0),
                            comment_count=stats.get("commentCount", 0),
                            share_count=stats.get("shareCount", 0),
                            view_count=stats.get("playCount", 0),
                            duration=item.get("video", {}).get("duration", 0),
                            hashtags=hashtags,
                            mentions=mentions,
                        )

        except Exception as e:
            logger.error(f"Failed to extract post: {e}")
            return None
