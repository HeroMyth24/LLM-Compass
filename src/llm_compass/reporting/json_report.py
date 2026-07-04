"""JSON report renderer."""

from __future__ import annotations

import json

from llm_compass.models import Report


def render_json(report: Report) -> str:
    return json.dumps(report.model_dump(mode="json", exclude_none=True), indent=2, sort_keys=True)
