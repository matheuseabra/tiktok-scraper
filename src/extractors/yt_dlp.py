"""yt-dlp based TikTok extractor."""

import json
import subprocess
from datetime import datetime
from typing import Optional

from loguru import logger

from .base import BaseExtractor
from ..models import TikTokPost
from ..rate_limiter import get_rate_limiter
from ..user_agent import get_user_agent_rotator
from ..proxy_manager import get_proxy_manager


class YtDlpExtractor(BaseExtractor):
    """Extractor using yt-dlp (most reliable)."""

    def __init__(self):
        self.ua_rotator = get_user_agent_rotator()
        self.proxy_manager = get_proxy_manager()
        self.rate_limiter = get_rate_limiter()

    async def extract_user_posts(
        self, username: str, max_posts: Optional[int] = None
    ) -> list[TikTokPost]:
        """Extract posts using yt-dlp."""
        # Rate limit
        await self.rate_limiter.acquire(username)

        cmd = [
            "yt-dlp",
            "--flat-playlist",
            "--print",
            "%(id)s|%(url)s|%(description)s|%(like_count)d|%(comment_count)d|%(share_count)d|%(view_count)d|%(duration)d|%(width)d|%(height)d|%(timestamp)s|%(tags)s|%(uploader)s",
            f"https://www.tiktok.com/@{username}",
        ]

        if max_posts:
            cmd.extend(["--playlist-end", str(max_posts)])

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode != 0:
                logger.error(f"yt-dlp error: {result.stderr}")
                return []

            posts = []
            for line in result.stdout.strip().split("\n"):
                if not line:
                    continue

                try:
                    parts = line.split("|")
                    if len(parts) >= 12:
                        post = TikTokPost(
                            id=parts[0],
                            url=parts[1],
                            username=username,
                            description=parts[2] or "",
                            like_count=int(parts[3]) if parts[3] else 0,
                            comment_count=int(parts[4]) if parts[4] else 0,
                            share_count=int(parts[5]) if parts[5] else 0,
                            view_count=int(parts[6]) if parts[6] else 0,
                            duration=int(parts[7]) if parts[7] else 0,
                            width=int(parts[8]) if parts[8] else 0,
                            height=int(parts[9]) if parts[9] else 0,
                            create_time=datetime.fromtimestamp(int(parts[10]))
                            if parts[10]
                            else datetime.now(),
                            hashtags=parts[11].split(",") if len(parts) > 11 and parts[11] else [],
                        )
                        posts.append(post)
                except (ValueError, IndexError) as e:
                    logger.warning(f"Failed to parse line: {line} - {e}")
                    continue

            logger.info(f"Extracted {len(posts)} posts from @{username}")
            return posts

        except subprocess.TimeoutExpired:
            logger.error(f"yt-dlp timeout for @{username}")
            return []
        except Exception as e:
            logger.error(f"yt-dlp failed: {e}")
            return []

    async def extract_post(self, post_url: str) -> Optional[TikTokPost]:
        """Extract a single post using yt-dlp."""
        await self.rate_limiter.acquire("single_post")

        cmd = [
            "yt-dlp",
            "--print",
            "%(id)s|%(url)s|%(description)s|%(like_count)d|%(comment_count)d|%(share_count)d|%(view_count)d|%(duration)d|%(width)d|%(height)d|%(timestamp)s|%(tags)s|%(uploader)s",
            post_url,
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                logger.error(f"yt-dlp error: {result.stderr}")
                return None

            line = result.stdout.strip()
            parts = line.split("|")

            if len(parts) >= 12:
                return TikTokPost(
                    id=parts[0],
                    url=parts[1],
                    username=parts[12] if len(parts) > 12 else "",
                    description=parts[2] or "",
                    like_count=int(parts[3]) if parts[3] else 0,
                    comment_count=int(parts[4]) if parts[4] else 0,
                    share_count=int(parts[5]) if parts[5] else 0,
                    view_count=int(parts[6]) if parts[6] else 0,
                    duration=int(parts[7]) if parts[7] else 0,
                    width=int(parts[8]) if parts[8] else 0,
                    height=int(parts[9]) if parts[9] else 0,
                    create_time=datetime.fromtimestamp(int(parts[10]))
                    if parts[10]
                    else datetime.now(),
                    hashtags=parts[11].split(",") if len(parts) > 11 and parts[11] else [],
                )

        except Exception as e:
            logger.error(f"Failed to extract post: {e}")
            return None
