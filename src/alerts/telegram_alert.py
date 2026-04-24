"""
src/alerts/telegram_alert.py — Sends breach alerts via Telegram Bot API.
Gracefully degrades (logs warning) if credentials are not configured.
"""

from __future__ import annotations

import os
from datetime import datetime

import requests

from src.utils.logger import get_logger

logger = get_logger(__name__)

TELEGRAM_API_BASE = "https://api.telegram.org/bot{token}/sendMessage"

RISK_EMOJI = {
    "CRITICAL": "🚨",
    "HIGH": "🔴",
    "MEDIUM": "🟡",
    "LOW": "🟢",
}

# Max Telegram message length
MAX_MESSAGE_LENGTH = 4096


class TelegramAlerter:
    """
    Sends formatted breach alert messages to a Telegram chat.
    Uses the Bot API directly (no heavy SDK dependency).
    """

    def __init__(
        self,
        bot_token: str | None = None,
        chat_id: str | None = None,
    ) -> None:
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID", "")
        self._enabled = bool(self.bot_token and self.chat_id)

        if not self._enabled:
            logger.warning(
                "[Telegram] Bot token or chat ID not configured. "
                "Alerts will be logged only. Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env"
            )

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    def send_breach_alert(
        self,
        title: str,
        summary: str,
        source: str,
        url: str,
        risk_level: str,
        risk_score: float,
        label: str,
        published_at: datetime | None = None,
    ) -> bool:
        """
        Format and send a breach alert.
        Returns True if sent successfully, False otherwise.
        """
        message = self._format_message(
            title=title,
            summary=summary,
            source=source,
            url=url,
            risk_level=risk_level,
            risk_score=risk_score,
            label=label,
            published_at=published_at,
        )

        # Always log the alert
        logger.info(
            f"[Alert] {risk_level} | {label} | score={risk_score:.2f} | {title[:80]}"
        )

        if not self._enabled:
            logger.debug(f"[Telegram] Skipped (not configured):\n{message}")
            return False

        return self._send(message)

    def _format_message(
        self,
        title: str,
        summary: str,
        source: str,
        url: str,
        risk_level: str,
        risk_score: float,
        label: str,
        published_at: datetime | None,
    ) -> str:
        emoji = RISK_EMOJI.get(risk_level, "⚠️")
        label_display = label.replace("_", " ").title()
        score_bar = self._score_bar(risk_score)
        date_str = published_at.strftime("%Y-%m-%d %H:%M UTC") if published_at else "Unknown"

        # Truncate summary to keep message manageable
        if len(summary) > 400:
            summary = summary[:397] + "..."

        message = (
            f"{emoji} *BREACH ALERT — {risk_level}*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"📌 *Title:* {self._escape(title)}\n\n"
            f"📝 *Summary:*\n{self._escape(summary)}\n\n"
            f"🏷️ *Classification:* `{label_display}`\n"
            f"📊 *Risk Score:* {score_bar} `{risk_score:.0%}`\n"
            f"📰 *Source:* {self._escape(source)}\n"
            f"🕐 *Published:* {date_str}\n\n"
            f"🔗 [Read Full Article]({url})\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"_Breach Intelligence System_"
        )

        return message[:MAX_MESSAGE_LENGTH]

    @staticmethod
    def _score_bar(score: float) -> str:
        """Visual progress bar for risk score."""
        filled = int(score * 10)
        return "█" * filled + "░" * (10 - filled)

    @staticmethod
    def _escape(text: str) -> str:
        """Escape special MarkdownV2 characters for Telegram."""
        # Using basic Markdown (parse_mode=Markdown) — fewer escaping issues
        for char in ["*", "_", "`", "["]:
            text = text.replace(char, f"\\{char}")
        return text

    def _send(self, message: str) -> bool:
        """POST message to Telegram Bot API."""
        url = TELEGRAM_API_BASE.format(token=self.bot_token)
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False,
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data.get("ok"):
                logger.info(f"[Telegram] Alert sent successfully (message_id={data['result']['message_id']})")
                return True
            else:
                logger.error(f"[Telegram] API returned error: {data.get('description')}")
                return False

        except requests.exceptions.Timeout:
            logger.error("[Telegram] Request timed out")
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"[Telegram] Request failed: {e}")
            return False

    def test_connection(self) -> bool:
        """Send a test ping to verify bot configuration."""
        if not self._enabled:
            logger.warning("[Telegram] Cannot test — credentials not configured.")
            return False

        test_msg = (
            "✅ *Breach Intelligence System*\n"
            "Bot connected successfully\\. Alerts are active\\."
        )
        return self._send(test_msg)


# Module-level singleton
_alerter_instance: TelegramAlerter | None = None


def get_alerter() -> TelegramAlerter:
    global _alerter_instance
    if _alerter_instance is None:
        _alerter_instance = TelegramAlerter()
    return _alerter_instance
