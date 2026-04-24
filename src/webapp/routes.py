"""
src/webapp/routes.py — Dashboard HTML routes (Blueprint).
"""

from __future__ import annotations

from flask import Blueprint, render_template, request
from sqlalchemy import desc, or_

from src.processing.database import Article, db

dashboard_bp = Blueprint("dashboard", __name__)

PAGE_SIZE = 20


@dashboard_bp.route("/")
def index():
    """Main dashboard — list of detected breaches with filters."""

    label_filter = request.args.get("label", "")
    risk_filter = request.args.get("risk", "")
    search_query = request.args.get("q", "").strip()
    page = max(1, int(request.args.get("page", 1)))

    query = db.session.query(Article).order_by(desc(Article.collected_at))

    if label_filter and label_filter in {"real_breach", "suspicious", "irrelevant"}:
        query = query.filter(Article.label == label_filter)

    if risk_filter:
        risk_map = {"critical": 0.80, "high": 0.60, "medium": 0.35}
        hi_map   = {"critical": 1.01, "high": 0.80, "medium": 0.60}
        if risk_filter.lower() in risk_map:
            lo = risk_map[risk_filter.lower()]
            hi = hi_map[risk_filter.lower()]
            query = query.filter(
                Article.risk_score >= lo,
                Article.risk_score < hi,
            )

    if search_query:
        like = f"%{search_query}%"
        query = query.filter(
            or_(
                Article.title.ilike(like),
                Article.clean_text.ilike(like),
                Article.source_name.ilike(like),
            )
        )

    total = query.count()
    articles = query.offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE).all()
    total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    stats = _get_stats()

    return render_template(
        "index.html",
        articles=articles,
        stats=stats,
        page=page,
        total_pages=total_pages,
        total=total,
        label_filter=label_filter,
        risk_filter=risk_filter,
        search_query=search_query,
    )


@dashboard_bp.route("/article/<int:article_id>")
def article_detail(article_id: int):
    """Detailed view of a single article."""
    article = db.session.get(Article, article_id)
    if article is None:
        from flask import abort
        abort(404)
    return render_template("detail.html", article=article)


def _get_stats() -> dict:
    """Aggregate stats for dashboard header cards."""
    total      = db.session.query(Article).count()
    breaches   = db.session.query(Article).filter_by(label="real_breach").count()
    suspicious = db.session.query(Article).filter_by(label="suspicious").count()
    alerts_sent= db.session.query(Article).filter_by(alert_sent=True).count()
    critical   = db.session.query(Article).filter(Article.risk_score >= 0.80).count()
    return {
        "total": total,
        "breaches": breaches,
        "suspicious": suspicious,
        "alerts_sent": alerts_sent,
        "critical": critical,
    }
