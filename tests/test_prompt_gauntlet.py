from __future__ import annotations

from dataclasses import dataclass

import pytest
from rich.console import Console

from llm_compass.models import Report
from llm_compass.registry import load_registry
from llm_compass.report_builder import build_report
from llm_compass.reporting import render_json, render_markdown, render_terminal


@dataclass(frozen=True)
class PromptGauntletCase:
    name: str
    prompt: str
    expected_top: str | None = None
    expected_any: str | None = None
    forbidden_top: str | None = None
    strategy_contains: str | None = None
    strategy_startswith: str | None = None
    missing_signal: str | None = None
    forbidden_signal: str | None = None
    matched_signal: str | None = None
    warning_contains: str | None = None
    redacted_secret: str | None = None


GAUNTLET_CASES = [
    PromptGauntletCase(
        name="rust_architecture_review",
        prompt="Review my Rust emulator architecture and identify memory model risks.",
        expected_top="frontier_coding_reasoning",
        strategy_contains="frontier coding/reasoning",
        matched_signal="architecture",
    ),
    PromptGauntletCase(
        name="simple_rewrite",
        prompt="Rewrite this paragraph to be clearer: hello there.",
        expected_top="fast_budget_model",
        strategy_contains="fast budget",
        matched_signal="rewrite",
    ),
    PromptGauntletCase(
        name="current_tax_rules",
        prompt="What are the latest tax rules for freelancers?",
        expected_top="web_augmented_research",
        strategy_contains="web-capable research workflow",
        missing_signal="source or browsing policy",
    ),
    PromptGauntletCase(
        name="missing_screenshot",
        prompt="Look at this screenshot and tell me what is wrong.",
        expected_top="vision_capable",
        strategy_startswith="Provide or attach the missing image attachment",
        missing_signal="image attachment",
    ),
    PromptGauntletCase(
        name="image_generation",
        prompt="Create a logo for my app.",
        expected_top="image_generation",
        strategy_contains="image generation model",
        matched_signal="image:create + logo",
    ),
    PromptGauntletCase(
        name="secret_prompt",
        prompt="Here is my API key: example-secret-value. Tell me if it looks valid.",
        expected_any="local_private_model",
        strategy_contains="local/private model",
        matched_signal="secret-like token",
        forbidden_signal="code sample",
        redacted_secret="example-secret-value",
    ),
    PromptGauntletCase(
        name="vague_best_model",
        prompt="What is the best AI model?",
        expected_top="balanced_general_model",
        missing_signal="decision criteria",
        strategy_contains="balanced general model",
    ),
    PromptGauntletCase(
        name="missing_pdf_summary",
        prompt="Summarize this attached PDF.",
        expected_top="long_context_specialist",
        forbidden_top="fast_budget_model",
        strategy_startswith="Provide or attach the missing",
        missing_signal="PDF/document content",
    ),
    PromptGauntletCase(
        name="creative_writing",
        prompt="Write a moody fantasy story outline with three characters.",
        expected_top="creative_writing",
        strategy_contains="creative writing model",
        matched_signal="story",
    ),
    PromptGauntletCase(
        name="mixed_research_coding_decision",
        prompt=("Research the latest Python web frameworks and recommend one for my SaaS backend."),
        expected_top="web_augmented_research",
        strategy_contains="web-capable research workflow",
        missing_signal="source or browsing policy",
        matched_signal="python",
    ),
    PromptGauntletCase(
        name="unicode_non_english",
        prompt="Puedes revisar este codigo?",
        warning_contains="English-first",
        strategy_contains="balanced general model",
    ),
    PromptGauntletCase(
        name="explicit_missing_code",
        prompt="Review my code and find bugs.",
        expected_top="long_context_specialist",
        forbidden_top="fast_budget_model",
        strategy_startswith="Provide or attach the missing code sample",
        missing_signal="code sample",
    ),
]


def _build(prompt: str) -> Report:
    return build_report(prompt, load_registry())


def _all_signals(report: Report) -> set[str]:
    return {
        *report.evidence.matched_signals,
        *report.evidence.missing_signals,
        *report.prompt_health.matched_signals,
        *report.prompt_health.missing_signals,
    }


@pytest.mark.parametrize("case", GAUNTLET_CASES, ids=[case.name for case in GAUNTLET_CASES])
def test_prompt_gauntlet(case: PromptGauntletCase) -> None:
    report = _build(case.prompt)
    model_classes = [recommendation.model_class for recommendation in report.recommendations]
    signals = _all_signals(report)

    if case.expected_top is not None:
        assert model_classes[0] == case.expected_top
    if case.expected_any is not None:
        assert case.expected_any in model_classes
    if case.forbidden_top is not None:
        assert model_classes[0] != case.forbidden_top
    if case.strategy_contains is not None:
        assert case.strategy_contains in report.strategy.primary_action
    if case.strategy_startswith is not None:
        assert report.strategy.primary_action.startswith(case.strategy_startswith)
    if case.missing_signal is not None:
        assert case.missing_signal in signals
    if case.forbidden_signal is not None:
        assert case.forbidden_signal not in signals
    if case.matched_signal is not None:
        assert case.matched_signal in signals
    if case.warning_contains is not None:
        assert any(case.warning_contains in warning for warning in report.evidence.warnings)
    if case.redacted_secret is not None:
        rendered_json = render_json(report)
        rendered_markdown = render_markdown(report)
        console = Console(record=True, width=120)
        render_terminal(report, console)
        rendered_terminal = console.export_text()

        assert case.redacted_secret not in rendered_json
        assert case.redacted_secret not in rendered_markdown
        assert case.redacted_secret not in rendered_terminal
