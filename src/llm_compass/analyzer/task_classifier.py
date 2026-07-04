"""Multi-label task classification."""

from __future__ import annotations

from dataclasses import dataclass

from llm_compass.analyzer.base import SignalRule, make_result, match_signals
from llm_compass.models import AnalyzerResult, TaskCategoryScore, clamp_score


@dataclass(frozen=True)
class CategoryRuleSet:
    id: str
    label: str
    rules: list[SignalRule]


CATEGORY_RULES: list[CategoryRuleSet] = [
    CategoryRuleSet(
        id="coding_architecture",
        label="Coding architecture",
        rules=[
            SignalRule("architecture", 0.22),
            SignalRule("system design", 0.22),
            SignalRule("api", 0.12),
            SignalRule("backend", 0.12),
            SignalRule("scalable", 0.12),
            SignalRule("rust", 0.18),
            SignalRule("python", 0.12),
            SignalRule("javascript", 0.12),
            SignalRule("code", 0.12),
            SignalRule("repository", 0.12),
            SignalRule("refactor", 0.12),
            SignalRule("debug", 0.12),
        ],
    ),
    CategoryRuleSet(
        id="code_review",
        label="Code review",
        rules=[
            SignalRule("review", 0.22),
            SignalRule("bug", 0.16),
            SignalRule("flaw", 0.16),
            SignalRule("risks", 0.16),
            SignalRule("memory model", 0.22),
            SignalRule("stack trace", 0.16),
            SignalRule("function", 0.12),
            SignalRule("class", 0.1),
        ],
    ),
    CategoryRuleSet(
        id="research",
        label="Research",
        rules=[
            SignalRule("research", 0.22),
            SignalRule("latest", 0.2),
            SignalRule("current", 0.18),
            SignalRule("news", 0.16),
            SignalRule("sources", 0.14),
            SignalRule("citations", 0.14),
            SignalRule("compare", 0.12),
        ],
    ),
    CategoryRuleSet(
        id="product_decision",
        label="Product decision",
        rules=[
            SignalRule("recommend", 0.18),
            SignalRule("choose", 0.14),
            SignalRule("best", 0.12),
            SignalRule("saas", 0.18),
            SignalRule("tradeoff", 0.18),
            SignalRule("strategy", 0.16),
            SignalRule("roadmap", 0.12),
        ],
    ),
    CategoryRuleSet(
        id="creative_writing",
        label="Creative writing",
        rules=[
            SignalRule("story", 0.2),
            SignalRule("novel", 0.2),
            SignalRule("character", 0.16),
            SignalRule("poem", 0.18),
            SignalRule("screenplay", 0.18),
            SignalRule("worldbuilding", 0.18),
            SignalRule("tone", 0.1),
            SignalRule("style", 0.1),
        ],
    ),
    CategoryRuleSet(
        id="simple_transformation",
        label="Simple transformation",
        rules=[
            SignalRule("rewrite", 0.22),
            SignalRule("summarize", 0.18),
            SignalRule("format", 0.16),
            SignalRule("proofread", 0.16),
            SignalRule("translate", 0.18),
            SignalRule("make clearer", 0.18),
            SignalRule("shorten", 0.14),
        ],
    ),
    CategoryRuleSet(
        id="math_analysis",
        label="Math analysis",
        rules=[
            SignalRule("prove", 0.22),
            SignalRule("equation", 0.18),
            SignalRule("calculate", 0.16),
            SignalRule("statistics", 0.16),
            SignalRule("probability", 0.18),
            SignalRule("optimization", 0.18),
        ],
    ),
    CategoryRuleSet(
        id="visual_analysis",
        label="Visual analysis",
        rules=[
            SignalRule("screenshot", 0.24),
            SignalRule("image", 0.18),
            SignalRule("photo", 0.18),
            SignalRule("diagram", 0.14),
            SignalRule("chart", 0.14),
            SignalRule("visual", 0.14),
            SignalRule("look at", 0.12),
        ],
    ),
]


def classify_task_categories(prompt: str) -> list[TaskCategoryScore]:
    categories: list[TaskCategoryScore] = []
    for rule_set in CATEGORY_RULES:
        matched = match_signals(prompt, rule_set.rules)
        if not matched:
            continue
        weight_map = {rule.signal: rule.weight for rule in rule_set.rules}
        confidence = clamp_score(0.18 + sum(weight_map[signal] for signal in matched))
        if confidence >= 0.24:
            categories.append(
                TaskCategoryScore(
                    id=rule_set.id,
                    label=rule_set.label,
                    confidence=confidence,
                    matched_signals=matched,
                )
            )
    if not categories:
        categories.append(
            TaskCategoryScore(
                id="general_assistance",
                label="General assistance",
                confidence=0.34,
                matched_signals=[],
            )
        )
    return sorted(categories, key=lambda item: item.confidence, reverse=True)


def analyze_task_category(prompt: str, categories: list[TaskCategoryScore]) -> AnalyzerResult:
    top_labels = [category.label for category in categories[:3]]
    matched = sorted({signal for category in categories for signal in category.matched_signals})
    score = categories[0].confidence if categories else 0.2
    explanation = "Detected likely task categories: " + ", ".join(top_labels) + "."
    return make_result(
        dimension="task_category",
        score=score,
        matched=matched,
        explanation=explanation,
        confidence=clamp_score(score),
    )
