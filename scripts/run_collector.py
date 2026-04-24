#!/usr/bin/env python3
"""
scripts/run_collector.py — Run the full collection + classification pipeline once.
Can be scheduled via cron or used for manual runs.

Usage:
    python scripts/run_collector.py
    python scripts/run_collector.py --schedule  # continuous scheduled mode
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.utils.logger import get_logger

logger = get_logger("run_collector")


def run_once(app):
    """Run pipeline once and print summary."""
    from config import settings
    from src.processing.pipeline import BreachIntelPipeline

    pipeline = BreachIntelPipeline(settings.RSS_FEEDS)
    summary = pipeline.run(app)

    print("\n── Run Summary ──────────────────────────────")
    for key, val in summary.items():
        print(f"  {key:<20}: {val}")
    print("─────────────────────────────────────────────\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description="Run the BreachIntel collection pipeline")
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="Run continuously on a schedule (uses FETCH_INTERVAL_MINUTES from .env)",
    )
    args = parser.parse_args()

    # Bootstrap Flask app (needed for DB context)
    from src.webapp.app import create_app
    app = create_app()

    if args.schedule:
        import os
        interval = int(os.getenv("FETCH_INTERVAL_MINUTES", 30))
        logger.info(f"[Scheduler] Running every {interval} minutes. Ctrl+C to stop.")

        while True:
            try:
                run_once(app)
            except Exception as exc:
                logger.error(f"[Scheduler] Pipeline run failed: {exc}")

            logger.info(f"[Scheduler] Sleeping {interval} minutes until next run...")
            time.sleep(interval * 60)
    else:
        run_once(app)


if __name__ == "__main__":
    main()
