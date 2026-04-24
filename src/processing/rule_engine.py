"""
src/processing/rule_engine.py — Keyword filtering + regex-based pattern detection.
Works alongside the AI classifier to form a hybrid decision system.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.utils.logger import get_logger

logger = get_logger(__name__)

# ── Regex Patterns ─────────────────────────────────────────────────────────────
_RE_EMAIL = re.compile(
    r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Z|a-z]{2,}\b"
)

_RE_DATABASE_KEYWORDS = re.compile(
    r"\b(sql\s*dump|database\s*dump|db\s*leak|mysql|mongodb|elasticsearch|"
    r"redis\s*exposure|cassandra|records\s+exposed|million\s+records|"
    r"billion\s+records|user\s+table|password\s+hash(?:es)?|plaintext\s+password)\b",
    re.IGNORECASE,
)

_RE_CREDENTIAL_PATTERNS = re.compile(
    r"\b(password(?:s)?\s+(?:stolen|leaked|exposed|compromised)|"
    r"login\s+credentials|api\s+key(?:s)?\s+(?:exposed|leaked)|"
    r"ssh\s+key(?:s)?\s+(?:exposed|leaked)|access\s+token(?:s)?\s+(?:stolen|exposed))\b",
    re.IGNORECASE,
)

_RE_VOLUME_INDICATORS = re.compile(
    r"\b(\d[\d,]*\s+(?:million|billion|thousand|M|B|K)?\s+"
    r"(?:users?|records?|accounts?|customers?|patients?|employees?)\s+(?:affected|exposed|leaked|compromised))\b",
    re.IGNORECASE,
)

_RE_RANSOM_PATTERNS = re.compile(
    r"\b(ransomware|ransom\s+(?:note|demand|payment)|"
    r"bitcoin\s+ransom|files?\s+encrypted|data\s+hostage|"
    r"lockbit|blackcat|revil|conti|darkside)\b",
    re.IGNORECASE,
)

# High-weight breach indicators
BREACH_KEYWORDS_HIGH: list[tuple[str, float]] = [
    ("data breach", 1.0),
    ("security breach", 1.0),
    ("data leak", 0.95),
    ("exposed database", 0.95),
    ("unauthorized access", 0.90),
    ("credentials leaked", 0.90),
    ("hacked", 0.85),
    ("cyberattack", 0.85),
    ("ransomware attack", 0.85),
    ("exfiltrated", 0.90),
    ("pwned", 0.80),
    ("compromised", 0.75),
    ("records exposed", 0.95),
]

# Medium-weight indicators
BREACH_KEYWORDS_MED: list[tuple[str, float]] = [
    ("vulnerability", 0.50),
    ("security incident", 0.65),
    ("personal data", 0.55),
    ("sensitive information", 0.55),
    ("phishing", 0.60),
    ("malware", 0.55),
    ("zero-day", 0.60),
    ("exploit", 0.55),
    ("threat actor", 0.65),
    ("nation state", 0.70),
    ("apt group", 0.75),
]

# Whitelist terms that reduce suspicion
NOISE_TERMS: list[str] = [
    "how to protect",
    "best practices",
    "security tip",
    "webinar",
    "product launch",
    "award",
    "hiring",
    "patch released",
    "vulnerability patched",
    "fixed",
    "update available",
]


@dataclass
class RuleEngineResult:
    """Output from the rule engine analysis."""

    keyword_score: float            # 0.0–1.0
    contains_email_pattern: bool
    contains_db_pattern: bool
    matched_high_keywords: list[str]
    matched_med_keywords: list[str]
    matched_regex: list[str]
    is_noise: bool


class RuleEngine:
    """
    Hybrid keyword + regex engine for breach signal detection.
    Produces a normalized score and binary pattern flags.
    """

    def analyze(self, text: str) -> RuleEngineResult:
        """
        Run all rules against the provided text.
        Text should be pre-cleaned (lowercase) for best matching.
        """
        if not text:
            return RuleEngineResult(
                keyword_score=0.0,
                contains_email_pattern=False,
                contains_db_pattern=False,
                matched_high_keywords=[],
                matched_med_keywords=[],
                matched_regex=[],
                is_noise=False,
            )

        text_lower = text.lower()

        # ── Keyword matching ───────────────────────────────────────────────
        high_matches = [kw for kw, _ in BREACH_KEYWORDS_HIGH if kw in text_lower]
        med_matches = [kw for kw, _ in BREACH_KEYWORDS_MED if kw in text_lower]
        noise_matches = [n for n in NOISE_TERMS if n in text_lower]

        # Weighted keyword score
        high_score = sum(w for kw, w in BREACH_KEYWORDS_HIGH if kw in text_lower)
        med_score = sum(w * 0.5 for kw, w in BREACH_KEYWORDS_MED if kw in text_lower)
        noise_penalty = len(noise_matches) * 0.25

        raw_score = high_score + med_score - noise_penalty
        # Clamp to [0, 1] — log scale so one hit != zero evidence
        keyword_score = min(1.0, max(0.0, raw_score / 3.0))

        # ── Regex detection ────────────────────────────────────────────────
        regex_hits: list[str] = []
        contains_email = bool(_RE_EMAIL.search(text))
        contains_db = bool(_RE_DATABASE_KEYWORDS.search(text))

        if contains_email:
            regex_hits.append("email_pattern")
        if contains_db:
            regex_hits.append("database_pattern")
        if _RE_CREDENTIAL_PATTERNS.search(text):
            regex_hits.append("credential_pattern")
            keyword_score = min(1.0, keyword_score + 0.15)
        if _RE_VOLUME_INDICATORS.search(text):
            regex_hits.append("volume_indicator")
            keyword_score = min(1.0, keyword_score + 0.20)
        if _RE_RANSOM_PATTERNS.search(text):
            regex_hits.append("ransomware_pattern")
            keyword_score = min(1.0, keyword_score + 0.20)

        is_noise = len(noise_matches) > 0 and len(high_matches) == 0

        logger.debug(
            f"Rule engine: score={keyword_score:.3f} "
            f"high={high_matches} regex={regex_hits} noise={is_noise}"
        )

        return RuleEngineResult(
            keyword_score=keyword_score,
            contains_email_pattern=contains_email,
            contains_db_pattern=contains_db,
            matched_high_keywords=high_matches,
            matched_med_keywords=med_matches,
            matched_regex=regex_hits,
            is_noise=is_noise,
        )
