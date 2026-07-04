"""Context-need analyzer."""

from __future__ import annotations

from llm_compass.analyzer.base import SignalRule, make_result, match_signals
from llm_compass.config import LONG_PROMPT_CHAR_THRESHOLD
from llm_compass.models import AnalyzerResult, TaskCategoryScore, clamp_score

CONTEXT_RULES = [
    SignalRule("attached", 0.18),
    SignalRule("file", 0.18),
    SignalRule("pdf", 0.22),
    SignalRule("document", 0.18),
    SignalRule("repository", 0.18),
    SignalRule("codebase", 0.22),
    SignalRule("architecture", 0.14),
    SignalRule("stack trace", 0.18),
    SignalRule("this paragraph", 0.12),
    SignalRule("this screenshot", 0.18),
]

MISSING_CONTEXT_PATTERNS = [
    ("attached", "referenced attachment"),
    ("attached file", "referenced file"),
    ("this file", "file content"),
    ("this pdf", "PDF/document content"),
    ("attached pdf", "PDF/document content"),
    ("this document", "document content"),
    ("attached document", "document content"),
    ("this screenshot", "image attachment"),
    ("this image", "image attachment"),
    ("my code", "code sample"),
    ("this code", "code sample"),
    ("codebase", "relevant files"),
    ("repository", "repository context"),
]

CODE_SAMPLE_CATEGORY_SIGNALS = {
    "architecture",
    "class",
    "code",
    "codebase",
    "debug",
    "function",
    "javascript",
    "memory model",
    "python",
    "refactor",
    "repository",
    "rust",
    "stack trace",
}


def analyze_context_need(prompt: str, categories: list[TaskCategoryScore]) -> AnalyzerResult:
    matched = match_signals(prompt, CONTEXT_RULES)
    category_ids = {category.id for category in categories}
    category_signals = {signal for category in categories for signal in category.matched_signals}
    score = 0.18 + len(matched) * 0.11
    if {"coding_architecture", "code_review"} & category_ids:
        score += 0.18
        matched.append("technical context")
    if "research" in category_ids:
        score += 0.08
        matched.append("source context")
    if len(prompt) > LONG_PROMPT_CHAR_THRESHOLD:
        score += 0.22
        matched.append("very long prompt")
    missing: list[str] = []
    lowered = prompt.casefold()
    for pattern, missing_signal in MISSING_CONTEXT_PATTERNS:
        if pattern in lowered:
            missing.append(missing_signal)
    should_request_code_sample = "code_review" in category_ids or bool(
        category_signals & CODE_SAMPLE_CATEGORY_SIGNALS
    )
    if should_request_code_sample and "```" not in prompt:
        missing.append("code sample")
    explanation = "Context need is based on references to files, code, documents, and task scope."
    return make_result(
        dimension="context_need",
        score=clamp_score(score),
        matched=sorted(set(matched)),
        missing=sorted(set(missing)),
        explanation=explanation,
    )
