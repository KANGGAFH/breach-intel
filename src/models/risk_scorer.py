"""
src/models/risk_scorer.py — Combines AI + rule engine signals into a final risk score.
Produces a 0.0–1.0 score and a CRITICAL/HIGH/MEDIUM/LOW risk level.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from src.utils.logger import get_logger

logger = get_logger(__name__)

# Risk level thresholds
RISK_THRESHOLDS = {
    "CRITICAL": 0.80,
    "HIGH": 0.60,
    "MEDIUM": 0.35,
    "LOW": 0.0,
}

# Scoring weights (must sum to 1.0)
WEIGHTS = {
    "ai_confidence": 0.40,
    "keyword_score": 0.25,
    "source_reliability": 0.20,
    "recency_score": 0.15,
}


@dataclass
class RiskResult:
    score: float          # 0.0 – 1.0
    risk_level: str       # CRITICAL | HIGH | MEDIUM | LOW
    label: str            # real_breach | suspicious | irrelevant
    breakdown: dict       # component scores for transparency


class RiskScorer:
    """
    Fuses multiple signals into a single normalized risk score.
    All inputs are optional — missing signals default to neutral (0.5).
    """

    def compute(
        self,
        ai_label: str,
        ai_confidence: float,
        keyword_score: float,
        source_reliability: float,
        published_at: datetime | None = None,
    ) -> RiskResult:

        # ── Component 1: AI confidence (adjusted by label) ────────────────
        label_multiplier = {
            "real_breach": 1.0,
            "suspicious": 0.55,
            "irrelevant": 0.10,
        }.get(ai_label, 0.5)
        ai_component = ai_confidence * label_multiplier

        # ── Component 2: Keyword score (from rule engine) ─────────────────
        kw_component = min(1.0, keyword_score)

        # ── Component 3: Source reliability ───────────────────────────────
        src_component = min(1.0, max(0.0, source_reliability))

        # ── Component 4: Recency score ────────────────────────────────────
        recency_component = self._recency_score(published_at)

        # ── Weighted sum ───────────────────────────────────────────────────
        score = (
            WEIGHTS["ai_confidence"] * ai_component
            + WEIGHTS["keyword_score"] * kw_component
            + WEIGHTS["source_reliability"] * src_component
            + WEIGHTS["recency_score"] * recency_component
        )
        score = round(min(1.0, max(0.0, score)), 4)

        # Override: irrelevant label hard-caps score
        if ai_label == "irrelevant" and keyword_score < 0.3:
            score = min(score, 0.25)

        risk_level = self._classify(score)

        return RiskResult(
            score=score,
            risk_level=risk_level,
            label=ai_label,
            breakdown={
                "ai_component": round(ai_component, 4),
                "kw_component": round(kw_component, 4),
                "src_component": round(src_component, 4),
                "recency_component": round(recency_component, 4),
                "weights": WEIGHTS,
            },
        )

    @staticmethod
    def _recency_score(published_at: datetime | None) -> float:
        """Newer articles get higher scores. Decays over 7 days."""
        if published_at is None:
            return 0.5  # neutral if unknown

        now = datetime.now(timezone.utc)
        # Ensure tz-aware
        if published_at.tzinfo is None:
            published_at = published_at.replace(tzinfo=timezone.utc)

        age_hours = (now - published_at).total_seconds() / 3600
        if age_hours < 0:
            return 0.5
        elif age_hours <= 6:
            return 1.0
        elif age_hours <= 24:
            return 0.85
        elif age_hours <= 72:
            return 0.65
        elif age_hours <= 168:  # 7 days
            return 0.40
        else:
            return 0.20

    @staticmethod
    def _classify(score: float) -> str:
        for level, threshold in RISK_THRESHOLDS.items():
            if score >= threshold:
                return level
        return "LOW"
