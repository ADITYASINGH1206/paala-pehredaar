"""Telegram Bot API client and SSM Parameter Store secret helpers (issue #12)."""

from __future__ import annotations

import json
import os
import urllib.request
import uuid
from functools import lru_cache
from typing import Any

import boto3

from common import config
from word.templates import BUTTONS, BUTTONS_EN

TELEGRAM_API_BASE = "https://api.telegram.org"


@lru_cache(maxsize=8)
def _read_ssm_param(param_name: str, region: str) -> str:
    ssm = boto3.client("ssm", region_name=region)
    resp = ssm.get_parameter(Name=param_name, WithDecryption=True)
    return str(resp["Parameter"]["Value"])


def get_secret(env_var: str, ssm_param_name: str, *, ssm_client: Any = None) -> str:
    """Read a secret from env override (tests/local) or SSM SecureString."""
    direct = os.environ.get(env_var, "").strip()
    if direct:
        return direct
    if ssm_client is not None:
        resp = ssm_client.get_parameter(Name=ssm_param_name, WithDecryption=True)
        return str(resp["Parameter"]["Value"])
    return _read_ssm_param(ssm_param_name, config.load().region)


def get_bot_token(ssm_client: Any = None) -> str:
    settings = config.load()
    return get_secret("TELEGRAM_BOT_TOKEN", settings.telegram_token_param, ssm_client=ssm_client)


def get_webhook_secret(ssm_client: Any = None) -> str:
    settings = config.load()
    return get_secret(
        "TELEGRAM_WEBHOOK_SECRET", settings.telegram_webhook_secret_param, ssm_client=ssm_client
    )


def inline_keyboard(kind: str, token_id: str, lang: str = "hi") -> dict[str, Any]:
    """Build Telegram inline_keyboard markup using short callback_data (<= 64 bytes)."""
    table = BUTTONS_EN if lang == "en" else BUTTONS
    buttons = table.get(kind, table["evening"])
    row = [{"text": label, "callback_data": f"{answer}:{token_id}"} for answer, label in buttons]
    return {"inline_keyboard": [row]}


class TelegramClient:
    """Minimal Telegram Bot HTTP client using Python stdlib urllib."""

    def __init__(self, bot_token: str, *, timeout: float = 5.0):
        self.bot_token = bot_token
        self.timeout = timeout

    def _url(self, method: str) -> str:
        return f"{TELEGRAM_API_BASE}/bot{self.bot_token}/{method}"

    def _post_json(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self._url(method),
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def get_me(self) -> dict[str, Any]:
        return self._post_json("getMe", {})

    def set_my_commands(
        self, commands: list[dict[str, str]], language_code: str | None = None
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"commands": commands}
        if language_code:
            payload["language_code"] = language_code
        return self._post_json("setMyCommands", payload)

    def send_message(
        self,
        chat_id: str | int,
        text: str,
        reply_markup: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"chat_id": str(chat_id), "text": text}
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        return self._post_json("sendMessage", payload)

    def send_voice(
        self,
        chat_id: str | int,
        voice_bytes: bytes,
        *,
        caption: str | None = None,
        reply_markup: dict[str, Any] | None = None,
        filename: str = "alert.ogg",
    ) -> dict[str, Any]:
        boundary = f"----paala-{uuid.uuid4().hex}"
        parts: list[bytes] = []

        def add_field(name: str, value: str) -> None:
            parts.append(
                (
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                    f"{value}\r\n"
                ).encode()
            )

        add_field("chat_id", str(chat_id))
        if caption:
            add_field("caption", caption)
        if reply_markup is not None:
            add_field("reply_markup", json.dumps(reply_markup, ensure_ascii=False))

        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="voice"; filename="{filename}"\r\n'
                f"Content-Type: audio/ogg\r\n\r\n"
            ).encode()
            + voice_bytes
            + b"\r\n"
        )
        parts.append(f"--{boundary}--\r\n".encode())
        body = b"".join(parts)

        req = urllib.request.Request(
            self._url("sendVoice"),
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def answer_callback_query(
        self, callback_query_id: str, text: str | None = None
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"callback_query_id": callback_query_id}
        if text:
            payload["text"] = text
        return self._post_json("answerCallbackQuery", payload)

    def download_file(self, file_id: str) -> bytes:
        """Fetch a Telegram voice/media file by file_id via getFile."""
        meta = self._post_json("getFile", {"file_id": file_id})
        file_path = (meta.get("result") or {}).get("file_path")
        if not file_path:
            raise ValueError(f"Telegram getFile returned no file_path for {file_id}")
        url = f"{TELEGRAM_API_BASE}/file/bot{self.bot_token}/{file_path}"
        with urllib.request.urlopen(url, timeout=self.timeout) as resp:
            return resp.read()
