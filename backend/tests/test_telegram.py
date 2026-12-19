"""Tests for Telegram send, webhook, SSM secrets, onboarding, and task-token resume (issue #12)."""

from __future__ import annotations

import json
import urllib.request

import boto3
from moto import mock_aws

from telegram import api, send, webhook


class _FakeTelegram:
    def __init__(self, voice_error: Exception | None = None):
        self.voice_error = voice_error
        self.messages: list[dict] = []
        self.voices: list[dict] = []
        self.callbacks: list[dict] = []

    def send_message(self, chat_id, text, reply_markup=None):
        self.messages.append({"chat_id": chat_id, "text": text, "reply_markup": reply_markup})
        return {"ok": True}

    def send_voice(
        self,
        chat_id,
        voice_bytes,
        *,
        caption=None,
        reply_markup=None,
        filename="alert.ogg",
    ):
        if self.voice_error:
            raise self.voice_error
        self.voices.append(
            {
                "chat_id": chat_id,
                "voice_bytes": voice_bytes,
                "caption": caption,
                "reply_markup": reply_markup,
            }
        )
        return {"ok": True}

    def answer_callback_query(self, callback_query_id, text=None):
        self.callbacks.append({"callback_query_id": callback_query_id, "text": text})
        return {"ok": True}


class _FakeSfn:
    def __init__(self):
        self.resumed: list[dict] = []

    def send_task_success(self, taskToken, output):  # noqa: N803 - boto3 naming
        self.resumed.append({"taskToken": taskToken, "output": json.loads(output)})
        return {}


def test_inline_keyboard_fits_telegram_64_byte_limit():
    for kind in ("evening", "morning"):
        kb = api.inline_keyboard(kind, "AbCdEf123456")
        for btn in kb["inline_keyboard"][0]:
            assert len(btn["callback_data"].encode("utf-8")) <= 64


def test_send_uploads_voice_from_s3_with_inline_buttons(store, lambda_context, monkeypatch):
    tg = _FakeTelegram()
    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="audio-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        s3.put_object(
            Bucket="audio-bucket",
            Key="audio/f1/2026-12-18.ogg",
            Body=b"OggS-voice-bytes",
        )
        monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")

        out = send.handler(
            {
                "taskToken": "sfn-token-123",
                "kind": "evening",
                "farmer": {"farmerId": "f1", "telegramChatId": "987654321"},
                "date": "2026-12-18",
                "message": {"text": "आज रात पाला पड़ सकता है।"},
                "audio": {"audioKey": "audio/f1/2026-12-18.ogg"},
            },
            lambda_context,
            store=store,
            telegram_client=tg,
            s3=s3,
        )

        token_id = out["tokenId"]
        assert len(tg.voices) == 1
        assert tg.voices[0]["voice_bytes"] == b"OggS-voice-bytes"
        assert tg.voices[0]["caption"] == "आज रात पाला पड़ सकता है।"
        buttons = tg.voices[0]["reply_markup"]["inline_keyboard"][0]
        assert buttons[0]["callback_data"] == f"irrigated:{token_id}"
        assert buttons[1]["callback_data"] == f"cant:{token_id}"
        assert store.claim_token(token_id)["taskToken"] == "sfn-token-123"


def test_send_falls_back_to_text_when_send_voice_fails_and_skips_demo_chat(
    store, lambda_context, monkeypatch
):
    tg = _FakeTelegram(voice_error=RuntimeError("Telegram 400"))
    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="audio-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        s3.put_object(Bucket="audio-bucket", Key="audio/f1/2026-12-18.ogg", Body=b"OggS")
        monkeypatch.setenv("AUDIO_BUCKET", "audio-bucket")

        send.handler(
            {
                "taskToken": "tok-1",
                "kind": "evening",
                "farmer": {"farmerId": "f1", "telegramChatId": "12345"},
                "date": "2026-12-18",
                "message": {"text": "चेतावनी"},
                "audio": {"audioKey": "audio/f1/2026-12-18.ogg"},
            },
            lambda_context,
            store=store,
            telegram_client=tg,
            s3=s3,
        )
        assert len(tg.messages) == 1 and tg.messages[0]["text"] == "चेतावनी"

        # Non-numeric demo chatId skips Telegram network send
        tg.messages.clear()
        out = send.handler(
            {
                "taskToken": "tok-2",
                "kind": "evening",
                "farmer": {"farmerId": "demo-balwinder", "telegramChatId": "demo-chat-balwinder"},
                "date": "2026-12-18",
                "message": {"text": "चेतावनी"},
            },
            lambda_context,
            store=store,
            telegram_client=tg,
            s3=s3,
        )
        assert out["tokenId"]
        assert tg.messages == []


