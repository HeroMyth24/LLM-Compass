"""Validate local registry files."""

from __future__ import annotations

from importlib.resources.abc import Traversable
from pathlib import Path

from llm_compass.config import DEFAULT_REGISTRY_RESOURCE
from llm_compass.models import RegistryValidationResult
from llm_compass.registry.loader import RegistryError, load_registry


def validate_registry(registry_dir: Path | Traversable | None = None) -> RegistryValidationResult:
    try:
        registry = load_registry(registry_dir or DEFAULT_REGISTRY_RESOURCE)
    except RegistryError as exc:
        return RegistryValidationResult(valid=False, errors=[str(exc)])

    warnings: list[str] = []
    if not registry.models:
        warnings.append("No model profiles are defined.")
    if registry.models and all(model.status == "example" for model in registry.models):
        warnings.append("All model profiles are examples; reports hide them by default.")
    if any(source.used_by_v0_1 for source in registry.benchmark_sources):
        warnings.append("benchmark_sources.yaml should remain unused by v0.1 recommendations.")
    return RegistryValidationResult(valid=True, warnings=warnings)
