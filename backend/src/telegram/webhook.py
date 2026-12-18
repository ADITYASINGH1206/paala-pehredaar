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
import os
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
from common import config
from common.http import json_response
from common.obs import logger, metrics, tracer
from common.store import Store
from telegram import commands
from telegram.api import TelegramClient, get_bot_token, get_webhook_secret, inline_keyboard
from telegram.voice import parse_intent, transcribe_voice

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
        return f"धन्यवाद {farmer['name']} जी! नीचे से अपना गाँव चुनें (या नाम लिखें):\n{names}"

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
            "सिंचाई न कर पाने पर मदद के लिए अपने पड़ोसी का ID लिखें, या 'नहीं' लिखें। "
            "बाद में /invite से पड़ोसी को लिंक भेज सकते हैं।"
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
        return (
            "आपका पंजीकरण पूरा हो गया है ✅\n"
            "अब हर शाम 5:30 बजे आपको खेत के पाले की सूचना मिलेगी।\n\n"
            "/aaj — अभी आज रात का खतरा · /invite — पड़ोसी को सहायक बनाएँ · /madad — मदद"
        )

    return "आपका पंजीकरण पहले से पूरा है। नया पंजीकरण करने के लिए /start लिखें।"


def _apply_answer(
    *,
    claimed: dict[str, Any],
    answer: str,
    via: str,
    store: Store,
    sfn: Any,
    telegram: TelegramClient,
    chat_id: Any,
    transcript: str | None = None,
) -> None:
    task_token = claimed.get("taskToken", "")
    if task_token and not task_token.startswith("direct:"):
        payload: dict[str, Any] = {"answer": answer, "via": via}
        if transcript is not None:
            payload["transcript"] = transcript
        sfn.send_task_success(taskToken=task_token, output=json.dumps(payload))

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
    if chat_id is not None:
        telegram.send_message(chat_id, ack)
    metrics.add_metric(name="RepliesReceived", unit=MetricUnit.Count, value=1)


def _onboarding_markup(farmer: dict[str, Any] | None, store: Store) -> dict[str, Any] | None:
    step = (farmer or {}).get("onboardingStep")
    if step == "village":
        return commands.village_keyboard(store.all_villages())
    if step == "consent":
        return commands.CONSENT_KEYBOARD
    return None


def _run_onboarding_step(
    farmer: dict[str, Any], text: str, chat_id: str, store: Store, telegram: TelegramClient
) -> dict[str, Any]:
    step = farmer.get("onboardingStep")
    reply_text = _handle_onboarding(farmer, text, store)
    updated = store.farmer_by_chat(chat_id) or farmer
    telegram.send_message(chat_id, reply_text, reply_markup=_onboarding_markup(updated, store))
    if step == "consent" and updated.get("onboardingStep") == "done":
        commands.link_invited_neighbour(updated, store, telegram)
    return {"handled": "onboarding_step", "step": step}


def _onboarding_button(
    data: str, chat_id: Any, cq_id: str, store: Store, telegram: TelegramClient
) -> dict[str, Any]:
    farmer = store.farmer_by_chat(str(chat_id))
    kind, value = data.split(":", 1)
    expected = "village" if kind == "v" else "consent"
    if not farmer or farmer.get("onboardingStep") != expected:
        telegram.answer_callback_query(cq_id, "यह बटन अब मान्य नहीं है।")
        return {"handled": "stale_onboarding_button"}
    telegram.answer_callback_query(cq_id, "✅")
    text = value if kind == "v" else ("हाँ" if value == "yes" else "नहीं")
    return _run_onboarding_step(farmer, text, str(chat_id), store, telegram)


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

    if data.startswith(("v:", "c:")):
        return _onboarding_button(data, chat_id, cq_id, store, telegram)
    if data.startswith("h:"):
        return commands.handle_helper(data, chat_id, store, telegram, cq_id)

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

    telegram.answer_callback_query(cq_id, CALLBACK_ACK_TEXT[answer])
    _apply_answer(
        claimed=claimed,
        answer=answer,
        via="button",
        store=store,
        sfn=sfn,
        telegram=telegram,
        chat_id=chat_id,
    )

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


def _find_open_token(store: Store, farmer_id: str) -> dict[str, Any] | None:
    now_ist = datetime.now(IST)
    today = now_ist.date().isoformat()
    yesterday = (now_ist.date() - timedelta(days=1)).isoformat()
    return (
        store.open_token_for(farmer_id, today, "evening")
        or store.open_token_for(farmer_id, yesterday, "morning")
        or store.open_token_for(farmer_id, today, "morning")
    )


