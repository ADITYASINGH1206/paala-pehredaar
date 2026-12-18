"""Judge mode drives a real execution; these tests use fakes for Step Functions."""

from __future__ import annotations

import json
from datetime import UTC, datetime

from judge import app as judge

ARN = "arn:aws:states:ap-southeast-2:123:stateMachine:paala-frost-night"


class FakeSfn:
    class meta:  # noqa: N801 - mimics boto3 client.meta
        region_name = "ap-southeast-2"

    def __init__(self, events=None, status="RUNNING"):
        self.started, self.success = [], []
        self.events, self.status = events or [], status

    def start_execution(self, stateMachineArn, name, input):  # noqa: A002, N803
        self.started.append((name, json.loads(input)))
        return {"executionArn": stateMachineArn.replace("stateMachine", "execution") + ":" + name}

    def describe_execution(self, executionArn):  # noqa: N803
        return {"status": self.status, "startDate": datetime(2026, 12, 18, 13, 0, tzinfo=UTC)}

    def get_execution_history(self, **kw):
        return {"events": self.events}

    def send_task_success(self, taskToken, output):  # noqa: N803
        self.success.append((taskToken, json.loads(output)))


class FakeS3:
    def generate_presigned_url(self, op, Params, ExpiresIn):  # noqa: N803
        return f"https://signed/{Params['Key']}"


def _ev(kind, name, t, output=None):
    key = "stateEnteredEventDetails" if kind == "Entered" else "stateExitedEventDetails"
    d = {"name": name}
    if output is not None:
        d["output"] = json.dumps(output)
    return {
        "type": f"TaskState{kind}",
        key: d,
        "timestamp": datetime(2026, 12, 18, 13, 0, t, tzinfo=UTC),
    }


def test_one_run_at_a_time_and_fresh_night(store):
    store.put_night({"farmerId": judge.FARMER_ID, "date": judge._today(), "escalated": True})
    sfn = FakeSfn()
    code, body = judge.start_run(store, sfn, ARN, now=1_800_000_000)
    assert code == 202 and body["name"].startswith("judge-")
    assert sfn.started[0][1]["farmerId"] == judge.FARMER_ID
    assert sfn.started[0][1]["replyTimeoutSeconds"] == judge.REPLY_TIMEOUT
    assert "escalated" not in store.get_night(judge.FARMER_ID, judge._today())

    code, _ = judge.start_run(store, sfn, ARN, now=1_800_000_010)
    assert code == 429
    code, _ = judge.start_run(store, sfn, ARN, now=1_800_000_000 + judge.LOCK_SECONDS + 1)
    assert code == 202


def test_status_summarises_steps_and_signs_audio(store):
    events = [
        _ev("Entered", "DecideRisk", 1),
        _ev(
            "Exited",
            "DecideRisk",
            2,
            {
                "decision": {
                    "risk": "FROST",
                    "facts": {"adjMinTempC": 0.8},
                    "hoursAtRisk": ["03:00"],
                },
                "ctx": {"farmer": {"name": "secret name"}},
            },
        ),
        _ev("Entered", "SpeakMessage", 3),
        _ev("Exited", "SpeakMessage", 4, {"audio": {"audioKey": "voice/x.ogg"}}),
        _ev("Entered", "SendAndWait", 5),
    ]
    code, body = judge.run_status("judge-2026-12-18-1", FakeSfn(events), FakeS3(), ARN, "bucket")
    assert code == 200
    assert [s["state"] for s in body["steps"]] == ["DecideRisk", "SpeakMessage", "SendAndWait"]
    assert body["steps"][0]["result"]["risk"] == "FROST"
    assert body["steps"][1]["result"]["audioUrl"] == "https://signed/voice/x.ogg"
    assert body["waitingForReply"] is True
    assert "secret name" not in json.dumps(body)
    assert body["executionArn"].endswith(":execution:paala-frost-night:judge-2026-12-18-1")


def test_status_rejects_other_executions(store):
    code, _ = judge.run_status("demo-balwinder-2026-12-18-evening", FakeSfn(), FakeS3(), ARN, "b")
    assert code == 404


def test_reply_resumes_the_waiting_run_once(store):
    store.save_token("TASK", judge.FARMER_ID, "2026-12-18", "evening")
    sfn = FakeSfn()
    code, _ = judge.reply("judge-2026-12-18-1", "cant", store, sfn)
    assert code == 200 and sfn.success == [("TASK", {"answer": "cant", "via": "judge"})]
    code, _ = judge.reply("judge-2026-12-18-1", "cant", store, sfn)
    assert code == 409
    code, _ = judge.reply("judge-2026-12-18-1", "maybe", store, sfn)
    assert code == 400


def test_fetch_uses_farmer_demo_night(monkeypatch, lambda_context):
    from fetch import app as fetch

    monkeypatch.delenv("DEMO_NIGHT", raising=False)
    farmer = {"farmerId": judge.FARMER_ID, "lat": 29.37, "lon": 75.9, "demoNight": "cold"}
    out = fetch.handler({"farmer": farmer, "date": "2026-12-18"}, lambda_context)
    assert out["source"] == "demo" and min(out["hourly"]["temperature_2m"]) < 2
