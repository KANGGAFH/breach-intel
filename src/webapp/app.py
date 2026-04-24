"""
src/webapp/app.py — Flask application factory + REST API endpoints.
Dashboard routes and JSON API for external integration.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, jsonify, render_template, request

from src.processing.database import Article, db, init_db
from src.utils.logger import get_logger

logger = get_logger(__name__)

VALID_LABELS = {"real_breach", "suspicious", "irrelevant"}
VALID_RISK_LEVELS = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}


def create_app(config=None) -> Flask:
    """Application factory — creates and configures the Flask app."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )

    # ── Configuration ──────────────────────────────────────────────────────
    db_url = os.getenv("DATABASE_URL", "sqlite:///data/breach_intel.db")

    # SQLite path fix for relative paths
    if db_url.startswith("sqlite:///") and not db_url.startswith("sqlite:////"):
        from pathlib import Path
        project_root = Path(__file__).resolve().parents[2]
        db_path = project_root / db_url.replace("sqlite:///", "")
        db_path.parent.mkdir(parents=True, exist_ok=True)
        db_url = f"sqlite:///{db_path}"

    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret")
    app.config["JSON_SORT_KEYS"] = False

    if config:
        app.config.update(config)

    # ── Extensions ─────────────────────────────────────────────────────────
    db.init_app(app)
    init_db(app)

    # ── Blueprints ─────────────────────────────────────────────────────────
    from src.webapp.routes import dashboard_bp
    from src.webapp.api import api_bp
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")

    logger.info(f"[App] Flask app created | DB: {db_url}")
    return app
