import json
from pathlib import Path

from rich.console import Console

from llm_compass.registry import load_registry
from llm_compass.report_builder import build_report
from llm_compass.reporting import render_json, render_markdown, render_terminal


def test_markdown_report_contains_golden_sections() -> None:
    registry = load_registry()
    report = build_report(
        "Review my Rust emulator architecture and identify memory model risks.",
        registry,
    )
    rendered = render_markdown(report)
    sections = Path("tests/fixtures/rust_code_review_expected_sections.txt").read_text(
        encoding="utf-8"
    )

    for section in sections.splitlines():
        assert section in rendered


def test_json_report_shape_is_versioned() -> None:
    registry = load_registry()
    report = build_report("Rewrite this paragraph to be clearer: hello there.", registry)
    payload = json.loads(render_json(report))

    assert payload["schema_version"] == "0.1"
    assert payload["app_version"] == "0.1.0"
    assert "prompt_summary" in payload
    assert "evidence" in payload
    assert "core" in payload["analysis"]
    assert "derived" in payload["analysis"]
    assert "prompt_health" in payload
    assert "strategy" in payload
    assert "recommendations" in payload
    assert "limitations" in payload


def test_sensitive_prompt_is_redacted_by_default() -> None:
    registry = load_registry()
    secret = "example-secret-value"
    report = build_report(
        f"Here is my API key: {secret}. Tell me if it looks valid.",
        registry,
    )
    rendered_json = render_json(report)
    rendered_markdown = render_markdown(report)
    console = Console(record=True, width=120)
    render_terminal(report, console)
    rendered_terminal = console.export_text()

    assert secret not in rendered_json
    assert secret not in rendered_markdown
    assert secret not in rendered_terminal
    assert report.redaction_notice is not None


def test_include_prompt_opt_in_can_include_sensitive_prompt() -> None:
    registry = load_registry()
    report = build_report(
        "Here is my API key: example-secret-value. Tell me if it looks valid.",
        registry,
        include_prompt=True,
    )

    assert report.original_prompt is not None
    assert "example-secret-value" in report.original_prompt


def test_terminal_report_uses_human_dimension_labels() -> None:
    registry = load_registry()
    report = build_report("Look at this screenshot and tell me what is wrong.", registry)
    console = Console(record=True, width=120)

    render_terminal(report, console)
    rendered = console.export_text()

    assert "Input Modalities Required" in rendered
    assert "input_modalities_required" not in rendered
