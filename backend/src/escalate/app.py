"""Escalation step.

PLACEHOLDER until #15 (neighbour or KVK alert, Cedar-checked by #6). Contract:

  in:  {farmer, village, date, decision, reply: {answer, via}}
  out: {escalated: bool, to: farmerId | "kvk:<villageId>" | null, reason: str}
"""

from __future__ import annotations

from typing import Any

from common.obs import logger, tracer


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context) -> dict[str, Any]:
    farmer, reply = event["farmer"], event.get("reply") or {}
    reason = "no reply" if reply.get("answer") == "timeout" else "farmer cannot irrigate"
    if not farmer.get("consentEscalation"):
        return {"escalated": False, "to": None, "reason": f"{reason}; no consent to escalate"}
    target = farmer.get("neighbourId") or f"kvk:{farmer['villageId']}"
    logger.info("escalating", extra={"to": target, "reason": reason})
    return {"escalated": True, "to": target, "reason": reason}
