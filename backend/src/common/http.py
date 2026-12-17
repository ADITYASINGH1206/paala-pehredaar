"""Small helpers for API Gateway HTTP API (payload v2) responses."""

from __future__ import annotations

import json
from typing import Any


def json_response(status: int, body: Any) -> dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": json.dumps(body, ensure_ascii=False, default=str),
    }
