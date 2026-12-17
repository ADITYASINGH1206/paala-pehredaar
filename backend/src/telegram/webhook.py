"""Telegram webhook Lambda (POST /telegram via API Gateway HTTP API) (issue #12).

Responsibilities:
- Verify X-Telegram-Bot-Api-Secret-Token against SSM SecureString secret.
- Deduplicate Telegram retries by update_id via Powertools Idempotency (TokensTable).
- Handle /start interactive farmer onboarding (name -> village -> crops -> neighbour -> consent).
- Handle inline button callback queries, claim the single-use tokenId, and resume
  waiting Step Functions executions with SendTaskSuccess.
"""

from __future__ import annotations

import hmac
import json
from datetime import datetime, timedelta, timezone
from typing import Any

import boto3
from aws_lambda_powertools.metrics import MetricUnit
from aws_lambda_powertools.utilities.idempotency import (
    DynamoDBPersistenceLayer,
    IdempotencyConfig,
    idempotent_function,
)

from calibrate.offset import calibrate_village
from common.http import json_response
from common.obs import logger, metrics, tracer
from common.store import Store
from telegram.api import TelegramClient, get_bot_token, get_webhook_secret
from telegram.voice import parse_intent, start_voice_reply

IST = timezone(timedelta(hours=5, minutes=30))
VALID_ANSWERS = frozenset({"irrigated", "cant", "frost_yes", "frost_no"})

CALLBACK_ACK_TEXT = {
    "irrigated": "सिंचाई दर्ज हो गई ✅ धन्यवाद!",
    "cant": "सूचना मिल गई। पड़ोसी / KVK को मदद के लिए संदेश भेजा जा रहा है।",
    "frost_yes": "धन्यवाद! 'पाला दिखा' दर्ज किया गया।",
    "frost_no": "धन्यवाद! 'पाला नहीं दिखा' दर्ज किया गया।",
}

CROP_ALIASES = {
    "आलू": "potato",
    "aloo": "potato",
    "potato": "potato",
    "potatoes": "potato",
    "सरसों": "mustard",
    "sarson": "mustard",
    "mustard": "mustard",
    "गेहूँ": "wheat",
    "wheat": "wheat",
}

YES_WORDS = frozenset({"हाँ", "हां", "ha", "haan", "yes", "y", "1", "ok"})
NO_WORDS = frozenset({"नहीं", "नही", "ना", "nahi", "nahin", "no", "n", "0", "skip", "-"})


def _header(headers: dict[str, Any] | None, name: str) -> str:
    if not headers:
        return ""
    target = name.lower()
    for key, value in headers.items():
        if key.lower() == target and value is not None:
            return str(value)
    return ""


def _parse_crops(text: str) -> list[str]:
    raw_parts = [p.strip().lower() for p in text.replace("और", ",").split(",")]
    tokens: list[str] = []
    for part in raw_parts:
        for word in part.split():
            if word:
                tokens.append(CROP_ALIASES.get(word, word))
    return list(dict.fromkeys(tokens)) or ["potato"]


def _match_village(text: str, villages: list[dict[str, Any]]) -> dict[str, Any] | None:
    needle = text.strip().lower()
    for village in villages:
        candidates = (
            village.get("villageId", ""),
            village.get("name", ""),
            village.get("nameHi", ""),
        )
        if any(str(c).strip().lower() == needle for c in candidates if c):
            return village
    return None


