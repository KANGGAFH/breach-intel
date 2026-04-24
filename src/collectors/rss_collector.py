"""
src/collectors/rss_collector.py — Fetches articles from RSS/Atom feeds.
Uses feedparser for robust parsing across feed flavors.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Optional

import feedparser
import requests
from bs4 import BeautifulSoup

from src.collectors.base import BaseCollector, RawArticle
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Max characters of article text to store
MAX_TEXT_LENGTH = 2000
REQUEST_TIMEOUT = 15  # seconds
USER_AGENT = (
    "Mozilla/5.0 (compatible; BreachIntelBot/1.0; "
    "+https://github.com/your-handle/breach-intel)"
)


class RSSCollector(BaseCollector):
    """
    Collects articles from a single RSS/Atom feed URL.
    Instantiate one per source for clear separation of concerns.
    """

    def __init__(self, name: str, url: str, reliability: float = 0.8) -> None:
        self.name = name
        self.url = url
        self.reliability = reliability

    def fetch(self) -> list[RawArticle]:
        logger.info(f"[RSS] Fetching → {self.name} ({self.url})")
        articles: list[RawArticle] = []

        try:
            feed = feedparser.parse(
                self.url,
                request_headers={"User-Agent": USER_AGENT},
            )

            if feed.bozo and not feed.entries:
                logger.warning(f"[RSS] Malformed feed from {self.name}: {feed.bozo_exception}")
                return []

            logger.info(f"[RSS] {self.name}: {len(feed.entries)} entries found")

            for entry in feed.entries:
                article = self._parse_entry(entry)
                if article:
                    articles.append(article)

        except Exception as exc:
            logger.error(f"[RSS] Failed to fetch {self.name}: {exc}")

        return articles

    def _parse_entry(self, entry) -> Optional[RawArticle]:
        """Parse a single feed entry into a RawArticle."""
        try:
            title = entry.get("title", "").strip()
            url = entry.get("link", "").strip()

            if not title or not url:
                return None

            # Extract text from summary/content
            raw_text = self._extract_text(entry)

            # Parse published date
            published_at = self._parse_date(entry)

            return RawArticle(
                title=title,
                url=url,
                source_name=self.name,
                source_reliability=self.reliability,
                raw_text=raw_text,
                published_at=published_at,
            )

        except Exception as exc:
            logger.debug(f"[RSS] Could not parse entry: {exc}")
            return None

    def _extract_text(self, entry) -> str:
        """Extract readable text from feed entry HTML."""
        # Prefer full content over summary
        raw_html = ""
        if hasattr(entry, "content") and entry.content:
            raw_html = entry.content[0].get("value", "")
        elif hasattr(entry, "summary"):
            raw_html = entry.summary or ""
        elif hasattr(entry, "description"):
            raw_html = entry.description or ""

        if raw_html:
            soup = BeautifulSoup(raw_html, "lxml")
            text = soup.get_text(separator=" ", strip=True)
        else:
            text = entry.get("title", "")

        return text[:MAX_TEXT_LENGTH]

    @staticmethod
    def _parse_date(entry) -> Optional[datetime]:
        """Try to extract a timezone-aware datetime from feed entry."""
        for attr in ("published", "updated", "created"):
            value = entry.get(attr)
            if value:
                try:
                    dt = parsedate_to_datetime(value)
                    return dt.astimezone(timezone.utc)
                except Exception:
                    pass

        # feedparser also provides *_parsed tuples
        for attr in ("published_parsed", "updated_parsed"):
            parsed = entry.get(attr)
            if parsed:
                try:
                    return datetime(*parsed[:6], tzinfo=timezone.utc)
                except Exception:
                    pass

        return None


class RSSCollectorPool:
    """
    Manages multiple RSSCollector instances.
    add_source() / fetch_all() provide a unified interface.
    """

    def __init__(self) -> None:
        self._collectors: list[RSSCollector] = []

    def add_source(self, name: str, url: str, reliability: float = 0.8) -> "RSSCollectorPool":
        self._collectors.append(RSSCollector(name, url, reliability))
        return self  # fluent API

    def fetch_all(self, delay_between: float = 1.0) -> list[RawArticle]:
        """Fetch from all sources sequentially with a polite delay."""
        all_articles: list[RawArticle] = []

        for collector in self._collectors:
            articles = collector.fetch()
            all_articles.extend(articles)
            time.sleep(delay_between)

        logger.info(f"[Pool] Total raw articles fetched: {len(all_articles)}")
        return all_articles
