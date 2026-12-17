"""Unit tests for Open-Meteo forecast fetch and S3 cache (issue #9)."""

from __future__ import annotations

import io
import json
import urllib.error
from datetime import UTC, datetime, timedelta

import boto3
import pytest
from moto import mock_aws

from fetch import app as fetch

FARMER = {"farmerId": "demo-balwinder", "lat": 29.16, "lon": 75.73}
DATE = "2026-12-17"


def _recorded_open_meteo_response() -> dict:
    """Recorded Open-Meteo 48-hour forecast fixture for Hisar (2026-12-17..18)."""
    times = [f"2026-12-17T{h:02d}:00" for h in range(24)] + [
        f"2026-12-18T{h:02d}:00" for h in range(24)
    ]
    temps = [15.0] * 22 + [6.5, 5.2, 4.1, 3.0, 2.2, 1.7, 1.4, 1.1, 1.5] + [12.0] * 17
    dew_points = [round(t - 1.5, 1) for t in temps]
    rh = [80] * 22 + [82, 84, 86, 88, 90, 92, 93, 94, 91] + [60] * 17
    clouds = [20] * 22 + [5, 5, 0, 0, 5, 5, 10, 10, 5] + [30] * 17
    winds = [2.5] * 22 + [1.4, 1.2, 1.0, 0.9, 0.8, 0.8, 1.0, 1.1, 1.3] + [2.2] * 17
    soils = [14.0] * 22 + [5.0, 3.8, 2.8, 1.9, 1.1, 0.6, 0.3, 0.1, 0.6] + [11.0] * 17
    return {
        "latitude": 29.13884,
        "longitude": 75.724144,
        "utc_offset_seconds": 19800,
        "timezone": "Asia/Kolkata",
        "hourly": {
            "time": times,
            "temperature_2m": temps,
            "dew_point_2m": dew_points,
            "relative_humidity_2m": rh,
            "cloud_cover": clouds,
            "wind_speed_10m": winds,
            "soil_temperature_0cm": soils,
        },
    }


def test_build_open_meteo_url_includes_required_params():
    url = fetch.build_open_meteo_url(29.16, 75.73, DATE)
    assert "latitude=29.16" in url
    assert "longitude=75.73" in url
    assert "wind_speed_unit=ms" in url
    assert "timezone=Asia%2FKolkata" in url
    assert "start_date=2026-12-17" in url
    assert "end_date=2026-12-18" in url
    for field in (
        "temperature_2m",
        "dew_point_2m",
        "relative_humidity_2m",
        "cloud_cover",
        "wind_speed_10m",
        "soil_temperature_0cm",
    ):
        assert field in url


def test_extract_night_forecast_slices_22_to_06_and_computes_grid_distance():
    raw = _recorded_open_meteo_response()
    out = fetch.extract_night_forecast(
        raw,
        date_str=DATE,
        farm_lat=29.16,
        farm_lon=75.73,
        issued_at="2026-12-17T14:00:00+05:30",
        source="open-meteo",
    )
    assert out["source"] == "open-meteo"
    assert out["issuedAt"] == "2026-12-17T14:00:00+05:30"
    assert out["gridLat"] == 29.1388
    assert out["gridLon"] == 75.7241
    assert out["gridDistanceKm"] == 2.4
    assert out["hourly"]["time"] == [
        "2026-12-17T22:00",
        "2026-12-17T23:00",
        "2026-12-18T00:00",
        "2026-12-18T01:00",
        "2026-12-18T02:00",
        "2026-12-18T03:00",
        "2026-12-18T04:00",
        "2026-12-18T05:00",
        "2026-12-18T06:00",
    ]
    assert min(out["hourly"]["temperature_2m"]) == 1.1
    assert len(out["hourly"]["relative_humidity_2m"]) == 9


def test_extract_night_forecast_raises_when_night_hours_missing():
    raw = {"latitude": 29.15, "longitude": 75.72, "hourly": {"time": [], "temperature_2m": []}}
    with pytest.raises(ValueError, match="no night hours"):
        fetch.extract_night_forecast(
            raw,
            date_str=DATE,
            farm_lat=29.16,
            farm_lon=75.73,
            issued_at="2026-12-17T14:00:00+05:30",
            source="open-meteo",
        )


