"""English / Hindi choice in the Telegram bot (/lang) and the small fixes that came with it."""

from __future__ import annotations

from calibrate import morning
from escalate import app as escalate
from telegram import commands, i18n, send
from test_bot_commands import Tg, _onboard, bot  # noqa: F401 - bot is a fixture


def _button_texts(markup):
    return [b["text"] for row in markup["inline_keyboard"] for b in row]


def test_start_offers_language_buttons_and_english_continues_in_english(bot, store):  # noqa: F811
    send_, _ = bot
    first = send_(1101, "/start")
    assert _button_texts(first["markup"]) == ["हिन्दी", "English"]
    assert "नमस्ते" in first["text"]

    again = send_(1101, data="l:en")
    assert again["text"].startswith("Hello!")
    assert store.farmer_by_chat("1101")["lang"] == "en"

    village_prompt = send_(1101, "Balwinder")
    assert "Pick your village" in village_prompt["text"] and "Hisar" in village_prompt["text"]
    assert "Hisar" in _button_texts(village_prompt["markup"])

    send_(1101, data="v:hisar")
    consent = send_(1101, "potato")
    assert "which crops" not in consent["text"].lower()
    consent = send_(1101, "no")
    assert _button_texts(consent["markup"]) == ["Yes ✅", "No"]
    done = send_(1101, data="c:yes")
    assert done["text"].startswith("You are registered")


def test_lang_command_switches_both_ways_and_help_follows(bot, store):  # noqa: F811
    send_, tg = bot
    _onboard(send_, 1201)
    prompt = send_(1201, "/lang")
    assert _button_texts(prompt["markup"]) == ["हिन्दी", "English"]

    switched = send_(1201, data="l:en")
    assert switched["text"].startswith("Language set to English")
    assert "Hindi" in switched["text"]
    assert tg.answers[-1] == "Language set to English ✅"
    assert "Commands:" in send_(1201, "/madad")["text"]
    assert "/lang" in send_(1201, "/madad")["text"]

    back = send_(1201, data="l:hi")
    assert back["text"] == "भाषा हिन्दी कर दी गई ✅"
    assert "आदेश:" in send_(1201, "/madad")["text"]


def test_lang_before_start_asks_to_register(bot):  # noqa: F811
    send_, tg = bot
    assert "/start" in send_(1301, "/lang")["text"]
    send_(1301, data="l:en")
    assert "/start" in tg.answers[-1]


def test_aaj_and_stop_and_invite_in_english(bot, store):  # noqa: F811
    send_, _ = bot
    _onboard(send_, 1401)
    send_(1401, data="l:en")
    store.put_night(
        {
            "farmerId": "tg-1401",
            "date": commands.tonight(),
            "risk": "FROST",
            "adjMinTempC": 0.8,
            "hoursAtRisk": ["03:00", "06:00"],
            "forecastIssuedAt": "2026-12-18T17:05:00+05:30",
        }
    )
    text = send_(1401, "/aaj")["text"]
    assert "Tonight in Hisar: Frost danger" in text
    assert "minimum about 0.8°C" in text and "03:00–06:00 h" in text
    assert "forecast issued 17:05" in text and "estimate" in text
    assert "Send this link" in send_(1401, "/invite")["text"]
    assert "off" in send_(1401, "/stop")["text"]


def test_start_again_keeps_the_chosen_language(bot, store):  # noqa: F811
    send_, _ = bot
    _onboard(send_, 1501)
    send_(1501, data="l:en")
    again = send_(1501, "/start")
    assert again["text"].startswith("Hello!")
    assert store.farmer_by_chat("1501")["lang"] == "en"


def test_a_command_during_registration_is_not_saved_as_the_name(bot, store):  # noqa: F811
    send_, _ = bot
    send_(1601, "/start")
    reply = send_(1601, "/aaj")
    assert "पंजीकरण पूरा करें" in reply["text"]
    farmer = store.farmer_by_chat("1601")
    assert farmer["onboardingStep"] == "name" and "name" not in farmer
    # /stop is the same: it must not become the name either
    send_(1601, "/stop")
    assert store.farmer_by_chat("1601")["onboardingStep"] == "name"


