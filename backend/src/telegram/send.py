"""Send-and-wait step (invoked with .waitForTaskToken).

PLACEHOLDER for the Telegram half until #12. It already does the part the
state machine depends on: it stores the task token behind a short tokenId so
the webhook (or scripts/resume.py in dev) can resume the execution.

  in:  {taskToken, kind: "evening"|"morning", farmer, date, decision, message, audio}
  out: {tokenId}   (the execution itself waits for SendTaskSuccess)

Resuming: SendTaskSuccess(taskToken, output={"answer": "irrigated"|"cant", "via": ...})
"""

from __future__ import annotations

from typing import Any

from common.obs import logger, tracer
from common.store import Store


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context, store: Store | None = None) -> dict[str, Any]:
    store = store or Store()
    farmer = event["farmer"]
    token_id = store.save_token(
        event["taskToken"], farmer["farmerId"], event["date"], event["kind"]
    )
    logger.info(
        "waiting for reply",
        extra={
            "farmerId": farmer["farmerId"],
            "tokenId": token_id,
            "text": event["message"]["text"],
        },
    )
    return {"tokenId": token_id}
