"""Proxy manager for rotating proxies."""

import random
from typing import Optional

from loguru import logger


class ProxyManager:
    """Manages a pool of proxies."""

    def __init__(self, proxies: list[str] | None = None):
        self.proxies = proxies or []
        self.current_index = 0
        self.failed_proxies: set[str] = set()

    def is_enabled(self) -> bool:
        """Check if proxy rotation is enabled."""
        return len(self.proxies) > 0

    def get_proxy(self) -> Optional[str]:
        """Get the next proxy from the pool."""
        if not self.proxies:
            return None

        # Filter out failed proxies
        available = [p for p in self.proxies if p not in self.failed_proxies]

        if not available:
            logger.warning("All proxies have failed, resetting")
            self.failed_proxies.clear()
            available = self.proxies

        # Rotate through proxies
        proxy = available[self.current_index % len(available)]
        self.current_index = (self.current_index + 1) % len(available)

        return proxy

    def mark_failed(self, proxy: str) -> None:
        """Mark a proxy as failed."""
        self.failed_proxies.add(proxy)
        logger.warning(f"Proxy marked as failed: {proxy}")

    def mark_success(self, proxy: str) -> None:
        """Mark a proxy as successful (remove from failed)."""
        if proxy in self.failed_proxies:
            self.failed_proxies.remove(proxy)

    def get_status(self) -> dict:
        """Get proxy pool status."""
        return {
            "total_proxies": len(self.proxies),
            "available": len(self.proxies) - len(self.failed_proxies),
            "failed": len(self.failed_proxies),
            "current": self.get_proxy(),
        }


# Global proxy manager instance
_manager: Optional[ProxyManager] = None


def get_proxy_manager() -> ProxyManager:
    """Get the global proxy manager instance."""
    global _manager
    if _manager is None:
        from .config import get_config

        cfg = get_config()
        _manager = ProxyManager(cfg.proxies if cfg.use_proxies else [])
    return _manager
