"""User agent rotation for anti-ban protection."""

import random
from typing import Optional

DEFAULT_USER_AGENTS = [
    "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 12; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 10; SM-A515F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
]


class UserAgentRotator:
    """Rotates user agents to mimic different browsers."""

    def __init__(self, user_agents: list[str] | None = None):
        self.user_agents = user_agents or DEFAULT_USER_AGENTS

    def get(self) -> str:
        """Get a random user agent."""
        return random.choice(self.user_agents)

    def get_headers(self) -> dict:
        """Get headers with a random user agent."""
        return {
            "User-Agent": self.get(),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }


# Global rotator instance
_rotator: Optional[UserAgentRotator] = None


def get_user_agent_rotator() -> UserAgentRotator:
    """Get the global user agent rotator instance."""
    global _rotator
    if _rotator is None:
        from .config import get_config

        cfg = get_config()
        if cfg.rotate_user_agent and cfg.user_agents:
            _rotator = UserAgentRotator(cfg.user_agents)
        else:
            _rotator = UserAgentRotator()
    return _rotator
