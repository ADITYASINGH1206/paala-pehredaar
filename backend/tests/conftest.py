import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault("AWS_DEFAULT_REGION", "ap-south-1")
os.environ.setdefault("AWS_REGION", "ap-south-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("POWERTOOLS_TRACE_DISABLED", "true")
os.environ.setdefault("POWERTOOLS_METRICS_NAMESPACE", "PaalaPehredaarTest")
os.environ.setdefault("POWERTOOLS_SERVICE_NAME", "paala-pehredaar")


class FakeContext:
    function_name = "test"
    memory_limit_in_mb = 128
    invoked_function_arn = "arn:aws:lambda:ap-south-1:123456789012:function:test"
    aws_request_id = "req-1"


import pytest  # noqa: E402


@pytest.fixture
def lambda_context():
    return FakeContext()


@pytest.fixture
def ddb():
    from moto import mock_aws

    from aws_fixtures import create_tables

    with mock_aws():
        yield create_tables()


@pytest.fixture
def store(ddb):
    from common.store import Store

    return Store(resource=ddb)
