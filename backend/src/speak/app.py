"""Voice step: synthesize Hindi voice note with Amazon Polly and save to S3 (issue #13).

Implements the SpeakMessage contract in docs/CONTRACTS.md:

  in:  {message: {text}, farmer, date}
  out: {audioKey: "audio/<farmerId>/<date>.ogg" | null}

Uses Polly Kajal neural (hi-IN, ogg_opus) and keeps spoken text <= 450 chars
(~30 s). Returning null falls back to text-only delivery in SendAndWait.
"""

from __future__ import annotations

from typing import Any

import boto3

from common import config
from common.obs import logger, tracer

VOICE_ID = "Kajal"
ENGINE = "neural"
LANGUAGE_CODE = "hi-IN"
OUTPUT_FORMAT = "ogg_opus"
MAX_TEXT_CHARS = 450


def prepare_speech_text(text: str, max_chars: int = MAX_TEXT_CHARS) -> str:
    """Normalize whitespace and cap length so Polly output stays under 30 s."""
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_chars:
        return cleaned
    clipped = cleaned[:max_chars]
    for sep in ("।", ".", " "):
        idx = clipped.rfind(sep)
        if idx > max_chars // 2:
            return clipped[: idx + (1 if sep != " " else 0)].strip()
    return clipped.strip()


def audio_key(farmer_id: str, date_str: str) -> str:
    safe_farmer = farmer_id.strip("/") or "unknown"
    return f"audio/{safe_farmer}/{date_str}.ogg"


def synthesize_voice_note(
    text: str,
    farmer_id: str,
    date_str: str,
    *,
    bucket: str,
    polly: Any,
    s3: Any,
) -> str | None:
    """Synthesize Hindi OGG/Opus audio with Polly and upload to S3."""
    speech_text = prepare_speech_text(text)
    if not speech_text or not bucket:
        return None

    resp = polly.synthesize_speech(
        Text=speech_text,
        TextType="text",
        OutputFormat=OUTPUT_FORMAT,
        VoiceId=VOICE_ID,
        Engine=ENGINE,
        LanguageCode=LANGUAGE_CODE,
    )
    stream = resp.get("AudioStream")
    if stream is None:
        return None
    audio_bytes = stream.read()
    if not audio_bytes:
        return None

    key = audio_key(farmer_id, date_str)
    s3.put_object(Bucket=bucket, Key=key, Body=audio_bytes, ContentType="audio/ogg")
    return key


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(
    event: dict[str, Any],
    context: Any,
    polly: Any = None,
    s3: Any = None,
) -> dict[str, Any]:
    message = event.get("message") or {}
    text = str(message.get("text") or "").strip()
    farmer = event.get("farmer") or {}
    farmer_id = str(farmer.get("farmerId") or "unknown")
    date_str = str(event["date"])

    bucket = config.load().audio_bucket
    if not text or not bucket:
        return {"audioKey": None}

    polly_client = polly or boto3.client("polly")
    s3_client = s3 or boto3.client("s3")
    try:
        key = synthesize_voice_note(
            text,
            farmer_id,
            date_str,
            bucket=bucket,
            polly=polly_client,
            s3=s3_client,
        )
    except Exception as exc:  # noqa: BLE001 - fall back to text-only alert
        logger.warning(
            "polly synthesis failed; falling back to text only",
            extra={"farmerId": farmer_id, "date": date_str, "error": str(exc)},
        )
        return {"audioKey": None}

    logger.info("voice note synthesized", extra={"farmerId": farmer_id, "audioKey": key})
    return {"audioKey": key}
