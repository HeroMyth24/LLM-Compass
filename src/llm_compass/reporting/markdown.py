"""Markdown report renderer."""

from __future__ import annotations

from llm_compass.models import Report, confidence_band


def _bullets(items: list[str]) -> str:
    if not items:
        return "- None detected"
    return "\n".join(f"- {item}" for item in items)


def render_markdown(report: Report) -> str:
    lines: list[str] = [
        "# LLM Compass Report",
        "",
        "## Prompt Summary",
        report.prompt_summary,
        "",
    ]
    if report.redaction_notice:
        lines.extend(["## Redaction Notice", report.redaction_notice, ""])
    if report.original_prompt:
        lines.extend(["## Original Prompt", "```text", report.original_prompt, "```", ""])

    top_categories = report.analysis.task_categories[:4]
    lines.extend(
        [
            "## Evidence",
            "Matched signals:",
            _bullets(report.evidence.matched_signals[:16]),
            "",
            "Missing signals:",
            _bullets(report.evidence.missing_signals[:12]),
            "",
        ]
    )
    if report.evidence.warnings:
        lines.extend(["Warnings:", _bullets(report.evidence.warnings), ""])

    lines.extend(["## Task Categories"])
    for category in top_categories:
        lines.append(
            f"- {category.label}: {confidence_band(category.confidence)} heuristic confidence"
        )
    lines.append("")

    lines.extend(["## Core Analysis"])
    for result in report.analysis.core.values():
        lines.append(
            f"- **{result.dimension}**: {result.label} "
            f"({confidence_band(result.confidence)} heuristic confidence)"
        )
        lines.append(f"  Evidence: {', '.join(result.matched_signals[:6]) or 'none'}")
        if result.missing_signals:
            lines.append(f"  Missing: {', '.join(result.missing_signals[:6])}")
    lines.append("")

    lines.extend(["## Prompt Health"])
    lines.append(f"{report.prompt_health.score}/100 - {report.prompt_health.label}")
    lines.append("")
    lines.append("Issues:")
    lines.append(_bullets(report.prompt_health.issues))
    lines.append("")
    lines.append("Suggestions:")
    lines.append(_bullets(report.prompt_health.suggestions))
    lines.append("")

    lines.extend(["## Recommended Strategy"])
    lines.append(f"- Primary action: {report.strategy.primary_action}")
    if report.strategy.cost_saving_tip:
        lines.append(f"- Cost tip: {report.strategy.cost_saving_tip}")
    if report.strategy.privacy_tip:
        lines.append(f"- Privacy tip: {report.strategy.privacy_tip}")
    if report.strategy.escalation_condition:
        lines.append(f"- Escalation condition: {report.strategy.escalation_condition}")
    lines.append("- Avoid:")
    lines.append(_bullets(report.strategy.avoid))
    lines.append("")

    lines.extend(["## Recommended Model Classes"])
    for recommendation in report.recommendations:
        lines.append(
            f"### {recommendation.name}\n"
            f"- Heuristic confidence: {confidence_band(recommendation.confidence)}\n"
            f"- Reason: {recommendation.reason}\n"
            f"- Use when: {', '.join(recommendation.use_when) or 'not specified'}\n"
            f"- Avoid when: {', '.join(recommendation.avoid_when) or 'not specified'}"
        )
        if recommendation.example_models:
            lines.append(f"- Example matching profiles: {', '.join(recommendation.example_models)}")
    lines.append("")

    lines.extend(["## Limitations", _bullets(report.limitations), ""])
    return "\n".join(lines).strip() + "\n"
