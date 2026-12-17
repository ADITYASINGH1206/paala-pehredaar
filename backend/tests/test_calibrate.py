"""Tests for 07:00 morning check and village frost threshold calibration (issue #11)."""

from __future__ import annotations

import json

from calibrate import morning
from calibrate.offset import calibrate_date, calibrate_village
from telegram import webhook


class _FakeTelegram:
    def __init__(self):
        self.messages: list[dict] = []
        self.callbacks: list[dict] = []

    def send_message(self, chat_id, text, reply_markup=None):
        self.messages.append({"chat_id": chat_id, "text": text, "reply_markup": reply_markup})
        return {"ok": True}

    def answer_callback_query(self, callback_query_id, text=None):
        self.callbacks.append({"callback_query_id": callback_query_id, "text": text})
        return {"ok": True}


class _FakeSfn:
    def send_task_success(self, **kwargs):  # pragma: no cover - direct tokens skip SFN
        raise AssertionError("direct morning token should not call Step Functions")


def _put_night(
    store,
    farmer_id: str,
    village_id: str,
    risk: str,
    frost_seen: bool | None = None,
    date: str = "2026-12-18",
) -> None:
    row = {"farmerId": farmer_id, "date": date, "villageId": village_id, "risk": risk}
    if frost_seen is not None:
        row["frostSeen"] = frost_seen
    store.put_night(row)


def test_morning_check_sends_hindi_question_with_buttons(store, lambda_context):
    store.put_farmer(
        {
            "farmerId": "f1",
            "name": "बलविंदर",
            "villageId": "hisar",
            "telegramChatId": "555123",
            "active": True,
        }
    )
    tg = _FakeTelegram()
    out = morning.handler(
        {"farmerId": "f1", "date": "2026-12-18"},
        lambda_context,
        store=store,
        telegram_client=tg,
    )
    assert out == {"asked": True, "tokenId": out["tokenId"], "sent": True}
    assert len(tg.messages) == 1
    msg = tg.messages[0]
    assert "पाला दिखा?" in msg["text"]
    buttons = msg["reply_markup"]["inline_keyboard"][0]
    assert [b["callback_data"] for b in buttons] == [
        f"frost_yes:{out['tokenId']}",
        f"frost_no:{out['tokenId']}",
    ]


def test_morning_check_skips_inactive_and_non_numeric_demo_chat(store, lambda_context):
    store.put_farmer({"farmerId": "inactive", "active": False, "telegramChatId": "111"})
    store.put_farmer(
        {"farmerId": "demo-b", "active": True, "telegramChatId": "demo-chat-balwinder"}
    )
    tg = _FakeTelegram()

    assert morning.handler(
        {"farmerId": "inactive", "date": "2026-12-18"},
        lambda_context,
        store=store,
        telegram_client=tg,
    ) == {"asked": False, "reason": "farmer_inactive_or_missing"}

    out = morning.handler(
        {"farmerId": "demo-b", "date": "2026-12-18"},
        lambda_context,
        store=store,
        telegram_client=tg,
    )
    assert out["asked"] is True and out["sent"] is False
    assert tg.messages == []


def test_calibration_moves_offset_down_on_missed_frost_with_audit_trail(store):
    store.put_village({"villageId": "hisar", "name": "Hisar", "offsetC": 0.0})
    _put_night(store, "f1", "hisar", "WATCH", True)
    _put_night(store, "f2", "hisar", "NONE", True)
    _put_night(store, "f3", "hisar", "WATCH", False)

    res = calibrate_village(store, "hisar", "2026-12-18")
    assert res["calibrated"] is True
    assert res["offsetC"] == -0.5

    village = store.get_village("hisar")
    assert village["offsetC"] == -0.5
    assert village["lastUpdated"] == "2026-12-18"
    assert village["offsetHistory"] == [
        {
            "date": "2026-12-18",
            "from": 0.0,
            "to": -0.5,
            "delta": -0.5,
            "votesYes": 2,
            "votesNo": 1,
            "predictedRisk": "NONE_OR_WATCH",
        }
    ]

    # Idempotent: calling again for the same night does not move a second time
    again = calibrate_village(store, "hisar", "2026-12-18")
    assert again["calibrated"] is False and again["reason"] == "already_calibrated"
    assert store.get_village("hisar")["offsetC"] == -0.5


