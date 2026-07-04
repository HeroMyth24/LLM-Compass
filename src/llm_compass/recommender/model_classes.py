"""Model-class lookup helpers."""

from __future__ import annotations

from llm_compass.models import ModelClassProfile, Registry


def model_class_by_id(registry: Registry) -> dict[str, ModelClassProfile]:
    return {model_class.id: model_class for model_class in registry.model_classes}
