"""Quality scoring placeholder module for future expansion."""

from __future__ import annotations

from llm_compass.models import AnalyzerResult


def quality_pressure(difficulty: AnalyzerResult, reasoning: AnalyzerResult) -> float:
    return max(difficulty.score, reasoning.score)
