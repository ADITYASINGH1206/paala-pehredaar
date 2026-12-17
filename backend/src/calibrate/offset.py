"""Village frost threshold calibration from 07:00 IST farmer replies (issue #11).

Rule (docs/ARCHITECTURE.md):
  - Majority 'frost_yes' on a night we called NONE/WATCH -> offsetC -= 0.5
  - Majority 'frost_no'  on a night we called FROST      -> offsetC += 0.5
  - Clamp offsetC to [-3.0, +3.0] C
  - Record an audit entry {date, from, to, delta, votesYes, votesNo, predictedRisk}
    in village.offsetHistory; skip if already calibrated for that date.
"""

from __future__ import annotations

from typing import Any

from common.obs import logger
from common.store import Store

STEP_C = 0.5
MIN_OFFSET_C = -3.0
MAX_OFFSET_C = 3.0


def clamp_offset(value: float) -> float:
    return max(MIN_OFFSET_C, min(MAX_OFFSET_C, round(value, 1)))


def calibrate_village(store: Store, village_id: str, date_str: str) -> dict[str, Any]:
    """Update a village's offsetC at most once per night based on majority frostSeen."""
    village = store.get_village(village_id)
    if not village:
        return {"villageId": village_id, "calibrated": False, "reason": "village_not_found"}

    history = village.get("offsetHistory") or []
    if any(entry.get("date") == date_str for entry in history):
        return {
            "villageId": village_id,
            "calibrated": False,
            "reason": "already_calibrated",
            "offsetC": float(village.get("offsetC", 0.0)),
        }

    village_nights = [
        n for n in store.nights_on(date_str) if n.get("villageId") == village_id
    ]
    answered = [n for n in village_nights if isinstance(n.get("frostSeen"), bool)]
    yes_votes = sum(1 for n in answered if n["frostSeen"] is True)
    no_votes = sum(1 for n in answered if n["frostSeen"] is False)

    if yes_votes == 0 and no_votes == 0:
        return {"villageId": village_id, "calibrated": False, "reason": "no_votes"}
    if yes_votes == no_votes:
        return {
            "villageId": village_id,
            "calibrated": False,
            "reason": "tie",
            "votesYes": yes_votes,
            "votesNo": no_votes,
        }

    frost_calls = sum(1 for n in village_nights if n.get("risk") == "FROST")
    non_frost_calls = sum(
        1 for n in village_nights if n.get("risk") in ("NONE", "WATCH")
    )
    predicted_frost = frost_calls >= non_frost_calls and frost_calls > 0
    predicted_label = "FROST" if predicted_frost else "NONE_OR_WATCH"

    delta = 0.0
    if yes_votes > no_votes and not predicted_frost:
        delta = -STEP_C
    elif no_votes > yes_votes and predicted_frost:
        delta = STEP_C

    current_offset = float(village.get("offsetC", 0.0))
    if delta == 0.0:
        return {
            "villageId": village_id,
            "calibrated": False,
            "reason": "matched_prediction",
            "offsetC": current_offset,
            "votesYes": yes_votes,
            "votesNo": no_votes,
        }

    new_offset = clamp_offset(current_offset + delta)
    if new_offset == current_offset:
        return {
            "villageId": village_id,
            "calibrated": False,
            "reason": "clamped",
            "offsetC": current_offset,
            "votesYes": yes_votes,
            "votesNo": no_votes,
        }

    change = {
        "date": date_str,
        "from": round(current_offset, 1),
        "to": new_offset,
        "delta": round(new_offset - current_offset, 1),
        "votesYes": yes_votes,
        "votesNo": no_votes,
        "predictedRisk": predicted_label,
    }
    store.set_village_offset(village_id, new_offset, change)
    logger.info("village offset calibrated", extra={"villageId": village_id, "change": change})
    return {"villageId": village_id, "calibrated": True, "change": change, "offsetC": new_offset}


def calibrate_date(store: Store, date_str: str) -> list[dict[str, Any]]:
    """Run calibration for every village that has recorded nights on date_str."""
    village_ids = sorted(
        {n["villageId"] for n in store.nights_on(date_str) if n.get("villageId")}
    )
    return [calibrate_village(store, vid, date_str) for vid in village_ids]
