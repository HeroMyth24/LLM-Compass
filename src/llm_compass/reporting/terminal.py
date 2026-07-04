"""Rich terminal report renderer."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from llm_compass.config import APP_NAME
from llm_compass.models import Report, confidence_band


def _compact(items: list[str], limit: int = 8) -> str:
    if not items:
        return "None detected"
    shown = items[:limit]
    suffix = "" if len(items) <= limit else f" (+{len(items) - limit} more)"
    return ", ".join(shown) + suffix


DIMENSION_LABELS = {
    "context_need": "Context Need",
    "difficulty": "Difficulty",
    "freshness_need": "Freshness Need",
    "input_modalities_required": "Input Modalities Required",
    "output_modalities_requested": "Output Modalities Requested",
    "privacy_sensitivity": "Privacy Sensitivity",
    "reasoning_depth": "Reasoning Depth",
    "task_category": "Task Category",
}


def _dimension_label(dimension: str) -> str:
    return DIMENSION_LABELS.get(dimension, dimension.replace("_", " ").title())


def render_terminal(report: Report, console: Console | None = None) -> None:
    target = console or Console()
    target.print(Panel.fit(f"[bold]{APP_NAME} Report[/bold]\n{report.prompt_summary}"))
    if report.redaction_notice:
        target.print(
            Panel(report.redaction_notice, title="Redaction Notice", border_style="yellow")
        )

    categories = Table(title="Task Categories")
    categories.add_column("Category")
    categories.add_column("Heuristic Confidence")
    categories.add_column("Signals")
    for category in report.analysis.task_categories[:4]:
        categories.add_row(
            category.label,
            confidence_band(category.confidence),
            _compact(category.matched_signals, 4),
        )
    target.print(categories)

    evidence = Table(title="Evidence")
    evidence.add_column("Matched Signals")
    evidence.add_column("Missing Signals")
    evidence.add_column("Warnings")
    evidence.add_row(
        _compact(report.evidence.matched_signals, 10),
        _compact(report.evidence.missing_signals, 10),
        _compact(report.evidence.warnings, 4),
    )
    target.print(evidence)

    core = Table(title="Core Analysis")
    core.add_column("Dimension")
    core.add_column("Need/Risk")
    core.add_column("Heuristic Confidence")
    core.add_column("Basis")
    for result in report.analysis.core.values():
        core.add_row(
            _dimension_label(result.dimension),
            result.label,
            confidence_band(result.confidence),
            _compact(result.matched_signals, 5),
        )
    target.print(core)

    target.print(
        Panel(
            f"[bold]{report.prompt_health.score}/100 - {report.prompt_health.label}[/bold]\n"
            f"Issues: {_compact(report.prompt_health.issues, 4)}\n"
            f"Suggestions: {_compact(report.prompt_health.suggestions, 4)}",
            title="Prompt Health",
        )
    )

    strategy_lines = [report.strategy.primary_action]
    if report.strategy.cost_saving_tip:
        strategy_lines.append(f"Cost: {report.strategy.cost_saving_tip}")
    if report.strategy.privacy_tip:
        strategy_lines.append(f"Privacy: {report.strategy.privacy_tip}")
    if report.strategy.escalation_condition:
        strategy_lines.append(f"Escalate: {report.strategy.escalation_condition}")
    if report.strategy.avoid:
        strategy_lines.append("Avoid: " + _compact(report.strategy.avoid, 3))
    target.print(Panel("\n".join(strategy_lines), title="Recommended Strategy"))

    recs = Table(title="Recommended Model Classes")
    recs.add_column("Class")
    recs.add_column("Confidence")
    recs.add_column("Reason")
    recs.add_column("Tradeoffs")
    for recommendation in report.recommendations:
        recs.add_row(
            recommendation.name,
            confidence_band(recommendation.confidence),
            recommendation.reason,
            _compact(recommendation.tradeoffs, 3),
        )
    target.print(recs)

    if any(recommendation.example_models for recommendation in report.recommendations):
        examples = [
            f"{recommendation.name}: {', '.join(recommendation.example_models)}"
            for recommendation in report.recommendations
            if recommendation.example_models
        ]
        target.print(Panel("\n".join(examples), title="Example Matching Profiles"))

    target.print(Panel("\n".join(f"- {item}" for item in report.limitations), title="Limitations"))
