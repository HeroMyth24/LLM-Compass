"""Context scoring helpers."""

from __future__ import annotations

from llm_compass.models import AnalyzerResult


def needs_long_context(context_need: AnalyzerResult) -> bool:
    return context_need.score >= 0.65
