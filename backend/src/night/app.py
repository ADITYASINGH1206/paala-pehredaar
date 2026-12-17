"""First and last steps of the frost-night state machine.

load:   {farmerId, date, replyTimeoutSeconds?} -> {farmer, village, replyTimeoutSeconds}
finish: the whole execution state -> writes the Nights row, emits metrics
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Any

from aws_lambda_powertools.metrics import MetricUnit

from common.obs import logger, metrics, tracer
from common.store import Store

DEFAULT_REPLY_TIMEOUT = 45 * 60


class FarmerNotFound(Exception):
    pass


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def load(event: dict[str, Any], context, store: Store | None = None) -> dict[str, Any]:
    store = store or Store()
    farmer = store.get_farmer(event["farmerId"])
    if not farmer:
        raise FarmerNotFound(event["farmerId"])
    village = store.get_village(farmer["villageId"]) or {
        "villageId": farmer["villageId"],
        "offsetC": 0.0,
    }
    timeout = int(
        event.get("replyTimeoutSeconds")
        or os.environ.get("REPLY_TIMEOUT_SECONDS", DEFAULT_REPLY_TIMEOUT)
    )
    logger.append_keys(farmerId=farmer["farmerId"], date=event["date"])
    return {"farmer": farmer, "village": village, "replyTimeoutSeconds": timeout}


def night_record(state: dict[str, Any]) -> dict[str, Any]:
    """Flatten the execution state into one Nights row."""
    farmer = (state.get("ctx") or {}).get("farmer") or {}
    forecast = (state.get("fetched") or {}).get("forecast") or {}
    decision = state.get("decision") or {}
    facts = decision.get("facts") or {}
    message = state.get("message") or {}
    reply = state.get("reply") or {}
    escalation = state.get("escalation") or {}
    error = state.get("error")
    return {
        "farmerId": farmer.get("farmerId") or state.get("farmerId"),
        "date": state["date"],
        "villageId": farmer.get("villageId"),
        "status": "failed" if error else "done",
        "risk": decision.get("risk"),
        "reason": decision.get("reason"),
        "hoursAtRisk": decision.get("hoursAtRisk"),
        "minTempC": facts.get("minTempC"),
        "adjMinTempC": facts.get("adjMinTempC"),
        "soilMinC": facts.get("soilMinC"),
        "cloudMeanPct": facts.get("cloudMeanPct"),
        "windMeanMs": facts.get("windMeanMs"),
        "forecastIssuedAt": forecast.get("issuedAt"),
        "gridDistanceKm": forecast.get("gridDistanceKm"),
        "forecastSource": forecast.get("source"),
        "messageText": message.get("text"),
        "usedTemplate": message.get("usedTemplate"),
        "audioKey": (state.get("audio") or {}).get("audioKey"),
        "reply": reply.get("answer"),
        "replyVia": reply.get("via"),
        "escalated": escalation.get("escalated", False),
        "escalatedTo": escalation.get("to"),
        "escalationReason": escalation.get("reason"),
        "error": (error or {}).get("Error"),
        "recordedAt": datetime.now(UTC).isoformat(),
    }


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics
def finish(event: dict[str, Any], context, store: Store | None = None) -> dict[str, Any]:
    store = store or Store()
    record = night_record(event)
    store.put_night(record)

    metrics.add_metric(name="NightsRecorded", unit=MetricUnit.Count, value=1)
    if record["status"] == "failed":
        metrics.add_metric(name="NightsFailed", unit=MetricUnit.Count, value=1)
    if record["risk"] in ("FROST", "WATCH"):
        metrics.add_metric(name="AlertsSent", unit=MetricUnit.Count, value=1)
    if record["reply"] in ("irrigated", "cant"):
        metrics.add_metric(name="Replies", unit=MetricUnit.Count, value=1)
    if record["escalated"]:
        metrics.add_metric(name="Escalations", unit=MetricUnit.Count, value=1)

    logger.info("night recorded", extra={"night": record})
    return {"recorded": True, "status": record["status"], "risk": record["risk"]}
