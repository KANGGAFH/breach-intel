"""
tests/test_risk_scorer.py — Unit tests for the risk scoring module.
"""

import pytest
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.models.risk_scorer import RiskScorer


class TestRiskScorer:
    def setup_method(self):
        self.scorer = RiskScorer()
        self.now = datetime.now(timezone.utc)

    def test_real_breach_high_confidence_gives_high_score(self):
        result = self.scorer.compute(
            ai_label="real_breach",
            ai_confidence=0.95,
            keyword_score=0.85,
            source_reliability=0.95,
            published_at=self.now,
        )
        assert result.score >= 0.70
        assert result.risk_level in ("CRITICAL", "HIGH")

    def test_irrelevant_label_low_score(self):
        result = self.scorer.compute(
            ai_label="irrelevant",
            ai_confidence=0.90,
            keyword_score=0.10,
            source_reliability=0.85,
            published_at=self.now,
        )
        assert result.score <= 0.35

    def test_suspicious_label_medium_score(self):
        result = self.scorer.compute(
            ai_label="suspicious",
            ai_confidence=0.75,
            keyword_score=0.55,
            source_reliability=0.80,
            published_at=self.now,
        )
        assert 0.20 <= result.score <= 0.75

    def test_score_clamped_between_0_and_1(self):
        result = self.scorer.compute(
            ai_label="real_breach",
            ai_confidence=1.5,   # intentionally over 1
            keyword_score=1.5,
            source_reliability=1.5,
            published_at=self.now,
        )
        assert 0.0 <= result.score <= 1.0

    def test_old_article_gets_lower_recency_score(self):
        old_date = self.now - timedelta(days=30)
        recent_date = self.now - timedelta(hours=1)

        old_result = self.scorer.compute(
            ai_label="real_breach", ai_confidence=0.85,
            keyword_score=0.70, source_reliability=0.90,
            published_at=old_date,
        )
        new_result = self.scorer.compute(
            ai_label="real_breach", ai_confidence=0.85,
            keyword_score=0.70, source_reliability=0.90,
            published_at=recent_date,
        )
        assert new_result.score > old_result.score

    def test_none_published_at_returns_neutral(self):
        result = self.scorer.compute(
            ai_label="suspicious",
            ai_confidence=0.60,
            keyword_score=0.40,
            source_reliability=0.75,
            published_at=None,
        )
        assert result.score is not None
        assert isinstance(result.risk_level, str)

    def test_risk_level_classification(self):
        from src.models.risk_scorer import RiskScorer, RISK_THRESHOLDS
        scorer = RiskScorer()

        # CRITICAL threshold
        r = scorer._classify(0.85)
        assert r == "CRITICAL"

        # HIGH threshold
        r = scorer._classify(0.65)
        assert r == "HIGH"

        # MEDIUM
        r = scorer._classify(0.45)
        assert r == "MEDIUM"

        # LOW
        r = scorer._classify(0.20)
        assert r == "LOW"

    def test_breakdown_contains_all_components(self):
        result = self.scorer.compute(
            ai_label="real_breach",
            ai_confidence=0.80,
            keyword_score=0.60,
            source_reliability=0.90,
            published_at=self.now,
        )
        assert "ai_component" in result.breakdown
        assert "kw_component" in result.breakdown
        assert "src_component" in result.breakdown
        assert "recency_component" in result.breakdown
