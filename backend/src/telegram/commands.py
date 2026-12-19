"""Farmer-initiated bot features: commands, button onboarding, neighbour invites, helper replies.

Commands (registered with setMyCommands by scripts/deploy.sh):
  /aaj     tonight's frost risk for my village, right now
  /madad   what the bot can do (also /help)
  /invite  a link to add my neighbour as my helper
  /lang    switch between Hindi and English
  /stop    stop evening alerts (start again with /start)

Callback data stays under Telegram's 64-byte limit:
  v:<villageId>              pick village during onboarding
  c:yes | c:no               escalation consent during onboarding
  h:<farmerId>:<date>        neighbour says "I'll help" on an escalation alert
  l:hi | l:en                language choice
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from common.obs import logger
from common.store import Store
from telegram.i18n import bot_commands, lang_of, t

IST = timezone(timedelta(hours=5, minutes=30))

HELP_TEXT = t("help", "hi")
BOT_COMMANDS = bot_commands("hi")

HELP_WORDS = {"/help", "/madad", "madad", "मदद", "help"}
TODAY_WORDS = {"/aaj", "aaj", "आज", "/today", "today"}
LANG_WORDS = {"/lang", "/language", "lang", "language", "भाषा"}


def village_keyboard(villages: list[dict[str, Any]], lang: str = "hi") -> dict[str, Any]:
    rows, row = [], []
    for v in villages:
        label = (
            (v.get("name") or v.get("nameHi")) if lang == "en" else (v.get("nameHi") or v["name"])
        )
        row.append({"text": label, "callback_data": f"v:{v['villageId']}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return {"inline_keyboard": rows}


def consent_keyboard(lang: str = "hi") -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {"text": t("btn_yes", lang), "callback_data": "c:yes"},
                {"text": t("btn_no", lang), "callback_data": "c:no"},
            ]
        ]
    }


CONSENT_KEYBOARD = consent_keyboard("hi")


def helper_keyboard(farmer_id: str, date: str, lang: str = "hi") -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [{"text": t("helper_button", lang), "callback_data": f"h:{farmer_id}:{date}"}]
        ]
    }


def tonight(now: datetime | None = None) -> str:
    """The night a message belongs to: before noon IST it is still last night."""
    now = (now or datetime.now(UTC)).astimezone(IST)
    if now.hour < 12:
        now -= timedelta(days=1)
    return now.date().isoformat()


def format_risk(
    village_name: str, decision: dict[str, Any], issued_at: str | None, lang: str = "hi"
) -> str:
    risk = decision.get("risk", "NONE")
    facts = decision.get("facts") or {}
    adj = facts.get("adjMinTempC")
    hours = decision.get("hoursAtRisk") or []
    if len(hours) > 1:
        span = t("risk_hours_range", lang, a=hours[0], b=hours[-1])
    elif hours:
        span = t("risk_hours_one", lang, a=hours[0])
    else:
        span = ""
    has_issued = bool(issued_at) and len(issued_at or "") >= 16
    issued = t("risk_issued", lang, hhmm=(issued_at or "")[11:16]) if has_issued else ""
    temp = t("risk_min", lang, t=f"{float(adj):.1f}") if adj is not None else ""
    detail = " · ".join(x for x in (temp, span) if x)
    tail = t("risk_estimate", lang, issued=f", {issued}" if issued else "")
    head, advice = {
        "FROST": (t("risk_frost", lang), t("advice_frost", lang)),
        "WATCH": (t("risk_watch", lang), t("advice_watch", lang)),
    }.get(risk, (t("risk_none", lang), ""))
    lines = [t("risk_title", lang, village=village_name, head=head), detail, advice, tail]
    return "\n".join(x for x in lines if x)


def risk_now(farmer: dict[str, Any], store: Store, *, fetch=None, decide=None) -> str:
    """Tonight's risk: the recorded 17:30 decision if there is one, else a fresh check."""
    village = store.get_village(farmer.get("villageId", "")) or {}
    lang = lang_of(farmer)
    hi_name, en_name = village.get("nameHi"), village.get("name")
    name = ((en_name or hi_name) if lang == "en" else (hi_name or en_name)) or farmer.get(
        "villageId", ""
    )
    date = tonight()
    night = store.get_night(farmer["farmerId"], date) or {}
    if night.get("risk"):
        decision = {
            "risk": night["risk"],
            "facts": {"adjMinTempC": night.get("adjMinTempC")},
            "hoursAtRisk": night.get("hoursAtRisk"),
        }
        return format_risk(name, decision, night.get("forecastIssuedAt"), lang)

    if fetch is None or decide is None:
        from fetch.app import fetch_forecast as fetch  # noqa: PLC0415 - heavy import, only here
        from rule.frost import decide  # noqa: PLC0415
    try:
        forecast = fetch(farmer, date)
        decision = decide(forecast, float(village.get("offsetC") or 0.0))
    except Exception:  # noqa: BLE001 - the bot must still answer
        logger.exception("on-demand forecast failed")
        return t("risk_fetch_failed", lang)
    return format_risk(name, decision, forecast.get("issuedAt"), lang)


def handle_helper(
    data: str, chat_id: Any, store: Store, telegram: Any, cq_id: str
) -> dict[str, Any]:
    """Neighbour taps "मैं मदद करूँगा": record it and tell the farmer who is coming."""
    _, farmer_id, date = (data.split(":", 2) + ["", ""])[:3]
    helper = store.farmer_by_chat(str(chat_id)) or {}
    farmer = store.get_farmer(farmer_id) or {}
    night = store.get_night(farmer_id, date) or {}
    hl = lang_of(helper)
    if not night.get("escalated") or farmer.get("neighbourId") != helper.get("farmerId"):
        telegram.answer_callback_query(cq_id, t("helper_invalid", hl))
        return {"handled": "helper_invalid"}
    if night.get("helperId"):
        telegram.answer_callback_query(cq_id, t("helper_already", hl))
        return {"handled": "helper_already"}
    store.update_night(
        farmer_id,
        date,
        {"helperId": helper["farmerId"], "helperAcceptedAt": datetime.now(UTC).isoformat()},
    )
    telegram.answer_callback_query(cq_id, t("helper_thanks", hl))
    if farmer.get("telegramChatId"):
        fl = lang_of(farmer)
        who = helper.get("name") or t("helper_default_name", fl)
        telegram.send_message(farmer["telegramChatId"], t("helper_coming", fl, who=who))
    return {"handled": "helper_accepted", "farmerId": farmer_id}


def invite_link(bot_username: str, farmer_id: str) -> str:
    return f"https://t.me/{bot_username}?start=nb_{farmer_id}"


def link_invited_neighbour(farmer: dict[str, Any], store: Store, telegram: Any) -> None:
    """After an invited neighbour finishes onboarding, make them the inviter's helper."""
    inviter_id = farmer.get("invitedBy")
    if not inviter_id:
        return
    inviter = store.get_farmer(inviter_id)
    if not inviter:
        return
    inviter["neighbourId"] = farmer["farmerId"]
    store.put_farmer(inviter)
    if not farmer.get("neighbourId"):
        farmer["neighbourId"] = inviter_id
        store.put_farmer(farmer)
    if inviter.get("telegramChatId"):
        il = lang_of(inviter)
        who = farmer.get("name") or t("helper_default_name", il)
        telegram.send_message(inviter["telegramChatId"], t("helper_linked", il, who=who))
