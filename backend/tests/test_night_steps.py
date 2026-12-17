"""Each step's handler against its contract, chained the way the state machine chains them."""

import pytest

from escalate import app as escalate
from fetch import app as fetch
from night import app as night
from rule import app as rule
from speak import app as speak
from telegram import send
from word import app as word

DATE = "2026-12-18"


@pytest.fixture
def seeded(store, monkeypatch):
    monkeypatch.setenv("DEMO_NIGHT", "cold")
    store.put_village({"villageId": "hisar", "name": "Hisar", "nameHi": "हिसार", "offsetC": -0.5})
    store.put_farmer(
        {
            "farmerId": "balwinder",
            "villageId": "hisar",
            "lat": 29.16,
            "lon": 75.73,
            "telegramChatId": "111",
            "neighbourId": "gurpreet",
            "consentEscalation": True,
        }
    )
    return store


def run_until_send(store, lambda_context):
    state = {"farmerId": "balwinder", "date": DATE}
    state["ctx"] = night.load(state, lambda_context, store=store)
    state["fetched"] = {
        "forecast": fetch.handler({"farmer": state["ctx"]["farmer"], "date": DATE}, lambda_context)
    }
    state["decision"] = rule.handler(
        {
            "forecast": state["fetched"]["forecast"],
            "village": state["ctx"]["village"],
            "date": DATE,
        },
        lambda_context,
    )
    state["message"] = word.handler(
        {"decision": state["decision"], "village": state["ctx"]["village"]}, lambda_context
    )
    state["audio"] = speak.handler({"message": state["message"], "date": DATE}, lambda_context)
    return state


def test_load_uses_env_timeout_and_input_override(seeded, lambda_context, monkeypatch):
    monkeypatch.setenv("REPLY_TIMEOUT_SECONDS", "120")
    out = night.load({"farmerId": "balwinder", "date": DATE}, lambda_context, store=seeded)
    assert out["replyTimeoutSeconds"] == 120 and out["village"]["offsetC"] == -0.5
    out = night.load(
        {"farmerId": "balwinder", "date": DATE, "replyTimeoutSeconds": 30},
        lambda_context,
        store=seeded,
    )
    assert out["replyTimeoutSeconds"] == 30


def test_load_unknown_farmer_fails(seeded, lambda_context):
    with pytest.raises(night.FarmerNotFound):
        night.load({"farmerId": "nobody", "date": DATE}, lambda_context, store=seeded)


def test_cold_night_produces_frost_message_with_facts_only(seeded, lambda_context):
    state = run_until_send(seeded, lambda_context)
    d = state["decision"]
    assert d["risk"] == "FROST"
    assert d["facts"]["adjMinTempC"] == 0.3  # 0.8 C forecast + -0.5 village offset
    text = state["message"]["text"]
    assert "पाला" in text and "0.3°C" in text and "अनुमान" in text and "14:00" in text
    assert state["message"]["usedTemplate"] is True


def test_mild_night_is_no_risk(seeded, lambda_context, monkeypatch):
    monkeypatch.setenv("DEMO_NIGHT", "mild")
    state = run_until_send(seeded, lambda_context)
    assert state["decision"]["risk"] == "NONE"


def test_send_stores_resumable_token(seeded, lambda_context):
    state = run_until_send(seeded, lambda_context)
    out = send.handler(
        {
            "taskToken": "tok-" + "x" * 500,
            "kind": "evening",
            "farmer": state["ctx"]["farmer"],
            "date": DATE,
            "message": state["message"],
        },
        lambda_context,
        store=seeded,
    )
    assert seeded.claim_token(out["tokenId"])["taskToken"].startswith("tok-")


@pytest.mark.parametrize(
    ("answer", "consent", "escalated", "to"),
    [
        ("cant", True, True, "gurpreet"),
        ("timeout", True, True, "gurpreet"),
        ("cant", False, False, None),
    ],
)
def test_escalation_respects_consent(seeded, lambda_context, answer, consent, escalated, to):
    farmer = seeded.get_farmer("balwinder") | {"consentEscalation": consent}
    out = escalate.handler({"farmer": farmer, "reply": {"answer": answer}}, lambda_context)
    assert out["escalated"] is escalated and out["to"] == to


def test_finish_records_whole_night(seeded, lambda_context):
    state = run_until_send(seeded, lambda_context)
    state["reply"] = {"answer": "timeout", "via": "timeout"}
    state["escalation"] = escalate.handler(
        {"farmer": state["ctx"]["farmer"], "reply": state["reply"]}, lambda_context
    )
    assert night.finish(state, lambda_context, store=seeded)["status"] == "done"
    row = seeded.get_night("balwinder", DATE)
    assert row["risk"] == "FROST" and row["reply"] == "timeout"
    assert row["escalated"] is True and row["escalatedTo"] == "gurpreet"
    assert row["forecastIssuedAt"].startswith(DATE) and row["forecastSource"] == "demo"


def test_finish_records_failures(seeded, lambda_context):
    state = {
        "farmerId": "balwinder",
        "date": DATE,
        "error": {"Error": "States.Timeout", "Cause": "x"},
    }
    assert night.finish(state, lambda_context, store=seeded)["status"] == "failed"
    assert seeded.get_night("balwinder", DATE)["error"] == "States.Timeout"
