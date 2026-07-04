"""Typed schemas used across analysis, registry loading, and reporting."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

ModelStatus = Literal["example", "community", "verified", "deprecated"]


def clamp_score(value: float) -> float:
    """Clamp a heuristic score into the public 0..1 range."""
    return round(max(0.0, min(1.0, value)), 3)


def label_for_score(score: float) -> str:
    if score >= 0.78:
        return "High"
    if score >= 0.58:
        return "Medium-High"
    if score >= 0.38:
        return "Medium"
    if score >= 0.18:
        return "Low-Medium"
    return "Low"


def health_label(score: int) -> str:
    if score >= 85:
        return "Strong"
    if score >= 70:
        return "Good"
    if score >= 50:
        return "Needs work"
    return "Weak"


def confidence_band(confidence: float) -> str:
    if confidence >= 0.78:
        return "High"
    if confidence >= 0.58:
        return "Medium-High"
    if confidence >= 0.38:
        return "Medium"
    return "Low"


class TaskCategoryScore(BaseModel):
    id: str
    label: str
    confidence: float
    matched_signals: list[str] = Field(default_factory=list)

    @field_validator("confidence")
    @classmethod
    def _clamp_confidence(cls, value: float) -> float:
        return clamp_score(value)


class AnalyzerResult(BaseModel):
    dimension: str
    score: float
    label: str
    confidence: float
    matched_signals: list[str] = Field(default_factory=list)
    missing_signals: list[str] = Field(default_factory=list)
    explanation: str
    derived_from: list[str] = Field(default_factory=list)

    @field_validator("score", "confidence")
    @classmethod
    def _clamp_numeric(cls, value: float) -> float:
        return clamp_score(value)


class PromptHealthResult(BaseModel):
    score: int
    label: str
    confidence: float
    issues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    matched_signals: list[str] = Field(default_factory=list)
    missing_signals: list[str] = Field(default_factory=list)
    explanation: str

    @field_validator("score")
    @classmethod
    def _clamp_health(cls, value: int) -> int:
        return max(0, min(100, value))

    @field_validator("confidence")
    @classmethod
    def _clamp_confidence(cls, value: float) -> float:
        return clamp_score(value)


class Evidence(BaseModel):
    matched_signals: list[str] = Field(default_factory=list)
    missing_signals: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class AnalysisBundle(BaseModel):
    core: dict[str, AnalyzerResult]
    derived: dict[str, AnalyzerResult]
    task_categories: list[TaskCategoryScore]


class StrategyAdvice(BaseModel):
    primary_action: str
    cost_saving_tip: str | None = None
    privacy_tip: str | None = None
    escalation_condition: str | None = None
    avoid: list[str] = Field(default_factory=list)


class Recommendation(BaseModel):
    model_class: str
    name: str
    confidence: float
    reason: str
    tradeoffs: list[str] = Field(default_factory=list)
    use_when: list[str] = Field(default_factory=list)
    avoid_when: list[str] = Field(default_factory=list)
    example_models: list[str] = Field(default_factory=list)

    @field_validator("confidence")
    @classmethod
    def _clamp_confidence(cls, value: float) -> float:
        return clamp_score(value)


class PricingProfile(BaseModel):
    input_per_million_tokens_usd: float | None = None
    output_per_million_tokens_usd: float | None = None


class Modalities(BaseModel):
    input: list[str] = Field(default_factory=lambda: ["text"])
    output: list[str] = Field(default_factory=lambda: ["text"])


class ModelClassProfile(BaseModel):
    id: str
    name: str
    description: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    best_for: list[str] = Field(default_factory=list)
    avoid_for: list[str] = Field(default_factory=list)


class ModelProfile(BaseModel):
    id: str
    name: str
    provider: str
    status: ModelStatus
    model_class: list[str]
    context_window: int
    modalities: Modalities
    supports_tools: bool
    supports_vision: bool
    supports_audio: bool
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    pricing: PricingProfile
    last_verified: date
    source_url: str
    notes: str


class ProviderProfile(BaseModel):
    id: str
    name: str
    status: ModelStatus
    source_url: str
    last_verified: date
    notes: str


class BenchmarkSource(BaseModel):
    id: str
    name: str
    enabled: bool = False
    used_by_v0_1: bool = False
    source_url: str
    notes: str


class Registry(BaseModel):
    model_classes: list[ModelClassProfile]
    models: list[ModelProfile]
    providers: list[ProviderProfile]
    benchmark_sources: list[BenchmarkSource]


class RegistryValidationResult(BaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class Report(BaseModel):
    schema_version: str
    app_version: str
    prompt_summary: str
    original_prompt: str | None = None
    redaction_notice: str | None = None
    evidence: Evidence
    analysis: AnalysisBundle
    prompt_health: PromptHealthResult
    strategy: StrategyAdvice
    recommendations: list[Recommendation]
    limitations: list[str]
