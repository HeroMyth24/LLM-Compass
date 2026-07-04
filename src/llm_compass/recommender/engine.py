"""Build model-class recommendations and strategy advice."""

from __future__ import annotations

from llm_compass.models import (
    AnalysisBundle,
    ModelClassProfile,
    PromptHealthResult,
    Recommendation,
    Registry,
    StrategyAdvice,
    clamp_score,
)
from llm_compass.recommender.model_classes import model_class_by_id


def _top_category_ids(analysis: AnalysisBundle) -> set[str]:
    return {category.id for category in analysis.task_categories[:4]}


DOCUMENT_OR_CONTEXT_MISSING = {
    "document content",
    "file content",
    "PDF/document content",
    "referenced attachment",
    "referenced file",
    "relevant files",
    "repository context",
}
MEDIA_MISSING = {"audio attachment", "image attachment"}
CODE_REQUIRED_SIGNALS = {"class", "code", "codebase", "function", "repository"}


def _missing_required_inputs(analysis: AnalysisBundle) -> list[str]:
    core = analysis.core
    context_missing = set(core["context_need"].missing_signals)
    modality_missing = set(core["input_modalities_required"].missing_signals)
    task_signals = set(core["task_category"].matched_signals)

    required = (context_missing | modality_missing) & (DOCUMENT_OR_CONTEXT_MISSING | MEDIA_MISSING)
    if "code sample" in context_missing and task_signals & CODE_REQUIRED_SIGNALS:
        required.add("code sample")

    priority = {
        "image attachment": 0,
        "audio attachment": 1,
        "referenced attachment": 2,
        "PDF/document content": 3,
        "document content": 4,
        "file content": 5,
        "referenced file": 6,
        "code sample": 7,
        "relevant files": 8,
        "repository context": 9,
    }
    return sorted(required, key=lambda signal: (priority.get(signal, 99), signal))


def _has_document_or_context_gap(missing_inputs: list[str]) -> bool:
    return bool(set(missing_inputs) & (DOCUMENT_OR_CONTEXT_MISSING | {"code sample"}))


def _format_missing_inputs(missing_inputs: list[str]) -> str:
    if not missing_inputs:
        return "required input"
    if len(missing_inputs) == 1:
        return missing_inputs[0]
    return ", ".join(missing_inputs[:-1]) + f", and {missing_inputs[-1]}"