def test_webhook_rejects_invalid_secret_and_reads_ssm_secrets(store, lambda_context, monkeypatch):
    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    with mock_aws():
        ssm = boto3.client("ssm", region_name="ap-south-1")
        ssm.put_parameter(
            Name="/paala/telegram/webhook-secret", Value="sec-123", Type="SecureString"
        )
        ssm.put_parameter(Name="/paala/telegram/token", Value="bot-tok-xyz", Type="SecureString")

        resp = webhook.handler(
            {
                "headers": {"x-telegram-bot-api-secret-token": "wrong"},
                "body": json.dumps({"update_id": 1}),
            },
            lambda_context,
            store=store,
            sfn=_FakeSfn(),
            telegram_client=_FakeTelegram(),
            ssm_client=ssm,
        )
        assert resp["statusCode"] == 401
        assert api.get_bot_token(ssm_client=ssm) == "bot-tok-xyz"


def test_webhook_callback_resumes_task_token_and_deduplicates_retries(
    store, lambda_context, monkeypatch
):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")
    token_id = store.save_token("sfn-real-token", "f1", "2026-12-18", "evening")
    sfn = _FakeSfn()
    tg = _FakeTelegram()

    event = {
        "headers": {"X-Telegram-Bot-Api-Secret-Token": "sec-123"},
        "body": json.dumps(
            {
                "update_id": 1001,
                "callback_query": {
                    "id": "cq-1",
                    "from": {"id": 555},
                    "message": {"chat": {"id": 555}},
                    "data": f"irrigated:{token_id}",
                },
            }
        ),
    }

    r1 = webhook.handler(event, lambda_context, store=store, sfn=sfn, telegram_client=tg)
    assert r1["statusCode"] == 200
    assert json.loads(r1["body"])["answer"] == "irrigated"
    assert sfn.resumed == [
        {"taskToken": "sfn-real-token", "output": {"answer": "irrigated", "via": "button"}}
    ]
    assert len(tg.callbacks) == 1 and len(tg.messages) == 1

    # Retry of the exact same update_id is deduplicated by Powertools Idempotency
    r2 = webhook.handler(event, lambda_context, store=store, sfn=sfn, telegram_client=tg)
    assert r2["statusCode"] == 200
    assert len(sfn.resumed) == 1
    assert len(tg.callbacks) == 1

    # A different update_id tapping the same button hits claim_token single-use guard
    double_tap = {
        "headers": {"X-Telegram-Bot-Api-Secret-Token": "sec-123"},
        "body": json.dumps(
            {
                "update_id": 1002,
                "callback_query": {
                    "id": "cq-2",
                    "from": {"id": 555},
                    "message": {"chat": {"id": 555}},
                    "data": f"cant:{token_id}",
                },
            }
        ),
    }
    r3 = webhook.handler(double_tap, lambda_context, store=store, sfn=sfn, telegram_client=tg)
    assert json.loads(r3["body"])["handled"] == "already_claimed"
    assert len(sfn.resumed) == 1


