"""TikTok Agentic Scraper."""

from .scraper import TikTokScraper, scrape
from .models import TikTokPost, ScrapeResult
from .config import get_config, load_config

__version__ = "0.1.0"
__all__ = ["TikTokScraper", "scrape", "TikTokPost", "ScrapeResult", "get_config", "load_config"]