def _handle_voice_message(
    voice: dict[str, Any],
    *,
    chat_id: str,
    farmer: dict[str, Any] | None,
    store: Store,
    sfn: Any,
    telegram: TelegramClient,
    s3: Any,
    transcribe: Any,
) -> dict[str, Any]:
    if not farmer:
        telegram.send_message(chat_id, "कृपया पहले /start लिखकर पंजीकरण करें।")
        return {"handled": "voice_no_farmer"}

    open_tok = _find_open_token(store, farmer["farmerId"])
    if not open_tok:
        telegram.send_message(chat_id, "अभी आपका कोई अलर्ट उत्तर के लिए प्रतीक्षारत नहीं है।")
        return {"handled": "voice_no_open_token"}

    kind = open_tok["kind"]
    token_id = open_tok["tokenId"]
    bucket = store.settings.audio_bucket or config.load().audio_bucket
    transcript = ""
    intent = "unknown"

    if bucket:
        try:
            audio_bytes = telegram.download_file(str(voice["file_id"]))
            s3_client = s3 or boto3.client("s3", region_name=store.settings.region)
            tr_client = transcribe or boto3.client("transcribe", region_name=store.settings.region)
            transcript = transcribe_voice(
                audio_bytes,
                farmer_id=farmer["farmerId"],
                file_unique_id=str(voice.get("file_unique_id") or voice["file_id"]),
                bucket=bucket,
                s3=s3_client,
                transcribe=tr_client,
            )
            parsed = parse_intent(transcript, context_kind=kind)
            expected = ("irrigated", "cant") if kind == "evening" else ("frost_yes", "frost_no")
            if parsed in expected:
                intent = parsed
        except Exception as exc:  # noqa: BLE001 - fall back to buttons
            logger.warning(
                "voice transcription failed; falling back to buttons",
                extra={"farmerId": farmer["farmerId"], "error": str(exc)},
            )

    if intent == "unknown":
        telegram.send_message(
            chat_id,
            "आपकी आवाज़ स्पष्ट समझ नहीं आई। कृपया नीचे दिए गए बटन दबाएं:",
            reply_markup=inline_keyboard(kind, token_id),
        )
        return {"handled": "voice_unknown", "transcript": transcript}

    claimed = store.claim_token(token_id)
    if not claimed:
        telegram.send_message(chat_id, "यह जवाब पहले ही दर्ज हो चुका है।")
        return {"handled": "already_claimed", "tokenId": token_id}

    _apply_answer(
        claimed=claimed,
        answer=intent,
        via="voice",
        store=store,
        sfn=sfn,
        telegram=telegram,
        chat_id=chat_id,
        transcript=transcript,
    )
    logger.info(
        "voice reply processed",
        extra={
            "farmerId": farmer["farmerId"],
            "answer": intent,
            "transcript": transcript,
        },
    )
    return {
        "handled": "voice_reply",
        "farmerId": farmer["farmerId"],
        "answer": intent,
        "transcript": transcript,
    }


def _dispatch_voice_async(
    voice: dict[str, Any],
    *,
    chat_id: str,
    farmer: dict[str, Any],
    store: Store,
    telegram: TelegramClient,
    function_arn: str,
    lambda_client: Any = None,
) -> dict[str, Any]:
    """ACK Telegram immediately and run Transcribe + task-token resume asynchronously."""
    client = lambda_client or boto3.client("lambda", region_name=store.settings.region)
    client.invoke(
        FunctionName=function_arn,
        InvocationType="Event",
        Payload=json.dumps(
            {
                "asyncVoiceTask": {
                    "voice": voice,
                    "chat_id": chat_id,
                    "farmer_id": farmer["farmerId"],
                }
            }
        ).encode("utf-8"),
    )
    telegram.send_message(chat_id, "आवाज़ सुन रहा हूँ… 🎙️")
    return {"handled": "voice_queued", "farmerId": farmer["farmerId"]}


