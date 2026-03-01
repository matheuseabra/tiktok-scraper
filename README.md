# TikTok Agentic Scraper

Automated TikTok scraper with anti-ban protection.

## Setup

```bash
cd tiktok-scraper
pip install -r requirements.txt
cp config/config.example.yaml config/config.yaml
# Edit config.yaml with your settings
python -m src.cli --help
```

## Usage

```bash
# Scrape a single user
python -m src.cli scrape username

# Scrape multiple users from file
python -m src.cli scrape-batch usernames.txt

# Check rate limit status
python -m src.cli status
```

## Configuration

See `config/config.example.yaml` for all options.

## Features

- Proxy rotation
- Rate limiting
- Multiple extraction methods (yt-dlp, direct HTTP)
- Account protection strategies
- Configurable delays and backoff
