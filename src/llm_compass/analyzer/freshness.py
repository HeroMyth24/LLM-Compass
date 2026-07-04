"""Freshness/current-information analyzer."""

from __future__ import annotations

import re

from llm_compass.analyzer.base import SignalRule, make_result, match_signals
from llm_compass.models import AnalyzerResult, clamp_score

FRESHNESS_RULES = [
    SignalRule("latest", 0.22),
    SignalRule("current", 0.2),
    SignalRule("today", 0.2),
    SignalRule("recent", 0.18),
    SignalRule("news", 0.2),
    SignalRule("price", 0.18),
    SignalRule("pricing", 0.18),
    SignalRule("law", 0.18),
    SignalRule("regulation", 0.18),
    SignalRule("version", 0.14),
    SignalRule("release", 0.14),
    SignalRule("tax rules", 0.24),
    SignalRule("web frameworks", 0.16),
]


def analyze_freshness_need(prompt: str) -> AnalyzerResult:
    matched = match_signals(prompt, FRESHNESS_RULES)
    if re.search(r"\b202[6-9]\b", prompt):
        matched.append("current-year reference")
    score = clamp_score(0.1 + len(matched) * 0.23)
    missing = []
    lowered = prompt.casefold()
    if score >= 0.55 and not any(
        signal in lowered
        for signal in ["source", "citation", "browse", "browsing", "web research", "web search"]
    ):
        missing.append("source or browsing policy")
    explanation = (
        "Freshness need rises when the prompt asks for latest, current, legal, pricing, "
        "release, or news-sensitive information."
    )
    return make_result(
        dimension="freshness_need",
        score=score,
        matched=sorted(set(matched)),
        missing=missing,
        explanation=explanation,
    )