def test_unknown_neighbour_id_is_refused_instead_of_silently_losing_alerts(bot, store):  # noqa: F811
    send_, _ = bot
    send_(1701, "/start")
    send_(1701, "Balwinder")
    send_(1701, data="v:hisar")
    send_(1701, "आलू")
    retry = send_(1701, "tg-does-not-exist")
    assert "ID" in retry["text"] and "नहीं" in retry["text"]
    assert store.farmer_by_chat("1701")["onboardingStep"] == "neighbour"
    # an existing neighbour is accepted
    store.put_farmer({"farmerId": "tg-neighbour", "name": "N", "active": True})
    accepted = send_(1701, "tg-neighbour")
    assert "45" in accepted["text"]
    assert store.farmer_by_chat("1701")["neighbourId"] == "tg-neighbour"
    # a farmer cannot be their own neighbour
    send_(1702, "/start")
    send_(1702, "Self")
    send_(1702, data="v:hisar")
    send_(1702, "आलू")
    assert "ID" in send_(1702, "tg-1702")["text"]


def test_every_text_has_both_languages_and_matching_placeholders():
    import re

    for key, pair in i18n.TEXTS.items():
        assert set(pair) == {"hi", "en"}, key
        assert re.findall(r"{(\w+)}", pair["hi"]) == re.findall(r"{(\w+)}", pair["en"]), key
    assert [c["command"] for c in i18n.bot_commands("en")] == list(i18n.COMMAND_ORDER)
    assert i18n.normalise("fr") == "hi" and i18n.lang_of(None) == "hi"


def test_english_farmer_gets_english_text_buttons_and_no_voice(store, lambda_context):
    class Telegram(Tg):
        def __init__(self):
            super().__init__()
            self.voices = []

        def send_voice(self, *a, **k):
            self.voices.append((a, k))

    tg = Telegram()
    send.handler(
        {
            "taskToken": "tok",
            "kind": "evening",
            "farmer": {"farmerId": "f1", "telegramChatId": "123456", "lang": "en"},
            "date": "2026-12-18",
            "message": {"text": "हिन्दी पाठ", "textEn": "Frost is likely tonight."},
            "audio": {"audioKey": "audio/f1/2026-12-18.ogg"},
        },
        lambda_context,
        store=store,
        telegram_client=tg,
    )
    assert tg.voices == []
    msg = tg.messages[-1]
    assert msg["text"] == "Frost is likely tonight."
    assert _button_texts(msg["markup"]) == ["I irrigated ✅", "I can't ❌"]


def test_morning_question_in_english(store, lambda_context):
    store.put_farmer(
        {
            "farmerId": "f2",
            "name": "Balwinder",
            "telegramChatId": "555",
            "active": True,
            "lang": "en",
        }
    )
    tg = Tg()
    morning.handler(
        {"farmerId": "f2", "date": "2026-12-18"}, lambda_context, store=store, telegram_client=tg
    )
    msg = tg.messages[-1]
    assert msg["text"].startswith("Good morning Balwinder") and "2026-12-18" in msg["text"]
    assert _button_texts(msg["markup"]) == ["Yes, I saw frost", "No frost"]


def test_escalation_alert_follows_the_neighbours_language(store, lambda_context):
    store.put_village({"villageId": "hisar", "name": "Hisar", "nameHi": "हिसार"})
    store.put_farmer(
        {
            "farmerId": "balwinder",
            "villageId": "hisar",
            "neighbourId": "gurpreet",
            "consentEscalation": True,
            "telegramChatId": "111222",
            "lat": 29.16,
            "lon": 75.73,
        }
    )
    store.put_farmer(
        {
            "farmerId": "gurpreet",
            "villageId": "hisar",
            "telegramChatId": "888999",
            "lang": "en",
        }
    )
    tg = Tg()
    escalate.handler(
        {
            "farmer": store.get_farmer("balwinder"),
            "village": store.get_village("hisar"),
            "decision": {"risk": "FROST"},
            "reply": {"answer": "cant"},
            "date": "2026-12-18",
        },
        lambda_context,
        store=store,
        telegram_client=tg,
    )
    msg = tg.messages[-1]
    assert msg["text"].startswith("Help request · Hisar") and "danger of frost" in msg["text"]
    assert _button_texts(msg["markup"]) == ["I will help 🤝"]
