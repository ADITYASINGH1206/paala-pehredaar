"""Hindi voice replies (issue #14).

1. The webhook gets a Telegram voice note, stores the OGG in S3 and starts an
   Amazon Transcribe job (hi-IN). The job name carries the farmer's open tokenId.
2. When the job finishes, EventBridge invokes `result_handler`, which reads the
   transcript, turns it into an intent with plain keyword rules, claims the token
   and resumes the waiting Step Functions execution.

The rules decide, not a model: an unclear transcript asks the farmer to tap a button.
"""

from __future__ import annotations

import json
import re
from typing import Any

import boto3
from aws_lambda_powertools.metrics import MetricUnit

from common.obs import logger, metrics, tracer
from common.store import Store
from telegram.api import TelegramClient, get_bot_token

JOB_PREFIX = "paala-voice-"

# "can't" phrases are checked first: "सिंचाई नहीं कर सकता" also contains "कर".
CANT_WORDS = (
    "नहीं कर",
    "नहीं हो",
    "नहीं सकता",
    "नहीं सकती",
    "नहीं पाऊंगा",
    "नहीं पाएंगे",
    "मदद",
    "मुश्किल",
    "बिजली नहीं",
    "can't",
    "cant",
    "cannot",
    "help",
)
IRRIGATED_WORDS = (
    "सिंचाई कर",
    "पानी लगा",
    "पानी दे",
    "पानी छोड़",
    "कर दी",
    "कर दिया",
    "हो गई",
    "हो गया",
    "लगा दिया",
    "irrigated",
    "done",
)

ACK_HEARD = "आपकी आवाज़ मिल गई, समझ रहे हैं… 🎙️"
ACK_UNCLEAR = "माफ़ कीजिए, आवाज़ साफ़ समझ नहीं आई। कृपया ऊपर का बटन दबाएँ।"
ACK_INTENT = {
    "irrigated": 'आपने कहा: "{text}" → सिंचाई दर्ज हो गई ✅ धन्यवाद!',
    "cant": 'आपने कहा: "{text}" → पड़ोसी / KVK को मदद के लिए संदेश भेजा जा रहा है।',
}


def parse_intent(text: str) -> str | None:
    lowered = (text or "").lower().strip()
    if not lowered:
        return None
    if any(w in lowered for w in CANT_WORDS):
        return "cant"
    if any(w in lowered for w in IRRIGATED_WORDS):
        return "irrigated"
    return None


def job_name(token_id: str, message_id: Any) -> str:
    return f"{JOB_PREFIX}{token_id}-{message_id}"


def token_from_job(name: str) -> str | None:
    m = re.fullmatch(rf"{JOB_PREFIX}([A-Za-z0-9_-]{{12}})-\d+", name or "")
    return m.group(1) if m else None


def start_voice_reply(
    *,
    msg: dict[str, Any],
    farmer: dict[str, Any],
    token: dict[str, Any],
    store: Store,
    telegram: TelegramClient,
    s3: Any = None,
    transcribe: Any = None,
) -> dict[str, Any]:
    settings = store.settings
    s3 = s3 or boto3.client("s3", region_name=settings.region)
    transcribe = transcribe or boto3.client("transcribe", region_name=settings.region)
    chat_id = str(msg["chat"]["id"])

    audio = telegram.get_file_bytes(msg["voice"]["file_id"])
    name = job_name(token["tokenId"], msg.get("message_id", 0))
    key = f"replies/{farmer['farmerId']}/{token['date']}/{name}.ogg"
    s3.put_object(Bucket=settings.audio_bucket, Key=key, Body=audio, ContentType="audio/ogg")

    transcribe.start_transcription_job(
        TranscriptionJobName=name,
        LanguageCode="hi-IN",
        MediaFormat="ogg",
        Media={"MediaFileUri": f"s3://{settings.audio_bucket}/{key}"},
        OutputBucketName=settings.audio_bucket,
        OutputKey=f"transcripts/{name}.json",
    )
    telegram.send_message(chat_id, ACK_HEARD)
    logger.info(
        "voice reply sent to Transcribe", extra={"job": name, "farmerId": farmer["farmerId"]}
    )
    return {"handled": "voice_transcribing", "job": name}


def _read_transcript(s3: Any, bucket: str, name: str) -> str:
    obj = s3.get_object(Bucket=bucket, Key=f"transcripts/{name}.json")
    data = json.loads(obj["Body"].read())
    items = (data.get("results") or {}).get("transcripts") or []
    return " ".join(t.get("transcript", "") for t in items).strip()


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics
def result_handler(
    event: dict[str, Any],
    context: Any,
    store: Store | None = None,
    s3: Any = None,
    sfn: Any = None,
    telegram_client: Any = None,
) -> dict[str, Any]:
    detail = event.get("detail") or {}
    name = detail.get("TranscriptionJobName", "")
    token_id = token_from_job(name)
    if not token_id:
        return {"handled": "ignored", "job": name}

    store = store or Store()
    settings = store.settings
    s3 = s3 or boto3.client("s3", region_name=settings.region)
    sfn = sfn or boto3.client("stepfunctions", region_name=settings.region)
    telegram = telegram_client or TelegramClient(get_bot_token())

    token = store.tokens.get_item(Key={"tokenId": token_id}).get("Item")
    farmer = store.get_farmer(token["farmerId"]) if token else None
    chat_id = (farmer or {}).get("telegramChatId")

    text = ""
    if detail.get("TranscriptionJobStatus") == "COMPLETED":
        text = _read_transcript(s3, settings.audio_bucket, name)
    intent = parse_intent(text)
    metrics.add_metric(name="VoiceReplies", unit=MetricUnit.Count, value=1)
    logger.info("voice transcript", extra={"job": name, "transcript": text, "intent": intent})

    if intent is None:
        metrics.add_metric(name="VoiceUnclear", unit=MetricUnit.Count, value=1)
        if chat_id:
            telegram.send_message(chat_id, ACK_UNCLEAR)
        return {"handled": "voice_unclear", "transcript": text}

    claimed = store.claim_token(token_id)
    if not claimed or not claimed.get("taskToken"):
        return {"handled": "voice_token_used", "intent": intent}

    sfn.send_task_success(
        taskToken=claimed["taskToken"],
        output=json.dumps(
            {"answer": intent, "via": "voice", "transcript": text}, ensure_ascii=False
        ),
    )
    metrics.add_metric(name="RepliesReceived", unit=MetricUnit.Count, value=1)
    if chat_id:
        telegram.send_message(chat_id, ACK_INTENT[intent].format(text=text[:80]))
    return {"handled": "voice_reply", "intent": intent, "transcript": text}
