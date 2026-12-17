"""Wording step: decided risk -> the farmer's message in Hindi (+ English).

Code decides; Bedrock Nova Lite may only reword the decided advice in simple
Hindi behind a Guardrail. Every number in Bedrock's text must appear in the
facts object (plus "10" for the 10 PM irrigation deadline), and the output must
carry both the forecast issue time and "अनुमान"; otherwise we fall back to the
safe template and record WordingFallbacks.

  in:  {decision: {risk, facts, ...}, farmer, village}
  out: {text, textEn, usedTemplate}
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import boto3
from aws_lambda_powertools.metrics import MetricUnit

from common.obs import logger, metrics, tracer
from word.templates import render

_PROMPT_PATH = Path(__file__).resolve().parents[2] / "prompts" / "word_v1.md"
_NUM_RE = re.compile(r"\d+(?:\.\d+)?")


def _load_system_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8").strip()
    return (
        "Rewrite the frost alert in simple spoken Hindi. "
        "Use only numbers from facts, include forecast issue time and अनुमान."
    )


def _norm_num(token: str) -> str:
    if "." in token:
        return str(float(token))
    return str(int(token))


def extract_allowed_numbers(facts: dict[str, Any], risk: str) -> set[str]:
    """Collect every numeric token present in facts (+ '10' for 10 PM deadline)."""
    allowed: set[str] = set()
    for match in _NUM_RE.findall(json.dumps(facts, default=str)):
        allowed.add(_norm_num(match))
    if risk in ("FROST", "WATCH"):
        allowed.add("10")
    return allowed


def validate_wording(text: str, facts: dict[str, Any], risk: str) -> tuple[bool, str]:
    """Verify Bedrock output invented no numbers and preserved required markers."""
    if not text or not text.strip():
        return False, "empty"
    if "अनुमान" not in text:
        return False, "missing_estimate_marker"
    issued = str(facts.get("forecastIssuedAt") or "")
    issued_hhmm = issued[11:16] if len(issued) >= 16 else ""
    if issued_hhmm and issued_hhmm not in text:
        return False, "missing_issued_time"

    allowed = extract_allowed_numbers(facts, risk)
    for match in _NUM_RE.findall(text):
        if _norm_num(match) not in allowed:
            return False, f"unexpected_number:{match}"
    return True, "ok"


def _call_bedrock(
    client: Any,
    model_id: str,
    guardrail_id: str,
    guardrail_version: str,
    risk: str,
    facts: dict[str, Any],
    village_name_hi: str,
    template_hi: str,
) -> tuple[str | None, str]:
    payload = {
        "risk": risk,
        "villageHi": village_name_hi,
        "facts": facts,
        "referenceHindi": template_hi,
    }
    kwargs: dict[str, Any] = {
        "modelId": model_id,
        "system": [{"text": _load_system_prompt()}],
        "messages": [
            {"role": "user", "content": [{"text": json.dumps(payload, ensure_ascii=False)}]}
        ],
        "inferenceConfig": {"maxTokens": 180, "temperature": 0.2},
    }
    if guardrail_id:
        kwargs["guardrailConfig"] = {
            "guardrailIdentifier": guardrail_id,
            "guardrailVersion": guardrail_version or "DRAFT",
        }
    resp = client.converse(**kwargs)
    if resp.get("stopReason") == "guardrail_intervened":
        return None, "guardrail_intervened"
    blocks = resp.get("output", {}).get("message", {}).get("content", [])
    text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict)).strip()
    return text, "ok"


@metrics.log_metrics
@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(
    event: dict[str, Any],
    context: Any,
    bedrock_client: Any = None,
) -> dict[str, Any]:
    decision, village = event["decision"], event.get("village") or {}
    risk = decision["risk"]
    facts = decision.get("facts") or {}
    village_hi = village.get("nameHi") or village.get("name") or village.get("villageId", "")
    village_en = village.get("name") or village.get("villageId", "")

    template_hi, template_en = render(risk, facts, village_hi, village_en)

    # No need to spend Bedrock tokens when there is no frost risk.
    if risk == "NONE":
        return {"text": template_hi, "textEn": template_en, "usedTemplate": True}

    use_bedrock = (
        bedrock_client is not None or os.environ.get("BEDROCK_ENABLED", "").lower() == "true"
    )
    if not use_bedrock:
        return {"text": template_hi, "textEn": template_en, "usedTemplate": True}

    model_id = os.environ.get("BEDROCK_MODEL_ID", "apac.amazon.nova-lite-v1:0")
    guardrail_id = os.environ.get("GUARDRAIL_ID", "")
    guardrail_version = os.environ.get("GUARDRAIL_VERSION", "DRAFT")

    client = bedrock_client or boto3.client("bedrock-runtime")
    try:
        candidate, call_status = _call_bedrock(
            client, model_id, guardrail_id, guardrail_version, risk, facts, village_hi, template_hi
        )
        if candidate is None:
            raise ValueError(call_status)
        ok, reason = validate_wording(candidate, facts, risk)
        if not ok:
            raise ValueError(reason)
        return {"text": candidate, "textEn": template_en, "usedTemplate": False}
    except Exception as exc:
        logger.warning("bedrock wording fallback", extra={"reason": str(exc), "risk": risk})
        metrics.add_metric(name="WordingFallbacks", unit=MetricUnit.Count, value=1)
        return {"text": template_hi, "textEn": template_en, "usedTemplate": True}
