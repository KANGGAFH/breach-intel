"""
src/processing/cleaner.py — Text normalization and cleaning pipeline.
Strips HTML, normalises whitespace, removes stopwords, deduplicates.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Optional

from bs4 import BeautifulSoup

from src.utils.logger import get_logger

logger = get_logger(__name__)

# ── Regex Patterns ─────────────────────────────────────────────────────────────
_RE_URL = re.compile(r"https?://\S+", re.IGNORECASE)
_RE_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b", re.IGNORECASE)
_RE_WHITESPACE = re.compile(r"\s+")
_RE_NON_ASCII = re.compile(r"[^\x00-\x7F]+")

# Basic English stopwords (no NLTK dependency for speed)
_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "has", "he", "in", "is", "it", "its", "of", "on", "or", "that",
        "the", "to", "was", "were", "will", "with", "this", "they", "their",
        "said", "have", "had", "but", "not", "also", "been", "which", "more",
        "about", "than", "can", "we", "our", "your", "who", "what", "when",
        "up", "out", "if", "so", "do", "did", "just", "into", "over", "after",
    }
)


class TextCleaner:
    """
    Stateless text cleaning utility.
    All methods are pure functions grouped for namespace convenience.
    """

    @staticmethod
    def strip_html(text: str) -> str:
        """Remove HTML tags and decode entities."""
        if not text:
            return ""
        soup = BeautifulSoup(text, "lxml")
        return soup.get_text(separator=" ")

    @staticmethod
    def normalize_unicode(text: str) -> str:
        """Normalize unicode characters to their closest ASCII equivalent."""
        return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")

    @staticmethod
    def remove_urls(text: str) -> str:
        return _RE_URL.sub(" ", text)

    @staticmethod
    def remove_extra_whitespace(text: str) -> str:
        return _RE_WHITESPACE.sub(" ", text).strip()

    @staticmethod
    def to_lowercase(text: str) -> str:
        return text.lower()

    @classmethod
    def clean(cls, raw: str) -> str:
        """
        Full cleaning pipeline:
        HTML → unicode → lowercase → remove URLs → normalise whitespace.
        Preserves email patterns for downstream regex detection.
        """
        if not raw:
            return ""
        text = cls.strip_html(raw)
        text = cls.normalize_unicode(text)
        text = cls.to_lowercase(text)
        text = cls.remove_urls(text)
        text = cls.remove_extra_whitespace(text)
        return text

    @classmethod
    def for_model(cls, raw: str) -> str:
        """
        Aggressive cleaning for ML feature extraction.
        Removes stopwords to reduce noise.
        """
        text = cls.clean(raw)
        tokens = [t for t in text.split() if t not in _STOPWORDS and len(t) > 2]
        return " ".join(tokens)


class DeduplicationCache:
    """
    In-memory set of seen GUIDs.
    Used to skip articles already stored in the DB during a collection run.
    """

    def __init__(self) -> None:
        self._seen: set[str] = set()

    def is_duplicate(self, guid: str) -> bool:
        if guid in self._seen:
            return True
        self._seen.add(guid)
        return False

    def preload(self, guids: list[str]) -> None:
        """Pre-populate from existing DB records."""
        self._seen.update(guids)

    def size(self) -> int:
        return len(self._seen)
