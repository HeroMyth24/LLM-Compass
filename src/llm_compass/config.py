"""Shared configuration for LLM Compass."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

APP_NAME = "LLM Compass"
PROJECT_SLUG = "llm-compass"
SCHEMA_VERSION = "0.1"

PACKAGE_ROOT = Path(__file__).resolve().parent
PACKAGE_DATA_ROOT = files("llm_compass") / "data"
DEFAULT_REGISTRY_RESOURCE = PACKAGE_DATA_ROOT / "registry"
DEFAULT_EXAMPLES_RESOURCE = PACKAGE_DATA_ROOT / "examples" / "prompts"

LONG_PROMPT_CHAR_THRESHOLD = 12_000
