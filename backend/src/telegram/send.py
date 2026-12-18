"""Send-and-wait step (invoked with .waitForTaskToken) (issue #12).

Saves the Step Functions task token under a short tokenId in DynamoDB, then
sends the Hindi voice note (if audioKey is present in S3) and/or text with
inline reply buttons to the farmer on Telegram.

  in:  {taskToken, kind: "evening"|"morning", farmer, date, decision?, message, audio?}
  out: {tokenId}   (the execution pauses until SendTaskSuccess from the webhook)
"""

from __future__ import annotations

import os
from typing import Any

import boto3

from common import config
from common.obs import logger, tracer
from common.store import Store
from telegram.api import TelegramClient, get_bot_token, inline_keyboard
from telegram.i18n import lang_of


def _is_numeric_chat_id(chat_id: Any) -> bool:
    if chat_id is None:
        return False
    text = str(chat_id).strip()
    return bool(text) and text.lstrip("-").isdigit()


def _load_voice_bytes(audio_key: str | None, bucket: str, s3_client: Any) -> bytes | None:
    if not audio_key or not bucket or s3_client is None:
        return None
    try:
        obj = s3_client.get_object(Bucket=bucket, Key=audio_key)
        data = obj["Body"].read()
        return data or None
    except Exception as exc:  # noqa: BLE001 - fall back to text message
        logger.warning(
            "failed reading voice note from S3",
            extra={"audioKey": audio_key, "error": str(exc)},
        )
        return None


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(
    event: dict[str, Any],
    context: Any,
    store: Store | None = None,
    telegram_client: Any = None,
    s3: Any = None,
) -> dict[str, Any]:
    store = store or Store()
    farmer = event["farmer"]
    kind = event.get("kind", "evening")
    token_id = store.save_token(event["taskToken"], farmer["farmerId"], event["date"], kind)

    message = event.get("message") or {}
    lang = lang_of(farmer)
    # English farmers get the English text and no voice note (the voice is Hindi only).
    text = (
        (message.get("textEn") or message.get("text", ""))
        if lang == "en"
        else message.get("text", "")
    )
    chat_id = farmer.get("telegramChatId")
    use_telegram = (
        telegram_client is not None or os.environ.get("TELEGRAM_ENABLED", "").lower() == "true"
    )
    if not use_telegram:
        logger.info(
            "waiting for reply (telegram disabled)",
            extra={"farmerId": farmer["farmerId"], "tokenId": token_id},
        )
        return {"tokenId": token_id}

    if not _is_numeric_chat_id(chat_id):
        logger.warning(
            "skipping telegram send for non-numeric chat id",
            extra={"farmerId": farmer["farmerId"], "chatId": chat_id, "tokenId": token_id},
        )
        return {"tokenId": token_id}

    client = telegram_client or TelegramClient(get_bot_token())
    markup = inline_keyboard(kind, token_id, lang)

    settings = config.load()
    audio_key = None if lang == "en" else (event.get("audio") or {}).get("audioKey")
    s3_client = s3 or (boto3.client("s3") if (audio_key and settings.audio_bucket) else None)
    voice_bytes = _load_voice_bytes(audio_key, settings.audio_bucket, s3_client)

    if voice_bytes is not None:
        try:
            client.send_voice(chat_id, voice_bytes, caption=text, reply_markup=markup)
            logger.info(
                "telegram voice alert sent",
                extra={"farmerId": farmer["farmerId"], "tokenId": token_id, "audioKey": audio_key},
            )
            return {"tokenId": token_id}
        except Exception as exc:  # noqa: BLE001 - fall back to text message
            logger.warning(
                "telegram sendVoice failed; falling back to sendMessage",
                extra={"farmerId": farmer["farmerId"], "error": str(exc)},
            )

    client.send_message(chat_id, text, reply_markup=markup)
    logger.info(
        "telegram text alert sent",
        extra={"farmerId": farmer["farmerId"], "tokenId": token_id},
    )
    return {"tokenId": token_id}
