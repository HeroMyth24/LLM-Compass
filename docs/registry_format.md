# Registry Format

The registry is local YAML. v0.1 recommendations use model classes first.

## Model Classes

`registry/model_classes.yaml` defines recommendation targets:

```yaml
model_classes:
  - id: frontier_reasoning
    name: Frontier reasoning model
    description: Useful for complex reasoning and planning.
    strengths:
      - complex reasoning
    weaknesses:
      - higher cost
    best_for:
      - strategic planning
    avoid_for:
      - simple rewriting
```

## Model Profiles

`registry/models.yaml` optionally maps specific models to classes. Entries must include a `status`:

- `example`: placeholder metadata, hidden by default
- `community`: contributed metadata that should be reviewed
- `verified`: sourced metadata with a recent `last_verified`
- `deprecated`: retained for history but not recommended

```yaml
models:
  - id: example-frontier-reasoning
    name: Example Frontier Reasoning Model
    provider: example-provider
    status: example
    model_class:
      - frontier_reasoning
    context_window: 200000
    modalities:
      input: [text]
      output: [text]
    supports_tools: true
    supports_vision: false
    supports_audio: false
    strengths:
      - complex reasoning
    weaknesses:
      - higher cost
    pricing:
      input_per_million_tokens_usd: null
      output_per_million_tokens_usd: null
    last_verified: "2026-07-03"
    source_url: "https://example.com"
    notes: "Example placeholder."
```

Do not add unsupported ranking claims. Treat specific model metadata as examples unless it is sourced and timestamped.
