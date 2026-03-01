"""CLI for TikTok scraper."""

import asyncio
import sys
from pathlib import Path

from loguru import logger

from .config import load_config, get_config
from .scraper import TikTokScraper
from .rate_limiter import get_rate_limiter
from .proxy_manager import get_proxy_manager


def setup_logging(level: str = "INFO", log_file: str = "./scraper.log"):
    """Configure logging."""
    logger.remove()
    logger.add(sys.stderr, level=level)
    logger.add(log_file, level=level, rotation="10 MB", retention="7 days")


async def cmd_scrape(args):
    """Scrape a single username."""
    scraper = TikTokScraper()
    result = await scraper.scrape_user(args.username, args.max_posts)

    if result.success:
        print(f"✓ Scraped {len(result.posts)} posts from @{result.username}")

        if args.save:
            path = scraper.save_result(result)
            print(f"  Saved to: {path}")

        if args.print:
            import json

            print(json.dumps(result.to_dict(), indent=2))
    else:
        print(f"✗ Failed: {result.error_message}")
        sys.exit(1)


async def cmd_scrape_batch(args):
    """Scrape multiple usernames from a file."""
    file_path = Path(args.file)
    if not file_path.exists():
        print(f"Error: File not found: {file_path}")
        sys.exit(1)

    usernames = [line.strip() for line in file_path.read_text().split("\n") if line.strip()]

    print(f"Scraping {len(usernames)} usernames...")

    scraper = TikTokScraper()
    results = await scraper.scrape_batch(usernames, args.max_posts)

    success_count = sum(1 for r in results if r.success)
    total_posts = sum(len(r.posts) for r in results)

    print(f"\n✓ Completed: {success_count}/{len(results)} users")
    print(f"  Total posts: {total_posts}")


async def cmd_status(args):
    """Show rate limit and proxy status."""
    rate_limiter = get_rate_limiter()
    proxy_manager = get_proxy_manager()

    print("=== Rate Limiter Status ===")
    print(f"  Requests this hour: {rate_limiter.get_status()['requests_this_hour']}")
    print(f"  Max per hour: {rate_limiter.get_status()['max_per_hour']}")

    print("\n=== Proxy Status ===")
    if proxy_manager.is_enabled():
        status = proxy_manager.get_status()
        print(f"  Total proxies: {status['total_proxies']}")
        print(f"  Available: {status['available']}")
        print(f"  Failed: {status['failed']}")
    else:
        print("  Proxies: disabled")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="TikTok Scraper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Scrape command
    scrape_parser = subparsers.add_parser("scrape", help="Scrape a TikTok user")
    scrape_parser.add_argument("username", help="TikTok username (without @)")
    scrape_parser.add_argument("--max-posts", "-n", type=int, help="Max posts to scrape")
    scrape_parser.add_argument("--save", "-s", action="store_true", help="Save results to file")
    scrape_parser.add_argument("--print", "-p", action="store_true", help="Print results to stdout")

    # Batch scrape command
    batch_parser = subparsers.add_parser("scrape-batch", help="Scrape multiple users from file")
    batch_parser.add_argument("file", help="File with usernames (one per line)")
    batch_parser.add_argument("--max-posts", "-n", type=int, help="Max posts per user")

    # Status command
    subparsers.add_parser("status", help="Show rate limit and proxy status")

    # Config command
    config_parser = subparsers.add_parser("config", help="Show current configuration")
    config_parser.add_argument("--path", help="Path to config file")

    args = parser.parse_args()

    # Setup logging
    cfg = get_config()
    setup_logging(cfg.log_level, cfg.log_file)

    # Run command
    if args.command == "scrape":
        asyncio.run(cmd_scrape(args))
    elif args.command == "scrape-batch":
        asyncio.run(cmd_scrape_batch(args))
    elif args.command == "status":
        asyncio.run(cmd_status(args))
    elif args.command == "config":
        import json

        print(json.dumps(cfg.model_dump(), indent=2))


if __name__ == "__main__":
    main()
