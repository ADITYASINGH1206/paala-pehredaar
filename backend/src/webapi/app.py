"""Read API for the web app.

GET  /villages                           public: tonight's risk per village
GET  /escalations                        Cognito JWT: tonight's escalations, own village only
POST /escalations/{id}/acknowledge       Cognito JWT: volunteer takes the job

Cedar decides every volunteer read. Responses never include farmer names, chat ids,
exact coordinates or history: only what the policy allows for tonight's alert.
"""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from common.authz import authorize_escalation
from common.http import json_response
from common.obs import logger, tracer
from common.store import Store

IST = timezone(timedelta(hours=5, minutes=30))
RISK_ORDER = {"NONE": 0, "WATCH": 1, "FROST": 2}


def night_date(now: datetime | None = None) -> str:
    """The 'night' a moment belongs to: before 12:00 IST it is still last night."""
    now = (now or datetime.now(UTC)).astimezone(IST)
    if now.hour < 12:
        now = now - timedelta(days=1)
    return now.date().isoformat()


def _num(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _opt(value: Any) -> float | None:
    """A number, or None when the night has no value (never a made-up 0)."""
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def village_risks(store: Store, date: str) -> list[dict[str, Any]]:
    nights = store.nights_on(date)
    worst: dict[str, dict[str, Any]] = {}
    for n in nights:
        vid = n.get("villageId")
        if not vid or not n.get("risk") or str(n.get("farmerId", "")).startswith("judge-"):
            continue
        cur = worst.get(vid)
        if cur is None or RISK_ORDER.get(n["risk"], 0) > RISK_ORDER.get(cur["risk"], 0):
            worst[vid] = n

    out = []
    for v in store.all_villages():
        n = worst.get(v["villageId"], {})
        offset = _num(v.get("offsetC"))
        min_t = _num(n.get("minTempC"), float("nan"))
        adj = _num(n.get("adjMinTempC"), float("nan"))
        out.append(
            {
                "villageId": v["villageId"],
                "name": v.get("name", v["villageId"]),
                "nameHi": v.get("nameHi", v.get("name", "")),
                "district": v.get("district", ""),
                "lat": round(_num(v.get("lat")), 2),
                "lon": round(_num(v.get("lon")), 2),
                "offsetC": offset,
                "risk": n.get("risk", "NONE"),
                "minTempC": None if min_t != min_t else min_t,
                "adjMinTempC": None if adj != adj else adj,
                "soilMinC": _opt(n.get("soilMinC")),
                "cloudMeanPct": _opt(n.get("cloudMeanPct")),
                "windMeanMs": _opt(n.get("windMeanMs")),
                "hoursAtRisk": n.get("hoursAtRisk") or [],
                "forecastIssuedAt": n.get("forecastIssuedAt") or "",
                "gridDistanceKm": _opt(n.get("gridDistanceKm")),
                "reason": n.get("reason") or "",
                "lastUpdated": v.get("lastUpdated"),
                "hasForecast": bool(n),
            }
        )
    return out


def _claims(event: dict[str, Any]) -> dict[str, Any]:
    auth = (event.get("requestContext") or {}).get("authorizer") or {}
    return (auth.get("jwt") or {}).get("claims") or {}


def _volunteer(claims: dict[str, Any]) -> tuple[str, str] | None:
    username = claims.get("cognito:username") or claims.get("username")
    village = claims.get("custom:villageId")
    if not username or not village:
        return None
    return str(username), str(village)


def _digest(farmer_id: str) -> str:
    return hashlib.sha256(farmer_id.encode()).hexdigest()


def _alias(farmer_id: str) -> str:
    return "Farmer " + _digest(farmer_id)[:4].upper()


def _escalation_id(farmer_id: str, date: str) -> str:
    """Opaque to the volunteer: no farmer id leaves the API."""
    return f"{date}.{_digest(farmer_id)[:16]}"


def escalations_for(store: Store, username: str, village_id: str, date: str) -> list[dict]:
    items = []
    for n in store.nights_on(date):
        if not n.get("escalated") or n.get("villageId") != village_id:
            continue
        farmer = store.get_farmer(n["farmerId"]) or {"farmerId": n["farmerId"]}
        allowed = authorize_escalation(
            principal_id=username,
            principal_role="kvk",
            principal_village_id=village_id,
            action="ViewTonightsAlert",
            farmer=farmer,
        )
        if not allowed:
            continue
        village = store.get_village(village_id) or {}
        items.append(
            {
                "escalationId": _escalation_id(n["farmerId"], date),
                "farmerId": _alias(n["farmerId"]),
                "farmerAlias": _alias(n["farmerId"]),
                "villageId": village_id,
                "villageName": village.get("name", village_id),
                "villageNameHi": village.get("nameHi", ""),
                "date": date,
                "risk": n.get("risk", "FROST"),
                "reason": n.get("escalationReason") or "",
                "escalatedAt": n.get("recordedAt") or "",
                "acknowledged": bool(n.get("acknowledged")),
                "acknowledgedAt": n.get("acknowledgedAt"),
                "acknowledgedBy": n.get("acknowledgedBy"),
                "cedarDecision": "ALLOW",
            }
        )
    return items


def acknowledge(store: Store, username: str, village_id: str, escalation_id: str):
    date, _, digest = escalation_id.partition(".")
    night = next(
        (
            n
            for n in (store.nights_on(date) if digest else [])
            if n.get("escalated") and _digest(n["farmerId"]).startswith(digest)
        ),
        None,
    )
    if night is None:
        return 404, {"error": "not found"}
    farmer_id = night["farmerId"]
    farmer = store.get_farmer(farmer_id) or {"farmerId": farmer_id}
    if not authorize_escalation(
        principal_id=username,
        principal_role="kvk",
        principal_village_id=village_id,
        action="AcknowledgeEscalation",
        farmer=farmer,
    ):
        return 403, {"error": "denied by Cedar policy"}
    at = datetime.now(UTC).isoformat()
    store.update_night(
        farmer_id, date, {"acknowledged": True, "acknowledgedAt": at, "acknowledgedBy": username}
    )
    return 200, {"acknowledged": True, "acknowledgedAt": at, "acknowledgedBy": username}


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context: Any, store: Store | None = None) -> dict[str, Any]:
    store = store or Store()
    route = event.get("routeKey", "")
    date = (event.get("queryStringParameters") or {}).get("date") or night_date()

    if route == "GET /villages":
        return json_response(200, {"date": date, "villages": village_risks(store, date)})

    who = _volunteer(_claims(event))
    if who is None:
        return json_response(401, {"error": "volunteer sign-in required"})
    username, village_id = who

    if route == "GET /escalations":
        return json_response(
            200, {"date": date, "escalations": escalations_for(store, username, village_id, date)}
        )
    if route == "POST /escalations/{id}/acknowledge":
        esc_id = (event.get("pathParameters") or {}).get("id", "")
        status, body = acknowledge(store, username, village_id, esc_id)
        return json_response(status, body)

    return json_response(404, {"error": "unknown route", "route": route})
