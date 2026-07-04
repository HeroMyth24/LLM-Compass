# Scoring

LLM Compass v0.1 scores are heuristic guidance, not measured probabilities.

Each analyzer returns:

- `dimension`
- `score`
- `label`
- `confidence`
- `matched_signals`
- `missing_signals`
- `explanation`

Derived scores also include `derived_from`.

## Core Examples

Reasoning depth starts with a low base score and increases when prompts contain signals such as `architecture`, `strategy`, `prove`, `diagnose`, `evaluate`, `compare`, `optimize`, `tradeoff`, `root cause`, `design a system`, `risks`, or `flawed`.

Context need rises for signals such as `attached`, `file`, `pdf`, `document`, `repository`, `codebase`, `architecture`, `stack trace`, `this paragraph`, and `this screenshot`. It records missing context such as `code sample`, `image attachment`, or `PDF/document content`.

Freshness need rises for signals such as `latest`, `current`, `today`, `recent`, `news`, `price`, `pricing`, `law`, `regulation`, `version`, `release`, `tax rules`, or a current-year reference.

Privacy sensitivity rises for `medical records`, `legal document`, `financial data`, `personal email`, `private key`, `password`, `customer data`, `confidential`, `NDA`, `api key`, `secret`, and secret-like token patterns.

## Prompt Health

Prompt Health starts from a task-aware baseline. Simple rewrite, translation, formatting, and short-summary prompts are not heavily penalized for lacking complex success criteria.

Complex prompts lose points for missing output format, missing success criteria, undefined `best`, missing attachments, missing code samples, missing source/browsing policy for current information, and privacy-sensitive content.

## Derived Score Provenance

- `coding_intensity` derives from `task_category` and `context_need`.
- `tool_use_need` derives from `freshness_need`, `input_modalities_required`, and `context_need`.
- `hallucination_risk` derives from `freshness_need`, `context_need`, `difficulty`, and `tool_use_need`.
- `cost_sensitivity` derives from `task_category` and `difficulty`.
- `latency_sensitivity` derives from `task_category`.
- `expected_output_length` derives from `task_category`.

## Calibration Status

v0.1 scores are heuristic and not statistically calibrated.

They are intended to provide transparent guidance, not measured probabilities. Future versions may add human-labeled prompt datasets, calibration tests, and regression suites.

