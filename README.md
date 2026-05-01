# BreachIntel — Automated Data Breach Intelligence System

> A production-ready threat intelligence pipeline that monitors cybersecurity RSS feeds, classifies potential data breaches using NLP, filters noise with a rule engine, and sends real-time alerts via Telegram.

```
 ██████╗ ██████╗ ███████╗ █████╗  ██████╗██╗  ██╗
 ██╔══██╗██╔══██╗██╔════╝██╔══██╗██╔════╝██║  ██║
 ██████╔╝██████╔╝█████╗  ███████║██║     ███████║
 ██╔══██╗██╔══██╗██╔══╝  ██╔══██║██║     ██╔══██║
 ██████╔╝██║  ██║███████╗██║  ██║╚██████╗██║  ██║
 ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝
 INTEL    Automated Threat Intelligence · v1.0.0
```

---

## Overview

<img width="1920" height="1033" alt="Screenshot 2026-05-01 at 20-15-15 BreachIntel — Threat Intelligence Dashboard" src="https://github.com/user-attachments/assets/d51a0ca0-33ff-4709-92f8-f51e579cc41b" />


BreachIntel is a **mini data engineering + AI + cybersecurity project** designed to demonstrate a production-quality pipeline for automated threat intelligence collection.

It automatically:
1. **Collects** articles from 8 curated cybersecurity RSS feeds (Krebs, BleepingComputer, CISA, etc.)
2. **Cleans** and deduplicates text using a normalization pipeline
3. **Classifies** each article as `real_breach`, `suspicious`, or `irrelevant` using a trained NLP model
4. **Scores** risk using a weighted multi-signal formula (AI + keywords + source reliability + recency)
5. **Alerts** via Telegram for high-risk items
6. **Visualizes** everything on a dark-mode terminal-aesthetic dashboard

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     BreachIntel Pipeline                        │
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │  RSS Feeds   │    │  Text        │    │  Rule Engine     │  │
│  │  (8 sources) │───▶│  Cleaner     │───▶│  Keywords +      │  │
│  │  feedparser  │    │  BS4 + NLTK  │    │  Regex + Blacklist│  │
│  └──────────────┘    └──────────────┘    └────────┬─────────┘  │
│                                                   │            │
│  ┌──────────────┐    ┌──────────────┐    ┌────────▼─────────┐  │
│  │  SQLite DB   │    │  Risk Scorer │    │  AI Classifier   │  │
│  │  (Articles)  │◀───│  Weighted    │◀───│  TF-IDF +        │  │
│  │  SQLAlchemy  │    │  Formula     │    │  LogisticRegr.   │  │
│  └──────┬───────┘    └──────────────┘    └──────────────────┘  │
│         │                                                       │
│  ┌──────▼───────┐    ┌──────────────┐                          │
│  │  Flask API   │    │  Telegram    │                          │
│  │  + Dashboard │    │  Alerter     │                          │
│  │  REST /api/  │    │  (optional)  │                          │
│  └──────────────┘    └──────────────┘                          │
└─────────────────────────────────────────────────────────────────┘
```

### Signal Fusion (Risk Score Formula)
```
Risk Score = (AI_confidence × 0.40)
           + (keyword_score  × 0.25)
           + (source_trust   × 0.20)
           + (recency_score  × 0.15)

Risk Levels:
  CRITICAL  ≥ 0.80
  HIGH      ≥ 0.60
  MEDIUM    ≥ 0.35
  LOW       < 0.35
