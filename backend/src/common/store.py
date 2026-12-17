"""DynamoDB access for farmers, villages, nights and task tokens.

Schema (see docs/ARCHITECTURE.md):
  farmers   PK farmerId            GSIs byChat (telegramChatId), byVillage (villageId)
  villages  PK villageId
  nights    PK farmerId, SK date   GSI byDate (date, farmerId)
  tokens    PK tokenId             TTL expiresAt

Telegram callback_data is limited to 64 bytes and a Step Functions task token
is far longer, so buttons carry a short tokenId and the real taskToken lives
in the tokens table.
"""

from __future__ import annotations

import secrets
import time
from decimal import Decimal
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key

from common import config


def _to_dynamo(value: Any) -> Any:
    """DynamoDB rejects float; store numbers as Decimal."""
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: _to_dynamo(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [_to_dynamo(v) for v in value]
    return value


def _from_dynamo(value: Any) -> Any:
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {k: _from_dynamo(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_dynamo(v) for v in value]
    return value


class Store:
    def __init__(self, settings: config.Settings | None = None, resource=None):
        self.settings = settings or config.load()
        ddb = resource or boto3.resource("dynamodb", region_name=self.settings.region)
        self.farmers = ddb.Table(self.settings.farmers_table)
        self.villages = ddb.Table(self.settings.villages_table)
        self.nights = ddb.Table(self.settings.nights_table)
        self.tokens = ddb.Table(self.settings.tokens_table)

    # ----- farmers -----
    def put_farmer(self, farmer: dict[str, Any]) -> None:
        self.farmers.put_item(Item=_to_dynamo(farmer))

    def get_farmer(self, farmer_id: str) -> dict[str, Any] | None:
        item = self.farmers.get_item(Key={"farmerId": farmer_id}).get("Item")
        return _from_dynamo(item) if item else None

    def farmer_by_chat(self, chat_id: str) -> dict[str, Any] | None:
        resp = self.farmers.query(
            IndexName="byChat", KeyConditionExpression=Key("telegramChatId").eq(str(chat_id))
        )
        items = resp.get("Items", [])
        return _from_dynamo(items[0]) if items else None

    def farmers_in_village(self, village_id: str) -> list[dict[str, Any]]:
        resp = self.farmers.query(
            IndexName="byVillage", KeyConditionExpression=Key("villageId").eq(village_id)
        )
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def all_farmers(self, active_only: bool = True) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        kwargs: dict[str, Any] = {}
        while True:
            resp = self.farmers.scan(**kwargs)
            items.extend(_from_dynamo(i) for i in resp.get("Items", []))
            if "LastEvaluatedKey" not in resp:
                break
            kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
        if active_only:
            items = [f for f in items if f.get("active", True)]
        return sorted(items, key=lambda f: f["farmerId"])

    # ----- villages -----
    def put_village(self, village: dict[str, Any]) -> None:
        self.villages.put_item(Item=_to_dynamo(village))

    def get_village(self, village_id: str) -> dict[str, Any] | None:
        item = self.villages.get_item(Key={"villageId": village_id}).get("Item")
        return _from_dynamo(item) if item else None

    def all_villages(self) -> list[dict[str, Any]]:
        resp = self.villages.scan()
        return sorted(
            (_from_dynamo(i) for i in resp.get("Items", [])), key=lambda v: v["villageId"]
        )

    def set_village_offset(self, village_id: str, offset_c: float, change: dict[str, Any]) -> None:
        """Update the calibration offset and append the evidence to its history."""
        self.villages.update_item(
            Key={"villageId": village_id},
            UpdateExpression=(
                "SET offsetC = :o, lastUpdated = :t, "
                "offsetHistory = list_append(if_not_exists(offsetHistory, :empty), :c)"
            ),
            ExpressionAttributeValues=_to_dynamo(
                {":o": offset_c, ":t": change.get("date", ""), ":c": [change], ":empty": []}
            ),
        )

    # ----- nights -----
    def put_night(self, night: dict[str, Any]) -> None:
        self.nights.put_item(Item=_to_dynamo(night))

    def update_night(self, farmer_id: str, date: str, fields: dict[str, Any]) -> None:
        fields = {k: v for k, v in fields.items() if v is not None}
        if not fields:
            return
        names = {f"#{i}": k for i, k in enumerate(fields)}
        values = {f":{i}": v for i, v in enumerate(fields.values())}
        expr = "SET " + ", ".join(f"#{i} = :{i}" for i in range(len(fields)))
        self.nights.update_item(
            Key={"farmerId": farmer_id, "date": date},
            UpdateExpression=expr,
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=_to_dynamo(values),
        )

    def get_night(self, farmer_id: str, date: str) -> dict[str, Any] | None:
        item = self.nights.get_item(Key={"farmerId": farmer_id, "date": date}).get("Item")
        return _from_dynamo(item) if item else None

    def nights_on(self, date: str) -> list[dict[str, Any]]:
        resp = self.nights.query(IndexName="byDate", KeyConditionExpression=Key("date").eq(date))
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    # ----- task tokens -----
    def save_token(
        self, task_token: str, farmer_id: str, date: str, kind: str, ttl_seconds: int = 6 * 3600
    ) -> str:
        """Store a Step Functions task token; return a short id safe for callback_data."""
        token_id = secrets.token_urlsafe(9)  # 12 chars
        self.tokens.put_item(
            Item={
                "tokenId": token_id,
                "taskToken": task_token,
                "farmerId": farmer_id,
                "date": date,
                "kind": kind,
                "used": False,
                "expiresAt": int(time.time()) + ttl_seconds,
            }
        )
        return token_id

    def claim_token(self, token_id: str) -> dict[str, Any] | None:
        """Mark a token used exactly once. Returns it, or None if missing or already used.

        Telegram retries webhooks and farmers double-tap, so the first claim wins.
        """
        try:
            resp = self.tokens.update_item(
                Key={"tokenId": token_id},
                UpdateExpression="SET used = :t",
                ConditionExpression="attribute_exists(tokenId) AND used = :f",
                ExpressionAttributeValues={":t": True, ":f": False},
                ReturnValues="ALL_NEW",
            )
        except self.tokens.meta.client.exceptions.ConditionalCheckFailedException:
            return None
        return _from_dynamo(resp["Attributes"])

    def open_token_for(self, farmer_id: str, date: str, kind: str) -> dict[str, Any] | None:
        """Find the farmer's unused token for a night (for voice or typed replies)."""
        resp = self.tokens.scan(
            FilterExpression="farmerId = :f AND #d = :d AND kind = :k AND used = :u",
            ExpressionAttributeNames={"#d": "date"},
            ExpressionAttributeValues={":f": farmer_id, ":d": date, ":k": kind, ":u": False},
        )
        items = resp.get("Items", [])
        return _from_dynamo(items[0]) if items else None
