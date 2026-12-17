"""GET /health - proves the stack is deployed and reports stage and version."""

from __future__ import annotations

from datetime import UTC, datetime

from aws_lambda_powertools import Logger, Tracer

from common import config
from common.http import json_response

logger = Logger()
tracer = Tracer()


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event, context):
    settings = config.load()
    return json_response(
        200,
        {
            "ok": True,
            "service": "paala-pehredaar",
            "stage": settings.stage,
            "version": config.VERSION,
            "time": datetime.now(UTC).isoformat(),
        },
    )
