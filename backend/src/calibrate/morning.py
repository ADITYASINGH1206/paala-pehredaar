"""07:00 IST morning check for one farmer: "पाला दिखा?" (frost seen?).

PLACEHOLDER until #11. Contract:

  in:  {farmerId, date}   (date = the night being asked about, i.e. yesterday)
  does: sends the question with frost_yes / frost_no buttons; the webhook stores
        frostSeen on the Nights row; calibration then updates the village offset
  out: {asked: bool}
"""

from __future__ import annotations

from typing import Any

from common.obs import logger, tracer


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context) -> dict[str, Any]:
    logger.info("morning check (placeholder)", extra=event)
    return {"asked": False}
