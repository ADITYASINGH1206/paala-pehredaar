"""Tests for Hindi voice-reply Transcribe pipeline and intent parser (issue #14)."""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timedelta, timezone

import boto3
import pytest
from moto import mock_aws

from telegram import api, webhook
from telegram.voice import parse_intent, transcribe_voice

IST = timezone(timedelta(hours=5, minutes=30))


TRANSCRIPT_CASES = [
    ("पानी लगा दिया", None, "irrigated"),
    ("सिंचाई कर दी है खेत में।", None, "irrigated"),
    ("paani laga diya ji", None, "irrigated"),
    ("sinchai ho gayi", None, "irrigated"),
    ("आज ट्यूबवेल की लाइट नहीं है, नहीं कर सकता", None, "cant"),
    ("सिंचाई नहीं कर पाऊंगा", None, "cant"),
    ("bijli nahi hai paani nahi laga sakta", None, "cant"),
    ("मदद चाहिए भाई", None, "cant"),
    ("हाँ पाला दिखा खेत में", None, "frost_yes"),
    ("खेत में पाला पड़ा था", None, "frost_yes"),
    ("पाला नहीं दिखा", None, "frost_no"),
    ("aaj paala nahi pada", None, "frost_no"),
    ("मौसम कैसा रहेगा कल?", None, "unknown"),
    ("", None, "unknown"),
    ("हाँ", "morning", "frost_yes"),
    ("नहीं", "morning", "frost_no"),
    ("हाँ", "evening", "unknown"),
    ("नहीं", "evening", "cant"),
]


@pytest.mark.parametrize(("transcript", "context_kind", "expected"), TRANSCRIPT_CASES)
def test_parse_intent_across_hindi_and_hinglish_transcripts(
    transcript, context_kind, expected
):
    assert parse_intent(transcript, context_kind=context_kind) == expected


class _FakeTranscribe:
    def __init__(self, s3_client, transcript: str = "", status: str = "COMPLETED"):
        self.s3 = s3_client
        self.transcript = transcript
        self.status = status
        self.jobs: list[dict] = []
        self.polls = 0

    def start_transcription_job(self, **kwargs):
        self.jobs.append(kwargs)
        if self.status == "COMPLETED":
            self.s3.put_object(
                Bucket=kwargs["OutputBucketName"],
                Key=kwargs["OutputKey"],
                Body=json.dumps(
                    {"results": {"transcripts": [{"transcript": self.transcript}]}}
                ).encode(),
            )
        return {"TranscriptionJob": {"TranscriptionJobName": kwargs["TranscriptionJobName"]}}

    def get_transcription_job(self, TranscriptionJobName):  # noqa: N803 - boto3 name
        self.polls += 1
        if self.status == "COMPLETED" and self.polls == 1:
            return {
                "TranscriptionJob": {
                    "TranscriptionJobName": TranscriptionJobName,
                    "TranscriptionJobStatus": "IN_PROGRESS",
                }
            }
        return {
            "TranscriptionJob": {
                "TranscriptionJobName": TranscriptionJobName,
                "TranscriptionJobStatus": self.status,
                "FailureReason": "bad audio" if self.status == "FAILED" else "",
            }
        }


class _FakeTelegram:
    def __init__(self, voice_bytes: bytes = b"OggS-spoken-reply"):
        self.voice_bytes = voice_bytes
        self.downloaded: list[str] = []
        self.messages: list[dict] = []

    def download_file(self, file_id: str) -> bytes:
        self.downloaded.append(file_id)
        return self.voice_bytes

    def send_message(self, chat_id, text, reply_markup=None):
        self.messages.append({"chat_id": chat_id, "text": text, "reply_markup": reply_markup})
        return {"ok": True}

    def answer_callback_query(self, callback_query_id, text=None):
        return {"ok": True}


class _FakeSfn:
    def __init__(self):
        self.resumed: list[dict] = []

    def send_task_success(self, taskToken, output):  # noqa: N803 - boto3 name
        self.resumed.append({"taskToken": taskToken, "output": json.loads(output)})
        return {}


