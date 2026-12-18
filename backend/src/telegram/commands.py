"""Farmer-initiated bot features: commands, button onboarding, neighbour invites, helper replies.

Commands (registered with setMyCommands by scripts/deploy.sh):
  /aaj     tonight's frost risk for my village, right now
  /madad   what the bot can do (also /help)
  /invite  a link to add my neighbour as my helper
  /stop    stop evening alerts (start again with /start)

Callback data stays under Telegram's 64-byte limit:
  v:<villageId>              pick village during onboarding
  c:yes | c:no               escalation consent during onboarding
  h:<farmerId>:<date>        neighbour says "I'll help" on an escalation alert
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from typing import Any

from common.obs import logger
from common.store import Store

IST = timezone(timedelta(hours=5, minutes=30))

HELP_TEXT = (
    "🌙 पाला पहरेदार आपके लिए:\n"
    "• हर शाम 5:30 बजे: आज रात पाले की चेतावनी (आवाज़ + संदेश)\n"
    '• बटन दबाएँ या बोलकर जवाब दें: "सिंचाई कर दी" / "नहीं कर सकता"\n'
    "• जवाब न मिले तो आपके पड़ोसी को मदद के लिए संदेश\n"
    '• हर सुबह 7 बजे: "पाला दिखा?" — आपके जवाब से गाँव का अनुमान सुधरता है\n\n'
    "आदेश:\n"
    "/aaj — अभी आज रात का खतरा देखें\n"
    "/invite — पड़ोसी को अपना सहायक बनाएँ\n"
    "/stop — चेतावनी बंद करें\n"
    "/start — फिर से पंजीकरण\n\n"
    "यह IMD की आधिकारिक सलाह नहीं है; हर संख्या अनुमान है।"
)

BOT_COMMANDS = [
    {"command": "aaj", "description": "आज रात पाले का खतरा"},
    {"command": "madad", "description": "बॉट क्या कर सकता है"},
    {"command": "invite", "description": "पड़ोसी को सहायक बनाएँ"},
    {"command": "stop", "description": "चेतावनी बंद करें"},
    {"command": "start", "description": "पंजीकरण शुरू करें"},
]

HELP_WORDS = {"/help", "/madad", "madad", "मदद", "help"}
TODAY_WORDS = {"/aaj", "aaj", "आज", "/today", "today"}


def village_keyboard(villages: list[dict[str, Any]]) -> dict[str, Any]:
    rows, row = [], []
    for v in villages:
        row.append({"text": v.get("nameHi") or v["name"], "callback_data": f"v:{v['villageId']}"})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return {"inline_keyboard": rows}


CONSENT_KEYBOARD = {
    "inline_keyboard": [
        [{"text": "हाँ ✅", "callback_data": "c:yes"}, {"text": "नहीं", "callback_data": "c:no"}]
    ]
}


def helper_keyboard(farmer_id: str, date: str) -> dict[str, Any]:
    return {
        "inline_keyboard": [[{"text": "मैं मदद करूँगा 🤝", "callback_data": f"h:{farmer_id}:{date}"}]]
    }


def tonight(now: datetime | None = None) -> str:
    """The night a message belongs to: before noon IST it is still last night."""
    now = (now or datetime.now(UTC)).astimezone(IST)
    if now.hour < 12:
        now -= timedelta(days=1)
    return now.date().isoformat()


def format_risk(village_name: str, decision: dict[str, Any], issued_at: str | None) -> str:
    risk = decision.get("risk", "NONE")
    facts = decision.get("facts") or {}
    adj = facts.get("adjMinTempC")
    hours = decision.get("hoursAtRisk") or []
    span = f"{hours[0]}–{hours[-1]} बजे" if len(hours) > 1 else (f"{hours[0]} बजे" if hours else "")
    issued = f"पूर्वानुमान {issued_at[11:16]} बजे का" if issued_at and len(issued_at) >= 16 else ""
    temp = f"न्यूनतम लगभग {float(adj):.1f}°C" if adj is not None else ""
    detail = " · ".join(x for x in (temp, span) if x)
    tail = f"(अनुमान{', ' + issued if issued else ''})"
    head, advice = {
        "FROST": ("पाला खतरा ❄️", "रात 10 बजे से पहले हल्की सिंचाई करें।"),
        "WATCH": ("सावधानी ⚠️", "खेत पर नज़र रखें; हो सके तो हल्की सिंचाई करें।"),
    }.get(risk, ("पाले का खतरा नहीं दिखता ✅", ""))
    lines = [f"🌙 आज रात {village_name}: {head}", detail, advice, tail]
    return "\n".join(x for x in lines if x)


def risk_now(farmer: dict[str, Any], store: Store, *, fetch=None, decide=None) -> str:
    """Tonight's risk: the recorded 17:30 decision if there is one, else a fresh check."""
    village = store.get_village(farmer.get("villageId", "")) or {}
    name = village.get("nameHi") or village.get("name") or farmer.get("villageId", "")
    date = tonight()
    night = store.get_night(farmer["farmerId"], date) or {}
    if night.get("risk"):
        decision = {
            "risk": night["risk"],
            "facts": {"adjMinTempC": night.get("adjMinTempC")},
            "hoursAtRisk": night.get("hoursAtRisk"),
        }
        return format_risk(name, decision, night.get("forecastIssuedAt"))

    if fetch is None or decide is None:
        from fetch.app import fetch_forecast as fetch  # noqa: PLC0415 - heavy import, only here
        from rule.frost import decide  # noqa: PLC0415
    try:
        forecast = fetch(farmer, date)
        decision = decide(forecast, float(village.get("offsetC") or 0.0))
    except Exception:  # noqa: BLE001 - the bot must still answer
        logger.exception("on-demand forecast failed")
        return "माफ़ कीजिए, अभी पूर्वानुमान नहीं मिल पाया। शाम 5:30 बजे की चेतावनी ज़रूर आएगी।"
    return format_risk(name, decision, forecast.get("issuedAt"))


