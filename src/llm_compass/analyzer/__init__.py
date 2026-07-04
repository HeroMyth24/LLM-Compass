"""Prompt analysis orchestration."""

from __future__ import annotations

from llm_compass.analyzer.base import has_low_english_confidence
from llm_compass.analyzer.context_need import analyze_context_need
from llm_compass.analyzer.difficulty import analyze_difficulty, analyze_reasoning_depth
from llm_compass.analyzer.freshness import analyze_freshness_need
from llm_compass.analyzer.modality import analyze_input_modalities, analyze_output_modalities
from llm_compass.analyzer.privacy import analyze_privacy_sensitivity
from llm_compass.analyzer.task_classifier import analyze_task_category, classify_task_categories
from llm_compass.config import LONG_PROMPT_CHAR_THRESHOLD
from llm_compass.models import AnalysisBundle, Evidence
from llm_compass.scoring.engine import derive_scores


def analyze_prompt(prompt: str) -> tuple[AnalysisBundle, Evidence]:
    categories = classify_task_categories(prompt)
    reasoning = analyze_reasoning_depth(prompt)
    core = {
        "task_category": analyze_task_category(prompt, categories),
        "reasoning_depth": reasoning,
        "context_need": analyze_context_need(prompt, categories),
        "freshness_need": analyze_freshness_need(prompt),
        "input_modalities_required": analyze_input_modalities(prompt),
        "output_modalities_requested": analyze_output_modalities(prompt),
        "privacy_sensitivity": analyze_privacy_sensitivity(prompt),
    }
    core["difficulty"] = analyze_difficulty(prompt, categories, reasoning)
    core = dict(sorted(core.items()))
    derived = derive_scores(prompt, core, categories)
    analysis = AnalysisBundle(core=core, derived=derived, task_categories=categories)

    matched = sorted(
        {
            signal
            for result in [*core.values(), *derived.values()]
            for signal in result.matched_signals
        }
    )
    missing = sorted(
        {
            signal
            for result in [*core.values(), *derived.values()]
            for signal in result.missing_signals
        }
    )
    warnings = []
    if len(prompt) > LONG_PROMPT_CHAR_THRESHOLD:
        warnings.append("Very long prompt detected; context need may dominate model choice.")
    if has_low_english_confidence(prompt):
        warnings.append("Unicode/non-English text detected; v0.1 analysis is English-first.")
    return analysis, Evidence(matched_signals=matched, missing_signals=missing, warnings=warnings)
