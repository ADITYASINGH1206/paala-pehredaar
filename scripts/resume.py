"""Answer a waiting frost-night execution by hand (dev and demo rehearsals).

    python scripts/resume.py --farmer demo-balwinder --date 2026-12-18 --answer cant
    python scripts/resume.py --token-id AbC123xyz --answer irrigated

This is what the Telegram webhook does when a farmer taps a button.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

ANSWERS = ("irrigated", "cant", "frost_yes", "frost_no")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--stage", default="dev")
    p.add_argument("--profile")
    p.add_argument("--farmer")
    p.add_argument("--date")
    p.add_argument("--kind", default="evening")
    p.add_argument("--token-id")
    p.add_argument("--answer", choices=ANSWERS, required=True)
    args = p.parse_args(argv)
    if args.profile:
        os.environ["AWS_PROFILE"] = args.profile
    os.environ.setdefault("TOKENS_TABLE", f"paala-{args.stage}-tokens")

    import boto3

    from common.store import Store

    store = Store()
    token_id = args.token_id
    if not token_id:
        if not (args.farmer and args.date):
            p.error("give --token-id, or --farmer and --date")
        open_token = store.open_token_for(args.farmer, args.date, args.kind)
        if not open_token:
            print("no open token: the execution is not waiting, or it was already answered")
            return 1
        token_id = open_token["tokenId"]
    claimed = store.claim_token(token_id)
    if not claimed:
        print("token already used or unknown")
        return 1
    boto3.client("stepfunctions").send_task_success(
        taskToken=claimed["taskToken"],
        output=json.dumps({"answer": args.answer, "via": "script"}),
    )
    print(f"resumed {claimed['farmerId']} {claimed['date']} with {args.answer}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
