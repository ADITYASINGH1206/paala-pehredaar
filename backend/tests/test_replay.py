"""Tests for Jan 2023 historical frost-night replay freeze & GET /replay/{date} (issue #16)."""

from __future__ import annotations

import json
from pathlib import Path

import boto3
from moto import mock_aws

from replay import app as replay_app
from replay.builder import DEFAULT_REPLAY_DATE, build_replay_night, load_seeded_villages, replay_key

FROZEN_PATH = (
    Path(__file__).resolve().parents[1] / "src" / "replay" / "frozen" / "2023-01-16.json"
)


def _historical_fixture(min_temp: float = 1.8, soil_min: float = -2.0) -> dict:
    times = [f"2023-01-16T{h:02d}:00" for h in range(24)] + [
        f"2023-01-17T{h:02d}:00" for h in range(24)
    ]
    temps = [10.0] * 22 + [5.4, 4.7, 4.3, 3.7, 3.1, 2.8, 2.7, 2.4, min_temp] + [12.0] * 17
    soils = [8.0] * 22 + [3.3, 1.1, 0.4, -0.3, -0.8, -1.3, -1.6, -1.6, soil_min] + [10.0] * 17
    return {
        "latitude": 29.15,
        "longitude": 75.72,
        "hourly": {
            "time": times,
            "temperature_2m": temps,
            "dew_point_2m": [round(t - 1.5, 1) for t in temps],
            "relative_humidity_2m": [85] * 48,
            "cloud_cover": [0] * 48,
            "wind_speed_10m": [2.2] * 48,
            "soil_temperature_0cm": soils,
        },
    }


def test_frozen_jan_2023_replay_marks_reported_hisar_villages_as_frost():
    data = json.loads(FROZEN_PATH.read_text(encoding="utf-8"))
    assert data["date"] == "2023-01-16"
    assert len(data["sources"]) >= 2
    assert len(data["events"]) >= 6

    villages = {v["villageId"]: v for v in data["villages"]}
    assert set(villages) == {"hisar", "hansi", "barwala", "adampur", "agroha", "uklana"}
    for vid, v in villages.items():
        assert v["risk"] == "FROST", f"{vid} expected FROST, got {v['risk']}"
        assert len(v["hourly"]["time"]) == 9
        assert v["hoursAtRisk"]


def test_build_replay_night_evaluates_seeded_villages_with_mocked_api():
    villages = load_seeded_villages()[:2]
    calls = []

    def fake_get(url: str, timeout: float) -> dict:
        calls.append(url)
        assert "historical-forecast-api.open-meteo.com" in url
        assert "start_date=2023-01-16" in url
        return _historical_fixture()

    out = build_replay_night(villages, date_str=DEFAULT_REPLAY_DATE, http_get=fake_get)
    assert len(calls) == 2
    assert out["date"] == "2023-01-16"
    assert all(v["risk"] == "FROST" for v in out["villages"])


def test_get_replay_endpoint_prefers_s3_then_falls_back_to_bundled(lambda_context, monkeypatch):
    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="data-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        monkeypatch.setenv("DATA_BUCKET", "data-bucket")

        # Bundled fallback works before S3 upload
        resp = replay_app.handler(
            {"pathParameters": {"date": "2023-01-16"}}, lambda_context, s3=s3
        )
        assert resp["statusCode"] == 200
        assert json.loads(resp["body"])["date"] == "2023-01-16"

        # S3 object takes precedence when present
        custom = {"date": "2023-01-16", "sourceNoteEn": "from-s3", "villages": [], "events": []}
        s3.put_object(
            Bucket="data-bucket",
            Key=replay_key("2023-01-16"),
            Body=json.dumps(custom).encode("utf-8"),
        )
        resp_s3 = replay_app.handler(
            {"pathParameters": {"date": "2023-01-16"}}, lambda_context, s3=s3
        )
        assert resp_s3["statusCode"] == 200
        assert json.loads(resp_s3["body"])["sourceNoteEn"] == "from-s3"

        # Validation & 404
        bad = replay_app.handler({"pathParameters": {"date": "bad-date"}}, lambda_context, s3=s3)
        assert bad["statusCode"] == 400
        missing = replay_app.handler(
            {"pathParameters": {"date": "2023-01-10"}}, lambda_context, s3=s3
        )
        assert missing["statusCode"] == 404