def _handle_onboarding(
    farmer: dict[str, Any],
    text: str,
    store: Store,
) -> str:
    step = farmer.get("onboardingStep")
    if step == "name":
        villages = store.all_villages()
        names = ", ".join(f"{v.get('nameHi') or v['name']} ({v['villageId']})" for v in villages)
        farmer["name"] = text.strip()
        farmer["onboardingStep"] = "village"
        store.put_farmer(farmer)
        return f"धन्यवाद {farmer['name']} जी! कृपया अपना गाँव लिखें:\n{names}"

    if step == "village":
        villages = store.all_villages()
        village = _match_village(text, villages)
        if not village:
            names = ", ".join(
                f"{v.get('nameHi') or v['name']} ({v['villageId']})" for v in villages
            )
            return f"यह गाँव सूची में नहीं मिला। कृपया इनमें से एक गाँव लिखें:\n{names}"
        farmer["villageId"] = village["villageId"]
        farmer["lat"] = round(float(village.get("lat", 29.15)), 2)
        farmer["lon"] = round(float(village.get("lon", 75.72)), 2)
        farmer["onboardingStep"] = "crops"
        store.put_farmer(farmer)
        return (
            f"गाँव {village.get('nameHi') or village['name']} चुना गया। "
            "आप कौन सी फसल उगाते हैं? (जैसे: आलू, सरसों)"
        )

    if step == "crops":
        farmer["crops"] = _parse_crops(text)
        farmer["onboardingStep"] = "neighbour"
        store.put_farmer(farmer)
        return (
            "सिंचाई न कर पाने पर मदद के लिए अपने पड़ोसी किसान का नाम या ID लिखें "
            "(यदि नहीं जोड़ना है तो 'नहीं' लिखें):"
        )

    if step == "neighbour":
        cleaned = text.strip()
        if cleaned.lower() in NO_WORDS:
            farmer.pop("neighbourId", None)
        else:
            farmer["neighbourId"] = cleaned
        farmer["onboardingStep"] = "consent"
        store.put_farmer(farmer)
        return (
            "यदि आप सिंचाई न कर पाएं या 45 मिनट में जवाब न दें, तो क्या हम आपके पड़ोसी "
            "या KVK स्वयंसेवक को आज रात की चेतावनी भेज सकते हैं? (हाँ / नहीं)"
        )

    if step == "consent":
        lowered = text.strip().lower()
        if lowered in YES_WORDS:
            consent = True
        elif lowered in NO_WORDS:
            consent = False
        else:
            return "कृपया केवल 'हाँ' या 'नहीं' में उत्तर दें।"
        farmer["consentEscalation"] = consent
        farmer["active"] = True
        farmer["onboardingStep"] = "done"
        store.put_farmer(farmer)
        return "आपका पंजीकरण पूरा हो गया है ✅\nअब हर शाम 5:30 बजे आपको खेत के पाले की सूचना मिलेगी।"

    return "आपका पंजीकरण पहले से पूरा है। नया पंजीकरण करने के लिए /start लिखें।"


def _handle_callback_query(
    cq: dict[str, Any],
    store: Store,
    sfn: Any,
    telegram: TelegramClient,
) -> dict[str, Any]:
    cq_id = str(cq["id"])
    data = str(cq.get("data") or "")
    chat_id = (cq.get("message") or {}).get("chat", {}).get("id") or (cq.get("from") or {}).get(
        "id"
    )

    if ":" not in data:
        telegram.answer_callback_query(cq_id, "अमान्य बटन।")
        return {"handled": "invalid_callback"}

    answer, token_id = data.split(":", 1)
    if answer not in VALID_ANSWERS:
        telegram.answer_callback_query(cq_id, "अमान्य उत्तर।")
        return {"handled": "invalid_answer"}

    claimed = store.claim_token(token_id)
    if not claimed:
        telegram.answer_callback_query(cq_id, "यह जवाब पहले ही दर्ज हो चुका है।")
        return {"handled": "already_claimed", "tokenId": token_id}

    task_token = claimed.get("taskToken", "")
    if task_token and not task_token.startswith("direct:"):
        sfn.send_task_success(
            taskToken=task_token,
            output=json.dumps({"answer": answer, "via": "button"}),
        )

    if answer in ("frost_yes", "frost_no"):
        store.update_night(
            claimed["farmerId"],
            claimed["date"],
            {"frostSeen": answer == "frost_yes"},
        )
        farmer = store.get_farmer(claimed["farmerId"]) or {}
        night = store.get_night(claimed["farmerId"], claimed["date"]) or {}
        village_id = farmer.get("villageId") or night.get("villageId")
        if village_id:
            calibrate_village(store, village_id, claimed["date"])

    ack = CALLBACK_ACK_TEXT[answer]
    telegram.answer_callback_query(cq_id, ack)
    if chat_id is not None:
        telegram.send_message(chat_id, ack)

    metrics.add_metric(name="RepliesReceived", unit=MetricUnit.Count, value=1)
    logger.info(
        "callback query processed",
        extra={
            "farmerId": claimed["farmerId"],
            "date": claimed["date"],
            "answer": answer,
            "tokenId": token_id,
        },
    )
    return {
        "handled": "callback",
        "farmerId": claimed["farmerId"],
        "answer": answer,
        "tokenId": token_id,
    }


