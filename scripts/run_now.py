"""Start tonight's run (or the morning check) now, instead of waiting for the schedule.

    python scripts/run_now.py --kind evening --profile paala
    python scripts/run_now.py --kind evening --farmer demo-balwinder --timeout 120
    python scripts/run_now.py --kind morning --date 2026-12-18

Safe to repeat: farmers already started tonight are skipped.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import boto3


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--stage", default="dev")
    p.add_argument("--profile")
    p.add_argument("--kind", choices=["evening", "morning"], default="evening")
    p.add_argument("--date", help="YYYY-MM-DD; defaults to tonight (or last night for morning)")
    p.add_argument("--farmer", action="append", help="limit to these farmerIds")
    p.add_argument("--timeout", type=int, help="reply timeout in seconds (demo rehearsals)")
    args = p.parse_args(argv)
    if args.profile:
        os.environ["AWS_PROFILE"] = args.profile

    session = boto3.Session(region_name="ap-southeast-2")
    stack = f"paala-pehredaar-{args.stage}"
    outputs = session.client("cloudformation").describe_stacks(StackName=stack)["Stacks"][0]
    fn = next(
        o["OutputValue"] for o in outputs["Outputs"] if o["OutputKey"] == "FanoutFunctionName"
    )

    event: dict = {"kind": args.kind}
    if args.date:
        event["date"] = args.date
    if args.farmer:
        event["farmerIds"] = args.farmer
    if args.timeout:
        event["replyTimeoutSeconds"] = args.timeout
    resp = session.client("lambda").invoke(FunctionName=fn, Payload=json.dumps(event).encode())
    print(json.dumps(json.loads(resp["Payload"].read()), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
