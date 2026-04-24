"""
tests/test_cleaner.py — Unit tests for the text cleaning pipeline.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.processing.cleaner import DeduplicationCache, TextCleaner


class TestTextCleaner:
    def test_strip_html(self):
        raw = "<p>Hello <strong>World</strong></p>"
        result = TextCleaner.strip_html(raw)
        assert "Hello" in result
        assert "World" in result
        assert "<p>" not in result
        assert "<strong>" not in result

    def test_remove_urls(self):
        text = "Visit https://example.com for more info http://test.org/page"
        result = TextCleaner.remove_urls(text)
        assert "https://" not in result
        assert "example.com" not in result
        assert "for more info" in result

    def test_to_lowercase(self):
        assert TextCleaner.to_lowercase("Hello WORLD") == "hello world"

    def test_remove_extra_whitespace(self):
        text = "  too   many    spaces  "
        result = TextCleaner.remove_extra_whitespace(text)
        assert result == "too many spaces"

    def test_clean_full_pipeline(self):
        raw = "<p>Data BREACH exposes https://hacked.com 500M records</p>"
        result = TextCleaner.clean(raw)
        assert "<p>" not in result
        assert "https://" not in result
        assert "data breach" in result.lower()

    def test_clean_empty_string(self):
        assert TextCleaner.clean("") == ""
        assert TextCleaner.clean(None) == ""  # type: ignore

    def test_for_model_removes_stopwords(self):
        text = "a data breach was the cause of this incident"
        result = TextCleaner.for_model(text)
        assert " a " not in f" {result} "
        assert " the " not in f" {result} "
        assert "data" in result
        assert "breach" in result

    def test_normalize_unicode(self):
        text = "caf\u00e9 na\u00efve r\u00e9sum\u00e9"
        result = TextCleaner.normalize_unicode(text)
        assert isinstance(result, str)


class TestDeduplicationCache:
    def test_new_guid_not_duplicate(self):
        cache = DeduplicationCache()
        assert cache.is_duplicate("abc123") is False

    def test_same_guid_is_duplicate(self):
        cache = DeduplicationCache()
        cache.is_duplicate("abc123")
        assert cache.is_duplicate("abc123") is True

    def test_preload(self):
        cache = DeduplicationCache()
        cache.preload(["guid1", "guid2", "guid3"])
        assert cache.is_duplicate("guid1") is True
        assert cache.is_duplicate("guid2") is True
        assert cache.is_duplicate("new_guid") is False

    def test_size(self):
        cache = DeduplicationCache()
        cache.preload(["a", "b", "c"])
        assert cache.size() == 3
        cache.is_duplicate("d")
        assert cache.size() == 4
