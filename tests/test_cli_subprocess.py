from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


@dataclass(frozen=True)
class CliResult:
    returncode: int
    stdout: str
    stderr: str


@contextmanager
def workspace_temp_dir() -> Iterator[Path]:
    temp_root = ROOT / ".tmp-tests"
    temp_root.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=temp_root) as directory:
        yield Path(directory)


def _run_cli(args: list[str], cwd: Path | None = None) -> CliResult:
    env = os.environ.copy()
    existing_pythonpath = env.get("PYTHONPATH")
    env["PYTHONPATH"] = (
        str(SRC) if not existing_pythonpath else str(SRC) + os.pathsep + existing_pythonpath
    )
    working_directory = cwd or ROOT
    stdout_path = working_directory / "stdout.txt"
    stderr_path = working_directory / "stderr.txt"
    with (
        stdout_path.open("w", encoding="utf-8") as stdout_file,
        stderr_path.open("w", encoding="utf-8") as stderr_file,
    ):
        completed = subprocess.run(
            [sys.executable, "-m", "llm_compass.cli", *args],
            cwd=working_directory,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=stdout_file,
            stderr=stderr_file,
            text=True,
            close_fds=True,
            check=False,
        )
    return CliResult(
        returncode=completed.returncode,
        stdout=stdout_path.read_text(encoding="utf-8"),
        stderr=stderr_path.read_text(encoding="utf-8"),
    )


def test_subprocess_json_success_writes_only_json_stdout() -> None:
    with workspace_temp_dir() as directory:
        result = _run_cli(
            ["analyze", "Rewrite this sentence to be clearer: hello there.", "--format", "json"],
            cwd=directory,
        )

    assert result.returncode == 0
    assert result.stderr == ""
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "0.1"


def test_subprocess_user_error_does_not_contaminate_stdout() -> None:
    with workspace_temp_dir() as directory:
        result = _run_cli(["analyze", "", "--format", "json"], cwd=directory)

    assert result.returncode == 2
    assert result.stdout == ""
    assert "Prompt cannot be empty" in result.stderr


def test_subprocess_registry_error_does_not_contaminate_stdout() -> None:
    with workspace_temp_dir() as directory:
        (directory / "model_classes.yaml").write_text("model_classes: [", encoding="utf-8")
        (directory / "models.yaml").write_text("models: []", encoding="utf-8")
        (directory / "providers.yaml").write_text("providers: []", encoding="utf-8")
        (directory / "benchmark_sources.yaml").write_text("benchmark_sources: []", encoding="utf-8")

        result = _run_cli(
            [
                "analyze",
                "hello",
                "--format",
                "json",
                "--registry-dir",
                str(directory),
            ],
            cwd=directory,
        )

    assert result.returncode == 1
    assert result.stdout == ""
    assert "Invalid YAML" in result.stderr


def test_subprocess_version_is_single_human_readable_line() -> None:
    with workspace_temp_dir() as directory:
        result = _run_cli(["--version"], cwd=directory)
    lines = result.stdout.strip().splitlines()

    assert result.returncode == 0
    assert result.stderr == ""
    assert lines == ["LLM Compass 0.1.0"]
