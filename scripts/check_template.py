"""Translate infra/template.yaml with the SAM translator, offline.

Catches SAM errors (bad event shapes, unknown properties) without AWS
credentials or the SAM CLI. Used in CI next to cfn-lint.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import boto3
from cfnlint.decode import decode_str
from samtranslator.translator.transform import transform

os.environ.setdefault("AWS_DEFAULT_REGION", "ap-south-1")
TEMPLATE = Path(__file__).resolve().parents[1] / "infra" / "template.yaml"


class NoManagedPolicies:
    def load(self):
        return {}


def main() -> int:
    template, matches = decode_str(TEMPLATE.read_text())
    if matches:
        print(matches)
        return 1
    # Local paths are replaced by `sam package`; stand in an S3 URI for the offline check.
    template.setdefault("Globals", {}).setdefault("Function", {})["CodeUri"] = "s3://check/code.zip"
    for res in template["Resources"].values():
        if res.get("Type") == "AWS::Serverless::Function":
            res.get("Properties", {}).pop("CodeUri", None)
        if res.get("Type") == "AWS::Serverless::StateMachine":
            props = res.get("Properties", {})
            if "DefinitionUri" in props:
                props.pop("DefinitionUri")
                noop = {"Noop": {"Type": "Pass", "End": True}}
                props["Definition"] = {"StartAt": "Noop", "States": noop}
    params = {"PowertoolsLayerArn": "arn:aws:lambda:ap-south-1:017000801446:layer:x:1"}
    out = transform(template, params, NoManagedPolicies(), boto3.Session(region_name="ap-south-1"))
    kinds: dict[str, int] = {}
    for res in out["Resources"].values():
        kinds[res["Type"]] = kinds.get(res["Type"], 0) + 1
    for kind, n in sorted(kinds.items()):
        print(f"{n:3d}  {kind}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
