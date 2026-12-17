#!/usr/bin/env python3
"""Small CLI demo for the video: Cedar ALLOW vs DENY on escalation visibility."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from common.authz import authorize_escalation  # noqa: E402

FARMER = {
    "farmerId": "balwinder",
    "villageId": "hisar",
    "neighbourId": "gurpreet",
    "consentEscalation": True,
}

CASES = [
    ("gurpreet", "neighbour", "hisar", "ViewTonightsAlert"),
    ("gurpreet", "neighbour", "hisar", "ViewFarmerHistory"),
    ("gurpreet", "neighbour", "hisar", "ViewExactLocation"),
    ("kvk-hisar", "kvk", "hisar", "AcknowledgeEscalation"),
    ("kvk-karnal", "kvk", "karnal", "ViewTonightsAlert"),
]

if __name__ == "__main__":
    for pid, role, village, action in CASES:
        ok = authorize_escalation(
            principal_id=pid,
            principal_role=role,
            principal_village_id=village,
            action=action,
            farmer=FARMER,
        )
        print(f"{'ALLOW' if ok else 'DENY ':5s} | {role:9s} {pid:10s} ({village:6s}) -> {action}")
