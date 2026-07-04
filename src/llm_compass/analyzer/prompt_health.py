"""Task-aware prompt health scoring."""

from __future__ import annotations

from llm_compass.models import (
    AnalysisBundle,
    AnalyzerResult,
    PromptHealthResult,
    TaskCategoryScore,
    health_label,
)

OUTPUT_FORMAT_SIGNALS = ["format", "json", "markdown", "table", "bullets", "list", "report"]
SUCCESS_SIGNALS = ["success", "criteria", "goal", "prioritize", "optimize for", "constraints"]
AUDIENCE_SIGNALS = ["audience", "beginner", "expert", "manager", "developer", "customer"]
EXAMPLE_SIGNALS = ["example", "for instance", "like this"]


def _has_any(prompt: str, signals: list[str]) -> bool:
    lowered = prompt.casefold()
    return any(signal in lowered for signal in signals)


def is_simple_transformation(
    categories: list[TaskCategoryScore], reasoning: AnalyzerResult
) -> bool:
    category_ids = {category.id for category in categories}
    return "simple_transformation" in category_ids and reasoning.score < 0.5


def analyze_prompt_health(
    prompt: str,
    categories: list[TaskCategoryScore],
    core_results: dict[str, AnalyzerResult],
) -> PromptHealthResult:
    reasoning = core_results["reasoning_depth"]
    freshness = core_results["freshness_need"]
    context = core_results["context_need"]
    input_modalities = core_results["input_modalities_required"]
    privacy = core_results["privacy_sensitivity"]
    simple_task = is_simple_transformation(categories, reasoning)

    score = 88
    issues: list[str] = []
    suggestions: list[str] = []
    matched: list[str] = []
    missing: list[str] = []
    handled_missing: set[str] = set()

    if len(prompt.strip()) < 12:
        score -= 24
        issues.append("The prompt is very short and may not describe a complete task.")
        suggestions.append("Add the task, relevant context, and the desired outcome.")
        missing.append("clear task")
    else:
        matched.append("clear task")

    if not _has_any(prompt, OUTPUT_FORMAT_SIGNALS):
        penalty = 3 if simple_task else 6
        score -= penalty
        issues.append("No desired output format was specified.")
        suggestions.append(
            "Specify whether the answer should be bullets, a table, JSON, Markdown, or prose."
        )
        missing.append("output format")
    else:
        matched.append("output format")

    if not _has_any(prompt, SUCCESS_SIGNALS) and not simple_task:
        score -= 6
        issues.append("No success criteria or constraints were provided.")
        suggestions.append(
            "State what matters most: correctness, speed, cost, privacy, tone, or depth."
        )
        missing.append("success criteria")
    elif _has_any(prompt, SUCCESS_SIGNALS):
        matched.append("success criteria")

    if not _has_any(prompt, AUDIENCE_SIGNALS) and not simple_task and reasoning.score >= 0.65:
        score -= 3
        missing.append("audience")
        suggestions.append(
            "Mention the intended audience if the answer should change depth or tone."
        )
    elif _has_any(prompt, AUDIENCE_SIGNALS):
        matched.append("audience")

    if not _has_any(prompt, EXAMPLE_SIGNALS) and not simple_task and reasoning.score >= 0.65:
        score -= 3
        missing.append("examples")
    elif _has_any(prompt, EXAMPLE_SIGNALS):
        matched.append("examples")

    lowered = prompt.casefold()
    if "best" in lowered and not any(
        term in lowered for term in ["cheapest", "fastest", "quality", "private"]
    ):
        score -= 10
        issues.append('The prompt asks for "best" without defining the criteria.')
        suggestions.append(
            "Define whether best means cheapest, highest quality, fastest, safest, or most private."
        )
        missing.append("decision criteria")

    for missing_signal in context.missing_signals:
        if missing_signal in {"image attachment", "PDF/document content"}:
            score -= 9
        elif missing_signal == "code sample":
            score -= 6
        else:
            score -= 4
        issues.append(f"The prompt references missing context: {missing_signal}.")
        suggestions.append(
            f"Include the relevant {missing_signal} or clarify that it is unavailable."
        )
        missing.append(missing_signal)
        handled_missing.add(missing_signal)

    if freshness.score >= 0.55 and "source or browsing policy" in freshness.missing_signals:
        score -= 8
        issues.append(
            "The prompt likely needs current information but does not define source "
            "or browsing rules."
        )
        suggestions.append("Specify whether web research, citations, or source dates are required.")
        missing.append("source or browsing policy")

    for missing_signal in input_modalities.missing_signals:
        if missing_signal in handled_missing:
            continue
        score -= 10
        issues.append(f"The task appears to require a missing input modality: {missing_signal}.")
        suggestions.append(f"Attach the {missing_signal} or ask for a text-only alternative.")
        missing.append(missing_signal)
        handled_missing.add(missing_signal)

    if privacy.score >= 0.75:
        score -= 4
        issues.append("The prompt appears privacy-sensitive or contains secret-like content.")
        suggestions.append(
            "Use local/private workflows and avoid sharing sensitive content with hosted models."
        )
        matched.append("privacy-sensitive content")

    final_score = max(0, min(100, score))
    confidence = min(0.86, 0.42 + (len(matched) + len(missing)) * 0.06)
    explanation = (
        "Prompt Health is task-aware: simple transformations need less context, while complex, "
        "freshness-sensitive, multimodal, or privacy-sensitive tasks need clearer constraints."
    )
    return PromptHealthResult(
        score=final_score,
        label=health_label(final_score),
        confidence=confidence,
        issues=issues,
        suggestions=suggestions,
        matched_signals=sorted(set(matched)),
        missing_signals=sorted(set(missing)),
        explanation=explanation,
    )


def build_health_from_analysis(prompt: str, analysis: AnalysisBundle) -> PromptHealthResult:
    return analyze_prompt_health(prompt, analysis.task_categories, analysis.core)
