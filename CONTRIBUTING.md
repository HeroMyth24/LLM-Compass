# Contributing to LLM Compass

Thanks for helping improve LLM Compass.

## Development Setup

```bash
pip install -e ".[dev]"
ruff format .
ruff check .
mypy src
python -m pytest
```

## Contribution Guidelines

- Keep v0.1 offline and local by default.
- Do not add provider API calls without a design discussion.
- Add tests for new analyzer rules, registry validation, or report fields.
- Keep reports honest: show evidence and avoid unsupported model-ranking claims.
- For model profiles, include `status`, `last_verified`, `source_url`, and notes.
- Do not add real prompts, credentials, customer data, or private code to fixtures or examples.

## Registry Changes

Prefer adding model classes before adding specific models. Model class recommendations are the main product. Specific models are examples unless they have current, sourced metadata.