def _handle_message(
    msg: dict[str, Any],
    store: Store,
    sfn: Any,
    telegram: TelegramClient,
) -> dict[str, Any]:
    chat_id = str(msg["chat"]["id"])
    text = str(msg.get("text") or "").strip()
    farmer = store.farmer_by_chat(chat_id)

    if text.startswith("/start"):
        farmer_id = farmer["farmerId"] if farmer else f"tg-{chat_id}"
        store.put_farmer(
            {
                "farmerId": farmer_id,
                "telegramChatId": chat_id,
                "lang": "hi",
                "active": False,
                "onboardingStep": "name",
                "demo": False,
            }
        )
        telegram.send_message(
            chat_id,
            "नमस्ते! पाला पहरेदार में आपका स्वागत है 🌾\nकृपया अपना पूरा नाम लिखें:",
        )
        return {"handled": "onboarding_start", "farmerId": farmer_id}

    if farmer and farmer.get("onboardingStep") in (
        "name",
        "village",
        "crops",
        "neighbour",
        "consent",
    ):
        reply_text = _handle_onboarding(farmer, text, store)
        telegram.send_message(chat_id, reply_text)
        return {"handled": "onboarding_step", "step": farmer.get("onboardingStep")}

    if msg.get("voice"):
        if farmer:
            today = datetime.now(IST).date().isoformat()
            open_tok = store.open_token_for(farmer["farmerId"], today, "evening")
            if open_tok:
                try:
                    return start_voice_reply(
                        msg=msg, farmer=farmer, token=open_tok, store=store, telegram=telegram
                    )
                except Exception:  # noqa: BLE001 - buttons still work if voice fails
                    logger.exception("voice reply failed")
        telegram.send_message(chat_id, "कृपया ऊपर दिए गए बटन दबाकर उत्तर दें।")
        return {"handled": "voice_no_open_alert"}

    if farmer and text:
        lowered = text.lower()
        today = datetime.now(IST).date().isoformat()
        intent = parse_intent(lowered)
        if intent:
            open_tok = store.open_token_for(farmer["farmerId"], today, "evening")
            if open_tok:
                claimed = store.claim_token(open_tok["tokenId"])
                if claimed and claimed.get("taskToken"):
                    sfn.send_task_success(
                        taskToken=claimed["taskToken"],
                        output=json.dumps({"answer": intent, "via": "text"}),
                    )
                    telegram.send_message(chat_id, CALLBACK_ACK_TEXT[intent])
                    metrics.add_metric(name="RepliesReceived", unit=MetricUnit.Count, value=1)
                    return {
                        "handled": "text_reply",
                        "farmerId": farmer["farmerId"],
                        "answer": intent,
                    }

    telegram.send_message(
        chat_id,
        "पाला पहरेदार: नया पंजीकरण करने के लिए /start लिखें, या चेतावनी संदेश के बटन दबाएं।",
    )
    return {"handled": "message_help"}


def process_update(
    update: dict[str, Any],
    *,
    store: Store,
    sfn: Any,
    telegram: TelegramClient,
    context: Any = None,
) -> dict[str, Any]:
    """Process one parsed Telegram update with Powertools update_id idempotency."""
    settings = store.settings
    persistence = DynamoDBPersistenceLayer(
        table_name=settings.tokens_table,
        key_attr="tokenId",
        expiry_attr="expiresAt",
        boto3_client=boto3.client("dynamodb", region_name=settings.region),
    )
    idem_config = IdempotencyConfig(
        event_key_jmespath="update_id",
        expires_after_seconds=24 * 3600,
    )
    if callable(getattr(context, "get_remaining_time_in_millis", None)):
        idem_config.register_lambda_context(context)

    @idempotent_function(
        data_keyword_argument="payload",
        persistence_store=persistence,
        config=idem_config,
    )
    def _dispatch(payload: dict[str, Any]) -> dict[str, Any]:
        if "callback_query" in payload:
            return _handle_callback_query(payload["callback_query"], store, sfn, telegram)
        if "message" in payload:
            return _handle_message(payload["message"], store, sfn, telegram)
        return {"handled": "ignored"}

    return _dispatch(payload=update)


@metrics.log_metrics
@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(
    event: dict[str, Any],
    context: Any,
    store: Store | None = None,
    sfn: Any = None,
    telegram_client: Any = None,
    ssm_client: Any = None,
) -> dict[str, Any]:
    expected_secret = get_webhook_secret(ssm_client=ssm_client)
    provided_secret = _header(event.get("headers"), "X-Telegram-Bot-Api-Secret-Token")
    if not expected_secret or not hmac.compare_digest(provided_secret, expected_secret):
        logger.warning("telegram webhook rejected: invalid secret token")
        return json_response(401, {"ok": False, "error": "unauthorized"})

    try:
        body = event.get("body") or "{}"
        update = json.loads(body) if isinstance(body, str) else body
        if not isinstance(update, dict) or "update_id" not in update:
            raise ValueError("missing update_id")
    except (json.JSONDecodeError, ValueError) as exc:
        return json_response(400, {"ok": False, "error": str(exc)})

    store = store or Store()
    sfn_client = sfn or boto3.client("stepfunctions", region_name=store.settings.region)
    tg_client = telegram_client or TelegramClient(get_bot_token(ssm_client=ssm_client))

    result = process_update(
        update, store=store, sfn=sfn_client, telegram=tg_client, context=context
    )
    return json_response(200, {"ok": True, **result})