def test_webhook_morning_callback_updates_frost_seen(store, lambda_context, monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")
    store.put_night({"farmerId": "f1", "date": "2026-12-18", "risk": "FROST"})
    token_id = store.save_token("direct:morning", "f1", "2026-12-18", "morning")
    sfn = _FakeSfn()
    tg = _FakeTelegram()

    event = {
        "headers": {"x-telegram-bot-api-secret-token": "sec-123"},
        "body": json.dumps(
            {
                "update_id": 2001,
                "callback_query": {
                    "id": "cq-m1",
                    "message": {"chat": {"id": 777}},
                    "data": f"frost_yes:{token_id}",
                },
            }
        ),
    }
    resp = webhook.handler(event, lambda_context, store=store, sfn=sfn, telegram_client=tg)
    assert resp["statusCode"] == 200
    assert store.get_night("f1", "2026-12-18")["frostSeen"] is True
    assert sfn.resumed == []


def test_webhook_start_onboarding_flow(store, lambda_context, monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")
    store.put_village(
        {"villageId": "hisar", "name": "Hisar", "nameHi": "हिसार", "lat": 29.15, "lon": 75.72}
    )
    store.put_farmer({"farmerId": "demo-gurpreet", "name": "Gurpreet", "active": True})
    tg = _FakeTelegram()
    sfn = _FakeSfn()

    steps = [
        (3001, "/start"),
        (3002, "बलविंदर सिंह"),
        (3003, "हिसार"),
        (3004, "आलू, सरसों"),
        (3005, "demo-gurpreet"),
        (3006, "हाँ"),
    ]
    for update_id, text in steps:
        resp = webhook.handler(
            {
                "headers": {"x-telegram-bot-api-secret-token": "sec-123"},
                "body": json.dumps(
                    {
                        "update_id": update_id,
                        "message": {"chat": {"id": 999001}, "text": text},
                    }
                ),
            },
            lambda_context,
            store=store,
            sfn=sfn,
            telegram_client=tg,
        )
        assert resp["statusCode"] == 200

    farmer = store.farmer_by_chat("999001")
    assert farmer is not None
    assert farmer["farmerId"] == "tg-999001"
    assert farmer["name"] == "बलविंदर सिंह"
    assert farmer["villageId"] == "hisar"
    assert farmer["lat"] == 29.15 and farmer["lon"] == 75.72
    assert farmer["crops"] == ["potato", "mustard"]
    assert farmer["neighbourId"] == "demo-gurpreet"
    assert farmer["consentEscalation"] is True
    assert farmer["active"] is True
    assert farmer["onboardingStep"] == "done"


def test_telegram_client_serializes_json_and_multipart_voice(monkeypatch):
    captured = []

    class _FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"ok": true}'

    def fake_urlopen(req, timeout=0):
        captured.append((req.full_url, dict(req.header_items()), req.data))
        return _FakeResp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    client = api.TelegramClient("123:ABC")
    client.send_voice("42", b"OggS-bytes", caption="नमस्ते", reply_markup={"inline_keyboard": []})
    url, headers, body = captured[0]
    assert url.endswith("/bot123:ABC/sendVoice")
    assert "multipart/form-data" in headers["Content-type"]
    assert b"OggS-bytes" in body
    assert "नमस्ते".encode() in body


def test_webhook_returns_200_when_telegram_blocks_or_errors(store, lambda_context, monkeypatch):
    monkeypatch.setenv("TELEGRAM_WEBHOOK_SECRET", "sec-123")

    class _BlockedTelegram(_FakeTelegram):
        def send_message(self, chat_id, text, reply_markup=None):
            raise urllib.error.HTTPError(
                "https://api.telegram.org/botx/sendMessage",
                403,
                "Forbidden: bot was blocked by the user",
                hdrs=None,
                fp=None,
            )

    resp = webhook.handler(
        {
            "headers": {"X-Telegram-Bot-Api-Secret-Token": "sec-123"},
            "body": json.dumps(
                {"update_id": 99123, "message": {"chat": {"id": 42}, "text": "/madad"}}
            ),
        },
        lambda_context,
        store=store,
        sfn=_FakeSfn(),
        telegram_client=_BlockedTelegram(),
    )
    assert resp["statusCode"] == 200
    assert json.loads(resp["body"])["handled"] == "telegram_send_failed"
