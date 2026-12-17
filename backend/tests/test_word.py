"""Tests for Bedrock wording, Guardrail handling, number check, and template fallback."""

from __future__ import annotations

from word import app as word

FACTS = {
    "adjMinTempC": 0.3,
    "startHour": "01:00",
    "endHour": "06:00",
    "forecastIssuedAt": "2026-12-18T14:00:00+05:30",
}
DECISION = {"risk": "FROST", "facts": FACTS}
VILLAGE = {"villageId": "hisar", "name": "Hisar", "nameHi": "हिसार"}


class _FakeBedrock:
    def __init__(
        self, text: str = "", stop_reason: str = "end_turn", error: Exception | None = None
    ):
        self.text = text
        self.stop_reason = stop_reason
        self.error = error
        self.calls: list[dict] = []

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return {
            "stopReason": self.stop_reason,
            "output": {"message": {"content": [{"text": self.text}]}},
        }


def test_bedrock_valid_hindi_wording_used(lambda_context, monkeypatch):
    monkeypatch.setenv("GUARDRAIL_ID", "gr-123")
    monkeypatch.setenv("GUARDRAIL_VERSION", "1")
    client = _FakeBedrock(
        "हिसार में आज रात 01:00 से 06:00 के बीच तापमान 0.3°C तक जा सकता है। "
        "रात 10 बजे से पहले हल्की सिंचाई करें। (अनुमान, 14:00 बजे का पूर्वानुमान)"
    )
    out = word.handler(
        {"decision": DECISION, "village": VILLAGE}, lambda_context, bedrock_client=client
    )
    assert out["usedTemplate"] is False
    assert "0.3°C" in out["text"] and "अनुमान" in out["text"]
    assert client.calls[0]["guardrailConfig"]["guardrailIdentifier"] == "gr-123"


def test_hallucinated_number_falls_back_to_template(lambda_context):
    client = _FakeBedrock(
        "हिसार में आज रात तापमान -4.5°C तक गिर सकता है। (अनुमान, 14:00 बजे का पूर्वानुमान)"
    )
    out = word.handler(
        {"decision": DECISION, "village": VILLAGE}, lambda_context, bedrock_client=client
    )
    assert out["usedTemplate"] is True
    assert "0.3°C" in out["text"] and "अनुमान" in out["text"] and "14:00" in out["text"]


def test_guardrail_intervened_falls_back_to_template(lambda_context):
    client = _FakeBedrock("Blocked", stop_reason="guardrail_intervened")
    out = word.handler(
        {"decision": DECISION, "village": VILLAGE}, lambda_context, bedrock_client=client
    )
    assert out["usedTemplate"] is True


def test_missing_estimate_or_time_falls_back_to_template(lambda_context):
    client = _FakeBedrock("हिसार में आज रात पाला पड़ सकता है, 0.3°C तापमान रहेगा।")
    out = word.handler(
        {"decision": DECISION, "village": VILLAGE}, lambda_context, bedrock_client=client
    )
    assert out["usedTemplate"] is True


def test_bedrock_error_falls_back_to_template(lambda_context):
    client = _FakeBedrock(error=RuntimeError("AccessDenied"))
    out = word.handler(
        {"decision": DECISION, "village": VILLAGE}, lambda_context, bedrock_client=client
    )
    assert out["usedTemplate"] is True


def test_none_risk_skips_bedrock(lambda_context):
    client = _FakeBedrock("should not be called")
    out = word.handler(
        {"decision": {"risk": "NONE", "facts": FACTS}, "village": VILLAGE},
        lambda_context,
        bedrock_client=client,
    )
    assert out["usedTemplate"] is True
    assert client.calls == []
