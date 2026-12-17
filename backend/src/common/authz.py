"""Cedar authorization helper for escalation visibility and volunteer read APIs."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import cedarpy

from common.obs import logger

# Lives inside backend/src so `sam build` packages it with the Lambda code.
_POLICY_DIR = Path(__file__).resolve().parents[1] / "policies"


@lru_cache(maxsize=1)
def _load_policies() -> tuple[cedarpy.PolicySet, cedarpy.Schema]:
    policy_str = (_POLICY_DIR / "escalation.cedar").read_text(encoding="utf-8")
    schema_str = (_POLICY_DIR / "escalation.cedarschema").read_text(encoding="utf-8")
    return cedarpy.PolicySet.from_str(policy_str), cedarpy.Schema.from_str(schema_str)


def authorize_escalation(
    *,
    principal_id: str,
    principal_role: str,
    principal_village_id: str,
    action: str,
    farmer: dict[str, Any],
) -> bool:
    """Evaluate Cedar escalation policy and log every allow/deny decision."""
    policies, schema = _load_policies()
    farmer_id = farmer["farmerId"]
    village_id = farmer.get("villageId", "")
    neighbour_id = farmer.get("neighbourId") or ""

    principal = {"type": "Actor", "id": principal_id}
    resource = {"type": "FarmerData", "id": farmer_id}
    action_uid = {"type": "Action", "id": action}

    farmer_attrs: dict[str, Any] = {
        "villageId": village_id,
        "consentEscalation": bool(farmer.get("consentEscalation")),
    }
    if neighbour_id:
        farmer_attrs["assignedNeighbour"] = {"__entity": {"type": "Actor", "id": neighbour_id}}

    entities = [
        {
            "uid": principal,
            "attrs": {"role": principal_role, "villageId": principal_village_id},
            "parents": [],
        },
        {
            "uid": resource,
            "attrs": farmer_attrs,
            "parents": [],
        },
    ]

    result = cedarpy.is_authorized(
        request={"principal": principal, "action": action_uid, "resource": resource},
        policies=policies,
        entities=entities,
        schema=schema,
    )
    allowed = result.decision == cedarpy.Decision.Allow
    logger.info(
        "cedar_authz",
        extra={
            "decision": "ALLOW" if allowed else "DENY",
            "principal": f'Actor::"{principal_id}"',
            "role": principal_role,
            "action": f'Action::"{action}"',
            "resource": f'FarmerData::"{farmer_id}"',
            "reasons": list(result.diagnostics.reasons),
        },
    )
    return allowed
