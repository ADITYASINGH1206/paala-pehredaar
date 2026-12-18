"""Runtime settings read from Lambda environment variables.

Every Lambda imports settings from here so names stay consistent with
infra/template.yaml. Missing optional values fall back to safe defaults so
unit tests can run without a deployed stack.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

VERSION = "0.1.0"


@dataclass(frozen=True)
class Settings:
    stage: str
    region: str
    data_bucket: str
    audio_bucket: str
    farmers_table: str
    villages_table: str
    nights_table: str
    tokens_table: str
    state_machine_arn: str
    bedrock_model_id: str
    guardrail_id: str
    guardrail_version: str
    telegram_token_param: str
    telegram_webhook_secret_param: str


def load() -> Settings:
    env = os.environ.get
    return Settings(
        stage=env("STAGE", "dev"),
        region=env("AWS_REGION", "ap-southeast-2"),
        data_bucket=env("DATA_BUCKET", ""),
        audio_bucket=env("AUDIO_BUCKET", ""),
        farmers_table=env("FARMERS_TABLE", "paala-farmers"),
        villages_table=env("VILLAGES_TABLE", "paala-villages"),
        nights_table=env("NIGHTS_TABLE", "paala-nights"),
        tokens_table=env("TOKENS_TABLE", "paala-tokens"),
        state_machine_arn=env("STATE_MACHINE_ARN", ""),
        bedrock_model_id=env("BEDROCK_MODEL_ID", "apac.amazon.nova-lite-v1:0"),
        guardrail_id=env("GUARDRAIL_ID", ""),
        guardrail_version=env("GUARDRAIL_VERSION", "DRAFT"),
        telegram_token_param=env("TELEGRAM_TOKEN_PARAM", "/paala/telegram/token"),
        telegram_webhook_secret_param=env(
            "TELEGRAM_WEBHOOK_SECRET_PARAM", "/paala/telegram/webhook-secret"
        ),
    )
