"""Build complete LLM Compass reports from a prompt."""

from __future__ import annotations

from llm_compass import __version__
from llm_compass.analyzer import analyze_prompt
from llm_compass.analyzer.privacy import detect_secret_like_content, redact_prompt
from llm_compass.analyzer.prompt_health import analyze_prompt_health
from llm_compass.config import SCHEMA_VERSION
from llm_compass.models import Evidence, Registry, Report
from llm_compass.recommender import build_recommendations, build_strategy

LIMITATIONS = [
    "This report is based on local heuristic analysis and local registry metadata.",
    "It does not use live benchmark data, provider APIs, routing, telemetry, or network calls.",
    "It does not know current provider availability or pricing unless the local registry "
    "was manually updated.",
    "v0.1 scores are heuristic guidance, not statistically calibrated probabilities.",
]


def summarize_prompt(prompt: str, report_evidence: Evidence, redacted: bool) -> str:
    if redacted:
        return (
            "The prompt appears to contain secret-like or privacy-sensitive content. "
            "Sensitive-looking text was not repeated in this report."
        )
    lower = prompt.casefold()
    if "rust" in lower and "architecture" in lower:
        return "This is a technical architecture or code-review task involving Rust."
    if "latest" in lower or "current" in lower or "today" in lower:
        return "This is a freshness-sensitive question that may require current sources."
    if "rewrite" in lower or "make clearer" in lower:
        return "This is a low-risk text transformation or rewrite task."
    if "screenshot" in lower or "image" in lower:
        return "This prompt appears to involve visual input or visual output requirements."
    if report_evidence.matched_signals:
        return "This prompt was analyzed using matched task, context, modality, and risk signals."
    return "This is a general text task with limited explicit constraints."


def build_report(
    prompt: str,
    registry: Registry,
    *,
    include_model_examples: bool = False,
    include_prompt: bool = False,
) -> Report:
    analysis, evidence = analyze_prompt(prompt)
    prompt_health = analyze_prompt_health(prompt, analysis.task_categories, analysis.core)
    secret_matches = detect_secret_like_content(prompt)
    redacted = bool(secret_matches and not include_prompt)
    redaction_notice = None
    original_prompt = None
    if include_prompt:
        original_prompt = prompt
        if secret_matches:
            redaction_notice = (
                "Sensitive-looking content was included because --include-prompt was used."
            )
    elif redacted:
        redaction_notice = "Sensitive-looking content was not repeated in this report."
    elif prompt != redact_prompt(prompt):
        redaction_notice = "Sensitive-looking content was detected."

    recommendations = build_recommendations(
        analysis,
        prompt_health,
        registry,
        include_model_examples=include_model_examples,
    )
    strategy = build_strategy(analysis, prompt_health)

    return Report(
        schema_version=SCHEMA_VERSION,
        app_version=__version__,
        prompt_summary=summarize_prompt(prompt, evidence, redacted),
        original_prompt=original_prompt,
        redaction_notice=redaction_notice,
        evidence=evidence,
        analysis=analysis,
        prompt_health=prompt_health,
        strategy=strategy,
        recommendations=recommendations,
        limitations=LIMITATIONS,
    )
