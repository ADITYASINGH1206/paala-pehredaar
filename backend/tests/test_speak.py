"""Unit tests for Polly Hindi voice note synthesis and S3 upload (issue #13)."""

from __future__ import annotations

import io

import boto3
from moto import mock_aws

from speak import app as speak

HINDI_ALERT = (
    "आज रात पाला पड़ सकता है। हिसार में रात 02:00 से 06:00 बजे तक तापमान लगभग 0.3°C तक जा सकता है। "
    "रात 10 बजे से पहले हल्की सिंचाई करें। (अनुमान, पूर्वानुमान 14:00 बजे का)"
)


class _FakePolly:
    def __init__(self, audio: bytes = b"OggS-fake-opus-bytes", error: Exception | None = None):
        self.audio = audio
        self.error = error
        self.calls: list[dict] = []

    def synthesize_speech(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return {"AudioStream": io.BytesIO(self.audio)}


def test_synthesizes_kajal_hi_in_ogg_opus_and_stores_in_s3(lambda_context, monkeypatch):
    polly = _FakePolly(b"OggS-hindi-voice-note")
    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="audio-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")

        out = speak.handler(
            {
                "message": {"text": HINDI_ALERT},
                "farmer": {"farmerId": "demo-balwinder"},
                "date": "2026-12-18",
            },
            lambda_context,
            polly=polly,
            s3=s3,
        )

        assert out == {"audioKey": "audio/demo-balwinder/2026-12-18.ogg"}
        assert len(polly.calls) == 1
        call = polly.calls[0]
        assert call["VoiceId"] == "Kajal"
        assert call["Engine"] == "neural"
        assert call["LanguageCode"] == "hi-IN"
        assert call["OutputFormat"] == "ogg_opus"
        assert call["Text"] == HINDI_ALERT

        stored = s3.get_object(Bucket="audio-bucket", Key="audio/demo-balwinder/2026-12-18.ogg")
        assert stored["Body"].read() == b"OggS-hindi-voice-note"
        assert stored["ContentType"] == "audio/ogg"


def test_prepare_speech_text_caps_length_at_sentence_boundary():
    long_text = (HINDI_ALERT + " ") * 4
    trimmed = speak.prepare_speech_text(long_text)
    assert len(trimmed) <= speak.MAX_TEXT_CHARS
    assert trimmed.endswith("।")


def test_empty_text_or_missing_bucket_returns_null_without_calling_polly(
    lambda_context, monkeypatch
):
    polly = _FakePolly()
    monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")
    assert speak.handler(
        {"message": {"text": "   "}, "farmer": {"farmerId": "f1"}, "date": "2026-12-18"},
        lambda_context,
        polly=polly,
        s3=object(),
    ) == {"audioKey": None}

    monkeypatch.delenv("AUDIO_BUCKET", raising=False)
    assert speak.handler(
        {"message": {"text": HINDI_ALERT}, "farmer": {"farmerId": "f1"}, "date": "2026-12-18"},
        lambda_context,
        polly=polly,
        s3=object(),
    ) == {"audioKey": None}
    assert polly.calls == []


def test_polly_failure_or_empty_stream_falls_back_to_null(lambda_context, monkeypatch):
    monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")

    failing_polly = _FakePolly(error=RuntimeError("PollyThrottled"))
    out = speak.handler(
        {"message": {"text": HINDI_ALERT}, "date": "2026-12-18"},
        lambda_context,
        polly=failing_polly,
        s3=object(),
    )
    assert out == {"audioKey": None}

    empty_polly = _FakePolly(audio=b"")
    out2 = speak.handler(
        {"message": {"text": HINDI_ALERT}, "date": "2026-12-18"},
        lambda_context,
        polly=empty_polly,
        s3=object(),
    )
    assert out2 == {"audioKey": None}
