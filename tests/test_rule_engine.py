"""
tests/test_rule_engine.py — Unit tests for the keyword + regex rule engine.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.processing.rule_engine import RuleEngine


class TestRuleEngine:
    def setup_method(self):
        self.engine = RuleEngine()

    def test_high_breach_keywords_score_high(self):
        text = "massive data breach exposes 500 million user records. database dump available."
        result = self.engine.analyze(text)
        assert result.keyword_score >= 0.25
        assert len(result.matched_high_keywords) > 0
        assert result.contains_db_pattern is True

    def test_irrelevant_text_scores_low(self):
        text = "company wins cybersecurity award at annual conference for best practices"
        result = self.engine.analyze(text)
        assert result.keyword_score < 0.5

    def test_noise_detection(self):
        text = "how to protect your organization from threats best practices guide webinar"
        result = self.engine.analyze(text)
        # Text with only noise/whitelist terms should be flagged or low score
        assert result.is_noise is True or result.keyword_score < 0.3

    def test_email_pattern_detection(self):
        text = "leaked database contains user@example.com and admin@company.org credentials"
        result = self.engine.analyze(text)
        assert result.contains_email_pattern is True

    def test_database_pattern_detection(self):
        text = "threat actor published a sql dump with 10 million records exposed"
        result = self.engine.analyze(text)
        assert result.contains_db_pattern is True

    def test_volume_indicator_boosts_score(self):
        text = "200 million users affected by data breach"
        result = self.engine.analyze(text)
        assert result.keyword_score > 0

    def test_ransomware_pattern_detected(self):
        text = "lockbit ransomware group threatens to release encrypted files unless ransom paid"
        result = self.engine.analyze(text)
        assert "ransomware_pattern" in result.matched_regex

    def test_empty_text_returns_zero(self):
        result = self.engine.analyze("")
        assert result.keyword_score == 0.0
        assert result.contains_email_pattern is False
        assert result.is_noise is False

    def test_score_clamped_to_unit(self):
        # Pile on many breach keywords — score should never exceed 1.0
        text = (
            "data breach data leak exposed compromised unauthorized access "
            "hacked cyberattack ransomware exfiltrated credentials stolen "
            "database dump records exposed pwned security breach"
        )
        result = self.engine.analyze(text)
        assert 0.0 <= result.keyword_score <= 1.0