def handle_helper(
    data: str, chat_id: Any, store: Store, telegram: Any, cq_id: str
) -> dict[str, Any]:
    """Neighbour taps "मैं मदद करूँगा": record it and tell the farmer who is coming."""
    _, farmer_id, date = (data.split(":", 2) + ["", ""])[:3]
    helper = store.farmer_by_chat(str(chat_id)) or {}
    farmer = store.get_farmer(farmer_id) or {}
    night = store.get_night(farmer_id, date) or {}
    if not night.get("escalated") or farmer.get("neighbourId") != helper.get("farmerId"):
        telegram.answer_callback_query(cq_id, "यह मदद अनुरोध अब मान्य नहीं है।")
        return {"handled": "helper_invalid"}
    if night.get("helperId"):
        telegram.answer_callback_query(cq_id, "धन्यवाद! मदद पहले ही दर्ज है।")
        return {"handled": "helper_already"}
    store.update_night(
        farmer_id,
        date,
        {"helperId": helper["farmerId"], "helperAcceptedAt": datetime.now(UTC).isoformat()},
    )
    telegram.answer_callback_query(cq_id, "धन्यवाद! किसान को बता दिया गया है 🤝")
    if farmer.get("telegramChatId"):
        who = helper.get("name") or "आपके पड़ोसी"
        telegram.send_message(
            farmer["telegramChatId"], f"🤝 {who} जी आज रात सिंचाई में मदद के लिए आ रहे हैं।"
        )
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
        telegram.send_message(
            inviter["telegramChatId"],
            f"🤝 {farmer.get('name') or 'आपके पड़ोसी'} जी अब आपके सहायक हैं। "
            "आप सिंचाई न कर पाएं तो उन्हें संदेश जाएगा।",
        )
