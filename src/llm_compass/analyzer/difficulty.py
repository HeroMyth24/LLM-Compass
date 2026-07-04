"""Difficulty and reasoning-depth analyzers."""

from __future__ import annotations

from llm_compass.analyzer.base import SignalRule, make_result, weighted_score
from llm_compass.models import AnalyzerResult, TaskCategoryScore, clamp_score

REASONING_RULES = [
    SignalRule("architecture", 0.18),
    SignalRule("strategy", 0.16),
    SignalRule("prove", 0.18),
    SignalRule("diagnose", 0.18),
    SignalRule("evaluate", 0.14),
    SignalRule("compare", 0.12),
    SignalRule("optimize", 0.16),
    SignalRule("tradeoff", 0.18),
    SignalRule("root cause", 0.18),
    SignalRule("design a system", 0.2),
    SignalRule("risks", 0.14),
    SignalRule("flawed", 0.14),
]


def analyze_reasoning_depth(prompt: str) -> AnalyzerResult:
    score, matched = weighted_score(prompt, REASONING_RULES, base=0.16)
    explanation = (
        "The prompt appears to require multi-step judgment."
        if matched
        else ("No strong multi-step reasoning signals were detected.")
    )
    return make_result(
        dimension="reasoning_depth",
        score=score,
        matched=matched,
        explanation=explanation,
    )


def analyze_difficulty(
    prompt: str,
    categories: list[TaskCategoryScore],
    reasoning: AnalyzerResult,
) -> AnalyzerResult:
    category_bonus = 0.0
    matched = list(reasoning.matched_signals)
    category_ids = {category.id for category in categories}
    if {"coding_architecture", "code_review"} & category_ids:
        category_bonus += 0.18
        matched.append("technical coding task")
    if "research" in category_ids and "product_decision" in category_ids:
        category_bonus += 0.12
        matched.append("mixed research and decision task")
    if "simple_transformation" in category_ids and reasoning.score < 0.4:
        category_bonus -= 0.2
        matched.append("simple transformation")
    length_bonus = min(len(prompt) / 8000, 0.18)
    score = clamp_score(0.18 + reasoning.score * 0.58 + category_bonus + length_bonus)
    explanation = (
        "Difficulty is estimated from reasoning depth, mixed task types, technical signals, "
        "and prompt length."
    )
    return make_result(
        dimension="difficulty",
        score=score,
        matched=sorted(set(matched)),
        explanation=explanation,
    )
