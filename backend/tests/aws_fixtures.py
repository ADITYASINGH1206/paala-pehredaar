"""Create the stack's DynamoDB tables in moto, matching infra/template.yaml."""

from __future__ import annotations

import boto3

TABLES = {
    "paala-farmers": {
        "keys": [("farmerId", "HASH")],
        "attrs": {"farmerId": "S", "telegramChatId": "S", "villageId": "S"},
        "gsis": {"byChat": [("telegramChatId", "HASH")], "byVillage": [("villageId", "HASH")]},
    },
    "paala-villages": {"keys": [("villageId", "HASH")], "attrs": {"villageId": "S"}, "gsis": {}},
    "paala-nights": {
        "keys": [("farmerId", "HASH"), ("date", "RANGE")],
        "attrs": {"farmerId": "S", "date": "S"},
        "gsis": {"byDate": [("date", "HASH"), ("farmerId", "RANGE")]},
    },
    "paala-tokens": {"keys": [("tokenId", "HASH")], "attrs": {"tokenId": "S"}, "gsis": {}},
}


def create_tables(region: str = "ap-south-1"):
    ddb = boto3.resource("dynamodb", region_name=region)
    for name, spec in TABLES.items():
        kwargs = {
            "TableName": name,
            "BillingMode": "PAY_PER_REQUEST",
            "KeySchema": [{"AttributeName": a, "KeyType": t} for a, t in spec["keys"]],
            "AttributeDefinitions": [
                {"AttributeName": a, "AttributeType": t} for a, t in spec["attrs"].items()
            ],
        }
        if spec["gsis"]:
            kwargs["GlobalSecondaryIndexes"] = [
                {
                    "IndexName": idx,
                    "KeySchema": [{"AttributeName": a, "KeyType": t} for a, t in keys],
                    "Projection": {"ProjectionType": "ALL"},
                }
                for idx, keys in spec["gsis"].items()
            ]
        ddb.create_table(**kwargs)
    return ddb
