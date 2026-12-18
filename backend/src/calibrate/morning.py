"""07:00 IST morning check and village calibration handler (issue #11).

Default mode (called per farmer by schedule.fanout):
  in:  {farmerId, date}   (date = the night just passed, i.e. yesterday)
  does: saves a morning token and sends "पाला दिखा?" with हाँ / नहीं buttons
  out: {asked: bool, tokenId?: str, reason?: str}

Calibration mode (action="calibrate"):
  in:  {action: "calibrate", date, villageId?}
  out: {results: [...]}
"""

from __future__ import annotations

import os
from typing import Any

from calibrate.offset import calibrate_date, calibrate_village
from common.obs import logger, tracer
from common.store import Store
from telegram.api import TelegramClient, get_bot_token, inline_keyboard
from telegram.i18n import lang_of, t


def _is_numeric_chat_id(chat_id: Any) -> bool:
    if chat_id is None:
        return False
    text = str(chat_id).strip()
    return bool(text) and text.lstrip("-").isdigit()


def ask_morning_check(
    farmer_id: str,
    date_str: str,
    *,
    store: Store,
    telegram_client: Any = None,
) -> dict[str, Any]:
    """Save a morning check token and send the 07:00 'पाला दिखा?' prompt."""
    farmer = store.get_farmer(farmer_id)
    if not farmer or not farmer.get("active", True):
        return {"asked": False, "reason": "farmer_inactive_or_missing"}

    token_id = store.save_token(f"direct:{farmer_id}:{date_str}", farmer_id, date_str, "morning")
    chat_id = farmer.get("telegramChatId")
    use_telegram = (
        telegram_client is not None or os.environ.get("TELEGRAM_ENABLED", "").lower() == "true"
    )
    if not use_telegram or not _is_numeric_chat_id(chat_id):
        logger.info(
            "morning check queued without telegram send",
            extra={"farmerId": farmer_id, "date": date_str, "tokenId": token_id},
        )
        return {"asked": True, "tokenId": token_id, "sent": False}

    client = telegram_client or TelegramClient(get_bot_token())
    lang = lang_of(farmer)
    name = farmer.get("name") or t("morning_default_name", lang)
    text = t("morning", lang, name=name, date=date_str)
    client.send_message(chat_id, text, reply_markup=inline_keyboard("morning", token_id, lang))
    logger.info(
        "morning check sent",
        extra={"farmerId": farmer_id, "date": date_str, "tokenId": token_id},
    )
    return {"asked": True, "tokenId": token_id, "sent": True}


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(
    event: dict[str, Any],
    context: Any,
    store: Store | None = None,
    telegram_client: Any = None,
) -> dict[str, Any]:
    store = store or Store()
    if event.get("action") == "calibrate":
        date_str = str(event["date"])
        village_id = event.get("villageId")
        if village_id:
            return {"results": [calibrate_village(store, str(village_id), date_str)]}
        return {"results": calibrate_date(store, date_str)}

    return ask_morning_check(
        str(event["farmerId"]),
        str(event["date"]),
        store=store,
        telegram_client=telegram_client,
    )
