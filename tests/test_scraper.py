"""Tests for TikTok scraper."""

import pytest
from datetime import datetime

from src.models import TikTokPost, ScrapeResult
from src.rate_limiter import RateLimiter
from src.proxy_manager import ProxyManager
from src.user_agent import UserAgentRotator, DEFAULT_USER_AGENTS


class TestModels:
    def test_tiktok_post_creation(self):
        post = TikTokPost(
            id="123456",
            url="https://www.tiktok.com/@test/video/123456",
            username="test",
            description="Test video #fyp",
            create_time=datetime.now(),
            like_count=100,
            view_count=1000,
        )
        assert post.id == "123456"
        assert post.username == "test"
        assert "fyp" in post.hashtags

    def test_tiktok_post_to_dict(self):
        post = TikTokPost(
            id="123456",
            url="https://www.tiktok.com/@test/video/123456",
            username="test",
            description="Test",
            create_time=datetime.now(),
        )
        data = post.to_dict()
        assert data["id"] == "123456"
        assert "create_time" in data


class TestRateLimiter:
    @pytest.mark.asyncio
    async def test_rate_limiter_acquire(self):
        limiter = RateLimiter(min_delay=0, max_delay=0, max_per_hour=10)
        delay = await limiter.acquire("test")
        assert delay == 0  # Should return delay amount

    def test_rate_limiter_status(self):
        limiter = RateLimiter(min_delay=60, max_delay=120, max_per_hour=50)
        status = limiter.get_status("test")
        assert status["max_per_hour"] == 50
        assert status["requests_this_hour"] == 0


class TestProxyManager:
    def test_proxy_manager_disabled(self):
        manager = ProxyManager([])
        assert not manager.is_enabled()
        assert manager.get_proxy() is None

    def test_proxy_manager_enabled(self):
        proxies = ["http://proxy1.com:8080", "http://proxy2.com:8080"]
        manager = ProxyManager(proxies)
        assert manager.is_enabled()
        proxy = manager.get_proxy()
        assert proxy in proxies


class TestUserAgentRotator:
    def test_get_random_ua(self):
        rotator = UserAgentRotator()
        ua = rotator.get()
        assert ua in DEFAULT_USER_AGENTS

    def test_get_headers(self):
        rotator = UserAgentRotator()
        headers = rotator.get_headers()
        assert "User-Agent" in headers
        assert "Accept" in headers
