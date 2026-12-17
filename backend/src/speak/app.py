"""Voice step.

PLACEHOLDER until #13 (Polly hi-IN voice note to S3). Contract:

  in:  {message: {text}, farmer, date}
  out: {audioKey: "audio/<farmerId>/<date>.ogg" | null}

Returning null is allowed: the send step then sends text only.
"""

from __future__ import annotations

from typing import Any

from common.obs import logger, tracer


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context) -> dict[str, Any]:
    return {"audioKey": None}
