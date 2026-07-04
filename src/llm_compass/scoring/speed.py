"""Speed scoring helpers."""

from __future__ import annotations

from llm_compass.models import AnalyzerResult


def favors_fast_response(latency_sensitivity: AnalyzerResult) -> bool:
    return latency_sensitivity.score >= 0.55
