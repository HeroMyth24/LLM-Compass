"""Command line interface for LLM Compass."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from llm_compass import __version__
from llm_compass.config import APP_NAME, DEFAULT_EXAMPLES_RESOURCE
from llm_compass.registry import RegistryError, load_registry, validate_registry
from llm_compass.report_builder import build_report
from llm_compass.reporting import render_json, render_markdown, render_terminal

app = typer.Typer(
    help=(
        "Offline prompt triage and model-class recommendations. "
        "No provider calls, routing, telemetry, or network requests at runtime."
    ),
    no_args_is_help=True,
)
registry_app = typer.Typer(help="Validate local model-class and registry metadata.")
app.add_typer(registry_app, name="registry")

VALID_FORMATS = {"terminal", "json", "markdown"}


def _fail(message: str, code: int = 1) -> None:
    typer.echo(f"Error: {message}", err=True)
    raise typer.Exit(code)


def _load_prompt(prompt: str | None, file_path: Path | None) -> str:
    if prompt is not None and file_path is not None:
        _fail("Provide either prompt text or --file, not both.", code=2)
    if prompt is None and file_path is None:
        _fail("Provide prompt text or --file.", code=2)
    if file_path is not None:
        if not file_path.exists():
            _fail(f"Prompt file does not exist: {file_path}", code=2)
        if not file_path.is_file():
            _fail(f"Prompt path is not a file: {file_path}", code=2)
        try:
            loaded = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            _fail(f"Prompt file is not valid UTF-8: {file_path}", code=2)
        prompt_text = loaded
    else:
        prompt_text = prompt or ""
    if not prompt_text.strip():
        _fail("Prompt cannot be empty.", code=2)
    return prompt_text


def _version_callback(show_version: bool) -> None:
    if show_version:
        typer.echo(f"{APP_NAME} {__version__}")
        raise typer.Exit(0)


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option(
            "--version",
            callback=_version_callback,
            help="Show the installed LLM Compass version and exit.",
            is_eager=True,
        ),
    ] = False,
) -> None:
    """Analyze prompts locally and recommend honest model-class workflows."""


@app.command()
def analyze(
    prompt: Annotated[
        str | None,
        typer.Argument(
            help="Prompt text to analyze. Omit this when using --file.",
        ),
    ] = None,
    file: Annotated[
        Path | None,
        typer.Option(
            "--file",
            "-f",
            help="Read one UTF-8 prompt from a text file instead of an argument.",
        ),
    ] = None,
    output_format: Annotated[
        str,
        typer.Option(
            "--format",
            help="Report format: terminal, json, or markdown.",
        ),
    ] = "terminal",
    include_model_examples: Annotated[
        bool,
        typer.Option(
            "--include-model-examples",
            help="Show example matching model profiles from the local registry.",
        ),
    ] = False,
    include_prompt: Annotated[
        bool,
        typer.Option(
            "--include-prompt",
            help=(
                "Include the original prompt in the report, even when sensitive "
                "content is detected."
            ),
        ),
    ] = False,
    registry_dir: Annotated[
        Path | None,
        typer.Option("--registry-dir", help="Override registry directory.", hidden=True),
    ] = None,
) -> None:
    """Analyze a prompt and recommend model classes/workflow strategy."""
    normalized_format = output_format.casefold()
    if normalized_format not in VALID_FORMATS:
        _fail("Unsupported --format. Use terminal, json, or markdown.", code=2)

    prompt_text = _load_prompt(prompt, file)
    try:
        registry = load_registry(registry_dir)
    except RegistryError as exc:
        _fail(str(exc), code=1)

    report = build_report(
        prompt_text,
        registry,
        include_model_examples=include_model_examples,
        include_prompt=include_prompt,
    )
    if normalized_format == "json":
        typer.echo(render_json(report))
    elif normalized_format == "markdown":
        typer.echo(render_markdown(report))
    else:
        render_terminal(report, Console())


@registry_app.command("validate")
def registry_validate(
    registry_dir: Annotated[
        Path | None,
        typer.Option("--registry-dir", help="Override registry directory.", hidden=True),
    ] = None,
) -> None:
    """Validate model classes, model profiles, providers, and benchmark metadata."""
    result = validate_registry(registry_dir)
    if not result.valid:
        for error in result.errors:
            typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1)
    typer.echo("Registry valid.")
    for warning in result.warnings:
        typer.echo(f"Warning: {warning}", err=True)


@app.command()
def examples(
    examples_dir: Annotated[
        Path | None,
        typer.Option("--examples-dir", help="Override examples directory.", hidden=True),
    ] = None,
) -> None:
    """List packaged example prompt files for quick local smoke tests."""
    source = examples_dir or DEFAULT_EXAMPLES_RESOURCE
    if isinstance(source, Path):
        if not source.exists():
            _fail(f"Examples directory does not exist: {source}", code=1)
        file_names = [path.name for path in sorted(source.glob("*.txt"))]
    else:
        if not source.is_dir():
            _fail(f"Examples directory does not exist: {source}", code=1)
        resource_files = sorted(
            [item for item in source.iterdir() if item.is_file() and item.name.endswith(".txt")],
            key=lambda item: item.name,
        )
        file_names = [item.name for item in resource_files]
    if not file_names:
        typer.echo("No example prompts found.")
        return
    typer.echo(f"{APP_NAME} example prompts:")
    for name in file_names:
        typer.echo(f"- {name}")


if __name__ == "__main__":
    app()
