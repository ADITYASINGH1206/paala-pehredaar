"""Escalation step: alerts a neighbour or KVK volunteer, Cedar-checked (issue #15).

Contract (docs/CONTRACTS.md):
  in:  {farmer, village?, date?, decision?, reply: {answer, via?}}
  out: {escalated: bool, to: farmerId | "kvk:<villageId>" | null, reason: str}

Privacy (Cedar):
  - Neighbour / KVK sees only tonight's risk and the village, never history
    or exact farm coordinates.
  - Prevents duplicate escalation for the same farmer and night.
"""

from __future__ import annotations

import os
from typing import Any

from common.authz import authorize_escalation
from common.obs import logger, tracer
from common.store import Store
from telegram.api import TelegramClient, get_bot_token
from telegram.commands import helper_keyboard
from telegram.i18n import TEXTS, lang_of, t

RISK_HI = {
    "FROST": "पाला पड़ने का खतरा",
    "WATCH": "कड़ाके की ठंड / पाले की संभावना",
    "NONE": "सामान्य",
}


def _is_numeric_chat_id(chat_id: Any) -> bool:
    if chat_id is None:
        return False
    text = str(chat_id).strip()
    return bool(text) and text.lstrip("-").isdigit()


def format_escalation_message(
    village: dict[str, Any] | None,
    village_id: str,
    decision: dict[str, Any] | None,
    date_str: str,
    lang: str = "hi",
) -> str:
    """Build a Cedar-safe alert containing only the village and tonight's risk."""
    v = village or {}
    hi_name, en_name = v.get("nameHi"), v.get("name")
    village_label = str(
        (en_name or hi_name) if lang == "en" else (hi_name or en_name) or village_id
    )
    risk = str((decision or {}).get("risk") or "FROST")
    risk_text = t(f"esc_risk_{risk}", lang) if f"esc_risk_{risk}" in TEXTS else risk
    date_part = f" ({date_str})" if date_str else ""
    return t("esc_alert", lang, village=village_label, date=date_part, risk=risk_text, code=risk)


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(
    event: dict[str, Any],
    context: Any,
    store: Store | None = None,
    telegram_client: Any = None,
) -> dict[str, Any]:
    farmer, reply = event["farmer"], event.get("reply") or {}
    reason = "no reply" if reply.get("answer") == "timeout" else "farmer cannot irrigate"

    neighbour_id = farmer.get("neighbourId")
    village_id = farmer["villageId"]
    if neighbour_id:
        principal_id, role, target = neighbour_id, "neighbour", neighbour_id
    else:
        principal_id, role, target = f"kvk-{village_id}", "kvk", f"kvk:{village_id}"

    allowed = authorize_escalation(
        principal_id=principal_id,
        principal_role=role,
        principal_village_id=village_id,
        action="ViewTonightsAlert",
        farmer=farmer,
    )
    if not allowed:
        return {"escalated": False, "to": None, "reason": f"{reason}; denied by Cedar policy"}

    date_str = str(event.get("date") or "")
    use_telegram = (
        telegram_client is not None or os.environ.get("TELEGRAM_ENABLED", "").lower() == "true"
    )
    active_store = store or (Store() if (date_str and use_telegram) else None)

    if active_store is not None and date_str:
        existing = active_store.get_night(farmer["farmerId"], date_str)
        if existing and existing.get("escalated"):
            logger.info(
                "skipping duplicate escalation",
                extra={"farmerId": farmer["farmerId"], "date": date_str},
            )
            return {
                "escalated": False,
                "to": existing.get("escalatedTo"),
                "reason": "already escalated tonight",
            }

    sent_telegram = False
    if neighbour_id and use_telegram and active_store is not None:
        neighbour = active_store.get_farmer(neighbour_id) or {}
        chat_id = neighbour.get("telegramChatId")
        if _is_numeric_chat_id(chat_id):
            client = telegram_client or TelegramClient(get_bot_token())
            alert_text = format_escalation_message(
                event.get("village"),
                village_id,
                event.get("decision"),
                date_str,
                lang_of(neighbour),
            )
            client.send_message(
                chat_id,
                alert_text,
                reply_markup=helper_keyboard(farmer["farmerId"], date_str, lang_of(neighbour)),
            )
            sent_telegram = True

    if active_store is not None and date_str:
        active_store.update_night(
            farmer["farmerId"],
            date_str,
            {
                "villageId": village_id,
                "escalated": True,
                "escalatedTo": target,
                "escalationReason": reason,
            },
        )

    logger.info(
        "escalating",
        extra={"to": target, "reason": reason, "sentTelegram": sent_telegram},
    )
    return {"escalated": True, "to": target, "reason": reason}
