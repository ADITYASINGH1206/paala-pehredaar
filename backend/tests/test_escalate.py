"""Unit tests for Cedar-checked escalation delivery and dedupe (issue #15)."""

from __future__ import annotations

from escalate import app as escalate


class _FakeTelegram:
    def __init__(self):
        self.messages: list[dict] = []

    def send_message(self, chat_id, text, reply_markup=None):
        self.messages.append({"chat_id": chat_id, "text": text})
        return {"ok": True}


def _seed_pair(store, *, consent: bool = True, neighbour_chat: str = "888999"):
    store.put_village({"villageId": "hisar", "name": "Hisar", "nameHi": "हिसार"})
    farmer = {
        "farmerId": "balwinder",
        "name": "Balwinder Singh",
        "villageId": "hisar",
        "lat": 29.16,
        "lon": 75.73,
        "neighbourId": "gurpreet",
        "consentEscalation": consent,
        "telegramChatId": "111222",
    }
    neighbour = {
        "farmerId": "gurpreet",
        "name": "Gurpreet",
        "villageId": "hisar",
        "telegramChatId": neighbour_chat,
    }
    store.put_farmer(farmer)
    store.put_farmer(neighbour)
    return farmer, store.get_village("hisar")


def test_escalation_sends_village_and_risk_only_and_prevents_double_escalation(
    store, lambda_context
):
    farmer, village = _seed_pair(store, consent=True)
    tg = _FakeTelegram()
    event = {
        "farmer": farmer,
        "village": village,
        "date": "2026-12-18",
        "decision": {"risk": "FROST"},
        "reply": {"answer": "cant", "via": "button"},
    }

    first = escalate.handler(event, lambda_context, store=store, telegram_client=tg)
    assert first == {
        "escalated": True,
        "to": "gurpreet",
        "reason": "farmer cannot irrigate",
    }
    assert len(tg.messages) == 1
    sent = tg.messages[0]
    assert sent["chat_id"] == "888999"
    assert "हिसार" in sent["text"] and "FROST" in sent["text"]
    # Cedar privacy check: no exact coordinates or farmer identity leaked
    assert "29.16" not in sent["text"] and "75.73" not in sent["text"]
    assert "Balwinder" not in sent["text"]

    # Second attempt on the same night is blocked by no-double-escalation guard
    second = escalate.handler(event, lambda_context, store=store, telegram_client=tg)
    assert second == {
        "escalated": False,
        "to": "gurpreet",
        "reason": "already escalated tonight",
    }
    assert len(tg.messages) == 1


def test_escalation_denied_by_cedar_sends_no_message(store, lambda_context):
    farmer, village = _seed_pair(store, consent=False)
    tg = _FakeTelegram()
    out = escalate.handler(
        {
            "farmer": farmer,
            "village": village,
            "date": "2026-12-18",
            "decision": {"risk": "FROST"},
            "reply": {"answer": "timeout"},
        },
        lambda_context,
        store=store,
        telegram_client=tg,
    )
    assert out["escalated"] is False and "Cedar" in out["reason"]
    assert tg.messages == []


def test_escalation_falls_back_to_kvk_without_neighbour(store, lambda_context):
    store.put_village({"villageId": "barwala", "name": "Barwala", "nameHi": "बरवाला"})
    farmer = {
        "farmerId": "sunita",
        "villageId": "barwala",
        "consentEscalation": True,
    }
    store.put_farmer(farmer)
    tg = _FakeTelegram()

    out = escalate.handler(
        {
            "farmer": farmer,
            "village": store.get_village("barwala"),
            "date": "2026-12-18",
            "decision": {"risk": "WATCH"},
            "reply": {"answer": "timeout"},
        },
        lambda_context,
        store=store,
        telegram_client=tg,
    )
    assert out == {"escalated": True, "to": "kvk:barwala", "reason": "no reply"}
    assert tg.messages == []
    assert store.get_night("sunita", "2026-12-18")["escalatedTo"] == "kvk:barwala"


def test_escalation_skips_non_numeric_demo_neighbour_chat(store, lambda_context):
    farmer, village = _seed_pair(store, consent=True, neighbour_chat="demo-chat-gurpreet")
    tg = _FakeTelegram()
    out = escalate.handler(
        {
            "farmer": farmer,
            "village": village,
            "date": "2026-12-18",
            "decision": {"risk": "FROST"},
            "reply": {"answer": "cant"},
        },
        lambda_context,
        store=store,
        telegram_client=tg,
    )
    assert out["escalated"] is True
    assert tg.messages == []
