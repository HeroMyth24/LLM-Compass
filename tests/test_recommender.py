from llm_compass.analyzer import analyze_prompt
from llm_compass.analyzer.prompt_health import analyze_prompt_health
from llm_compass.recommender import build_recommendations, build_strategy
from llm_compass.registry import load_registry


def _recommend(prompt: str):
    registry = load_registry()
    analysis, _ = analyze_prompt(prompt)
    health = analyze_prompt_health(prompt, analysis.task_categories, analysis.core)
    return analysis, health, build_recommendations(analysis, health, registry)


def test_coding_architecture_recommends_frontier_coding() -> None:
    _, _, recommendations = _recommend(
        "Review my Rust emulator architecture and identify memory model risks."
    )

    assert recommendations[0].model_class == "frontier_coding_reasoning"
    assert recommendations[0].reason


def test_current_information_recommends_research_workflow() -> None:
    _, _, recommendations = _recommend("What are the latest tax rules for freelancers?")

    assert any(item.model_class == "web_augmented_research" for item in recommendations)


def test_simple_rewrite_recommends_fast_budget() -> None:
    _, _, recommendations = _recommend("Rewrite this paragraph to be clearer: hello there.")

    assert recommendations[0].model_class == "fast_budget_model"


def test_missing_document_summary_does_not_recommend_fast_budget_first() -> None:
    analysis, health, recommendations = _recommend("Summarize this attached PDF.")
    strategy = build_strategy(analysis, health)

    assert recommendations[0].model_class == "long_context_specialist"
    assert recommendations[0].model_class != "fast_budget_model"
    assert strategy.primary_action.startswith("Provide or attach the missing")
    assert "PDF/document content" in analysis.core["context_need"].missing_signals


def test_missing_screenshot_strategy_starts_with_attachment() -> None:
    analysis, health, recommendations = _recommend(
        "Look at this screenshot and tell me what is wrong."
    )
    strategy = build_strategy(analysis, health)

    assert recommendations[0].model_class == "vision_capable"
    assert strategy.primary_action.startswith("Provide or attach the missing image attachment")
    assert "vision-capable" in strategy.primary_action


def test_explicit_missing_code_sample_blocks_fast_budget_shortcut() -> None:
    analysis, health, recommendations = _recommend("Review my code and find bugs.")
    strategy = build_strategy(analysis, health)

    assert recommendations[0].model_class == "long_context_specialist"
    assert strategy.primary_action.startswith("Provide or attach the missing code sample")
    assert "code sample" in analysis.core["context_need"].missing_signals


def test_privacy_sensitive_prompt_recommends_private_strategy() -> None:
    analysis, health, recommendations = _recommend(
        "Here is my API key: example-secret-value. Tell me if it looks valid."
    )
    strategy = build_strategy(analysis, health)

    assert any(item.model_class == "local_private_model" for item in recommendations)
    assert strategy.privacy_tip is not None


def test_reference_image_generation_strategy_mentions_input_and_output() -> None:
    analysis, health, recommendations = _recommend("Use this reference image to generate a logo")
    strategy = build_strategy(analysis, health)

    assert {item.model_class for item in recommendations} >= {
        "vision_capable",
        "image_generation",
    }
    assert "reference image" in strategy.primary_action
    assert "image generation" in strategy.primary_action


def test_recommendations_can_include_example_models() -> None:
    registry = load_registry()
    analysis, _ = analyze_prompt("Rewrite this paragraph to be clearer: hello there.")
    health = analyze_prompt_health(
        "Rewrite this paragraph to be clearer: hello there.",
        analysis.task_categories,
        analysis.core,
    )

    recommendations = build_recommendations(analysis, health, registry, include_model_examples=True)

    assert recommendations[0].example_models
