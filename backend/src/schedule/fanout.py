"""EventBridge Scheduler target: start tonight's work for every active farmer.

  {"kind": "evening"}  17:30 IST -> one frost-night execution per farmer, for today
  {"kind": "morning"}  07:00 IST -> one morning check per farmer, for last night

Execution names are `<farmerId>-<date>-evening`, so a second run (a scheduler
retry, or `scripts/run_now.py`) never starts a duplicate: Step Functions
rejects a repeated name and we count it as already started.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Any

import boto3
from aws_lambda_powertools.metrics import MetricUnit

from common import config
from common.obs import logger, metrics, tracer
from common.store import Store

IST = timezone(timedelta(hours=5, minutes=30))


def night_date(kind: str, now: datetime | None = None) -> str:
    """The date a night is filed under: today for the evening, yesterday for the morning check."""
    now = (now or datetime.now(IST)).astimezone(IST)
    day = now.date() if kind == "evening" else (now - timedelta(days=1)).date()
    return day.isoformat()


def execution_name(farmer_id: str, date: str, kind: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_-]", "-", f"{farmer_id}-{date}-{kind}")
    return name[:80]


def run(
    kind: str,
    date: str,
    store: Store,
    sfn,
    lam,
    state_machine_arn: str,
    morning_function: str,
    only: list[str] | None = None,
    reply_timeout: int | None = None,
) -> dict[str, Any]:
    farmers = store.all_farmers()
    if only:
        farmers = [f for f in farmers if f["farmerId"] in only]
    started, skipped = [], []
    for farmer in farmers:
        fid = farmer["farmerId"]
        if kind == "evening":
            payload: dict[str, Any] = {"farmerId": fid, "date": date}
            if reply_timeout:
                payload["replyTimeoutSeconds"] = reply_timeout
            try:
                sfn.start_execution(
                    stateMachineArn=state_machine_arn,
                    name=execution_name(fid, date, kind),
                    input=json.dumps(payload),
                )
                started.append(fid)
            except sfn.exceptions.ExecutionAlreadyExists:
                skipped.append(fid)
        else:
            lam.invoke(
                FunctionName=morning_function,
                InvocationType="Event",
                Payload=json.dumps({"farmerId": fid, "date": date}).encode(),
            )
            started.append(fid)
    return {"kind": kind, "date": date, "started": started, "alreadyStarted": skipped}


@logger.inject_lambda_context
@tracer.capture_lambda_handler
@metrics.log_metrics
def handler(event: dict[str, Any], context, store: Store | None = None, sfn=None, lam=None):
    settings = config.load()
    kind = event.get("kind", "evening")
    if kind not in ("evening", "morning"):
        raise ValueError(f"unknown kind {kind}")
    date = event.get("date") or night_date(kind)
    result = run(
        kind,
        date,
        store or Store(settings),
        sfn or boto3.client("stepfunctions"),
        lam or boto3.client("lambda"),
        settings.state_machine_arn,
        os.environ.get("MORNING_FUNCTION", ""),
        only=event.get("farmerIds"),
        reply_timeout=event.get("replyTimeoutSeconds"),
    )
    metrics.add_metric(
        name="EveningRunsStarted" if kind == "evening" else "MorningChecksStarted",
        unit=MetricUnit.Count,
        value=len(result["started"]),
    )
    logger.info("fan-out done", extra=result)
    return result