```

---

## Project Structure

```
breach-intel/
├── config.py                    # Central config (env vars + feed list)
├── run.py                       # Web server entry point
├── requirements.txt
├── .env.example                 # Template for environment variables
├── .gitignore
├── Dockerfile
├── docker-compose.yml
│
├── src/
│   ├── collectors/
│   │   ├── base.py              # Abstract base collector
│   │   └── rss_collector.py     # RSS/Atom feed collector (pool)
│   │
│   ├── processing/
│   │   ├── cleaner.py           # Text normalization + deduplication
│   │   ├── rule_engine.py       # Keyword + regex engine
│   │   ├── database.py          # SQLAlchemy models (Article)
│   │   └── pipeline.py          # Main orchestration pipeline
│   │
│   ├── models/
│   │   ├── classifier.py        # NLP model (TF-IDF + LogReg)
│   │   └── risk_scorer.py       # Multi-signal risk scorer
│   │
│   ├── alerts/
│   │   └── telegram_alert.py    # Telegram Bot alerter
│   │
│   └── webapp/
│       ├── app.py               # Flask app factory
│       ├── routes.py            # Dashboard routes
│       ├── api.py               # REST API blueprint
│       ├── templates/
│       │   ├── index.html       # Main dashboard
│       │   └── detail.html      # Article detail view
│       └── static/
│           ├── css/dashboard.css
│           └── js/dashboard.js
│
├── data/
│   ├── training_data.json       # 50 labeled samples (real_breach/suspicious/irrelevant)
│   └── breach_classifier.joblib # (generated after training)
│
├── scripts/
│   ├── train_model.py           # Train/retrain the classifier
│   └── run_collector.py         # Manual or scheduled pipeline run
│
├── tests/
│   ├── test_cleaner.py
│   ├── test_rule_engine.py
│   ├── test_risk_scorer.py
│   └── test_api.py
│
└── notebooks/
    └── (exploratory analysis — add your own)
```

---

## Quick Start

### 1. Clone & Setup

```bash
git clone https://github.com/your-handle/breach-intel.git
cd breach-intel

python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your settings (Telegram is optional)
```

Key variables:
```env
FLASK_SECRET_KEY=your-random-secret
TELEGRAM_BOT_TOKEN=your-bot-token     # Optional
TELEGRAM_CHAT_ID=your-chat-id         # Optional
```

### 3. Train the Model

```bash
python scripts/train_model.py
```

Expected output:
```
TRAINING COMPLETE
  Samples used     : 50
  CV F1 (weighted) : 0.8821 ± 0.0312
  Test accuracy    : 0.9000
  Model saved to   : data/breach_classifier.joblib
```

### 4. Run the Dashboard

```bash
python run.py
# Open http://localhost:5000
```

### 5. Run a Collection Scan

```bash
# One-shot run
python scripts/run_collector.py

# Scheduled (every 30 minutes)
python scripts/run_collector.py --schedule
```

---

## Docker Deployment

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f web
docker-compose logs -f collector

# Stop
docker-compose down
```

---

## API Reference

All endpoints return JSON. Base path: `/api/v1/`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/health` | Health check |
| GET | `/api/v1/stats` | Aggregate statistics |
| GET | `/api/v1/articles` | List articles (paginated) |
| GET | `/api/v1/articles/:id` | Get single article |
| POST | `/api/v1/trigger-run` | Trigger manual scan |

### Query Parameters (`/api/v1/articles`)

| Param | Values | Description |
|-------|--------|-------------|
| `label` | `real_breach`, `suspicious`, `irrelevant` | Filter by classification |
| `risk_level` | `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` | Filter by risk tier |
| `q` | string | Full-text search in title |
| `page` | integer | Page number (default: 1) |
| `per_page` | integer | Results per page (max: 100) |

### Example API Calls

```bash
# Get all critical breaches
curl http://localhost:5000/api/v1/articles?risk_level=CRITICAL

# Search for ransomware
curl http://localhost:5000/api/v1/articles?q=ransomware

# Get stats
curl http://localhost:5000/api/v1/stats

# Trigger a scan (with API secret)
curl -X POST http://localhost:5000/api/v1/trigger-run \
  -H "Authorization: Bearer your-api-secret"
```

---

## Telegram Bot Setup

1. Message [@BotFather](https://t.me/botfather) → `/newbot` → copy the token
2. Get your chat ID by messaging [@userinfobot](https://t.me/userinfobot)
3. Set in `.env`:
   ```env
   TELEGRAM_BOT_TOKEN=1234567890:ABCdef...
   TELEGRAM_CHAT_ID=987654321
   ```
4. Test the connection:
   ```bash
   python -c "
   from src.alerts.telegram_alert import TelegramAlerter
   TelegramAlerter().test_connection()
   "
   ```

Alert format:
```
🚨 BREACH ALERT — CRITICAL
━━━━━━━━━━━━━━━━━━━━━━
📌 Title: Major Bank Data Breach Exposes 10M Records
📝 Summary: Customer names, emails and encrypted...
🏷️ Classification: Real Breach
📊 Risk Score: ████████░░ 82%
📰 Source: Krebs on Security
🕐 Published: 2024-03-15 14:32 UTC
🔗 Read Full Article
```

---

## Running Tests

```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=src --cov-report=term-missing

