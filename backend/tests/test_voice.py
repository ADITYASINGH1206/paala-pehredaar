"""Hindi voice replies via Transcribe (issue #14)."""

from __future__ import annotations

import io
import json

import pytest

from telegram import voice


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("मैंने पानी लगा दिया", "irrigated"),
        ("सिंचाई कर दी है", "irrigated"),
        ("आज सिंचाई नहीं कर सकता", "cant"),
        ("बिजली नहीं है मदद चाहिए", "cant"),
        ("राम राम", None),
        ("", None),
    ],
)
def test_parse_intent(text, intent):
    assert voice.parse_intent(text) == intent


def test_job_name_round_trip():
    name = voice.job_name("AbC_def-1234", 77)
    assert voice.token_from_job(name) == "AbC_def-1234"
    assert voice.token_from_job("someone-elses-job") is None


class FakeTelegram:
    def __init__(self):
        self.sent = []

    def get_file_bytes(self, file_id):
        return b"OggS-fake"

    def send_message(self, chat_id, text, reply_markup=None):
        self.sent.append(text)


class FakeS3:
    def __init__(self, transcript=""):
        self.objects = {}
        self.transcript = transcript

    def put_object(self, Bucket, Key, Body, ContentType=None):
        self.objects[Key] = Body

    def get_object(self, Bucket, Key):
        body = json.dumps({"results": {"transcripts": [{"transcript": self.transcript}]}})
        return {"Body": io.BytesIO(body.encode())}


class FakeTranscribe:
    def __init__(self):
        self.jobs = []

    def start_transcription_job(self, **kw):
        self.jobs.append(kw)


class FakeSfn:
    def __init__(self):
        self.success = []

    def send_task_success(self, taskToken, output):
        self.success.append((taskToken, json.loads(output)))


def test_voice_note_goes_to_transcribe_then_resumes_execution(store, lambda_context):
    store.put_farmer({"farmerId": "balwinder", "telegramChatId": "42", "villageId": "hisar"})
    token_id = store.save_token("TASK-TOKEN", "balwinder", "2026-12-17", "evening")
    token = store.open_token_for("balwinder", "2026-12-17", "evening")
    tg, s3, tr = FakeTelegram(), FakeS3("मैंने पानी लगा दिया"), FakeTranscribe()

    out = voice.start_voice_reply(
        msg={"chat": {"id": 42}, "message_id": 9, "voice": {"file_id": "f1"}},
        farmer={"farmerId": "balwinder"},
        token=token,
        store=store,
        telegram=tg,
        s3=s3,
        transcribe=tr,
    )
    job = tr.jobs[0]
    assert job["LanguageCode"] == "hi-IN" and job["MediaFormat"] == "ogg"
    assert job["TranscriptionJobName"] == out["job"] == f"paala-voice-{token_id}-9"

    sfn = FakeSfn()
    event = {"detail": {"TranscriptionJobName": out["job"], "TranscriptionJobStatus": "COMPLETED"}}
    res = voice.result_handler(
        event, lambda_context, store=store, s3=s3, sfn=sfn, telegram_client=tg
    )
    assert res["intent"] == "irrigated"
    assert sfn.success == [
        ("TASK-TOKEN", {"answer": "irrigated", "via": "voice", "transcript": "मैंने पानी लगा दिया"})
    ]
    # a second event for the same job does not resume twice
    again = voice.result_handler(
        event, lambda_context, store=store, s3=s3, sfn=sfn, telegram_client=tg
    )
    assert again["handled"] == "voice_token_used" and len(sfn.success) == 1


def test_unclear_voice_asks_for_buttons_and_keeps_token(store, lambda_context):
    store.put_farmer({"farmerId": "b", "telegramChatId": "42"})
    token_id = store.save_token("T", "b", "2026-12-17", "evening")
    tg, sfn = FakeTelegram(), FakeSfn()
    event = {
        "detail": {
            "TranscriptionJobName": voice.job_name(token_id, 1),
            "TranscriptionJobStatus": "COMPLETED",
        }
    }
    res = voice.result_handler(
        event, lambda_context, store=store, s3=FakeS3("राम राम"), sfn=sfn, telegram_client=tg
    )
    assert res["handled"] == "voice_unclear" and sfn.success == []
    assert store.open_token_for("b", "2026-12-17", "evening") is not None
