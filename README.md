# LLM Compass

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

LLM Compass helps you understand your prompt before you spend your tokens.

It analyzes a prompt, estimates the capabilities required, checks prompt health, and recommends the type of model or workflow that makes sense. v0.1 is offline, local, heuristic, English-first, and does not route prompts.

```bash
llm-compass analyze "Review my Rust emulator architecture and identify memory model risks"
```

```text
+----------------------------------------------------------------------+
| LLM Compass Report                                                   |
| This is a technical architecture or code-review task involving Rust. |
+----------------------------------------------------------------------+

Task Categories
| Code review         | High        | review, risks, memory model |
| Coding architecture | Medium-High | architecture, rust          |

Prompt Health
| 70/100 - Good |

Recommended Strategy
| Use a frontier coding/reasoning model for the first architecture or review pass.
| Cost: Use a cheaper model for final formatting, summaries, or rewriting after the hard review.

Recommended Model Classes
| Frontier coding/reasoning model | Medium-High |

Limitations
| This report is based on local heuristic analysis and local registry metadata.
| It does not use live benchmark data, provider APIs, routing, telemetry, or network calls.
```

## Install

```bash
pip install -e ".[dev]"
```

LLM Compass performs no network requests at runtime. Installation may require package downloads unless your Python environment already has the dependencies.

## CLI Usage

Analyze direct prompt text:

```bash
llm-compass analyze "Write me a fantasy novel outline" --format terminal
```

Analyze a UTF-8 text file:

```bash
llm-compass analyze --file examples/prompts/rust_code_review.txt
```

Output formats:

```bash
llm-compass analyze "Rewrite this paragraph to be clearer" --format json
llm-compass analyze "Rewrite this paragraph to be clearer" --format markdown
```

Optional model examples are hidden by default because v0.1 ships placeholder metadata:

```bash
llm-compass analyze "Review my Rust emulator architecture" --include-model-examples
```

Validate the local registry:

```bash
llm-compass registry validate
```

List included prompts:

```bash
llm-compass examples
```

## Why not just use the biggest model?

Because many prompts do not need one.

LLM Compass helps identify when a cheap, fast, local, or smaller model is good enough, and when a premium reasoning model is actually worth it.

## Why no automatic routing in v0.1?

Routing introduces API keys, billing, privacy concerns, provider failures, and trust issues.

LLM Compass starts with explainable analysis first. Routing can be added later once the recommendation layer is useful on its own.

## How Recommendations Work

v0.1 uses transparent heuristics:

- Core analyzers estimate task category, difficulty, reasoning depth, context need, freshness need, input modalities, output modalities, privacy sensitivity, and prompt health.
- Derived scores such as hallucination risk and cost sensitivity declare which core dimensions they came from.
- The recommender maps analysis results to model classes from `registry/model_classes.yaml`.
- Specific model profiles in `registry/models.yaml` are secondary and hidden unless requested.

Every report includes matched signals, missing signals, heuristic confidence bands, and limitations.

## Privacy By Default

LLM Compass v0.1 runs locally, performs no network requests, sends no prompts to providers, collects no telemetry, and does not log prompts.

If secret-like content is detected, reports avoid echoing the full prompt by default and show a redacted summary. Use `--include-prompt` only when you explicitly want the original prompt included in the report.

## Contributing Model Metadata

Model classes are the primary product surface. Add or improve classes in `registry/model_classes.yaml`.

Specific model profiles belong in `registry/models.yaml` and must include:

- `status`: `example`, `community`, `verified`, or `deprecated`
- `last_verified`
- `source_url`
- context window, modalities, strengths, weaknesses, and notes

Do not claim a model is best unless the registry entry has current, sourced evidence.

## Known Limitations

LLM Compass v0.1 may struggle with:

- very short prompts with little context
- highly specialized domains
- prompts that intentionally hide their goal
- multilingual prompts beyond basic Unicode-safe handling
- prompts requiring files that are not provided
- current model pricing, benchmark, or availability changes

Scores are heuristic guidance, not calibrated probabilities.

## Development

```bash
pip install -e ".[dev]"
ruff format .
ruff format --check .
ruff check .
mypy src
python -m pytest
llm-compass registry validate
llm-compass examples
llm-compass --version
```

## v0.1 Acceptance Checks

Before publishing or committing a release candidate, verify the normal CLI loop and package data:

```bash
llm-compass analyze "Review my Rust emulator architecture and identify memory model risks" --format terminal
llm-compass analyze "Summarize this attached PDF." --format json
llm-compass analyze "Here is my API key: sk-test123. Is this valid?" --format json
```

## Roadmap

- v0.1: offline CLI, local registry, terminal/Markdown/JSON reports
- v0.2: web demo, richer registry, prompt comparison mode
- v0.3: plugin system, benchmark adapters, community registry updates
- v0.4: optional provider integrations, OpenRouter/LiteLLM integration, user-owned API keys
- v1.0: explainable recommendation engine, stable plugin API, trusted open model registry

## License

MIT. See [LICENSE](LICENSE).
