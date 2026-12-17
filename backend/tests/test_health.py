import json

from health import app


def test_health_reports_ok_and_stage(lambda_context, monkeypatch):
    monkeypatch.setenv("STAGE", "dev")
    resp = app.handler({}, lambda_context)
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert body["ok"] is True
    assert body["stage"] == "dev"
    assert body["service"] == "paala-pehredaar"
