"""Privacy and secret-detection analyzer."""

from __future__ import annotations

import re

from llm_compass.analyzer.base import SignalRule, make_result, match_signals
from llm_compass.models import AnalyzerResult, clamp_score

PRIVACY_RULES = [
    SignalRule("medical records", 0.28),
    SignalRule("legal document", 0.22),
    SignalRule("financial data", 0.24),
    SignalRule("personal email", 0.22),
    SignalRule("private key", 0.34),
    SignalRule("password", 0.28),
    SignalRule("customer data", 0.26),
    SignalRule("confidential", 0.24),
    SignalRule("nda", 0.22),
    SignalRule("api key", 0.32),
    SignalRule("secret", 0.22),
]

SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"\b[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    re.compile(r"(?i)\b(api[_ -]?key|password|token|secret)\s*[:=]\s*\S+"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def detect_secret_like_content(prompt: str) -> list[str]:
    matches: list[str] = []
    for pattern in SECRET_PATTERNS:
        if pattern.search(prompt):
            matches.append("secret-like token")
    return sorted(set(matches))


def redact_prompt(prompt: str) -> str:
    redacted = prompt
    for pattern in SECRET_PATTERNS:
        redacted = pattern.sub("[REDACTED_SECRET]", redacted)
    return redacted


def analyze_privacy_sensitivity(prompt: str) -> AnalyzerResult:
    matched = match_signals(prompt, PRIVACY_RULES)
    secret_matches = detect_secret_like_content(prompt)
    matched.extend(secret_matches)
    score = clamp_score(0.08 + len(matched) * 0.18)
    if secret_matches:
        score = max(score, 0.82)
    explanation = (
        "Privacy sensitivity is based on personal, legal, financial, confidential, "
        "or secret-like content signals."
    )
    missing = ["redaction policy"] if secret_matches else []
    return make_result(
        dimension="privacy_sensitivity",
        score=score,
        matched=sorted(set(matched)),
        missing=missing,
        explanation=explanation,
    )
