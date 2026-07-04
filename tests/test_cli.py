import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from typer.testing import CliRunner

from llm_compass.cli import app

runner = CliRunner()


@contextmanager
def temp_dir() -> Iterator[Path]:
    root = Path.cwd() / ".tmp-tests" if os.name == "nt" else None
    if root is not None:
        root.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=root) as directory:
        yield Path(directory)


def test_cli_direct_prompt_json_output_is_valid() -> None:
    result = runner.invoke(
        app,
        [
            "analyze",
            "Review my Rust emulator architecture and identify memory model risks.",
            "--format",
            "json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["schema_version"] == "0.1"
    assert "LLM Compass Report" not in result.output


def test_cli_file_input_json_output() -> None:
    with temp_dir() as directory:
        prompt_file = directory / "prompt.txt"
        prompt_file.write_text(
            "Rewrite this paragraph to be clearer: hello there.", encoding="utf-8"
        )

        result = runner.invoke(app, ["analyze", "--file", str(prompt_file), "--format", "json"])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["recommendations"][0]["model_class"] == "fast_budget_model"


def test_cli_markdown_contains_expected_sections() -> None:
    result = runner.invoke(app, ["analyze", "Create a logo for my app.", "--format", "markdown"])

    assert result.exit_code == 0, result.output
    assert "## Recommended Strategy" in result.output
    assert "## Recommended Model Classes" in result.output


def test_cli_registry_validate() -> None:
    result = runner.invoke(app, ["registry", "validate"])

    assert result.exit_code == 0, result.output
    assert "Registry valid." in result.output


def test_cli_examples_lists_prompts() -> None:
    result = runner.invoke(app, ["examples"])

    assert result.exit_code == 0, result.output
    assert "rust_code_review.txt" in result.output


def test_cli_empty_prompt_exits_two() -> None:
    result = runner.invoke(app, ["analyze", "", "--format", "json"])

    assert result.exit_code == 2
    assert "Prompt cannot be empty" in result.output


def test_cli_prompt_and_file_exits_two() -> None:
    with temp_dir() as directory:
        prompt_file = directory / "prompt.txt"
        prompt_file.write_text("hello", encoding="utf-8")

        result = runner.invoke(app, ["analyze", "hello", "--file", str(prompt_file)])

    assert result.exit_code == 2
    assert "either prompt text or --file" in result.output


def test_cli_missing_file_exits_two() -> None:
    result = runner.invoke(app, ["analyze", "--file", "missing.txt"])

    assert result.exit_code == 2
    assert "does not exist" in result.output


def test_cli_unsupported_format_exits_two() -> None:
    result = runner.invoke(app, ["analyze", "hello", "--format", "xml"])

    assert result.exit_code == 2
    assert "Unsupported --format" in result.output


def test_cli_invalid_registry_exits_one() -> None:
    with temp_dir() as directory:
        (directory / "model_classes.yaml").write_text("model_classes: [", encoding="utf-8")
        (directory / "models.yaml").write_text("models: []", encoding="utf-8")
        (directory / "providers.yaml").write_text("providers: []", encoding="utf-8")
        (directory / "benchmark_sources.yaml").write_text("benchmark_sources: []", encoding="utf-8")

        result = runner.invoke(
            app,
            ["analyze", "hello", "--format", "json", "--registry-dir", str(directory)],
        )

    assert result.exit_code == 1
    assert "Invalid YAML" in result.output


def test_cli_analyze_rejects_empty_model_classes() -> None:
    with temp_dir() as directory:
        (directory / "model_classes.yaml").write_text("model_classes: []\n", encoding="utf-8")
        (directory / "models.yaml").write_text("models: []\n", encoding="utf-8")
        (directory / "providers.yaml").write_text("providers: []\n", encoding="utf-8")
        (directory / "benchmark_sources.yaml").write_text(
            "benchmark_sources: []\n", encoding="utf-8"
        )

        result = runner.invoke(
            app,
            ["analyze", "hello", "--format", "json", "--registry-dir", str(directory)],
        )

    assert result.exit_code == 1
    assert "model_classes must not be empty" in result.output
