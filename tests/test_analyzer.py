import pytest

from llm_compass.analyzer import analyze_prompt


def test_task_category_supports_multiple_labels() -> None:
    analysis, _ = analyze_prompt(
        "Research the latest Python web frameworks and recommend one for my SaaS backend."
    )

    category_ids = {category.id for category in analysis.task_categories}

    assert "research" in category_ids
    assert "coding_architecture" in category_ids
    assert "product_decision" in category_ids


def test_screenshot_prompt_requires_image_input() -> None:
    analysis, _ = analyze_prompt("Look at this screenshot and tell me what is wrong.")

    result = analysis.core["input_modalities_required"]

    assert result.score >= 0.45
    assert "image attachment" in result.missing_signals


@pytest.mark.parametrize(
    "prompt",
    [
        "Generate an image of a cat",
        "Create a logo for my bakery",
        "Draw a robot in a cyberpunk city",
    ],
)
def test_image_output_prompts_do_not_require_image_input(prompt: str) -> None:
    analysis, _ = analyze_prompt(prompt)

    assert analysis.core["input_modalities_required"].score < 0.35
    assert analysis.core["input_modalities_required"].missing_signals == []
    assert analysis.core["output_modalities_requested"].score >= 0.45


@pytest.mark.parametrize(
    "prompt",
    [
        "Analyze this screenshot",
        "Describe the attached photo",
        "Look at this image and tell me what is wrong",
    ],
)
def test_image_input_prompts_require_missing_image(prompt: str) -> None:
    analysis, _ = analyze_prompt(prompt)

    assert analysis.core["input_modalities_required"].score >= 0.45
    assert analysis.core["output_modalities_requested"].score < 0.35
    assert "image attachment" in analysis.core["input_modalities_required"].missing_signals


@pytest.mark.parametrize(
    "prompt",
    [
        "Use this reference image to generate a logo",
        "Create a new image based on this uploaded photo",
    ],
)
def test_image_reference_generation_prompts_detect_input_and_output(prompt: str) -> None:
    analysis, _ = analyze_prompt(prompt)

    assert analysis.core["input_modalities_required"].score >= 0.45
    assert analysis.core["output_modalities_requested"].score >= 0.45
    assert "image attachment" in analysis.core["input_modalities_required"].missing_signals


def test_image_prompt_request_does_not_require_image_input() -> None:
    analysis, _ = analyze_prompt("Write a prompt for an image model about a glass city.")

    assert analysis.core["input_modalities_required"].score < 0.35
    assert analysis.core["output_modalities_requested"].score < 0.35


def test_image_prompt_generation_is_text_prompt_writing() -> None:
    analysis, _ = analyze_prompt("Generate an image prompt for Midjourney")

    assert analysis.core["input_modalities_required"].score < 0.35
    assert analysis.core["output_modalities_requested"].score < 0.35


def test_image_generation_prompt_requests_image_output() -> None:
    analysis, _ = analyze_prompt("Create a logo for my app.")

    assert analysis.core["output_modalities_requested"].score >= 0.45


def test_current_events_prompt_triggers_freshness() -> None:
    analysis, _ = analyze_prompt("What are the latest tax rules for freelancers?")

    assert analysis.core["freshness_need"].score >= 0.55
    assert "source or browsing policy" in analysis.core["freshness_need"].missing_signals


def test_privacy_prompt_triggers_privacy_warning() -> None:
    analysis, _ = analyze_prompt("Here is my API key: example-secret-value. Is it valid?")

    assert analysis.core["privacy_sensitivity"].score >= 0.75


def test_unicode_input_does_not_crash_and_warns() -> None:
    _, evidence = analyze_prompt("Puedes revisar este codigo?")

    assert any("English-first" in warning for warning in evidence.warnings)
