"""Frost rule step.

PLACEHOLDER until #10 (full rule engine with tests). The real version must
keep this output contract (docs/CONTRACTS.md):

  in:  {forecast, village: {offsetC}, farmer, date}
  out: {risk: "NONE"|"WATCH"|"FROST", hoursAtRisk: [..], reason: str,
        facts: {minTempC, adjMinTempC, offsetC, cloudMeanPct, windMeanMs,
                soilMinC, startHour, endHour, forecastIssuedAt, gridDistanceKm}}

Every number in `facts` may appear in the farmer's message; nothing else may.
This placeholder applies only the temperature part of the rule.
"""

from __future__ import annotations

from typing import Any

from common.obs import logger, tracer


def decide(forecast: dict[str, Any], offset_c: float) -> dict[str, Any]:
    h = forecast["hourly"]
    temps = h["temperature_2m"]
    min_t = min(temps)
    adj = round(min_t + offset_c, 1)
    risk = "FROST" if adj <= 2 else "WATCH" if adj <= 4 else "NONE"
    cold_hours = [h["time"][i][11:16] for i, t in enumerate(temps) if t + offset_c <= 4]
    facts = {
        "minTempC": round(min_t, 1),
        "adjMinTempC": adj,
        "offsetC": offset_c,
        "cloudMeanPct": round(sum(h["cloud_cover"]) / len(h["cloud_cover"])),
        "windMeanMs": round(sum(h["wind_speed_10m"]) / len(h["wind_speed_10m"]), 1),
        "soilMinC": round(min(h["soil_temperature_0cm"]), 1),
        "startHour": cold_hours[0] if cold_hours else None,
        "endHour": cold_hours[-1] if cold_hours else None,
        "forecastIssuedAt": forecast.get("issuedAt"),
        "gridDistanceKm": forecast.get("gridDistanceKm"),
    }
    reason = f"placeholder rule: adjusted minimum {adj} C"
    return {"risk": risk, "hoursAtRisk": cold_hours, "reason": reason, "facts": facts}


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context) -> dict[str, Any]:
    offset = float((event.get("village") or {}).get("offsetC", 0.0))
    return decide(event["forecast"], offset)