def test_cache_miss_fetches_live_and_writes_s3():
    raw = _recorded_open_meteo_response()
    calls = []

    def fake_get(url: str, timeout: float) -> dict:
        calls.append((url, timeout))
        return raw

    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="data-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        now = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
        out = fetch.fetch_forecast(
            FARMER, DATE, s3=s3, bucket="data-bucket", http_get=fake_get, now=now
        )
        assert out["source"] == "open-meteo"
        assert out["issuedAt"] == "2026-12-17T17:30:00+05:30"
        assert len(calls) == 1

        cached = s3.get_object(Bucket="data-bucket", Key="forecast/2026-12-17/29.16_75.73.json")
        assert json.loads(cached["Body"].read())["latitude"] == 29.13884


def test_fresh_s3_cache_hit_skips_http_within_3_hours():
    raw = _recorded_open_meteo_response()
    calls = []

    def fake_get(url: str, timeout: float) -> dict:
        calls.append(url)
        return raw

    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="data-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        key = fetch.cache_key(DATE, 29.16, 75.73)
        s3.put_object(Bucket="data-bucket", Key=key, Body=json.dumps(raw).encode("utf-8"))
        # Read immediately (age ~0s <= 3h)
        out = fetch.fetch_forecast(
            FARMER,
            DATE,
            s3=s3,
            bucket="data-bucket",
            http_get=fake_get,
        )
        assert out["source"] == "open-meteo-cache"
        assert calls == []


def test_stale_cache_refreshes_from_open_meteo_and_falls_back_on_error():
    raw = _recorded_open_meteo_response()
    key = fetch.cache_key(DATE, 29.16, 75.73)

    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="data-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        s3.put_object(Bucket="data-bucket", Key=key, Body=json.dumps(raw).encode("utf-8"))
        last_mod = s3.head_object(Bucket="data-bucket", Key=key)["LastModified"]

        # Pretend 4 hours have passed (> 3h TTL), and Open-Meteo is down
        later = last_mod + timedelta(hours=4)

        def failing_get(url: str, timeout: float) -> dict:
            raise urllib.error.URLError("timeout")

        out = fetch.fetch_forecast(
            FARMER,
            DATE,
            s3=s3,
            bucket="data-bucket",
            http_get=failing_get,
            sleep=lambda _: None,
            now=later,
        )
        assert out["source"] == "open-meteo-cache"
        assert out["gridDistanceKm"] == 2.4

        # Now Open-Meteo recovers -> stale cache is refreshed
        calls = []

        def working_get(url: str, timeout: float) -> dict:
            calls.append(url)
            return raw

        refreshed = fetch.fetch_forecast(
            FARMER,
            DATE,
            s3=s3,
            bucket="data-bucket",
            http_get=working_get,
            now=later,
        )
        assert refreshed["source"] == "open-meteo"
        assert len(calls) == 1


def test_retries_transient_http_errors_and_fails_fast_on_400():
    raw = _recorded_open_meteo_response()
    attempts = 0
    sleeps = []

    def flaky_get(url: str, timeout: float) -> dict:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise urllib.error.HTTPError(url, 503, "Service Unavailable", {}, io.BytesIO(b""))
        return raw

    out = fetch.fetch_open_meteo(
        29.16, 75.73, DATE, http_get=flaky_get, sleep=sleeps.append
    )
    assert out["latitude"] == 29.13884
    assert attempts == 3
    assert sleeps == [0.5, 1.0]

    bad_attempts = 0

    def bad_request(url: str, timeout: float) -> dict:
        nonlocal bad_attempts
        bad_attempts += 1
        raise urllib.error.HTTPError(url, 400, "Bad Request", {}, io.BytesIO(b""))

    with pytest.raises(urllib.error.HTTPError):
        fetch.fetch_open_meteo(29.16, 75.73, DATE, http_get=bad_request, sleep=lambda _: None)
    assert bad_attempts == 1


def test_handler_uses_data_bucket_and_returns_contract(lambda_context, monkeypatch):
    raw = _recorded_open_meteo_response()
    with mock_aws():
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="test-data-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        monkeypatch.setenv("DATA_BUCKET", "test-data-bucket")
        monkeypatch.delenv("DEMO_NIGHT", raising=False)

        out = fetch.handler(
            {"farmer": FARMER, "date": DATE},
            lambda_context,
            s3=s3,
            http_get=lambda url, timeout: raw,
        )
        assert out["source"] == "open-meteo"
        assert len(out["hourly"]["time"]) == 9
