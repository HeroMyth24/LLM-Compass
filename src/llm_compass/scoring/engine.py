"""Derived scoring engine."""

from __future__ import annotations

from llm_compass.analyzer.base import SignalRule, make_result, match_signals
from llm_compass.models import AnalyzerResult, TaskCategoryScore, clamp_score

MATH_SIGNALS = [
    SignalRule("prove", 0.22),
    SignalRule("equation", 0.18),
    SignalRule("calculate", 0.16),
    SignalRule("statistics", 0.16),
    SignalRule("probability", 0.18),
    SignalRule("optimization", 0.18),
]

TOOL_SIGNALS = [
    SignalRule("run", 0.12),
    SignalRule("browse", 0.18),
    SignalRule("web", 0.16),
    SignalRule("fetch", 0.14),
    SignalRule("search", 0.14),
    SignalRule("attached", 0.14),
    SignalRule("pdf", 0.18),
    SignalRule("screenshot", 0.18),
]

LATENCY_SIGNALS = [
    SignalRule("quick", 0.2),
    SignalRule("fast", 0.2),
    SignalRule("immediately", 0.18),
    SignalRule("brief", 0.12),
]

COST_SIGNALS = [
    SignalRule("cheap", 0.24),
    SignalRule("budget", 0.24),
    SignalRule("cost", 0.18),
    SignalRule("local", 0.16),
]

LONG_OUTPUT_SIGNALS = [
    SignalRule("detailed", 0.18),
    SignalRule("report", 0.16),
    SignalRule("outline", 0.14),
    SignalRule("novel", 0.2),
    SignalRule("step by step", 0.16),
    SignalRule("comprehensive", 0.18),
]


def _category_confidence(categories: list[TaskCategoryScore], category_id: str) -> float:
    for category in categories:
        if category.id == category_id:
            return category.confidence
    return 0.0


def derive_scores(
    prompt: str,
    core: dict[str, AnalyzerResult],
    categories: list[TaskCategoryScore],
) -> dict[str, AnalyzerResult]:
    coding = _derive_coding_intensity(core, categories)
    creativity = _derive_creativity_need(categories)
    math = _derive_math_intensity(prompt)
    tool_use = _derive_tool_use_need(prompt, core)
    hallucination = _derive_hallucination_risk(core, tool_use)
    cost = _derive_cost_sensitivity(prompt, core, categories)
    latency = _derive_latency_sensitivity(prompt, categories)
    output_length = _derive_expected_output_length(prompt, categories)
    return {
        "coding_intensity": coding,
        "cost_sensitivity": cost,
        "creativity_need": creativity,
        "expected_output_length": output_length,
        "hallucination_risk": hallucination,
        "latency_sensitivity": latency,
        "math_intensity": math,
        "tool_use_need": tool_use,
    }


def _derive_coding_intensity(
    core: dict[str, AnalyzerResult], categories: list[TaskCategoryScore]
) -> AnalyzerResult:
    coding_conf = max(
        _category_confidence(categories, "coding_architecture"),
        _category_confidence(categories, "code_review"),
    )
    score = clamp_score(coding_conf * 0.75 + core["context_need"].score * 0.18)
    matched = []
    if coding_conf:
        matched.append("coding category")
    matched.extend(core["context_need"].matched_signals)
    return make_result(
        dimension="coding_intensity",
        score=score,
        matched=sorted(set(matched)),
        explanation="Derived from coding task categories and context need.",
        derived_from=["task_category", "context_need"],
    )


def _derive_creativity_need(categories: list[TaskCategoryScore]) -> AnalyzerResult:
    score = _category_confidence(categories, "creative_writing")
    return make_result(
        dimension="creativity_need",
        score=score,
        matched=["creative writing category"] if score else [],
        explanation="Derived from creative-writing category confidence.",
        derived_from=["task_category"],
    )


