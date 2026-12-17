"""Fetch, evaluate, and freeze a Jan 2023 Haryana frost night replay to S3 (issue #16).

    python scripts/freeze_replay.py --date 2023-01-16 --profile paala
    python scripts/freeze_replay.py --date 2023-01-16 --write-local --no-s3
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from replay.builder import (  # noqa: E402
    DEFAULT_REPLAY_DATE,
    build_replay_night,
    load_seeded_villages,
    replay_key,
)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--date", default=DEFAULT_REPLAY_DATE)
    p.add_argument("--stage", default="dev")
    p.add_argument("--profile")
    p.add_argument("--bucket")
    p.add_argument("--write-local", action="store_true")
    p.add_argument("--no-s3", action="store_true")
    args = p.parse_args(argv)

    if args.profile:
        os.environ["AWS_PROFILE"] = args.profile

    villages = load_seeded_villages()
    replay = build_replay_night(villages, date_str=args.date)
    body = json.dumps(replay, ensure_ascii=False, indent=2)

    if args.write_local:
        out_path = ROOT / "backend" / "src" / "replay" / "frozen" / f"{args.date}.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(body + "\n", encoding="utf-8")
        print(f"wrote {out_path}")

    if not args.no_s3:
        bucket = args.bucket or os.environ.get("DATA_BUCKET", "")
        if not bucket:
            cfn = boto3.client("cloudformation", region_name="ap-south-1")
            stack = cfn.describe_stacks(StackName=f"paala-pehredaar-{args.stage}")["Stacks"][0]
            outputs = {o["OutputKey"]: o["OutputValue"] for o in stack.get("Outputs", [])}
            bucket = outputs["DataBucketName"]
        key = replay_key(args.date)
        boto3.client("s3", region_name="ap-south-1").put_object(
            Bucket=bucket,
            Key=key,
            Body=body.encode("utf-8"),
            ContentType="application/json",
        )
        print(f"uploaded s3://{bucket}/{key}")

    for v in replay["villages"]:
        print(
            f"  {v['villageId']:8s} -> {v['risk']:5s} "
            f"(minT={v['minTempC']}C, soilMin={v['soilMinC']}C, cloud={v['cloudMeanPct']}%)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