def _choose_class_ids(
    analysis: AnalysisBundle, health: PromptHealthResult
) -> list[tuple[str, float, str]]:
    core = analysis.core
    derived = analysis.derived
    categories = _top_category_ids(analysis)
    missing_inputs = _missing_required_inputs(analysis)
    picks: list[tuple[str, float, str]] = []

    if core["privacy_sensitivity"].score >= 0.65:
        picks.append(
            (
                "local_private_model",
                0.84,
                "The prompt contains privacy-sensitive or secret-like signals.",
            )
        )
    if "image attachment" in missing_inputs or core["input_modalities_required"].score >= 0.45:
        picks.append(
            (
                "vision_capable",
                0.86 if "image attachment" in missing_inputs else 0.82,
                "The task appears to require inspecting an image, screenshot, chart, or diagram.",
            )
        )
    if _has_document_or_context_gap(missing_inputs):
        picks.append(
            (
                "long_context_specialist",
                0.86,
                "The task references missing documents, files, code, or attachment context.",
            )
        )
    if core["output_modalities_requested"].score >= 0.45:
        picks.append(
            (
                "image_generation",
                0.82,
                "The requested output appears to be an image or visual asset.",
            )
        )
    if core["freshness_need"].score >= 0.55:
        picks.append(
            (
                "web_augmented_research",
                0.8,
                "The prompt asks for current information, source-sensitive facts, "
                "or recent changes.",
            )
        )
    if derived["coding_intensity"].score >= 0.5 and core["reasoning_depth"].score >= 0.45:
        picks.append(
            (
                "frontier_coding_reasoning",
                clamp_score(0.62 + core["reasoning_depth"].score * 0.26),
                "The prompt combines coding context with architecture, review, debugging, "
                "or risk analysis.",
            )
        )
    elif core["reasoning_depth"].score >= 0.6:
        picks.append(
            (
                "frontier_reasoning",
                clamp_score(0.58 + core["reasoning_depth"].score * 0.24),
                "The prompt requires multi-step reasoning and tradeoff-heavy judgment.",
            )
        )
    if core["context_need"].score >= 0.65:
        picks.append(
            (
                "long_context_specialist",
                clamp_score(0.58 + core["context_need"].score * 0.26),
                "The task depends on large or missing context such as files, documents, or code.",
            )
        )
    if "creative_writing" in categories:
        picks.append(
            (
                "creative_writing",
                clamp_score(0.58 + analysis.derived["creativity_need"].score * 0.28),
                "The prompt asks for story, style, tone, characters, or creative drafting.",
            )
        )
    if (
        "simple_transformation" in categories
        and core["difficulty"].score < 0.45
        and not missing_inputs
    ):
        picks.append(
            (
                "fast_budget_model",
                0.78,
                "The task looks like a low-risk rewrite, formatting, translation, "
                "or short summary.",
            )
        )
    if not picks:
        picks.append(
            (
                "balanced_general_model",
                0.58 if health.score >= 60 else 0.46,
                "No strong specialized requirement was detected.",
            )
        )

    deduped: dict[str, tuple[str, float, str]] = {}
    for class_id, confidence, reason in picks:
        existing = deduped.get(class_id)
        if existing is None or confidence > existing[1]:
            deduped[class_id] = (class_id, confidence, reason)
    return sorted(deduped.values(), key=lambda item: item[1], reverse=True)[:4]


def _example_models_for_class(registry: Registry, class_id: str) -> list[str]:
    return [
        model.name
        for model in registry.models
        if class_id in model.model_class and model.status in {"example", "community", "verified"}
    ][:3]


def _recommendation_from_class(
    profile: ModelClassProfile,
    confidence: float,
    reason: str,
    examples: list[str],
) -> Recommendation:
    return Recommendation(
        model_class=profile.id,
        name=profile.name,
        confidence=confidence,
        reason=reason,
        tradeoffs=profile.weaknesses[:3],
        use_when=profile.best_for[:4],
        avoid_when=profile.avoid_for[:4],
        example_models=examples,
    )


def build_recommendations(
    analysis: AnalysisBundle,
    prompt_health: PromptHealthResult,
    registry: Registry,
    include_model_examples: bool = False,
) -> list[Recommendation]:
    class_map = model_class_by_id(registry)
    recommendations: list[Recommendation] = []
    for class_id, confidence, reason in _choose_class_ids(analysis, prompt_health):
        profile = class_map.get(class_id)
        if profile is None:
            continue
        examples = _example_models_for_class(registry, class_id) if include_model_examples else []
        recommendations.append(_recommendation_from_class(profile, confidence, reason, examples))
    return recommendations


