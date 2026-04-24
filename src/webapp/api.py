"""
src/webapp/api.py — REST API Blueprint for external integration.
All endpoints return JSON. Documented with inline docstrings.
"""

from __future__ import annotations

from flask import Blueprint, abort, jsonify, request
from sqlalchemy import desc

from src.processing.database import Article, db
from src.utils.logger import get_logger

logger = get_logger(__name__)

api_bp = Blueprint("api", __name__)


def _paginate(query, page: int = 1, per_page: int = 20):
    """Helper: paginate a SQLAlchemy query."""
    per_page = min(100, max(1, per_page))
    page = max(1, page)
    total = query.count()
    items = query.offset((page - 1) * per_page).limit(per_page).all()
    return {
        "items": [a.to_dict() for a in items],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": max(1, (total + per_page - 1) // per_page),
        },
    }


@api_bp.route("/articles", methods=["GET"])
def list_articles():
    """
    GET /api/v1/articles
    Query params: label, risk_level, page, per_page, q
    """
    label      = request.args.get("label")
    risk_level = request.args.get("risk_level")
    search     = request.args.get("q", "").strip()
    page       = int(request.args.get("page", 1))
    per_page   = int(request.args.get("per_page", 20))

    query = db.session.query(Article).order_by(desc(Article.risk_score))

    if label:
        query = query.filter(Article.label == label)
    if risk_level:
        risk_map = {"CRITICAL": 0.80, "HIGH": 0.60, "MEDIUM": 0.35, "LOW": 0.0}
        hi_map   = {"CRITICAL": 2.0,  "HIGH": 0.80, "MEDIUM": 0.60, "LOW": 0.35}
        lo = risk_map.get(risk_level.upper(), 0)
        hi = hi_map.get(risk_level.upper(), 2.0)
        query = query.filter(Article.risk_score >= lo, Article.risk_score < hi)
    if search:
        query = query.filter(Article.title.ilike(f"%{search}%"))

    return jsonify(_paginate(query, page, per_page))


@api_bp.route("/articles/<int:article_id>", methods=["GET"])
def get_article(article_id: int):
    """GET /api/v1/articles/:id"""
    article = db.session.get(Article, article_id)
    if article is None:
        abort(404)
    return jsonify(article.to_dict())


@api_bp.route("/stats", methods=["GET"])
def get_stats():
    """GET /api/v1/stats — Aggregate counts and risk distribution."""
    total = db.session.query(Article).count()

    by_label = {
        label: db.session.query(Article).filter_by(label=label).count()
        for label in ("real_breach", "suspicious", "irrelevant")
    }

    by_risk = {
        "CRITICAL": db.session.query(Article).filter(Article.risk_score >= 0.80).count(),
        "HIGH":     db.session.query(Article).filter(Article.risk_score >= 0.60, Article.risk_score < 0.80).count(),
        "MEDIUM":   db.session.query(Article).filter(Article.risk_score >= 0.35, Article.risk_score < 0.60).count(),
        "LOW":      db.session.query(Article).filter(Article.risk_score < 0.35).count(),
    }

    recent = (
        db.session.query(Article)
        .order_by(desc(Article.collected_at))
        .limit(5)
        .all()
    )

    return jsonify({
        "total_articles": total,
        "by_label": by_label,
        "by_risk_level": by_risk,
        "alerts_sent": db.session.query(Article).filter_by(alert_sent=True).count(),
        "recent_breaches": [a.to_dict() for a in recent],
    })


@api_bp.route("/health", methods=["GET"])
def health_check():
    """GET /api/v1/health — Simple health probe for uptime monitoring."""
    try:
        db.session.execute(db.select(Article).limit(1))
        db_status = "ok"
    except Exception as e:
        db_status = f"error: {e}"

    return jsonify({
        "status": "ok" if db_status == "ok" else "degraded",
        "database": db_status,
        "version": "1.0.0",
    }), 200 if db_status == "ok" else 503


@api_bp.route("/trigger-run", methods=["POST"])
def trigger_run():
    """
    POST /api/v1/trigger-run
    Manually trigger a collection + classification run.
    Protected by a simple bearer token (set API_SECRET in .env).
    """
    import os
    import threading

    api_secret = os.getenv("API_SECRET", "")
    if api_secret:
        auth = request.headers.get("Authorization", "")
        if auth != f"Bearer {api_secret}":
            return jsonify({"error": "Unauthorized"}), 401

    from config import settings
    from flask import current_app
    from src.processing.pipeline import BreachIntelPipeline

    app = current_app._get_current_object()

    def run_in_thread():
        pipeline = BreachIntelPipeline(settings.RSS_FEEDS)
        pipeline.run(app)

    thread = threading.Thread(target=run_in_thread, daemon=True)
    thread.start()

    return jsonify({"status": "Pipeline run triggered", "thread_started": True}), 202
