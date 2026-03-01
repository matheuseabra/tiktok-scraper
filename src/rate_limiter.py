"""Rate limiter for TikTok scraping."""

import asyncio
import random
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

from loguru import logger


@dataclass
class RateLimitBucket:
    """Rate limit bucket for tracking requests."""

    requests: list[float] = field(default_factory=list)
    requests_per_hour: int = 0
    last_request_time: float = 0


class RateLimiter:
    """Rate limiter with configurable limits."""

    def __init__(
        self,
        min_delay: int = 60,
        max_delay: int = 120,
        max_per_hour: int = 50,
    ):
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.max_per_hour = max_per_hour
        self._buckets: dict[str, RateLimitBucket] = defaultdict(RateLimitBucket)
        self._lock = asyncio.Lock()

    def _cleanup_old_requests(self, bucket: RateLimitBucket, now: float) -> None:
        """Remove requests older than 1 hour."""
        hour_ago = now - 3600
        bucket.requests = [t for t in bucket.requests if t > hour_ago]
        bucket.requests_per_hour = len(bucket.requests)

    async def acquire(self, key: str = "default") -> float:
        """Acquire a slot, returns the delay waited."""
        async with self._lock:
            now = time.time()
            bucket = self._buckets[key]

            # Clean up old requests
            self._cleanup_old_requests(bucket, now)

            # Check if we're at the limit
            if bucket.requests_per_hour >= self.max_per_hour:
                # Calculate wait time until oldest request expires
                oldest = min(bucket.requests)
                wait_time = max(0, 3600 - (now - oldest))
                logger.warning(
                    f"Rate limit reached for {key}, waiting {wait_time:.0f}s"
                )
                await asyncio.sleep(wait_time)
                now = time.time()
                self._cleanup_old_requests(bucket, now)

            # Calculate delay
            delay = random.uniform(self.min_delay, self.max_delay)

            # Don't make requests too close together
            if bucket.last_request_time > 0:
                time_since_last = now - bucket.last_request_time
                if time_since_last < delay:
                    wait = delay - time_since_last
                    logger.debug(f"Waiting {wait:.1f}s before next request")
                    await asyncio.sleep(wait)
                    now = time.time()

            # Record this request
            bucket.requests.append(now)
            bucket.last_request_time = now
            bucket.requests_per_hour = len(bucket.requests)

            return delay

    def get_status(self, key: str = "default") -> dict:
        """Get current rate limit status."""
        now = time.time()
        bucket = self._buckets[key]
        self._cleanup_old_requests(bucket, now)

        return {
            "key": key,
            "requests_this_hour": bucket.requests_per_hour,
            "max_per_hour": self.max_per_hour,
            "last_request_ago": now - bucket.last_request_time
            if bucket.last_request_time
            else None,
        }

    def reset(self, key: str = "default") -> None:
        """Reset the rate limit bucket."""
        self._buckets[key] = RateLimitBucket()


# Global rate limiter instance
_limiter: Optional[RateLimiter] = None


def get_rate_limiter() -> RateLimiter:
    """Get the global rate limiter instance."""
    global _limiter
    if _limiter is None:
        from .config import get_config

        cfg = get_config()
        _limiter = RateLimiter(
            min_delay=cfg.min_delay,
            max_delay=cfg.max_delay,
            max_per_hour=cfg.max_requests_per_hour,
        )
    return _limiter
