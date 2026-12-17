"""Escalation step: alerts a neighbour or KVK volunteer, Cedar-checked.

Contract:
  in:  {farmer, village, date, decision, reply: {answer, via}}
  out: {escalated: bool, to: farmerId | "kvk:<villageId>" | null, reason: str}
"""

from __future__ import annotations

from typing import Any

from common.authz import authorize_escalation
from common.obs import logger, tracer


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    farmer, reply = event["farmer"], event.get("reply") or {}
    reason = "no reply" if reply.get("answer") == "timeout" else "farmer cannot irrigate"

    neighbour_id = farmer.get("neighbourId")
    village_id = farmer["villageId"]
    if neighbour_id:
        principal_id, role, target = neighbour_id, "neighbour", neighbour_id
    else:
        principal_id, role, target = f"kvk-{village_id}", "kvk", f"kvk:{village_id}"

    allowed = authorize_escalation(
        principal_id=principal_id,
        principal_role=role,
        principal_village_id=village_id,
        action="ViewTonightsAlert",
        farmer=farmer,
    )
    if not allowed:
        return {"escalated": False, "to": None, "reason": f"{reason}; denied by Cedar policy"}

    logger.info("escalating", extra={"to": target, "reason": reason})
    return {"escalated": True, "to": target, "reason": reason}