def test_transcribe_voice_uploads_ogg_and_polls_hi_in_job():
    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="audio-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        tr = _FakeTranscribe(s3, transcript="पानी लगा दिया")
        out = transcribe_voice(
            b"OggS-audio",
            farmer_id="balwinder",
            file_unique_id="uniq1",
            bucket="audio-bucket",
            s3=s3,
            transcribe=tr,
            sleep=lambda _: None,
        )
        assert out == "पानी लगा दिया"
        assert tr.polls == 2
        job = tr.jobs[0]
        assert job["LanguageCode"] == "hi-IN"
        assert job["MediaFormat"] == "ogg"
        assert job["Media"]["MediaFileUri"] == "s3://audio-bucket/voice-in/balwinder/uniq1.ogg"
        stored = s3.get_object(Bucket="audio-bucket", Key="voice-in/balwinder/uniq1.ogg")
        assert stored["Body"].read() == b"OggS-audio"


def test_webhook_voice_pani_laga_diya_resumes_execution_as_irrigated(
    store, lambda_context, monkeypatch
):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")
    monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")
    store.put_farmer({"farmerId": "balwinder", "telegramChatId": "555", "villageId": "hisar"})
    today = datetime.now(IST).date().isoformat()
    token_id = store.save_token("sfn-voice-tok", "balwinder", today, "evening")

    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="audio-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        tr = _FakeTranscribe(s3, transcript="पानी लगा दिया")
        tg = _FakeTelegram()
        sfn = _FakeSfn()

        resp = webhook.handler(
            {
                "headers": {"x-telegram-bot-api-secret-token": "sec-123"},
                "body": json.dumps(
                    {
                        "update_id": 7001,
                        "message": {
                            "chat": {"id": 555},
                            "voice": {"file_id": "tg-file-1", "file_unique_id": "uniq-1"},
                        },
                    }
                ),
            },
            lambda_context,
            store=store,
            sfn=sfn,
            telegram_client=tg,
            s3=s3,
            transcribe=tr,
        )
        assert resp["statusCode"] == 200
        body = json.loads(resp["body"])
        assert body["handled"] == "voice_reply"
        assert body["answer"] == "irrigated"
        assert sfn.resumed == [
            {
                "taskToken": "sfn-voice-tok",
                "output": {
                    "answer": "irrigated",
                    "via": "voice",
                    "transcript": "पानी लगा दिया",
                },
            }
        ]
        assert store.claim_token(token_id) is None


def test_webhook_voice_unknown_reasks_with_buttons_and_keeps_token_open(
    store, lambda_context, monkeypatch
):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")
    monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")
    store.put_farmer({"farmerId": "balwinder", "telegramChatId": "555", "villageId": "hisar"})
    today = datetime.now(IST).date().isoformat()
    token_id = store.save_token("sfn-voice-tok-2", "balwinder", today, "evening")

    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="audio-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        tr = _FakeTranscribe(s3, transcript="आवाज़ कट गई")
        tg = _FakeTelegram()
        sfn = _FakeSfn()

        resp = webhook.handler(
            {
                "headers": {"x-telegram-bot-api-secret-token": "sec-123"},
                "body": json.dumps(
                    {
                        "update_id": 7002,
                        "message": {
                            "chat": {"id": 555},
                            "voice": {"file_id": "tg-file-2", "file_unique_id": "uniq-2"},
                        },
                    }
                ),
            },
            lambda_context,
            store=store,
            sfn=sfn,
            telegram_client=tg,
            s3=s3,
            transcribe=tr,
        )
        assert resp["statusCode"] == 200
        assert json.loads(resp["body"])["handled"] == "voice_unknown"
        assert sfn.resumed == []
        assert len(tg.messages) == 1
        buttons = tg.messages[0]["reply_markup"]["inline_keyboard"][0]
        assert buttons[0]["callback_data"] == f"irrigated:{token_id}"
        assert store.open_token_for("balwinder", today, "evening") is not None


