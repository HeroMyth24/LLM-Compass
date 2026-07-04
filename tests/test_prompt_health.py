from llm_compass.analyzer import analyze_prompt
from llm_compass.analyzer.prompt_health import analyze_prompt_health


def _health(prompt: str):
    analysis, _ = analyze_prompt(prompt)
    return analyze_prompt_health(prompt, analysis.task_categories, analysis.core)


def test_ambiguous_best_prompt_flags_missing_criteria() -> None:
    health = _health("What is the best AI model?")

    assert "decision criteria" in health.missing_signals
    assert any("best" in issue for issue in health.issues)


def test_simple_rewrite_is_not_over_penalized() -> None:
    health = _health("Rewrite this paragraph to be clearer: Our app helps teams do work better.")

    assert health.score >= 75
    assert "success criteria" not in health.missing_signals


def test_missing_pdf_attachment_is_flagged() -> None:
    health = _health("Summarize this attached PDF.")

    assert any("referenced attachment" in signal for signal in health.missing_signals)


def test_missing_screenshot_is_flagged() -> None:
    health = _health("Look at this screenshot and tell me what is wrong.")

    assert "image attachment" in health.missing_signals


def test_missing_screenshot_attachment_is_not_reported_twice() -> None:
    health = _health("Analyze this screenshot")

    duplicate_issues = [issue for issue in health.issues if "image attachment" in issue]

    assert len(duplicate_issues) == 1