def _derive_math_intensity(prompt: str) -> AnalyzerResult:
    matched = match_signals(prompt, MATH_SIGNALS)
    score = clamp_score(0.05 + len(matched) * 0.17)
    return make_result(
        dimension="math_intensity",
        score=score,
        matched=matched,
        explanation="Derived from mathematical reasoning signals in the prompt.",
        derived_from=["task_category", "reasoning_depth"],
    )


def _derive_tool_use_need(prompt: str, core: dict[str, AnalyzerResult]) -> AnalyzerResult:
    matched = match_signals(prompt, TOOL_SIGNALS)
    score = (
        0.08
        + core["freshness_need"].score * 0.42
        + core["input_modalities_required"].score * 0.28
        + min(len(matched) * 0.09, 0.28)
    )
    missing = []
    missing.extend(core["freshness_need"].missing_signals)
    missing.extend(core["input_modalities_required"].missing_signals)
    return make_result(
        dimension="tool_use_need",
        score=clamp_score(score),
        matched=sorted(set(matched + core["freshness_need"].matched_signals)),
        missing=sorted(set(missing)),
        explanation="Derived from freshness, modality, attachment, and browsing/search signals.",
        derived_from=["freshness_need", "input_modalities_required", "context_need"],
    )


def _derive_hallucination_risk(
    core: dict[str, AnalyzerResult], tool_use: AnalyzerResult
) -> AnalyzerResult:
    score = (
        0.1
        + core["freshness_need"].score * 0.34
        + core["context_need"].score * 0.24
        + core["difficulty"].score * 0.18
        + tool_use.score * 0.16
    )
    missing = sorted(
        set(
            core["freshness_need"].missing_signals
            + core["context_need"].missing_signals
            + tool_use.missing_signals
        )
    )
    return make_result(
        dimension="hallucination_risk",
        score=clamp_score(score),
        matched=sorted(
            set(
                core["freshness_need"].matched_signals
                + core["context_need"].matched_signals
                + core["difficulty"].matched_signals
            )
        ),
        missing=missing,
        explanation=(
            "Derived from current-info need, missing context, task difficulty, and tool need."
        ),
        derived_from=["freshness_need", "context_need", "difficulty", "tool_use_need"],
    )


def _derive_cost_sensitivity(
    prompt: str,
    core: dict[str, AnalyzerResult],
    categories: list[TaskCategoryScore],
) -> AnalyzerResult:
    matched = match_signals(prompt, COST_SIGNALS)
    simple = _category_confidence(categories, "simple_transformation")
    score = clamp_score(
        0.18 + len(matched) * 0.16 + simple * 0.34 - core["difficulty"].score * 0.12
    )
    if simple:
        matched.append("simple transformation")
    return make_result(
        dimension="cost_sensitivity",
        score=score,
        matched=sorted(set(matched)),
        explanation="Derived from explicit budget signals, simple-task signals, and difficulty.",
        derived_from=["task_category", "difficulty"],
    )


def _derive_latency_sensitivity(
    prompt: str,
    categories: list[TaskCategoryScore],
) -> AnalyzerResult:
    matched = match_signals(prompt, LATENCY_SIGNALS)
    simple = _category_confidence(categories, "simple_transformation")
    score = clamp_score(0.12 + len(matched) * 0.18 + simple * 0.28)
    if simple:
        matched.append("simple transformation")
    return make_result(
        dimension="latency_sensitivity",
        score=score,
        matched=sorted(set(matched)),
        explanation="Derived from speed/briefness signals and simple-task classification.",
        derived_from=["task_category"],
    )


def _derive_expected_output_length(
    prompt: str,
    categories: list[TaskCategoryScore],
) -> AnalyzerResult:
    matched = match_signals(prompt, LONG_OUTPUT_SIGNALS)
    if _category_confidence(categories, "creative_writing"):
        matched.append("creative writing category")
    if _category_confidence(categories, "simple_transformation") and not matched:
        score = 0.22
    else:
        score = 0.18 + len(matched) * 0.14
    return make_result(
        dimension="expected_output_length",
        score=clamp_score(score),
        matched=sorted(set(matched)),
        explanation="Derived from requested output form, detail level, and task category.",
        derived_from=["task_category"],
    )