def test_webhook_voice_morning_frost_yes_calibrates_village(store, lambda_context, monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")
    monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")
    store.put_village({"villageId": "hisar", "name": "Hisar", "offsetC": 0.0})
    store.put_farmer({"farmerId": "balwinder", "telegramChatId": "555", "villageId": "hisar"})
    yesterday = (datetime.now(IST).date() - timedelta(days=1)).isoformat()
    store.put_night(
        {"farmerId": "balwinder", "date": yesterday, "villageId": "hisar", "risk": "WATCH"}
    )
    store.save_token(f"direct:balwinder:{yesterday}", "balwinder", yesterday, "morning")

    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="audio-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        tr = _FakeTranscribe(s3, transcript="हाँ पाला दिखा")
        tg = _FakeTelegram()

        resp = webhook.handler(
            {
                "headers": {"x-telegram-bot-api-secret-token": "sec-123"},
                "body": json.dumps(
                    {
                        "update_id": 7003,
                        "message": {
                            "chat": {"id": 555},
                            "voice": {"file_id": "tg-file-3", "file_unique_id": "uniq-3"},
                        },
                    }
                ),
            },
            lambda_context,
            store=store,
            sfn=_FakeSfn(),
            telegram_client=tg,
            s3=s3,
            transcribe=tr,
        )
        assert resp["statusCode"] == 200
        assert json.loads(resp["body"])["answer"] == "frost_yes"
        assert store.get_night("balwinder", yesterday)["frostSeen"] is True
        assert store.get_village("hisar")["offsetC"] == -0.5


def test_telegram_client_download_file(monkeypatch):
    calls = []

    class _FakeResp:
        def __init__(self, data: bytes):
            self._data = data

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return self._data

    def fake_urlopen(req, timeout=0):
        url = req if isinstance(req, str) else req.full_url
        calls.append(url)
        if url.endswith("/getFile"):
            return _FakeResp(b'{"ok": true, "result": {"file_path": "voice/file_9.oga"}}')
        return _FakeResp(b"OggS-downloaded")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    client = api.TelegramClient("123:ABC")
    data = client.download_file("file-id-9")
    assert data == b"OggS-downloaded"
    assert calls == [
        "https://api.telegram.org/bot123:ABC/getFile",
        "https://api.telegram.org/file/bot123:ABC/voice/file_9.oga",
    ]


class _FakeLambda:
    def __init__(self):
        self.invocations = []

    def invoke(self, **kwargs):
        self.invocations.append(kwargs)
        return {"StatusCode": 202}


def test_webhook_voice_async_dispatch_acks_fast(store, lambda_context, monkeypatch):
    monkeypatch.setenv("ASYNC_VOICE_DISPATCH", "true")
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")
    store.put_farmer({"farmerId": "balwinder", "telegramChatId": "555", "villageId": "hisar"})
    today = datetime.now(IST).date().isoformat()
    store.save_token("sfn-voice-async", "balwinder", today, "evening")

    tg = _FakeTelegram()
    lmb = _FakeLambda()
    resp = webhook.handler(
        {
            "headers": {"x-telegram-bot-api-secret-token": "sec-123"},
            "body": json.dumps(
                {
                    "update_id": 7801,
                    "message": {
                        "chat": {"id": 555},
                        "voice": {"file_id": "tg-file-a", "file_unique_id": "uniq-a"},
                    },
                }
            ),
        },
        lambda_context,
        store=store,
        sfn=_FakeSfn(),
        telegram_client=tg,
        lambda_client=lmb,
    )
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert body["handled"] == "voice_queued"
    assert len(lmb.invocations) == 1
    assert lmb.invocations[0]["InvocationType"] == "Event"
    payload = json.loads(lmb.invocations[0]["Payload"].decode("utf-8"))
    assert payload["asyncVoiceTask"]["farmer_id"] == "balwinder"
    assert any("आवाज़ सुन रहा हूँ" in m["text"] for m in tg.messages)


def test_webhook_async_voice_task_runs_transcribe_and_resumes(store, lambda_context, monkeypatch):
    monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")
    store.put_farmer({"farmerId": "balwinder", "telegramChatId": "555", "villageId": "hisar"})
    today = datetime.now(IST).date().isoformat()
    token_id = store.save_token("sfn-voice-tok-2", "balwinder", today, "evening")

    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-southeast-2")
        s3.create_bucket(
            Bucket="audio-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-southeast-2"},
        )
        tr = _FakeTranscribe(s3, transcript="मैंने पानी लगा दिया")
        tg = _FakeTelegram()
        sfn = _FakeSfn()

        out = webhook.handler(
            {
                "asyncVoiceTask": {
                    "voice": {"file_id": "tg-file-2", "file_unique_id": "uniq-2"},
                    "chat_id": "555",
                    "farmer_id": "balwinder",
                }
            },
            lambda_context,
            store=store,
            sfn=sfn,
            telegram_client=tg,
            s3=s3,
            transcribe=tr,
        )
        assert out["ok"] is True
        assert out["answer"] == "irrigated"
        assert len(sfn.resumed) == 1
        assert sfn.resumed[0]["taskToken"] == "sfn-voice-tok-2"
        assert store.claim_token(token_id) is None

