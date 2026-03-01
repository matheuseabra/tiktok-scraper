"""Main TikTok scraper orchestration."""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from loguru import logger

from .config import get_config, ScraperConfig
from .models import TikTokPost, ScrapeResult
from .extractors import YtDlpExtractor, HttpExtractor, BaseExtractor


class TikTokScraper:
    """Main scraper class."""

    def __init__(self, config: Optional[ScraperConfig] = None):
        self.config = config or get_config()
        self.extractor: BaseExtractor = self._create_extractor()
        self.output_dir = Path(self.config.output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)

    def _create_extractor(self) -> BaseExtractor:
        """Create the appropriate extractor based on config."""
        if self.config.extraction_method == "yt-dlp":
            logger.info("Using yt-dlp extractor")
            return YtDlpExtractor()
        else:
            logger.info("Using HTTP extractor")
            return HttpExtractor()

    async def scrape_user(
        self, username: str, max_posts: Optional[int] = None
    ) -> ScrapeResult:
        """Scrape all posts from a user's profile."""
        result = ScrapeResult(
            username=username,
            posts=[],
            success=False,
            started_at=datetime.now(),
        )

        try:
            logger.info(f"Scraping @{username}")
            posts = await self.extractor.extract_user_posts(username, max_posts)

            result.posts = posts
            result.success = True
            logger.info(f"Successfully scraped {len(posts)} posts from @{username}")

        except Exception as e:
            logger.error(f"Failed to scrape @{username}: {e}")
            result.error_message = str(e)

        result.completed_at = datetime.now()
        return result

    async def scrape_post(self, post_url: str) -> Optional[TikTokPost]:
        """Scrape a single post by URL."""
        try:
            return await self.extractor.extract_post(post_url)
        except Exception as e:
            logger.error(f"Failed to scrape post {post_url}: {e}")
            return None

    def save_result(self, result: ScrapeResult) -> Path:
        """Save scrape result to file."""
        filename = f"{result.username}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        ext = self.config.output_format

        filepath = self.output_dir / f"{filename}.{ext}"

        if ext == "json":
            with open(filepath, "w") as f:
                json.dump(result.to_dict(), f, indent=2)
        elif ext == "csv":
            self._save_csv(result, filepath)

        logger.info(f"Saved results to {filepath}")
        return filepath

    def _save_csv(self, result: ScrapeResult, filepath: Path) -> None:
        """Save result as CSV."""
        import csv

        if not result.posts:
            return

        fieldnames = [
            "id",
            "url",
            "username",
            "description",
            "create_time",
            "like_count",
            "comment_count",
            "share_count",
            "view_count",
            "duration",
            "hashtags",
        ]

        with open(filepath, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for post in result.posts:
                writer.writerow({
                    "id": post.id,
                    "url": post.url,
                    "username": post.username,
                    "description": post.description,
                    "create_time": post.create_time.isoformat(),
                    "like_count": post.like_count,
                    "comment_count": post.comment_count,
                    "share_count": post.share_count,
                    "view_count": post.view_count,
                    "duration": post.duration,
                    "hashtags": ",".join(post.hashtags),
                })

    async def scrape_batch(
        self, usernames: list[str], max_posts: Optional[int] = None
    ) -> list[ScrapeResult]:
        """Scrape multiple users."""
        results = []

        for username in usernames:
            result = await self.scrape_user(username, max_posts)
            results.append(result)

            # Save each result
            if result.posts:
                self.save_result(result)

            # Small delay between users
            await asyncio.sleep(2)

        return results


# Convenience function
async def scrape(username: str, max_posts: Optional[int] = None) -> ScrapeResult:
    """Quick scrape function."""
    scraper = TikTokScraper()
    return await scraper.scrape_user(username, max_posts)
