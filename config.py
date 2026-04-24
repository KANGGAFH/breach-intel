"""
config.py — Central configuration loader.
Reads from environment variables (via .env) with sensible defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    # ── Flask ──────────────────────────────────────────────────────────────
    SECRET_KEY: str = os.getenv("FLASK_SECRET_KEY", "dev-secret-change-me")
    PORT: int = int(os.getenv("FLASK_PORT", 5000))
    DEBUG: bool = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    # ── Database ───────────────────────────────────────────────────────────
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/data/breach_intel.db")

    # ── Telegram ───────────────────────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")

    # ── Collector ──────────────────────────────────────────────────────────
    FETCH_INTERVAL_MINUTES: int = int(os.getenv("FETCH_INTERVAL_MINUTES", 30))
    MAX_ARTICLES_PER_SOURCE: int = int(os.getenv("MAX_ARTICLES_PER_SOURCE", 50))

    # ── Model ──────────────────────────────────────────────────────────────
    MODEL_PATH: str = os.getenv("MODEL_PATH", str(BASE_DIR / "data" / "breach_classifier.joblib"))
    CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", 0.65))

    # ── Logging ────────────────────────────────────────────────────────────
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", str(BASE_DIR / "logs" / "breach_intel.log"))

    # ── RSS Feed Sources ───────────────────────────────────────────────────
    RSS_FEEDS: list[dict] = [
        {
            "name": "Krebs on Security",
            "url": "https://krebsonsecurity.com/feed/",
            "reliability": 0.95,
        },
        {
            "name": "The Hacker News",
            "url": "https://feeds.feedburner.com/TheHackersNews",
            "reliability": 0.90,
        },
        {
            "name": "BleepingComputer",
            "url": "https://www.bleepingcomputer.com/feed/",
            "reliability": 0.88,
        },
        {
            "name": "Dark Reading",
            "url": "https://www.darkreading.com/rss.xml",
            "reliability": 0.85,
        },
        {
            "name": "SecurityWeek",
            "url": "https://feeds.feedburner.com/securityweek",
            "reliability": 0.85,
        },
        {
            "name": "Threatpost",
            "url": "https://threatpost.com/feed/",
            "reliability": 0.82,
        },
        {
            "name": "CISA Alerts",
            "url": "https://www.cisa.gov/news.xml",
            "reliability": 0.98,
        },
        {
            "name": "Have I Been Pwned Blog",
            "url": "https://feeds.feedburner.com/HaveIBeenPwnedLatestBreaches",
            "reliability": 0.99,
        },
    ]

    # ── Keyword Engine ─────────────────────────────────────────────────────
    BREACH_KEYWORDS: list[str] = [
        "data breach", "leaked", "exposed", "hacked", "compromised",
        "stolen", "unauthorized access", "ransomware", "exfiltrated",
        "database dump", "credentials stolen", "personal data",
        "sensitive information", "security incident", "cyberattack",
        "data exposure", "records exposed", "breached", "pwned",
        "phishing", "malware", "zero-day", "vulnerability exploited",
    ]

    IRRELEVANT_KEYWORDS: list[str] = [
        "patch tuesday", "security tip", "how to protect", "best practices",
        "security awareness", "training", "webinar", "product launch",
        "acquisition", "partnership", "award", "hiring",
    ]

    # ── Risk Scoring Weights ───────────────────────────────────────────────
    RISK_WEIGHTS: dict = {
        "ai_confidence": 0.40,
        "keyword_score": 0.25,
        "source_reliability": 0.20,
        "recency_score": 0.15,
    }


settings = Config()
