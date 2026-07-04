"""Input and output modality analyzers."""

from __future__ import annotations

from llm_compass.analyzer.base import SignalRule, make_result, match_signals
from llm_compass.models import AnalyzerResult, clamp_score

IMAGE_INPUT_OBJECTS = [
    "image",
    "screenshot",
    "photo",
    "diagram",
    "chart",
    "visual",
    "ui mockup",
]

IMAGE_INSPECTION_SIGNALS = [
    "analyze",
    "inspect",
    "review",
    "look at",
    "describe",
    "read",
    "extract",
    "ocr",
    "tell me what is wrong",
]

IMAGE_INPUT_CONTEXT_RULES = [
    SignalRule("attached image", 0.24),
    SignalRule("uploaded image", 0.24),
    SignalRule("this image", 0.24),
    SignalRule("reference image", 0.24),
    SignalRule("based on this image", 0.24),
    SignalRule("attached photo", 0.24),
    SignalRule("uploaded photo", 0.24),
    SignalRule("this photo", 0.24),
    SignalRule("based on this uploaded photo", 0.24),
    SignalRule("this screenshot", 0.24),
    SignalRule("attached screenshot", 0.24),
]

IMAGE_OUTPUT_OBJECTS = [
    "image",
    "logo",
    "illustration",
    "visual",
    "picture",
    "icon",
    "poster",
    "banner",
    "asset",
]

IMAGE_OUTPUT_VERBS = ["generate", "create", "make", "design", "render"]

IMAGE_OUTPUT_DIRECT_RULES = [
    SignalRule("draw", 0.24),
    SignalRule("illustrate", 0.24),
    SignalRule("image generation", 0.2),
]

IMAGE_PROMPT_WRITING_SIGNALS = [
    "prompt for an image",
    "image prompt",
    "prompt for midjourney",
    "midjourney prompt",
]

AUDIO_INPUT_RULES = [
    SignalRule("audio", 0.2),
    SignalRule("transcribe", 0.24),
    SignalRule("recording", 0.2),
]


def _is_image_prompt_writing(prompt: str) -> bool:
    lowered = prompt.casefold()
    return any(signal in lowered for signal in IMAGE_PROMPT_WRITING_SIGNALS)


def _has_image_input_intent(prompt: str) -> tuple[float, list[str]]:
    lowered = prompt.casefold()
    phrase_matches = match_signals(prompt, IMAGE_INPUT_CONTEXT_RULES)
    inspection_matches = [
        f"{verb} + image object"
        for verb in IMAGE_INSPECTION_SIGNALS
        if verb in lowered and any(image_object in lowered for image_object in IMAGE_INPUT_OBJECTS)
    ]
    matched = sorted(set(phrase_matches + inspection_matches))
    if not matched:
        return 0.08, []
    return clamp_score(0.28 + len(matched) * 0.2), matched


def _has_image_output_intent(prompt: str) -> tuple[float, list[str]]:
    if _is_image_prompt_writing(prompt):
        return 0.08, []
    lowered = prompt.casefold()
    direct_matches = match_signals(prompt, IMAGE_OUTPUT_DIRECT_RULES)
    paired_matches = [
        f"{verb} + {image_object}"
        for verb in IMAGE_OUTPUT_VERBS
        for image_object in IMAGE_OUTPUT_OBJECTS
        if verb in lowered and image_object in lowered
    ]
    matched = sorted(set(direct_matches + paired_matches))
    if not matched:
        return 0.08, []
    return clamp_score(0.28 + len(matched) * 0.18), matched


def analyze_input_modalities(prompt: str) -> AnalyzerResult:
    image_score, image_matches = _has_image_input_intent(prompt)
    audio_matches = match_signals(prompt, AUDIO_INPUT_RULES)
    matched = [f"image:{item}" for item in image_matches] + [
        f"audio:{item}" for item in audio_matches
    ]
    missing: list[str] = []
    if image_matches:
        missing.append("image attachment")
    if audio_matches:
        missing.append("audio attachment")
    score = clamp_score(max(image_score, 0.08 + len(audio_matches) * 0.22))
    label = "Image/audio input likely required" if matched else "Text input likely sufficient"
    return make_result(
        dimension="input_modalities_required",
        score=score,
        matched=matched,
        missing=missing,
        explanation=label,
    )


def analyze_output_modalities(prompt: str) -> AnalyzerResult:
    score, image_matches = _has_image_output_intent(prompt)
    matched = [f"image:{item}" for item in image_matches]
    label = "Non-text output may be requested." if matched else "Text output appears sufficient."
    return make_result(
        dimension="output_modalities_requested",
        score=score,
        matched=matched,
        explanation=label,
    )