def build_strategy(analysis: AnalysisBundle, health: PromptHealthResult) -> StrategyAdvice:
    core = analysis.core
    derived = analysis.derived
    categories = _top_category_ids(analysis)
    missing_inputs = _missing_required_inputs(analysis)

    avoid: list[str] = [
        "Treating the recommendation as a live provider ranking.",
        "Assuming local registry metadata reflects current pricing or availability.",
    ]
    cost_tip = None
    privacy_tip = None
    escalation = None

    if core["privacy_sensitivity"].score >= 0.65:
        privacy_tip = (
            "Use a local/private model or redact sensitive content before using hosted providers."
        )
        avoid.append("Pasting secrets or customer data into a hosted model without review.")

    if missing_inputs:
        missing_text = _format_missing_inputs(missing_inputs)
        primary = f"Provide or attach the missing {missing_text} before choosing a model."
        if (
            "image attachment" in missing_inputs
            and core["output_modalities_requested"].score >= 0.45
        ):
            primary += (
                " Once it is available, use a vision-capable workflow to inspect the "
                "reference image, then use an image generation model for the new visual output."
            )
        elif "image attachment" in missing_inputs:
            primary += " Once it is available, use a vision-capable model for the visual analysis."
        elif _has_document_or_context_gap(missing_inputs):
            primary += (
                " Once it is available, use a long-context or tool-assisted workflow "
                "if the material is large."
            )
        cost_tip = "Do not spend premium tokens until the missing input is available."
        escalation = (
            "Escalate after the missing input is provided if the task is still "
            "reasoning-heavy, high-stakes, or too large for the chosen model."
        )
    elif core["privacy_sensitivity"].score >= 0.65:
        primary = (
            "Use a local/private model or redact sensitive content before using hosted providers."
        )
        cost_tip = "Spend effort on redaction before spending tokens on hosted model calls."
        escalation = (
            "Escalate only after secrets, credentials, or private data have been removed "
            "or a local/private workflow is available."
        )
    elif "simple_transformation" in categories and core["difficulty"].score < 0.45:
        primary = (
            "Use a fast budget model for the rewrite, formatting, translation, or short summary."
        )
        cost_tip = (
            "Do not spend premium tokens on cleanup-only work unless quality requirements change."
        )
        escalation = (
            "Escalate only if the task becomes reasoning-heavy or requires domain expertise."
        )
    elif derived["coding_intensity"].score >= 0.5 and core["reasoning_depth"].score >= 0.45:
        primary = "Use a frontier coding/reasoning model for the first architecture or review pass."
        cost_tip = (
            "Use a cheaper model for final formatting, summaries, or rewriting "
            "after the hard review."
        )
        escalation = (
            "Escalate to long-context or tool-assisted workflows if code files, "
            "traces, or tests are needed."
        )
    elif core["freshness_need"].score >= 0.55:
        primary = "Use a web-capable research workflow with dated sources and citations."
        cost_tip = "Use a smaller model for drafting once current sources are gathered."
        escalation = (
            "Escalate if the answer affects legal, financial, medical, or safety decisions."
        )
    elif (
        core["input_modalities_required"].score >= 0.45
        and core["output_modalities_requested"].score >= 0.45
    ):
        primary = (
            "Use a vision-capable workflow to inspect the reference image, then use "
            "an image generation model for the new visual output."
        )
        cost_tip = "Draft and refine the visual brief before spending image-generation calls."
        escalation = "Provide the reference image before expecting useful visual iteration."
    elif core["input_modalities_required"].score >= 0.45:
        primary = (
            "Use a vision-capable model and provide the actual image, screenshot, "
            "chart, or diagram."
        )
        escalation = "Escalate to a text-only fallback only if the visual input cannot be provided."
    elif core["output_modalities_requested"].score >= 0.45:
        primary = (
            "Use an image generation model for the visual output, then a text model "
            "for critique or iteration."
        )
        cost_tip = "Draft the visual brief with a cheap text model before using image generation."
    elif "creative_writing" in categories:
        primary = (
            "Use a creative writing model or strong general model with explicit tone "
            "and style constraints."
        )
        cost_tip = (
            "Use cheaper models for variant generation, then a stronger model for final polish."
        )
    else:
        primary = (
            "Use a balanced general model; upgrade only if the prompt becomes "
            "ambiguous or high-stakes."
        )
        cost_tip = (
            "Start inexpensive, then escalate if the first answer misses important reasoning."
        )

    if health.score < 60:
        escalation = (
            "Improve the prompt before paying for a premium model; missing context "
            "may dominate quality."
        )

    return StrategyAdvice(
        primary_action=primary,
        cost_saving_tip=cost_tip,
        privacy_tip=privacy_tip,
        escalation_condition=escalation,
        avoid=avoid,
    )
