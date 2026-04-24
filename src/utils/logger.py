"""
src/utils/logger.py — Centralized logging configuration.
Uses colorlog for colored console output + rotating file handler.
"""

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

try:
    import colorlog
    HAS_COLORLOG = True
except ImportError:
    HAS_COLORLOG = False


def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger with both console (colored) and file handlers.
    Subsequent calls with the same name return the cached logger.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        # Already configured — don't add duplicate handlers
        return logger

    log_level_str = os.getenv("LOG_LEVEL", "INFO").upper()
    log_level = getattr(logging, log_level_str, logging.INFO)
    logger.setLevel(log_level)

    # ── Console Handler ────────────────────────────────────────────────────
    if HAS_COLORLOG:
        console_fmt = colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s [%(levelname)-8s]%(reset)s %(name)s — %(message)s",
            datefmt="%H:%M:%S",
            log_colors={
                "DEBUG": "cyan",
                "INFO": "green",
                "WARNING": "yellow",
                "ERROR": "red",
                "CRITICAL": "bold_red",
            },
        )
    else:
        console_fmt = logging.Formatter(
            "%(asctime)s [%(levelname)-8s] %(name)s — %(message)s",
            datefmt="%H:%M:%S",
        )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(console_fmt)
    logger.addHandler(console_handler)

    # ── File Handler ───────────────────────────────────────────────────────
    log_file = os.getenv("LOG_FILE", "logs/breach_intel.log")
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)

    file_fmt = logging.Formatter(
        "%(asctime)s [%(levelname)-8s] %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(file_fmt)
    logger.addHandler(file_handler)

    return logger
