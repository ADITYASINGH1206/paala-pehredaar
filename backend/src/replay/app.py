"""GET /replay/{date} API handler serving frozen historical replay JSON (issue #16)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import boto3
from botocore.exceptions import ClientError

from common import config
from common.http import json_response
from common.obs import logger, tracer
from replay.builder import DEFAULT_REPLAY_DATE, replay_key

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FROZEN_DIR = Path(__file__).resolve().parent / "frozen"


def load_replay(date_str: str, *, bucket: str = "", s3: Any = None) -> dict[str, Any] | None:
    """Load frozen replay JSON from S3 first, falling back to bundled frozen file."""
    if bucket and s3 is not None:
        try:
            obj = s3.get_object(Bucket=bucket, Key=replay_key(date_str))
            return json.loads(obj["Body"].read().decode("utf-8"))
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code not in ("NoSuchKey", "404", "NotFound"):
                logger.warning(
                    "failed reading replay from S3",
                    extra={"date": date_str, "error": str(exc)},
                )

    local_file = _FROZEN_DIR / f"{date_str}.json"
    if local_file.exists():
        return json.loads(local_file.read_text(encoding="utf-8"))
    return None


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context: Any, s3: Any = None) -> dict[str, Any]:
    path_params = event.get("pathParameters") or {}
    date_str = str(path_params.get("date") or DEFAULT_REPLAY_DATE).strip()
    if not _DATE_RE.match(date_str):
        return json_response(400, {"error": "invalid date format; expected YYYY-MM-DD"})

    bucket = config.load().data_bucket
    s3_client = s3 or (boto3.client("s3") if bucket else None)
    payload = load_replay(date_str, bucket=bucket, s3=s3_client)
    if payload is None:
        return json_response(404, {"error": f"replay not found for {date_str}"})

    return json_response(200, payload)