def test_calibration_moves_offset_up_on_false_alarm_and_respects_agreement_and_ties(store):
    store.put_village({"villageId": "hansi", "name": "Hansi", "offsetC": -0.5})
    _put_night(store, "a1", "hansi", "FROST", False)
    _put_night(store, "a2", "hansi", "FROST", False)
    res = calibrate_village(store, "hansi", "2026-12-18")
    assert res["calibrated"] is True and res["offsetC"] == 0.0

    # Agreement (FROST + majority yes) -> no change
    store.put_village({"villageId": "barwala", "name": "Barwala", "offsetC": 0.0})
    _put_night(store, "b1", "barwala", "FROST", True)
    agree = calibrate_village(store, "barwala", "2026-12-18")
    assert agree["calibrated"] is False and agree["reason"] == "matched_prediction"

    # Tie (1 yes, 1 no) -> no change
    store.put_village({"villageId": "adampur", "name": "Adampur", "offsetC": 0.0})
    _put_night(store, "c1", "adampur", "NONE", True)
    _put_night(store, "c2", "adampur", "NONE", False)
    tie = calibrate_village(store, "adampur", "2026-12-18")
    assert tie["calibrated"] is False and tie["reason"] == "tie"


def test_calibration_clamps_to_plus_minus_3c(store):
    store.put_village({"villageId": "cold", "offsetC": -3.0})
    _put_night(store, "f1", "cold", "NONE", True)
    res_min = calibrate_village(store, "cold", "2026-12-18")
    assert res_min["calibrated"] is False and res_min["reason"] == "clamped"
    assert store.get_village("cold")["offsetC"] == -3.0

    store.put_village({"villageId": "warm", "offsetC": 3.0})
    _put_night(store, "f2", "warm", "FROST", False)
    res_max = calibrate_village(store, "warm", "2026-12-18")
    assert res_max["calibrated"] is False and res_max["reason"] == "clamped"
    assert store.get_village("warm")["offsetC"] == 3.0


def test_webhook_frost_yes_triggers_village_calibration(store, lambda_context, monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")
    store.put_village({"villageId": "hisar", "name": "Hisar", "offsetC": 0.0})
    store.put_farmer(
        {
            "farmerId": "balwinder",
            "villageId": "hisar",
            "telegramChatId": "777",
            "active": True,
        }
    )
    _put_night(store, "balwinder", "hisar", "WATCH")

    tg = _FakeTelegram()
    asked = morning.handler(
        {"farmerId": "balwinder", "date": "2026-12-18"},
        lambda_context,
        store=store,
        telegram_client=tg,
    )
    token_id = asked["tokenId"]

    resp = webhook.handler(
        {
            "headers": {"x-telegram-bot-api-secret-token": "sec-123"},
            "body": json.dumps(
                {
                    "update_id": 5001,
                    "callback_query": {
                        "id": "cq-cal",
                        "message": {"chat": {"id": 777}},
                        "data": f"frost_yes:{token_id}",
                    },
                }
            ),
        },
        lambda_context,
        store=store,
        sfn=_FakeSfn(),
        telegram_client=tg,
    )
    assert resp["statusCode"] == 200
    assert store.get_night("balwinder", "2026-12-18")["frostSeen"] is True
    assert store.get_village("hisar")["offsetC"] == -0.5


def test_calibrate_date_and_handler_action(store, lambda_context):
    store.put_village({"villageId": "hisar", "offsetC": 0.0})
    _put_night(store, "f1", "hisar", "NONE", True)
    out = morning.handler(
        {"action": "calibrate", "date": "2026-12-18"}, lambda_context, store=store
    )
    assert len(out["results"]) == 1 and out["results"][0]["offsetC"] == -0.5
    assert calibrate_date(store, "2026-12-18")[0]["reason"] == "already_calibrated"
