"""Cost scoring helpers."""

from __future__ import annotations

from llm_compass.models import AnalyzerResult


def favors_low_cost(cost_sensitivity: AnalyzerResult) -> bool:
    return cost_sensitivity.score >= 0.55
