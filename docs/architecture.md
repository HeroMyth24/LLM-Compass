# Architecture

LLM Compass v0.1 is a local CLI pipeline:

1. The CLI reads prompt text from an argument or UTF-8 file.
2. The registry loader validates local YAML files.
3. Core analyzers produce evidence-bearing results.
4. Derived scoring converts core analysis into secondary guidance.
5. Prompt Health evaluates prompt quality in a task-aware way.
6. The recommender maps results to model classes and workflow strategy.
7. Renderers produce terminal, Markdown, or JSON output.

## Boundaries

v0.1 does not call provider APIs, browse the web, route prompts, collect telemetry, or log prompts.

## Core vs Derived Analysis

Core analyzers inspect the prompt directly:

- multi-label task category
- difficulty
- reasoning depth
- context need
- freshness need
- input modalities required
- output modalities requested
- privacy sensitivity
- prompt health

Derived scores declare provenance through `derived_from`:

- coding intensity
- creativity need
- math intensity
- tool-use need
- hallucination risk
- cost sensitivity
- latency sensitivity
- expected output length

## Registry

`registry/model_classes.yaml` is the primary recommendation source. `registry/models.yaml` is secondary and may contain example, community, verified, or deprecated model profiles.

`registry/benchmark_sources.yaml` is reserved for future ingestion and is not used by v0.1 recommendations.

