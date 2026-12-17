import json
from datetime import UTC, datetime, timedelta, timezone

import boto3
import pytest
from moto import mock_aws

from schedule import fanout

IST = timezone(timedelta(hours=5, minutes=30))
ASL = {"StartAt": "Wait", "States": {"Wait": {"Type": "Pass", "End": True}}}


def test_night_date_evening_is_today_morning_is_yesterday():
    evening = datetime(2026, 12, 18, 17, 30, tzinfo=IST)
    morning = datetime(2026, 12, 19, 7, 0, tzinfo=IST)
    assert fanout.night_date("evening", evening) == "2026-12-18"
    assert fanout.night_date("morning", morning) == "2026-12-18"
    # 17:30 IST is 12:00 UTC: the IST date must win even from a UTC clock
    assert fanout.night_date("evening", evening.astimezone(UTC)) == "2026-12-18"


def test_execution_name_is_valid_and_bounded():
    name = fanout.execution_name("farmer with spaces/and:colons", "2026-12-18", "evening")
    assert " " not in name and "/" not in name and ":" not in name and len(name) <= 80


class FakeSfn:
    """Step Functions' naming rule: a name can be used once per state machine.

    (Real Step Functions returns the existing execution for a repeat with the same
    input while it runs, and raises ExecutionAlreadyExists once it has closed or if
    the input differs. Either way no second execution starts.)
    """

    class exceptions:  # noqa: N801 - mirrors boto3's client.exceptions
        class ExecutionAlreadyExists(Exception):
            pass

    def __init__(self):
        self.executions = {}

    def start_execution(self, stateMachineArn, name, input):  # noqa: N803 - boto3 names
        if name in self.executions:
            raise self.exceptions.ExecutionAlreadyExists(name)
        self.executions[name] = json.loads(input)
        return {"executionArn": f"{stateMachineArn}:{name}"}


class FakeLambda:
    def __init__(self):
        self.calls = []

    def invoke(self, **kwargs):
        self.calls.append(json.loads(kwargs["Payload"]))
        return {"StatusCode": 202}


@pytest.fixture
def farmers(store):
    for fid, active in (("a", True), ("b", True), ("c", False)):
        store.put_farmer({"farmerId": fid, "villageId": "hisar", "active": active})
    return store


def test_evening_starts_one_execution_per_active_farmer_and_is_idempotent(farmers):
    sfn = FakeSfn()
    first = fanout.run("evening", "2026-12-18", farmers, sfn, FakeLambda(), "arn:sm", "m")
    assert first["started"] == ["a", "b"] and first["alreadyStarted"] == []
    again = fanout.run("evening", "2026-12-18", farmers, sfn, FakeLambda(), "arn:sm", "m")
    assert again["started"] == [] and again["alreadyStarted"] == ["a", "b"]
    assert set(sfn.executions) == {"a-2026-12-18-evening", "b-2026-12-18-evening"}


def test_evening_passes_demo_timeout_and_farmer_filter(farmers):
    sfn = FakeSfn()
    out = fanout.run(
        "evening",
        "2026-12-18",
        farmers,
        sfn,
        FakeLambda(),
        "arn:sm",
        "m",
        only=["b"],
        reply_timeout=120,
    )
    assert out["started"] == ["b"]
    assert sfn.executions["b-2026-12-18-evening"] == {
        "farmerId": "b",
        "date": "2026-12-18",
        "replyTimeoutSeconds": 120,
    }


def test_evening_against_moto_step_functions(farmers):
    with mock_aws():
        role = boto3.client("iam").create_role(
            RoleName="sfn",
            AssumeRolePolicyDocument=json.dumps({"Version": "2012-10-17", "Statement": []}),
        )["Role"]["Arn"]
        sfn = boto3.client("stepfunctions")
        arn = sfn.create_state_machine(name="night", definition=json.dumps(ASL), roleArn=role)[
            "stateMachineArn"
        ]
        out = fanout.run("evening", "2026-12-18", farmers, sfn, FakeLambda(), arn, "m")
        assert out["started"] == ["a", "b"]
        assert len(sfn.list_executions(stateMachineArn=arn)["executions"]) == 2


def test_morning_invokes_check_for_each_farmer(farmers):
    lam = FakeLambda()
    out = fanout.run("morning", "2026-12-18", farmers, FakeSfn(), lam, "arn:sm", "morning-fn")
    assert out["started"] == ["a", "b"]
    assert lam.calls == [
        {"farmerId": "a", "date": "2026-12-18"},
        {"farmerId": "b", "date": "2026-12-18"},
    ]


def test_handler_rejects_unknown_kind(lambda_context):
    with pytest.raises(ValueError):
        fanout.handler({"kind": "noon"}, lambda_context, store=object(), sfn=object(), lam=object())
