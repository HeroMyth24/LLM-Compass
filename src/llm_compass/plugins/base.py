"""Minimal extension interfaces reserved for future versions."""

from __future__ import annotations

from typing import Protocol

from llm_compass.models import AnalyzerResult


class AnalyzerPlugin(Protocol):
    """Protocol for future analyzer plugins."""

    name: str

    def analyze(self, prompt: str) -> AnalyzerResult:
        """Analyze a prompt and return an analyzer result."""
