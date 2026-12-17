"""Web read API: public villages, Cognito + Cedar scoped escalations."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from webapi import app as webapi

DATE = "2026-12-17"


def _seed(store):
    store.put_village(
        {
            "villageId": "hisar",
            "name": "Hisar",
            "nameHi": "हिसार",
            "district": "Hisar",
            "lat": 29.15,
            "lon": 75.72,
            "offsetC": -0.5,
        }
    )
    store.put_village(
        {
            "villageId": "hansi",
            "name": "Hansi",
            "nameHi": "हांसी",
            "district": "Hisar",
            "lat": 29.10,
            "lon": 75.97,
            "offsetC": 0.0,
        }
    )
    store.put_farmer(
        {
            "farmerId": "balwinder",
            "name": "Balwinder Singh",
            "villageId": "hisar",
            "lat": 29.1612,
            "lon": 75.7311,
            "consentEscalation": True,
            "telegramChatId": "1",
        }
    )
    store.put_farmer({"farmerId": "nocon", "villageId": "hisar", "consentEscalation": False})
    store.put_night(
        {
            "farmerId": "balwinder",
            "date": DATE,
            "villageId": "hisar",
            "risk": "FROST",
            "minTempC": 1.2,
            "adjMinTempC": 0.7,
            "hoursAtRisk": ["02:00", "06:00"],
            "forecastIssuedAt": "2026-12-17T14:00",
            "gridDistanceKm": 3.2,
            "escalated": True,
            "escalationReason": "farmer cannot irrigate",
        }
    )
    store.put_night(
        {
            "farmerId": "nocon",
            "date": DATE,
            "villageId": "hisar",
            "risk": "WATCH",
            "escalated": True,
        }
    )


def _event(route, claims=None, path=None):
    ev = {"routeKey": route, "queryStringParameters": {"date": DATE}, "pathParameters": path or {}}
    if claims:
        ev["requestContext"] = {"authorizer": {"jwt": {"claims": claims}}}
    return ev


KVK = {"cognito:username": "kvk-hisar", "custom:villageId": "hisar"}


def test_villages_takes_worst_risk_and_marks_missing_forecasts(store, lambda_context):
    _seed(store)
    res = webapi.handler(_event("GET /villages"), lambda_context, store=store)
    body = json.loads(res["body"])
    by_id = {v["villageId"]: v for v in body["villages"]}
    assert by_id["hisar"]["risk"] == "FROST"
    assert by_id["hisar"]["adjMinTempC"] == 0.7
    assert by_id["hisar"]["offsetC"] == -0.5
    assert by_id["hansi"]["hasForecast"] is False
    assert by_id["hansi"]["adjMinTempC"] is None


def test_escalations_need_sign_in(store, lambda_context):
    res = webapi.handler(_event("GET /escalations"), lambda_context, store=store)
    assert res["statusCode"] == 401


def test_escalations_are_cedar_scoped_and_hide_farmer_details(store, lambda_context):
    _seed(store)
    res = webapi.handler(_event("GET /escalations", KVK), lambda_context, store=store)
    items = json.loads(res["body"])["escalations"]
    # the farmer without consent is filtered out by Cedar
    assert len(items) == 1
    raw = json.dumps(items, ensure_ascii=False)
    assert (
        "Balwinder" not in raw
        and "29.1612" not in raw
        and "balwinder" not in raw.split('"escalationId"')[0]
    )
    assert items[0]["farmerAlias"].startswith("Farmer ")

    other = {"cognito:username": "kvk-hansi", "custom:villageId": "hansi"}
    res = webapi.handler(_event("GET /escalations", other), lambda_context, store=store)
    assert json.loads(res["body"])["escalations"] == []


def test_acknowledge_checks_cedar_and_records_volunteer(store, lambda_context):
    _seed(store)
    listed = webapi.handler(_event("GET /escalations", KVK), lambda_context, store=store)
    esc_id = json.loads(listed["body"])["escalations"][0]["escalationId"]
    ok = webapi.handler(
        _event("POST /escalations/{id}/acknowledge", KVK, {"id": esc_id}),
        lambda_context,
        store=store,
    )
    assert ok["statusCode"] == 200
    assert store.get_night("balwinder", DATE)["acknowledgedBy"] == "kvk-hisar"

    other = {"cognito:username": "kvk-hansi", "custom:villageId": "hansi"}
    denied = webapi.handler(
        _event("POST /escalations/{id}/acknowledge", other, {"id": esc_id}),
        lambda_context,
        store=store,
    )
    assert denied["statusCode"] == 403


def test_night_date_rolls_back_before_noon_ist():
    assert webapi.night_date(datetime(2026, 12, 18, 1, 0, tzinfo=UTC)) == "2026-12-17"  # 06:30 IST
    assert webapi.night_date(datetime(2026, 12, 17, 12, 0, tzinfo=UTC)) == "2026-12-17"  # 17:30 IST
