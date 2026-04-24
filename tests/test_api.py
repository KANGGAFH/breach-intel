"""
tests/test_api.py — Integration tests for the Flask REST API.
Uses an in-memory SQLite database for test isolation.
"""

import json
import pytest
import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def app():
    """Create a test Flask app with in-memory SQLite."""
    from src.webapp.app import create_app

    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    }
    application = create_app(config=test_config)
    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def sample_articles(app):
    """Seed the test DB with sample articles."""
    from src.processing.database import Article, db

    with app.app_context():
        articles = [
            Article(
                guid="guid001",
                title="Major Bank Data Breach Exposes 10M Records",
                url="https://example.com/breach1",
                source_name="Krebs on Security",
                source_reliability=0.95,
                clean_text="Bank suffered data breach exposing 10 million customer records.",
                label="real_breach",
                ai_confidence=0.92,
                keyword_score=0.85,
                risk_score=0.88,
                alert_sent=True,
                published_at=datetime.now(timezone.utc),
                collected_at=datetime.now(timezone.utc),
            ),
            Article(
                guid="guid002",
                title="Suspicious Activity Detected on Cloud Platform",
                url="https://example.com/suspicious1",
                source_name="BleepingComputer",
                source_reliability=0.88,
                clean_text="Anomalous activity detected on cloud platform. Investigation ongoing.",
                label="suspicious",
                ai_confidence=0.72,
                keyword_score=0.45,
                risk_score=0.55,
                alert_sent=False,
                published_at=datetime.now(timezone.utc),
                collected_at=datetime.now(timezone.utc),
            ),
            Article(
                guid="guid003",
                title="Patch Tuesday: Microsoft Fixes 78 Vulnerabilities",
                url="https://example.com/patch1",
                source_name="SecurityWeek",
                source_reliability=0.85,
                clean_text="Microsoft released monthly security updates fixing 78 vulnerabilities.",
                label="irrelevant",
                ai_confidence=0.88,
                keyword_score=0.10,
                risk_score=0.12,
                alert_sent=False,
                published_at=datetime.now(timezone.utc),
                collected_at=datetime.now(timezone.utc),
            ),
        ]
        db.session.add_all(articles)
        db.session.commit()


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200

    def test_health_response_structure(self, client):
        data = client.get("/api/v1/health").get_json()
        assert "status" in data
        assert "database" in data
        assert "version" in data


class TestArticlesEndpoint:
    def test_list_articles_empty(self, client, app):
        resp = client.get("/api/v1/articles")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "items" in data
        assert "pagination" in data

    def test_list_articles_with_data(self, client, app, sample_articles):
        resp = client.get("/api/v1/articles")
        data = resp.get_json()
        assert data["pagination"]["total"] == 3

    def test_filter_by_label(self, client, app, sample_articles):
        resp = client.get("/api/v1/articles?label=real_breach")
        data = resp.get_json()
        assert data["pagination"]["total"] == 1
        assert data["items"][0]["label"] == "real_breach"

    def test_filter_by_risk_level(self, client, app, sample_articles):
        resp = client.get("/api/v1/articles?risk_level=CRITICAL")
        data = resp.get_json()
        for item in data["items"]:
            assert item["risk_score"] >= 0.80

    def test_search_by_title(self, client, app, sample_articles):
        resp = client.get("/api/v1/articles?q=Bank")
        data = resp.get_json()
        assert data["pagination"]["total"] >= 1
        assert "Bank" in data["items"][0]["title"]

    def test_get_article_by_id(self, client, app, sample_articles):
        resp = client.get("/api/v1/articles/1")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "title" in data
        assert "risk_score" in data

    def test_get_nonexistent_article(self, client):
        resp = client.get("/api/v1/articles/99999")
        assert resp.status_code == 404


class TestStatsEndpoint:
    def test_stats_structure(self, client, app, sample_articles):
        resp = client.get("/api/v1/stats")
        assert resp.status_code == 200
        data = resp.get_json()
        assert "total_articles" in data
        assert "by_label" in data
        assert "by_risk_level" in data
        assert "alerts_sent" in data

    def test_stats_counts_accurate(self, client, app, sample_articles):
        data = client.get("/api/v1/stats").get_json()
        assert data["total_articles"] == 3
        assert data["by_label"]["real_breach"] == 1
        assert data["by_label"]["suspicious"] == 1
        assert data["by_label"]["irrelevant"] == 1
        assert data["alerts_sent"] == 1


class TestDashboard:
    def test_index_returns_200(self, client, app):
        resp = client.get("/")
        assert resp.status_code == 200

    def test_index_with_label_filter(self, client, app, sample_articles):
        resp = client.get("/?label=real_breach")
        assert resp.status_code == 200

    def test_index_with_search(self, client, app, sample_articles):
        resp = client.get("/?q=breach")
        assert resp.status_code == 200

    def test_article_detail(self, client, app, sample_articles):
        resp = client.get("/article/1")
        assert resp.status_code == 200

    def test_article_detail_404(self, client, app):
        resp = client.get("/article/99999")
        assert resp.status_code == 404
