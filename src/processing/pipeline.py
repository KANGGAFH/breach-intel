"""
src/processing/pipeline.py — Main orchestration pipeline.
Connects collectors → cleaner → rule engine → AI classifier → risk scorer → DB → alerts.
"""

from __future__ import annotations

from datetime import datetime, timezone

from src.alerts.telegram_alert import get_alerter
from src.collectors.base import RawArticle
from src.collectors.rss_collector import RSSCollectorPool
from src.models.classifier import get_classifier
from src.models.risk_scorer import RiskScorer
from src.processing.cleaner import DeduplicationCache, TextCleaner
from src.processing.database import Article, db
from src.processing.rule_engine import RuleEngine
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Minimum risk score to trigger an alert
ALERT_THRESHOLD = 0.60
# Labels that can trigger alerts
ALERT_LABELS = {"real_breach", "suspicious"}


class BreachIntelPipeline:
    """
    End-to-end pipeline:
    1. Fetch from all RSS sources
    2. Clean + deduplicate
    3. Apply rule engine
    4. Run AI classifier
    5. Compute risk score
    6. Persist to database
    7. Send alerts for high-risk items
    """

    def __init__(self, sources: list[dict]) -> None:
        self.cleaner = TextCleaner()
        self.rule_engine = RuleEngine()
        self.risk_scorer = RiskScorer()
        self.dedup_cache = DeduplicationCache()

        # Build collector pool from config
        self.pool = RSSCollectorPool()
        for source in sources:
            self.pool.add_source(
                name=source["name"],
                url=source["url"],
                reliability=source.get("reliability", 0.8),
            )

    def run(self, flask_app) -> dict:
        """
        Execute the full pipeline within a Flask app context.
        Returns a summary dict of what was processed.
        """
        with flask_app.app_context():
            return self._run_pipeline()

    def _run_pipeline(self) -> dict:
        start_time = datetime.now(timezone.utc)
        logger.info("=" * 60)
        logger.info("[Pipeline] Starting breach intelligence collection run")
        logger.info("=" * 60)

        # ── Step 1: Pre-load existing GUIDs to skip duplicates ────────────
        existing_guids = [row[0] for row in db.session.query(Article.guid).all()]
        self.dedup_cache.preload(existing_guids)
        logger.info(f"[Pipeline] Pre-loaded {len(existing_guids)} known GUIDs")

        # ── Step 2: Fetch raw articles ────────────────────────────────────
        raw_articles = self.pool.fetch_all(delay_between=1.0)
        logger.info(f"[Pipeline] Fetched {len(raw_articles)} raw articles")

        # ── Step 3: Process each article ──────────────────────────────────
        stats = {
            "fetched": len(raw_articles),
            "new": 0,
            "duplicates": 0,
            "real_breach": 0,
            "suspicious": 0,
            "irrelevant": 0,
            "alerts_sent": 0,
            "errors": 0,
        }

        classifier = get_classifier()
        alerter = get_alerter()

        for raw in raw_articles:
            try:
                result = self._process_article(raw, classifier, alerter)
                if result == "duplicate":
                    stats["duplicates"] += 1
                elif result:
                    stats["new"] += 1
                    stats[result] = stats.get(result, 0) + 1
                    if result in ALERT_LABELS:
                        stats["alerts_sent"] += 1
            except Exception as exc:
                logger.error(f"[Pipeline] Error processing '{raw.title[:60]}': {exc}")
                stats["errors"] += 1

        elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
        stats["elapsed_seconds"] = round(elapsed, 2)

        logger.info(
            f"[Pipeline] Run complete in {elapsed:.1f}s | "
            f"New: {stats['new']} | Dupes: {stats['duplicates']} | "
            f"Breaches: {stats['real_breach']} | Alerts: {stats['alerts_sent']}"
        )

        return stats

    def _process_article(
        self,
        raw: RawArticle,
        classifier,
        alerter,
    ) -> str | None:
        """
        Process a single raw article through the full pipeline.
        Returns the article's label, "duplicate", or None on skip.
        """

        # ── Deduplication ──────────────────────────────────────────────────
        guid = Article.make_guid(raw.url, raw.title)
        if self.dedup_cache.is_duplicate(guid):
            return "duplicate"

        # ── Clean text ─────────────────────────────────────────────────────
        combined_raw = f"{raw.title} {raw.raw_text}"
        clean_text = self.cleaner.clean(combined_raw)
        model_text = self.cleaner.for_model(combined_raw)

        # ── Rule engine ────────────────────────────────────────────────────
        rule_result = self.rule_engine.analyze(clean_text)

        # Hard skip obvious noise
        if rule_result.is_noise and len(clean_text) < 100:
            logger.debug(f"[Pipeline] Skipped noise: {raw.title[:60]}")
            return "irrelevant"

        # ── AI classification ──────────────────────────────────────────────
        if classifier.is_ready:
            prediction = classifier.predict(model_text)
            ai_label = prediction["label"]
            ai_confidence = prediction["confidence"]
        else:
            # Fallback: use keyword score heuristic
            ai_label, ai_confidence = self._heuristic_label(rule_result.keyword_score)

        # ── Risk scoring ───────────────────────────────────────────────────
        risk = self.risk_scorer.compute(
            ai_label=ai_label,
            ai_confidence=ai_confidence,
            keyword_score=rule_result.keyword_score,
            source_reliability=raw.source_reliability,
            published_at=raw.published_at,
        )

        # ── Persist to database ────────────────────────────────────────────
        article = Article(
            guid=guid,
            title=raw.title,
            url=raw.url,
            source_name=raw.source_name,
            source_reliability=raw.source_reliability,
            raw_text=raw.raw_text[:2000] if raw.raw_text else "",
            clean_text=clean_text[:2000],
            published_at=raw.published_at,
            label=ai_label,
            ai_confidence=ai_confidence,
            keyword_score=rule_result.keyword_score,
            risk_score=risk.score,
            contains_email_pattern=rule_result.contains_email_pattern,
            contains_db_pattern=rule_result.contains_db_pattern,
            alert_sent=False,
        )
        db.session.add(article)
        db.session.flush()  # get ID before alert

        # ── Alert ──────────────────────────────────────────────────────────
        should_alert = (
            ai_label in ALERT_LABELS
            and risk.score >= ALERT_THRESHOLD
            and not article.alert_sent
        )

        if should_alert:
            sent = alerter.send_breach_alert(
                title=raw.title,
                summary=clean_text[:500],
                source=raw.source_name,
                url=raw.url,
                risk_level=risk.risk_level,
                risk_score=risk.score,
                label=ai_label,
                published_at=raw.published_at,
            )
            article.alert_sent = sent

        db.session.commit()

        logger.info(
            f"[Pipeline] ✓ [{ai_label.upper()}] score={risk.score:.2f} | "
            f"{raw.source_name} | {raw.title[:70]}"
        )

        return ai_label

    @staticmethod
    def _heuristic_label(keyword_score: float) -> tuple[str, float]:
        """Simple fallback when model is not yet trained."""
        if keyword_score >= 0.6:
            return "real_breach", keyword_score
        elif keyword_score >= 0.3:
            return "suspicious", keyword_score
        else:
            return "irrelevant", 1.0 - keyword_score
