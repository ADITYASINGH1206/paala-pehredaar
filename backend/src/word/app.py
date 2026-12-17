"""Wording step: decided risk -> the farmer's message in Hindi (+ English).

This version always uses the safe templates. #5 adds Bedrock rewording with a
Guardrail and a number check, falling back to these templates.

  in:  {decision: {risk, facts, ...}, farmer, village}
  out: {text, textEn, usedTemplate}
"""

from __future__ import annotations

from typing import Any

from common.obs import logger, tracer
from word.templates import render


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context) -> dict[str, Any]:
    decision, village = event["decision"], event.get("village") or {}
    hi, en = render(
        decision["risk"],
        decision.get("facts") or {},
        village.get("nameHi") or village.get("name") or village.get("villageId", ""),
        village.get("name") or village.get("villageId", ""),
    )
    return {"text": hi, "textEn": en, "usedTemplate": True}
