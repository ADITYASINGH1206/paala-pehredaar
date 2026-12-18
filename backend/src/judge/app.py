"""Judge mode: run one real frost night on the deployed stack, from the browser.

POST /judge/runs                      start an execution for the judge farmer (cold demo night)
GET  /judge/runs/{name}               states entered so far, with what each step produced
POST /judge/runs/{name}/reply         answer for Balwinder ("irrigated" or "cant")

Nothing here is scripted. The page shows what Step Functions, Bedrock, Polly, Cedar
and DynamoDB actually returned. The judge farmer has no Telegram chat, so no real
phone is messaged, and it is inactive, so the nightly schedule never picks it up.
A global lock allows one run at a time, and runs time out after a short wait.
"""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import boto3
from botocore.exceptions import ClientError

from common.http import json_response
from common.obs import logger, tracer
from common.store import Store

IST = timezone(timedelta(hours=5, minutes=30))
FARMER_ID = "judge-balwinder"
LOCK_ID = "judge-lock"
LOCK_SECONDS = 40
REPLY_TIMEOUT = 60
PREFIX = "judge-"
TRACKED = [
    "LoadFarmer",
    "FetchForecast",
    "DecideRisk",
    "IsThereRisk",
    "WordMessage",
    "SpeakMessage",
    "SendAndWait",
    "NoReply",
    "WhatDidTheySay",
    "Escalate",
    "RecordNight",
    "RecordFailure",
]


def _today() -> str:
    return datetime.now(UTC).astimezone(IST).date().isoformat()


def _take_lock(store: Store, now: int) -> bool:
    try:
        store.tokens.put_item(
            Item={"tokenId": LOCK_ID, "expiresAt": now + LOCK_SECONDS, "kind": "lock"},
            ConditionExpression="attribute_not_exists(tokenId) OR expiresAt < :now",
            ExpressionAttributeValues={":now": now},
        )
        return True
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def start_run(store: Store, sfn: Any, state_machine_arn: str, now: int | None = None):
    now = int(now or time.time())
    if not _take_lock(store, now):
        return 429, {"error": "a judge run started less than 40 seconds ago; try again shortly"}
    date = _today()
    # Fresh night each run, so escalation dedupe does not hide the second run.
    store.put_night({"farmerId": FARMER_ID, "date": date, "status": "judge-reset"})
    name = f"{PREFIX}{date}-{now}"
    resp = sfn.start_execution(
        stateMachineArn=state_machine_arn,
        name=name,
        input=json.dumps(
            {"farmerId": FARMER_ID, "date": date, "replyTimeoutSeconds": REPLY_TIMEOUT}
        ),
    )
    logger.info("judge run started", extra={"execution": name})
    return 202, {
        "name": name,
        "executionArn": resp["executionArn"],
        "startedAt": datetime.fromtimestamp(now, UTC).isoformat(),
        "replyTimeoutSeconds": REPLY_TIMEOUT,
    }


def _summary(state: str, out: dict[str, Any], s3: Any, bucket: str) -> dict[str, Any]:
    """Pick out what each step produced, for display. Never the whole state."""
    if state == "LoadFarmer":
        v = (out.get("ctx") or {}).get("village") or {}
        return {"village": v.get("name") or v.get("villageId"), "offsetC": v.get("offsetC")}
    if state == "FetchForecast":
        f = (out.get("fetched") or {}).get("forecast") or {}
        temps = (f.get("hourly") or {}).get("temperature_2m") or []
        return {
            "source": f.get("source"),
            "issuedAt": f.get("issuedAt"),
            "gridDistanceKm": f.get("gridDistanceKm"),
            "hourlyTemps": temps[:12],
        }
    if state == "DecideRisk":
        d = out.get("decision") or {}
        facts = d.get("facts") or {}
        return {
            "risk": d.get("risk"),
            "reason": d.get("reason"),
            "minTempC": facts.get("minTempC"),
            "adjMinTempC": facts.get("adjMinTempC"),
            "hoursAtRisk": d.get("hoursAtRisk"),
        }
    if state == "WordMessage":
        m = out.get("message") or {}
        return {"text": m.get("text"), "usedTemplate": m.get("usedTemplate")}
    if state == "SpeakMessage":
        key = (out.get("audio") or {}).get("audioKey")
        url = None
        if key and bucket:
            url = s3.generate_presigned_url(
                "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=900
            )
        return {"audioKey": key, "audioUrl": url}
    if state in ("WhatDidTheySay", "NoReply"):
        r = out.get("reply") or {}
        return {"answer": r.get("answer"), "via": r.get("via"), "timedOut": "timeout" in out}
    if state == "Escalate":
        return out.get("escalation") or {}
    if state == "RecordNight":
        return {"recorded": (out.get("record") or {}).get("recorded")}
    return {}


