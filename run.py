#!/usr/bin/env python3
"""
run.py — Main entry point for the BreachIntel web dashboard.
Starts the Flask development server (use gunicorn/uwsgi in production).

Usage:
    python run.py
    FLASK_PORT=8080 python run.py
"""

import sys
from pathlib import Path

# Ensure project root is in Python path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.webapp.app import create_app
from src.utils.logger import get_logger

logger = get_logger("run")


def main():
    import os
    app = create_app()

    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"

    logger.info(f"Starting BreachIntel dashboard on http://0.0.0.0:{port}")
    logger.info(f"Debug mode: {debug}")
    logger.info("API endpoints available at /api/v1/")
    logger.info("Press Ctrl+C to stop.")

    app.run(host="0.0.0.0", port=port, debug=debug, use_reloader=debug)


if __name__ == "__main__":
    main()
