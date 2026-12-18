"""Farmer-initiated bot features: commands, button onboarding, invites, helper replies."""

from __future__ import annotations

import json
from itertools import count

import pytest

from telegram import commands, webhook

_ids = count(70_000)


class Tg:
    def __init__(self):
        self.messages, self.answers = [], []

    def send_message(self, chat_id, text, reply_markup=None):
        self.messages.append({"chat_id": str(chat_id), "text": text, "markup": reply_markup})
        return {"ok": True}

    def answer_callback_query(self, cq_id, text=None):
        self.answers.append(text)
        return {"ok": True}

    def get_me(self):
        return {"ok": True, "result": {"username": "PaalaPehredaarBot"}}


class Sfn:
    def send_task_success(self, **kw):
        pass


@pytest.fixture
def bot(store, lambda_context, monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "s")
    store.put_village(
        {
            "villageId": "hisar",
            "name": "Hisar",
            "nameHi": "हिसार",
            "lat": 29.15,
            "lon": 75.72,
            "offsetC": -1.0,
        }
    )
    store.put_village(
        {
            "villageId": "barwala",
            "name": "Barwala",
            "nameHi": "बरवाला",
            "lat": 29.37,
            "lon": 75.9,
            "offsetC": 0.0,
        }
    )
    tg = Tg()

    def send(chat, text=None, data=None):
        update = {"update_id": next(_ids)}
        if data:
            update["callback_query"] = {"id": "cq", "data": data, "message": {"chat": {"id": chat}}}
        else:
            update["message"] = {"chat": {"id": chat}, "text": text}
        res = webhook.handler(
            {"headers": {"x-telegram-bot-api-secret-token": "s"}, "body": json.dumps(update)},
            lambda_context,
            store=store,
            sfn=Sfn(),
            telegram_client=tg,
        )
        assert res["statusCode"] == 200
        return tg.messages[-1] if tg.messages else None

    return send, tg


def _onboard(send, chat, name="Balwinder", start="/start"):
    send(chat, start)
    msg = send(chat, name)
    assert msg["markup"]["inline_keyboard"][0][0]["callback_data"].startswith("v:")
    send(chat, data="v:hisar")
    send(chat, "आलू")
    msg = send(chat, "नहीं")
    assert msg["markup"] == commands.CONSENT_KEYBOARD
    return send(chat, data="c:yes")


def test_onboarding_with_village_and_consent_buttons(bot, store):
    send, _ = bot
    done = _onboard(send, 501)
    assert "पंजीकरण पूरा" in done["text"] and "/aaj" in done["text"]
    f = store.farmer_by_chat("501")
    assert f["villageId"] == "hisar" and f["consentEscalation"] is True and f["active"] is True


def test_stale_onboarding_button_is_refused(bot, store):
    send, tg = bot
    _onboard(send, 502)
    send(502, data="v:barwala")
    assert tg.answers[-1] == "यह बटन अब मान्य नहीं है।"
    assert store.farmer_by_chat("502")["villageId"] == "hisar"


def test_invite_link_makes_the_neighbour_a_helper(bot, store):
    send, tg = bot
    _onboard(send, 601, "Balwinder")
    msg = send(601, "/invite")
    assert "https://t.me/PaalaPehredaarBot?start=nb_tg-601" in msg["text"]
    _onboard(send, 602, "Gurpreet", start="/start nb_tg-601")
    assert store.get_farmer("tg-601")["neighbourId"] == "tg-602"
    assert store.get_farmer("tg-602")["neighbourId"] == "tg-601"
    told = [m for m in tg.messages if m["chat_id"] == "601"][-1]
    assert "Gurpreet" in told["text"] and "सहायक" in told["text"]


def test_helper_button_tells_the_farmer_who_is_coming(bot, store):
    send, tg = bot
    _onboard(send, 701, "Balwinder")
    _onboard(send, 702, "Gurpreet")
    f = store.get_farmer("tg-701")
    f["neighbourId"] = "tg-702"
    store.put_farmer(f)
    store.put_night({"farmerId": "tg-701", "date": "2026-12-18", "escalated": True})

    send(702, data="h:tg-701:2026-12-18")
    assert store.get_night("tg-701", "2026-12-18")["helperId"] == "tg-702"
    assert "Gurpreet" in [m for m in tg.messages if m["chat_id"] == "701"][-1]["text"]
    send(702, data="h:tg-701:2026-12-18")
    assert tg.answers[-1].startswith("धन्यवाद! मदद पहले ही")


def test_helper_button_from_a_stranger_is_refused(bot, store):
    send, tg = bot
    _onboard(send, 801, "Balwinder")
    _onboard(send, 802, "Stranger")
    store.put_night({"farmerId": "tg-801", "date": "2026-12-18", "escalated": True})
    send(802, data="h:tg-801:2026-12-18")
    assert tg.answers[-1] == "यह मदद अनुरोध अब मान्य नहीं है।"
    assert "helperId" not in store.get_night("tg-801", "2026-12-18")


def test_help_and_stop(bot, store):
    send, _ = bot
    _onboard(send, 901)
    assert "/invite" in send(901, "/madad")["text"]
    assert "बंद" in send(901, "/stop")["text"]
    assert store.farmer_by_chat("901")["active"] is False


def test_aaj_uses_tonights_recorded_decision(bot, store):
    send, _ = bot
    _onboard(send, 1001)
    store.put_night(
        {
            "farmerId": "tg-1001",
            "date": commands.tonight(),
            "risk": "FROST",
            "adjMinTempC": 0.8,
            "hoursAtRisk": ["03:00", "06:00"],
            "forecastIssuedAt": "2026-12-18T17:05:00+05:30",
        }
    )
    text = send(1001, "/aaj")["text"]
    assert "पाला खतरा" in text and "0.8°C" in text and "03:00–06:00" in text and "17:05" in text


def test_risk_now_checks_fresh_forecast_with_village_offset(store):
    store.put_village({"villageId": "hisar", "name": "Hisar", "nameHi": "हिसार", "offsetC": -1.5})
    farmer = {"farmerId": "x", "villageId": "hisar", "lat": 29.15, "lon": 75.72}
    seen = {}

    def fake_decide(forecast, offset):
        seen["offset"] = offset
        return {"risk": "WATCH", "facts": {"adjMinTempC": 2.9}, "hoursAtRisk": ["05:00"]}

    text = commands.risk_now(
        farmer,
        store,
        fetch=lambda f, d: {"issuedAt": "2026-12-18T20:00:00+05:30"},
        decide=fake_decide,
    )
    assert seen["offset"] == -1.5 and "सावधानी" in text and "20:00" in text


def test_risk_now_still_answers_when_forecast_fails(store):
    def boom(f, d):
        raise RuntimeError("down")

    text = commands.risk_now(
        {"farmerId": "x", "villageId": "v"}, store, fetch=boom, decide=lambda f, o: {}
    )
    assert "5:30" in text


def test_callback_data_fits_telegram_limit():
    assert (
        len(
            commands.helper_keyboard("tg-1234567890123", "2026-12-18")["inline_keyboard"][0][0][
                "callback_data"
            ].encode()
        )
        <= 64
    )
