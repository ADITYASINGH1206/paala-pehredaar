"""Frost rule Lambda handler.

Delegates decision logic to ``rule.frost.decide`` while keeping the step
contract in docs/CONTRACTS.md:

  in:  {forecast, village: {offsetC}, farmer?, date?}
  out: {risk: "NONE"|"WATCH"|"FROST", hoursAtRisk: [..], reason: str,
        facts: {minTempC, adjMinTempC, offsetC, cloudMeanPct, windMeanMs,
                soilMinC, startHour, endHour, forecastIssuedAt, gridDistanceKm}}
"""

from __future__ import annotations

from typing import Any

from common.obs import logger, tracer
from rule.frost import decide


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    village = event.get("village") or {}
    raw_offset = village.get("offsetC")
    offset = 0.0 if raw_offset is None else float(raw_offset)
    decision = decide(event["forecast"], offset)
    logger.info(
        "frost rule evaluated",
        extra={
            "risk": decision["risk"],
            "reason": decision["reason"],
            "facts": decision["facts"],
        },
    )
    return decision
