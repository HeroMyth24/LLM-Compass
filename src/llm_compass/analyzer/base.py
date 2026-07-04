"""Reusable helpers for heuristic analyzers."""

from __future__ import annotations

import re
from dataclasses import dataclass

from llm_compass.models import AnalyzerResult, clamp_score, label_for_score


@dataclass(frozen=True)
class SignalRule:
    signal: str
    weight: float = 0.12


def normalize_text(prompt: str) -> str:
    return prompt.casefold()


def contains_non_ascii(prompt: str) -> bool:
    return any(ord(char) > 127 for char in prompt)


def has_low_english_confidence(prompt: str) -> bool:
    lowered = normalize_text(prompt)
    non_english_markers = [
        "puedes",
        "revisar",
        "codigo",
        "código",
        "bonjour",
        "hola",
        "kannst",
        "bitte",
        "この",
        "コード",
    ]
    return contains_non_ascii(prompt) or any(marker in lowered for marker in non_english_markers)


def match_signals(prompt: str, rules: list[SignalRule]) -> list[str]:
    text = normalize_text(prompt)
    matched: list[str] = []
    for rule in rules:
        signal = rule.signal.casefold()
        if " " in signal:
            if signal in text:
                matched.append(rule.signal)
            continue
        pattern = rf"(?<![\w-]){re.escape(signal)}(?![\w-])"
        if re.search(pattern, text):
            matched.append(rule.signal)
    return matched


def weighted_score(
    prompt: str, rules: list[SignalRule], base: float = 0.1
) -> tuple[float, list[str]]:
    matched = match_signals(prompt, rules)
    weight_by_signal = {rule.signal: rule.weight for rule in rules}
    score = base + sum(weight_by_signal[signal] for signal in matched)
    return clamp_score(score), matched


def make_result(
    *,
    dimension: str,
    score: float,
    matched: list[str],
    missing: list[str] | None = None,
    explanation: str,
    confidence: float | None = None,
    derived_from: list[str] | None = None,
) -> AnalyzerResult:
    clamped = clamp_score(score)
    evidence_count = len(matched) + len(missing or [])
    inferred_confidence = clamp_score(0.32 + min(0.46, evidence_count * 0.08) + clamped * 0.18)
    return AnalyzerResult(
        dimension=dimension,
        score=clamped,
        label=label_for_score(clamped),
        confidence=confidence if confidence is not None else inferred_confidence,
        matched_signals=matched,
        missing_signals=missing or [],
        explanation=explanation,
        derived_from=derived_from or [],
    )


def has_any(prompt: str, signals: list[str]) -> bool:
    return bool(match_signals(prompt, [SignalRule(signal) for signal in signals]))