# Single module
pytest tests/test_rule_engine.py -v
```

---

## Expanding the Dataset

The default `data/training_data.json` contains 50 labeled samples. For better accuracy:

1. **Manual labeling**: Add articles to `data/training_data.json` in the format:
   ```json
   {"text": "Article title + content...", "label": "real_breach"}
   ```
   Labels: `real_breach` | `suspicious` | `irrelevant`

2. **Bulk sources**:
   - [CISA Known Exploited Vulnerabilities](https://www.cisa.gov/known-exploited-vulnerabilities-catalog)
   - [HaveIBeenPwned Breach List](https://haveibeenpwned.com/PwnedWebsites)
   - [Verizon DBIR Dataset](https://www.verizon.com/business/resources/reports/dbir/)

3. **Retrain**:
   ```bash
   python scripts/train_model.py --data data/training_data.json
   ```

### Upgrading to a Transformer Model

Replace the TF-IDF pipeline in `src/models/classifier.py` with:

```python
from transformers import pipeline

clf = pipeline(
    "text-classification",
    model="jackaduma/SecBERT",  # Security-domain BERT
    truncation=True,
    max_length=512,
)
```

Note: Requires `transformers` and `torch` in requirements.txt. Significantly slower but more accurate on domain-specific language.

---

## Adding New Data Sources

Implement `BaseCollector` in a new file under `src/collectors/`:

```python
from src.collectors.base import BaseCollector, RawArticle

class MyCustomCollector(BaseCollector):
    name = "my_source"
    reliability = 0.85

    def fetch(self) -> list[RawArticle]:
        # Your collection logic here
        return [RawArticle(title=..., url=..., ...)]
```

Then register it in `config.py`:
```python
RSS_FEEDS = [
    ...,
    {"name": "My Source", "url": "https://mysource.com/feed", "reliability": 0.85},
]
```

---

## Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `FLASK_SECRET_KEY` | `dev-secret` | Flask session secret |
| `FLASK_PORT` | `5000` | Web server port |
| `FLASK_DEBUG` | `false` | Enable debug mode |
| `DATABASE_URL` | `sqlite:///data/breach_intel.db` | Database connection string |
| `TELEGRAM_BOT_TOKEN` | — | Telegram bot token |
| `TELEGRAM_CHAT_ID` | — | Telegram chat/channel ID |
| `FETCH_INTERVAL_MINUTES` | `30` | Collector schedule interval |
| `MAX_ARTICLES_PER_SOURCE` | `50` | Max articles per feed per run |
| `MODEL_PATH` | `data/breach_classifier.joblib` | Path to trained model |
| `CONFIDENCE_THRESHOLD` | `0.65` | Min AI confidence to trust prediction |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `LOG_FILE` | `logs/breach_intel.log` | Log file path |
| `API_SECRET` | — | Bearer token for `/trigger-run` endpoint |

---

## Future Improvements

- [ ] **PostgreSQL support** — swap SQLite for production Postgres
- [ ] **MITRE ATT&CK tagging** — auto-tag tactics/techniques from article content
- [ ] **CVE extraction** — regex + NVD API lookup for mentioned CVEs
- [ ] **Twitter/X monitoring** — via Twitter API v2 (requires account)
- [ ] **Shodan integration** — cross-reference exposed IP/domains
- [ ] **Email digest** — daily summary email via SendGrid/SMTP
- [ ] **Slack alerts** — alternative to Telegram
- [ ] **SecBERT model** — replace TF-IDF with domain-specific transformer
- [ ] **Threat actor tracking** — entity extraction for APT group names
- [ ] **Geographic heatmap** — D3.js map of breach origins
- [ ] **Prometheus metrics** — expose `/metrics` for Grafana monitoring

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| Web Framework | Flask 3.0 + SQLAlchemy |
| Database | SQLite (dev) / PostgreSQL (prod) |
| NLP Model | TF-IDF + Logistic Regression (scikit-learn) |
| Feed Collection | feedparser + requests + BeautifulSoup4 |
| Data Processing | pandas + numpy |
| Alerts | Telegram Bot API |
| Containerization | Docker + docker-compose |
| Testing | pytest + pytest-cov |
| Logging | colorlog + RotatingFileHandler |

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feat/your-feature`
3. Run tests: `pytest tests/ -v`
4. Submit a pull request

---

*Built as a portfolio project demonstrating the intersection of data engineering, NLP, and cybersecurity operations.*
