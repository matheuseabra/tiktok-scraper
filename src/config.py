"""Configuration loader for TikTok scraper."""

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class ScraperConfig(BaseModel):
    """Main scraper configuration."""

    extraction_method: str = "yt-dlp"
    min_delay: int = 60
    max_delay: int = 120
    max_requests_per_hour: int = 50
    use_proxies: bool = False
    proxies: list[str] = Field(default_factory=list)

    use_sacrificial_account: bool = False
    account_email: str = ""
    account_password: str = ""

    use_marketing_api: bool = False
    marketing_api_token: str = ""

    rotate_user_agent: bool = True
    user_agents: list[str] = Field(default_factory=list)

    initial_backoff: int = 30
    max_backoff: int = 300
    backoff_multiplier: int = 2
    max_retries: int = 3

    output_format: str = "json"
    output_dir: str = "./output"

    log_level: str = "INFO"
    log_file: str = "./scraper.log"


def load_config(config_path: str | None = None) -> ScraperConfig:
    """Load configuration from YAML file."""
    if config_path is None:
        config_path = os.getenv(
            "TIKTOK_SCRAPER_CONFIG",
            str(Path(__file__).parent.parent / "config" / "config.yaml"),
        )

    config_file = Path(config_path)

    if not config_file.exists():
        # Return defaults if no config file
        return ScraperConfig()

    with open(config_file) as f:
        data = yaml.safe_load(f) or {}

    return ScraperConfig(**data)


# Global config instance
_config: ScraperConfig | None = None


def get_config() -> ScraperConfig:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = load_config()
    return _config
