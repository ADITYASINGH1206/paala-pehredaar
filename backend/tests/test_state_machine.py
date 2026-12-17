"""Structural checks on the frost-night ASL, so a broken edit fails CI, not a deploy."""

import json
from pathlib import Path

ASL = Path(__file__).resolve().parents[2] / "infra" / "statemachine" / "frost_night.asl.json"
SAFE_TO_RETRY_ON_ANYTHING = {
    "FetchForecast",
    "WordMessage",
    "SpeakMessage",
    "Escalate",
    "RecordNight",
}


def load():
    return json.loads(ASL.read_text())


def edges(state):
    out = []
    if "Next" in state:
        out.append(state["Next"])
    out += [c["Next"] for c in state.get("Choices", [])]
    if "Default" in state:
        out.append(state["Default"])
    out += [c["Next"] for c in state.get("Catch", [])]
    return out


def test_every_transition_points_at_a_real_state():
    asl = load()
    names = set(asl["States"])
    assert asl["StartAt"] in names
    for name, state in asl["States"].items():
        for target in edges(state):
            assert target in names, f"{name} -> {target}"


def test_every_state_is_reachable():
    asl = load()
    seen, todo = set(), [asl["StartAt"]]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        todo += edges(asl["States"][name])
    assert seen == set(asl["States"])


def test_wait_for_reply_has_timeout_and_escalates_on_it():
    s = load()["States"]["SendAndWait"]
    assert s["Resource"].endswith("lambda:invoke.waitForTaskToken")
    assert s["Parameters"]["Payload"]["taskToken.$"] == "$$.Task.Token"
    assert "TimeoutSecondsPath" in s or "TimeoutSeconds" in s
    timeout = [c for c in s["Catch"] if "States.Timeout" in c["ErrorEquals"]]
    assert timeout and timeout[0]["Next"] == "NoReply"
    assert load()["States"]["NoReply"]["Next"] == "Escalate"


def test_only_irrigated_skips_escalation():
    s = load()["States"]["WhatDidTheySay"]
    assert s["Choices"] == [
        {"Variable": "$.reply.answer", "StringEquals": "irrigated", "Next": "RecordNight"}
    ]
    assert s["Default"] == "Escalate"


def test_no_risk_goes_straight_to_record():
    s = load()["States"]["IsThereRisk"]
    assert s["Choices"][0]["StringEquals"] == "NONE"
    assert s["Choices"][0]["Next"] == "RecordNight"


def test_send_step_is_not_blindly_retried():
    # Retrying on States.ALL would send the farmer a second alert.
    retry = load()["States"]["SendAndWait"]["Retry"]
    assert all("States.ALL" not in r["ErrorEquals"] for r in retry)


def test_every_task_retries_and_every_lambda_task_has_a_catch_or_is_terminal():
    for name, state in load()["States"].items():
        if state["Type"] != "Task":
            continue
        assert state.get("Retry") or name == "RecordFailure", name
        if any("States.ALL" in r["ErrorEquals"] for r in state.get("Retry", [])):
            assert name in SAFE_TO_RETRY_ON_ANYTHING, name
        assert state.get("Catch") or state.get("End") or name == "RecordFailure", name
