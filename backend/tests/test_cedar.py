"""Tests for Cedar escalation visibility policies (allow and deny cases)."""

from __future__ import annotations

from common.authz import authorize_escalation
from escalate import app as escalate

FARMER = {
    "farmerId": "balwinder",
    "villageId": "hisar",
    "neighbourId": "gurpreet",
    "consentEscalation": True,
}


def test_neighbour_allowed_tonights_alert_with_consent():
    assert authorize_escalation(
        principal_id="gurpreet",
        principal_role="neighbour",
        principal_village_id="hisar",
        action="ViewTonightsAlert",
        farmer=FARMER,
    )


def test_neighbour_denied_farmer_history_and_exact_location():
    for action in ("ViewFarmerHistory", "ViewExactLocation"):
        assert not authorize_escalation(
            principal_id="gurpreet",
            principal_role="neighbour",
            principal_village_id="hisar",
            action=action,
            farmer=FARMER,
        )


def test_other_neighbour_denied():
    assert not authorize_escalation(
        principal_id="stranger",
        principal_role="neighbour",
        principal_village_id="hisar",
        action="ViewTonightsAlert",
        farmer=FARMER,
    )


def test_kvk_volunteer_same_village_allowed_other_village_denied():
    assert authorize_escalation(
        principal_id="kvk-hisar",
        principal_role="kvk",
        principal_village_id="hisar",
        action="AcknowledgeEscalation",
        farmer=FARMER,
    )
    assert not authorize_escalation(
        principal_id="kvk-karnal",
        principal_role="kvk",
        principal_village_id="karnal",
        action="ViewTonightsAlert",
        farmer=FARMER,
    )


def test_escalate_handler_respects_cedar_deny_without_consent(lambda_context):
    no_consent = {**FARMER, "consentEscalation": False}
    out = escalate.handler(
        {"farmer": no_consent, "reply": {"answer": "cant"}}, lambda_context
    )
    assert out["escalated"] is False
    assert "Cedar" in out["reason"]
