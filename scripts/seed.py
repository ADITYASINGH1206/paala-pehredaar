"""Load seed villages and demo farmers into DynamoDB (idempotent).

    python scripts/seed.py --stage dev [--profile paala] [--reset-offsets]

Re-running never creates duplicates, and never overwrites a village's learned
calibration offset unless --reset-offsets is passed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", default="dev")
    parser.add_argument("--profile")
    parser.add_argument("--reset-offsets", action="store_true")
    args = parser.parse_args(argv)

    if args.profile:
        os.environ["AWS_PROFILE"] = args.profile
    for name in ("farmers", "villages", "nights", "tokens"):
        os.environ.setdefault(f"{name.upper()}_TABLE", f"paala-{args.stage}-{name}")

    from common.store import Store  # after env is set

    store = Store()
    villages = json.loads((ROOT / "backend/seed/villages.json").read_text())
    farmers = json.loads((ROOT / "backend/seed/farmers.json").read_text())

    for v in villages:
        existing = store.get_village(v["villageId"])
        if existing and not args.reset_offsets:
            v = {**v, "offsetC": existing.get("offsetC", 0.0)}
            v["offsetHistory"] = existing.get("offsetHistory", [])
        store.put_village(v)
    for f in farmers:
        store.put_farmer(f)

    print(
        f"seeded {len(villages)} villages and {len(farmers)} demo farmers into stage {args.stage}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
