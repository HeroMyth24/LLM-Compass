"""Load the local YAML registry."""

from __future__ import annotations

from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from llm_compass.config import DEFAULT_REGISTRY_RESOURCE
from llm_compass.models import Registry

RegistrySource = Path | Traversable

REQUIRED_MODEL_CLASS_IDS = {
    "balanced_general_model",
    "creative_writing",
    "fast_budget_model",
    "frontier_coding_reasoning",
    "frontier_reasoning",
    "image_generation",
    "local_private_model",
    "long_context_specialist",
    "vision_capable",
    "web_augmented_research",
}


class RegistryError(RuntimeError):
    """Raised when registry files cannot be loaded or validated."""


def _child(directory: RegistrySource, name: str) -> RegistrySource:
    if isinstance(directory, Path):
        return directory / name
    return directory.joinpath(name)


def _read_yaml(path: RegistrySource) -> dict[str, Any]:
    if not path.is_file():
        raise RegistryError(f"Missing registry file: {path}")
    try:
        with path.open("r", encoding="utf-8") as handle:
            loaded = yaml.safe_load(handle)
    except UnicodeDecodeError as exc:
        raise RegistryError(f"Registry file is not valid UTF-8: {path}") from exc
    except yaml.YAMLError as exc:
        raise RegistryError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise RegistryError(f"Registry file must contain a mapping: {path}")
    return loaded


def load_registry(registry_dir: RegistrySource | None = None) -> Registry:
    directory = registry_dir or DEFAULT_REGISTRY_RESOURCE
    model_classes = _read_yaml(_child(directory, "model_classes.yaml")).get("model_classes", [])
    models = _read_yaml(_child(directory, "models.yaml")).get("models", [])
    providers = _read_yaml(_child(directory, "providers.yaml")).get("providers", [])
    benchmark_sources = _read_yaml(_child(directory, "benchmark_sources.yaml")).get(
        "benchmark_sources", []
    )
    try:
        registry = Registry(
            model_classes=model_classes,
            models=models,
            providers=providers,
            benchmark_sources=benchmark_sources,
        )
    except ValidationError as exc:
        raise RegistryError(f"Registry validation failed: {exc}") from exc

    if not registry.model_classes:
        raise RegistryError("Registry validation failed: model_classes must not be empty.")

    class_ids = {item.id for item in registry.model_classes}
    missing_required = sorted(REQUIRED_MODEL_CLASS_IDS - class_ids)
    if missing_required:
        raise RegistryError(
            "Registry validation failed: missing required model classes: "
            + ", ".join(missing_required)
        )

    provider_ids = {item.id for item in registry.providers}
    errors = []
    for model in registry.models:
        missing_classes = [
            model_class for model_class in model.model_class if model_class not in class_ids
        ]
        if missing_classes:
            errors.append(f"{model.id} references unknown model classes: {missing_classes}")
        if model.provider not in provider_ids:
            errors.append(f"{model.id} references unknown provider: {model.provider}")
    if errors:
        raise RegistryError("; ".join(errors))
    return registry
