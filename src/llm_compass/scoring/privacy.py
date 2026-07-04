"""Privacy scoring helpers."""

from __future__ import annotations

from llm_compass.models import AnalyzerResult


def needs_private_workflow(privacy_sensitivity: AnalyzerResult) -> bool:
    return privacy_sensitivity.score >= 0.65
