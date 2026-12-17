"""Hindi voice-reply transcription (Amazon Transcribe hi-IN) and intent parsing (issue #14)."""

from __future__ import annotations

import json
import re
import time
import urllib.request
import uuid
from collections.abc import Callable
from typing import Any

from common.obs import logger

CANT_KEYWORDS = (
    "नहीं कर सक",
    "नहीं हो पा",
    "नहीं हो सक",
    "नहीं होगा",
    "नहीं लगा पा",
    "नहीं लगा सक",
    "नहीं दे पा",
    "सिंचाई नहीं",
    "पानी नहीं",
    "बिजली नहीं",
    "लाइट नहीं",
    "मोटर खराब",
    "मदद चाहिए",
    "असमर्थ",
    "nahi kar sak",
    "nahin kar sak",
    "nahi ho pa",
    "nahi laga pa",
    "bijli nahi",
    "light nahi",
    "paani nahi",
    "pani nahi",
    "sinchai nahi",
    "madad",
    "can't",
    "cant",
    "cannot",
    "unable",
)

IRRIGATED_KEYWORDS = (
    "सिंचाई कर",
    "सिंचाई हो",
    "सिंचाई पूर",
    "पानी लगा",
    "पानी दे द",
    "पानी चल",
    "पानी चला",
    "लगा दिया पानी",
    "खेत सींच",
    "sinchai kar",
    "sinchai ho",
    "paani laga",
    "pani laga",
    "paani de",
    "pani de",
    "paani chala",
    "pani chala",
    "irrigated",
    "watered",
)

FROST_NO_KEYWORDS = (
    "पाला नहीं",
    "पाला नह",
    "नहीं दिखा",
    "नहीं पड़ा",
    "नहीं था",
    "बर्फ नहीं",
    "pala nahi",
    "paala nahi",
    "nahi dikha",
    "nahin dikha",
    "nahi pada",
    "no frost",
    "not seen",
)

FROST_YES_KEYWORDS = (
    "पाला दिख",
    "पाला पड़",
    "पाला लग",
    "पाला था",
    "पाला जम",
    "बर्फ जम",
    "सफेद परत",
    "हाँ पाला",
    "हां पाला",
    "pala dikh",
    "paala dikh",
    "pala pad",
    "paala pad",
    "frost seen",
    "yes frost",
)

BARE_YES = frozenset({"हाँ", "हां", "जी हाँ", "जी हां", "ha", "haan", "yes"})
BARE_NO = frozenset({"नहीं", "नही", "ना", "जी नहीं", "nahi", "nahin", "no"})

SleepFn = Callable[[float], None]


def _normalize(text: str) -> str:
    cleaned = re.sub(r"[।,.?!;:\"'()]+", " ", text.lower())
    return " ".join(cleaned.split())


def parse_intent(transcript: str, *, context_kind: str | None = None) -> str:
    """Map a Hindi/Hinglish voice transcript to irrigated/cant/frost_yes/frost_no/unknown."""
    norm = _normalize(transcript)
    if not norm:
        return "unknown"

    # Negation phrases must run before positive irrigation/frost phrases.
    if any(k in norm for k in CANT_KEYWORDS):
        return "cant"
    if any(k in norm for k in IRRIGATED_KEYWORDS):
        return "irrigated"
    if any(k in norm for k in FROST_NO_KEYWORDS):
        return "frost_no"
    if any(k in norm for k in FROST_YES_KEYWORDS):
        return "frost_yes"

    if context_kind == "morning":
        if norm in BARE_YES:
            return "frost_yes"
        if norm in BARE_NO:
            return "frost_no"
    elif context_kind == "evening":
        if norm in BARE_NO:
            return "cant"

    return "unknown"


def _read_transcript_from_s3_or_uri(
    job: dict[str, Any],
    *,
    bucket: str,
    output_key: str,
    s3: Any,
) -> str:
    if bucket and s3 is not None:
        try:
            obj = s3.get_object(Bucket=bucket, Key=output_key)
            payload = json.loads(obj["Body"].read().decode("utf-8"))
            transcripts = (payload.get("results") or {}).get("transcripts") or []
            if transcripts:
                return str(transcripts[0].get("transcript") or "").strip()
        except Exception as exc:  # noqa: BLE001 - fall back to TranscriptFileUri
            logger.warning("failed reading transcript from S3", extra={"error": str(exc)})

    uri = (job.get("Transcript") or {}).get("TranscriptFileUri")
    if uri:
        with urllib.request.urlopen(uri, timeout=5.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        transcripts = (payload.get("results") or {}).get("transcripts") or []
        if transcripts:
            return str(transcripts[0].get("transcript") or "").strip()
    return ""


def transcribe_voice(
    audio_bytes: bytes,
    *,
    farmer_id: str,
    file_unique_id: str,
    bucket: str,
    s3: Any,
    transcribe: Any,
    sleep: SleepFn | None = None,
    max_wait_s: float = 22.0,
    poll_interval_s: float = 1.5,
) -> str:
    """Upload OGG voice note to S3, run Transcribe hi-IN, and return transcript text."""
    if not audio_bytes or not bucket:
        raise ValueError("audio_bytes and audio bucket are required for transcription")

    safe_farmer = re.sub(r"[^0-9A-Za-z_-]", "-", farmer_id or "unknown")
    safe_file = re.sub(r"[^0-9A-Za-z_-]", "-", file_unique_id or uuid.uuid4().hex[:8])
    ogg_key = f"voice-in/{safe_farmer}/{safe_file}.ogg"
    s3.put_object(Bucket=bucket, Key=ogg_key, Body=audio_bytes, ContentType="audio/ogg")

    job_name = f"paala-in-{safe_farmer[:20]}-{uuid.uuid4().hex[:10]}"
    output_key = f"transcripts/{job_name}.json"

    transcribe.start_transcription_job(
        TranscriptionJobName=job_name,
        LanguageCode="hi-IN",
        MediaFormat="ogg",
        Media={"MediaFileUri": f"s3://{bucket}/{ogg_key}"},
        OutputBucketName=bucket,
        OutputKey=output_key,
    )

    sleeper = sleep or time.sleep
    elapsed = 0.0
    while True:
        resp = transcribe.get_transcription_job(TranscriptionJobName=job_name)
        job = resp["TranscriptionJob"]
        status = job["TranscriptionJobStatus"]
        if status == "COMPLETED":
            return _read_transcript_from_s3_or_uri(
                job, bucket=bucket, output_key=output_key, s3=s3
            )
        if status == "FAILED":
            raise RuntimeError(job.get("FailureReason") or "transcription failed")
        if elapsed >= max_wait_s:
            raise TimeoutError(f"transcription job {job_name} exceeded {max_wait_s}s")
        sleeper(poll_interval_s)
        elapsed += poll_interval_s