def run_status(name: str, sfn: Any, s3: Any, state_machine_arn: str, bucket: str):
    if not name.startswith(PREFIX):
        return 404, {"error": "not a judge run"}
    exec_arn = state_machine_arn.replace(":stateMachine:", ":execution:") + f":{name}"
    try:
        desc = sfn.describe_execution(executionArn=exec_arn)
    except ClientError as exc:
        if exc.response["Error"]["Code"] in ("ExecutionDoesNotExist", "InvalidArn"):
            return 404, {"error": "run not found"}
        raise

    steps: dict[str, dict[str, Any]] = {}
    kwargs: dict[str, Any] = {"executionArn": exec_arn, "maxResults": 500}
    while True:
        page = sfn.get_execution_history(**kwargs)
        for ev in page.get("events", []):
            t = ev["type"]
            details = ev.get("stateEnteredEventDetails") or ev.get("stateExitedEventDetails")
            if not details or details.get("name") not in TRACKED:
                continue
            st = details["name"]
            at = (
                ev["timestamp"].isoformat()
                if hasattr(ev["timestamp"], "isoformat")
                else str(ev["timestamp"])
            )
            step = steps.setdefault(st, {"state": st})
            if t.endswith("StateEntered"):
                step["enteredAt"] = at
            elif t.endswith("StateExited"):
                step["exitedAt"] = at
                try:
                    out = json.loads(details.get("output") or "{}")
                except json.JSONDecodeError:
                    out = {}
                step["result"] = _summary(st, out, s3, bucket)
        token = page.get("nextToken")
        if not token:
            break
        kwargs["nextToken"] = token

    ordered = sorted(steps.values(), key=lambda s: s.get("enteredAt", ""))
    waiting = "SendAndWait" in steps and "exitedAt" not in steps["SendAndWait"]
    return 200, {
        "name": name,
        "executionArn": exec_arn,
        "status": desc["status"],
        "startedAt": desc["startDate"].isoformat()
        if hasattr(desc["startDate"], "isoformat")
        else str(desc["startDate"]),
        "waitingForReply": waiting and desc["status"] == "RUNNING",
        "steps": ordered,
        "consoleUrl": (
            f"https://console.aws.amazon.com/states/home?region={sfn.meta.region_name}"
            f"#/v2/executions/details/{exec_arn}"
        ),
    }


def reply(name: str, answer: str, store: Store, sfn: Any):
    if not name.startswith(PREFIX):
        return 404, {"error": "not a judge run"}
    if answer not in ("irrigated", "cant"):
        return 400, {"error": "answer must be irrigated or cant"}
    date = name[len(PREFIX) : len(PREFIX) + 10]
    tok = store.open_token_for(FARMER_ID, date, "evening")
    if not tok:
        return 409, {"error": "this run is not waiting for a reply"}
    claimed = store.claim_token(tok["tokenId"])
    if not claimed:
        return 409, {"error": "already answered"}
    sfn.send_task_success(
        taskToken=claimed["taskToken"], output=json.dumps({"answer": answer, "via": "judge"})
    )
    return 200, {"answer": answer, "tokenId": tok["tokenId"]}


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context: Any, store: Store | None = None, sfn=None, s3=None):
    store = store or Store()
    sfn = sfn or boto3.client("stepfunctions")
    s3 = s3 or boto3.client("s3")
    arn = os.environ["STATE_MACHINE_ARN"]
    bucket = os.environ.get("AUDIO_BUCKET", "")
    route = event.get("routeKey", "")
    name = (event.get("pathParameters") or {}).get("name", "")

    if route == "POST /judge/runs":
        status, body = start_run(store, sfn, arn)
    elif route == "GET /judge/runs/{name}":
        status, body = run_status(name, sfn, s3, arn, bucket)
    elif route == "POST /judge/runs/{name}/reply":
        try:
            answer = json.loads(event.get("body") or "{}").get("answer", "")
        except json.JSONDecodeError:
            answer = ""
        status, body = reply(name, answer, store, sfn)
    else:
        status, body = 404, {"error": "unknown route"}
    return json_response(status, body)