def _handle_message(
    msg: dict[str, Any],
    store: Store,
    sfn: Any,
    telegram: TelegramClient,
    *,
    context: Any = None,
    s3: Any = None,
    transcribe: Any = None,
    lambda_client: Any = None,
) -> dict[str, Any]:
    chat_id = str(msg["chat"]["id"])
    text = str(msg.get("text") or "").strip()
    farmer = store.farmer_by_chat(chat_id)

    if text.startswith("/start"):
        farmer_id = farmer["farmerId"] if farmer else f"tg-{chat_id}"
        record: dict[str, Any] = {
            "farmerId": farmer_id,
            "telegramChatId": chat_id,
            "lang": "hi",
            "active": False,
            "onboardingStep": "name",
            "demo": False,
        }
        payload = text.split(maxsplit=1)[1] if " " in text else ""
        if payload.startswith("nb_") and payload[3:] != farmer_id:
            record["invitedBy"] = payload[3:]
        store.put_farmer(record)
        telegram.send_message(
            chat_id,
            "नमस्ते! पाला पहरेदार में आपका स्वागत है 🌾\nकृपया अपना पूरा नाम लिखें:",
        )
        return {"handled": "onboarding_start", "farmerId": farmer_id}

    lowered_cmd = text.lower().split("@")[0]
    if lowered_cmd in commands.HELP_WORDS:
        telegram.send_message(chat_id, commands.HELP_TEXT)
        return {"handled": "help"}

    if farmer and farmer.get("onboardingStep") in (
        "name",
        "village",
        "crops",
        "neighbour",
        "consent",
    ):
        return _run_onboarding_step(farmer, text, chat_id, store, telegram)

    if farmer and lowered_cmd in commands.TODAY_WORDS:
        telegram.send_message(chat_id, commands.risk_now(farmer, store))
        return {"handled": "risk_now"}

    if farmer and lowered_cmd == "/stop":
        farmer["active"] = False
        store.put_farmer(farmer)
        telegram.send_message(
            chat_id, "ठीक है, शाम की चेतावनी बंद कर दी गई है। फिर शुरू करने के लिए /start लिखें।"
        )
        return {"handled": "stopped"}

    if farmer and lowered_cmd == "/invite":
        username = telegram.get_me().get("result", {}).get("username", "")
        link = commands.invite_link(username, farmer["farmerId"])
        telegram.send_message(
            chat_id,
            "यह लिंक अपने पड़ोसी को भेजें। वह जुड़ते ही आपका सहायक बन जाएगा, "
            f"और आप सिंचाई न कर पाएं तो उसे संदेश जाएगा:\n{link}",
        )
        return {"handled": "invite"}

    if msg.get("voice"):
        fn_arn = getattr(context, "invoked_function_arn", "") if context else ""
        if (
            os.environ.get("ASYNC_VOICE_DISPATCH", "").lower() == "true"
            and fn_arn
            and farmer
            and _find_open_token(store, farmer["farmerId"])
        ):
            return _dispatch_voice_async(
                msg["voice"],
                chat_id=chat_id,
                farmer=farmer,
                store=store,
                telegram=telegram,
                function_arn=fn_arn,
                lambda_client=lambda_client,
            )
        return _handle_voice_message(
            msg["voice"],
            chat_id=chat_id,
            farmer=farmer,
            store=store,
            sfn=sfn,
            telegram=telegram,
            s3=s3,
            transcribe=transcribe,
        )

    if farmer and text:
        open_tok = _find_open_token(store, farmer["farmerId"])
        if open_tok:
            intent = parse_intent(text, context_kind=open_tok["kind"])
            expected = (
                ("irrigated", "cant")
                if open_tok["kind"] == "evening"
                else ("frost_yes", "frost_no")
            )
            if intent in expected:
                claimed = store.claim_token(open_tok["tokenId"])
                if claimed:
                    _apply_answer(
                        claimed=claimed,
                        answer=intent,
                        via="text",
                        store=store,
                        sfn=sfn,
                        telegram=telegram,
                        chat_id=chat_id,
                    )
                    return {
                        "handled": "text_reply",
                        "farmerId": farmer["farmerId"],
                        "answer": intent,
                    }

    telegram.send_message(
        chat_id,
        "पाला पहरेदार: /aaj से आज रात का खतरा देखें, /madad से सब विकल्प, "
        "या चेतावनी संदेश के बटन दबाएं। नया पंजीकरण: /start",
    )
    return {"handled": "message_help"}


def process_update(
    update: dict[str, Any],
    *,
    store: Store,
    sfn: Any,
    telegram: TelegramClient,
    context: Any = None,
    s3: Any = None,
    transcribe: Any = None,
    lambda_client: Any = None,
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
            return _handle_message(
                payload["message"],
                store,
                sfn,
                telegram,
                context=context,
                s3=s3,
                transcribe=transcribe,
                lambda_client=lambda_client,
            )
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
    s3: Any = None,
    transcribe: Any = None,
    lambda_client: Any = None,
) -> dict[str, Any]:
    if isinstance(event, dict) and "asyncVoiceTask" in event:
        task = event["asyncVoiceTask"]
        store = store or Store()
        sfn_client = sfn or boto3.client("stepfunctions", region_name=store.settings.region)
        tg_client = telegram_client or TelegramClient(get_bot_token(ssm_client=ssm_client))
        farmer = store.get_farmer(task["farmer_id"])
        result = _handle_voice_message(
            task["voice"],
            chat_id=str(task["chat_id"]),
            farmer=farmer,
            store=store,
            sfn=sfn_client,
            telegram=tg_client,
            s3=s3,
            transcribe=transcribe,
        )
        return {"ok": True, **result}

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
        update,
        store=store,
        sfn=sfn_client,
        telegram=tg_client,
        context=context,
        s3=s3,
        transcribe=transcribe,
        lambda_client=lambda_client,
    )
    return json_response(200, {"ok": True, **result})
