"""
src/processing/database.py — SQLAlchemy models and DB initialization.
Supports SQLite (default) and PostgreSQL via DATABASE_URL env var.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Optional

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)


class Article(db.Model):
    """Represents a collected news article or blog post."""

    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    guid: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    url: Mapped[str] = mapped_column(String(2000), nullable=False)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    source_reliability: Mapped[float] = mapped_column(Float, default=0.5)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    clean_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    collected_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # ── Classification ─────────────────────────────────────────────────────
    label: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True
    )  # "real_breach" | "suspicious" | "irrelevant"
    ai_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    keyword_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # ── Flags ──────────────────────────────────────────────────────────────
    alert_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    contains_email_pattern: Mapped[bool] = mapped_column(Boolean, default=False)
    contains_db_pattern: Mapped[bool] = mapped_column(Boolean, default=False)

    def __repr__(self) -> str:
        return f"<Article id={self.id} label={self.label} source={self.source_name}>"

    @staticmethod
    def make_guid(url: str, title: str) -> str:
        """Deterministic GUID based on URL + title to prevent duplicates."""
        raw = f"{url}|{title}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:32]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "url": self.url,
            "source_name": self.source_name,
            "source_reliability": self.source_reliability,
            "label": self.label,
            "ai_confidence": round(self.ai_confidence or 0, 3),
            "keyword_score": round(self.keyword_score or 0, 3),
            "risk_score": round(self.risk_score or 0, 3),
            "alert_sent": self.alert_sent,
            "contains_email_pattern": self.contains_email_pattern,
            "contains_db_pattern": self.contains_db_pattern,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "collected_at": self.collected_at.isoformat() if self.collected_at else None,
            "clean_text": self.clean_text,
        }


def init_db(app) -> None:
    """Create all tables if they don't exist."""
    with app.app_context():
        db.create_all()
