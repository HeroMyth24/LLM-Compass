import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from llm_compass.registry import load_registry, validate_registry


@contextmanager
def temp_dir() -> Iterator[Path]:
    root = Path.cwd() / ".tmp-tests" if os.name == "nt" else None
    if root is not None:
        root.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=root) as directory:
        yield Path(directory)


def test_registry_loads_default_files() -> None:
    registry = load_registry()

    assert registry.model_classes
    assert registry.models
    assert registry.models[0].status == "example"


def test_registry_loads_packaged_defaults_independent_of_cwd() -> None:
    original_cwd = Path.cwd()
    with temp_dir() as directory:
        os.chdir(directory)
        try:
            registry = load_registry()
        finally:
            os.chdir(original_cwd)

    assert registry.model_classes
    assert {model_class.id for model_class in registry.model_classes}


def test_registry_validate_reports_invalid_yaml() -> None:
    with temp_dir() as directory:
        (directory / "model_classes.yaml").write_text("model_classes: [", encoding="utf-8")
        (directory / "models.yaml").write_text("models: []", encoding="utf-8")
        (directory / "providers.yaml").write_text("providers: []", encoding="utf-8")
        (directory / "benchmark_sources.yaml").write_text("benchmark_sources: []", encoding="utf-8")

        result = validate_registry(directory)

    assert not result.valid
    assert result.errors


def test_registry_validate_rejects_empty_model_classes() -> None:
    with temp_dir() as directory:
        write_registry(directory, model_classes="model_classes: []\n")

        result = validate_registry(directory)

    assert not result.valid
    assert "model_classes must not be empty" in result.errors[0]


def test_registry_validate_rejects_missing_model_classes_key() -> None:
    with temp_dir() as directory:
        write_registry(directory, model_classes="not_model_classes: []\n")

        result = validate_registry(directory)

    assert not result.valid
    assert "model_classes must not be empty" in result.errors[0]


def test_registry_validate_rejects_invalid_model_class_entries() -> None:
    with temp_dir() as directory:
        write_registry(directory, model_classes="model_classes:\n  - id: incomplete\n")

        result = validate_registry(directory)

    assert not result.valid
    assert "Registry validation failed" in result.errors[0]


def test_registry_validate_rejects_incompatible_model_class_ids() -> None:
    with temp_dir() as directory:
        write_registry(
            directory,
            model_classes=(
                "model_classes:\n"
                "  - id: custom_only\n"
                "    name: Custom only\n"
                "    description: Valid shape but not a class emitted by the recommender.\n"
                "    strengths: []\n"
                "    weaknesses: []\n"
                "    best_for: []\n"
                "    avoid_for: []\n"
            ),
        )

        result = validate_registry(directory)

    assert not result.valid
    assert "missing required model classes" in result.errors[0]


def write_registry(directory: Path, *, model_classes: str) -> None:
    (directory / "model_classes.yaml").write_text(model_classes, encoding="utf-8")
    (directory / "models.yaml").write_text("models: []\n", encoding="utf-8")
    (directory / "providers.yaml").write_text("providers: []\n", encoding="utf-8")
    (directory / "benchmark_sources.yaml").write_text("benchmark_sources: []\n", encoding="utf-8")
