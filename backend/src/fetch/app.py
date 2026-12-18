"""Forecast fetch step: Open-Meteo hourly night forecast with S3 cache (issue #9).

Implements the FetchForecast contract in docs/CONTRACTS.md:

  in:  {farmer: {lat, lon, ...}, date: "YYYY-MM-DD"}
  out: {source, issuedAt, gridLat, gridLon, gridDistanceKm,
        hourly: {time: [...], temperature_2m: [...], dew_point_2m: [...],
                 relative_humidity_2m: [...], cloud_cover: [...],
                 wind_speed_10m: [...], soil_temperature_0cm: [...]}}

Caches the raw Open-Meteo response at `forecast/<date>/<lat>_<lon>.json` in S3
and reuses it for up to 3 hours. Retries transient Open-Meteo failures and
falls back to any cached S3 forecast (even stale) when Open-Meteo is down.

Set DEMO_NIGHT=cold or DEMO_NIGHT=mild for deterministic offline rehearsals.
"""

from __future__ import annotations

import json
import math
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone
from datetime import date as date_type
from typing import Any

import boto3
from botocore.exceptions import ClientError

from common import config
from common.obs import logger, tracer

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
IST = timezone(timedelta(hours=5, minutes=30))
CACHE_TTL = timedelta(hours=3)
DEFAULT_TIMEOUT_SECONDS = 5.0
DEFAULT_MAX_ATTEMPTS = 3

HOURLY_VARS = (
    "temperature_2m",
    "dew_point_2m",
    "relative_humidity_2m",
    "cloud_cover",
    "wind_speed_10m",
    "soil_temperature_0cm",
)

DEMO_NIGHTS = {
    "cold": {
        "t": [6.0, 5.0, 4.0, 3.0, 2.0, 1.5, 1.0, 0.8, 1.2],
        "rh": [80, 82, 85, 88, 90, 92, 94, 95, 92],
        "cloud": 5,
        "wind": 1.0,
    },
    "mild": {
        "t": [12.0, 11.5, 11.0, 10.5, 10.0, 9.8, 9.5, 9.6, 10.0],
        "rh": [65, 66, 68, 70, 72, 74, 75, 74, 70],
        "cloud": 80,
        "wind": 3.5,
    },
}

HttpGetFn = Callable[[str, float], dict[str, Any]]
SleepFn = Callable[[float], None]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km between farm coordinates and grid point."""
    earth_radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
    )
    return round(2 * earth_radius_km * math.asin(math.sqrt(a)), 1)


def cache_key(date_str: str, lat: float, lon: float) -> str:
    return f"forecast/{date_str}/{float(lat)}_{float(lon)}.json"


def night_timestamps(date_str: str) -> list[str]:
    """Return the 22:00..06:00 IST hourly ISO prefixes for the given night date."""
    next_date = (date_type.fromisoformat(date_str) + timedelta(days=1)).isoformat()
    return [f"{date_str}T22:00", f"{date_str}T23:00"] + [
        f"{next_date}T{hour:02d}:00" for hour in range(7)
    ]


def extract_night_forecast(
    raw: dict[str, Any],
    *,
    date_str: str,
    farm_lat: float,
    farm_lon: float,
    issued_at: str,
    source: str,
) -> dict[str, Any]:
    """Slice a raw Open-Meteo response to the night window and contract shape."""
    raw_hourly = raw.get("hourly") or {}
    raw_times = raw_hourly.get("time") or []
    index_by_time = {str(ts)[:16]: idx for idx, ts in enumerate(raw_times)}

    selected: list[tuple[str, int]] = []
    for target in night_timestamps(date_str):
        if target in index_by_time:
            selected.append((target, index_by_time[target]))

    if not selected:
        raise ValueError(f"no night hours (22:00-06:00 IST) found in forecast for {date_str}")

    hourly: dict[str, list[Any]] = {"time": [ts for ts, _ in selected]}
    for field in HOURLY_VARS:
        series = raw_hourly.get(field) or []
        hourly[field] = [series[idx] if idx < len(series) else None for _, idx in selected]

    if not any(v is not None for v in hourly["temperature_2m"]):
        raise ValueError(f"forecast missing temperature_2m values for {date_str}")

    grid_lat = float(raw.get("latitude", farm_lat))
    grid_lon = float(raw.get("longitude", farm_lon))

    return {
        "source": source,
        "issuedAt": issued_at,
        "gridLat": round(grid_lat, 4),
        "gridLon": round(grid_lon, 4),
        "gridDistanceKm": haversine_km(farm_lat, farm_lon, grid_lat, grid_lon),
        "hourly": hourly,
    }


def _default_http_get(url: str, timeout: float) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "paala-pehredaar/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_open_meteo_url(
    lat: float, lon: float, date_str: str, base_url: str = OPEN_METEO_URL
) -> str:
    next_date = (date_type.fromisoformat(date_str) + timedelta(days=1)).isoformat()
    params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "hourly": ",".join(HOURLY_VARS),
            "wind_speed_unit": "ms",
            "timezone": "Asia/Kolkata",
            "start_date": date_str,
            "end_date": next_date,
        }
    )
    return f"{base_url}?{params}"


def fetch_open_meteo(
    lat: float,
    lon: float,
    date_str: str,
    *,
    http_get: HttpGetFn | None = None,
    sleep: SleepFn | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    base_url: str = OPEN_METEO_URL,
) -> dict[str, Any]:
    """Fetch Open-Meteo hourly forecast with timeout and retries on transient errors."""
    getter = http_get or _default_http_get
    sleeper = sleep or time.sleep
    url = build_open_meteo_url(lat, lon, date_str, base_url=base_url)

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return getter(url, timeout)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504):
                raise
            last_error = exc
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            last_error = exc

        if attempt < max_attempts:
            sleeper(0.5 * attempt)

    assert last_error is not None
    raise last_error


def _read_s3_cache(s3: Any, bucket: str, key: str) -> tuple[dict[str, Any], datetime] | None:
    try:
        obj = s3.get_object(Bucket=bucket, Key=key)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in ("NoSuchKey", "404", "NotFound"):
            return None
        logger.warning("failed reading forecast cache", extra={"key": key, "error": str(exc)})
        return None

    last_modified = obj["LastModified"]
    if last_modified.tzinfo is None:
        last_modified = last_modified.replace(tzinfo=UTC)
    else:
        last_modified = last_modified.astimezone(UTC)

    payload = json.loads(obj["Body"].read().decode("utf-8"))
    return payload, last_modified


def _write_s3_cache(s3: Any, bucket: str, key: str, raw: dict[str, Any]) -> None:
    try:
        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=json.dumps(raw).encode("utf-8"),
            ContentType="application/json",
        )
    except Exception as exc:  # noqa: BLE001 - cache write failure shouldn't break forecast
        logger.warning("failed writing forecast cache", extra={"key": key, "error": str(exc)})


def fetch_forecast(
    farmer: dict[str, Any],
    date_str: str,
    *,
    s3: Any = None,
    bucket: str = "",
    http_get: HttpGetFn | None = None,
    sleep: SleepFn | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return tonight's forecast from fresh S3 cache, Open-Meteo API, or stale S3 fallback."""
    farm_lat = float(farmer["lat"])
    farm_lon = float(farmer["lon"])
    now_utc = (now or datetime.now(UTC)).astimezone(UTC)
    key = cache_key(date_str, farm_lat, farm_lon)

    stale_cache: tuple[dict[str, Any], datetime] | None = None
    if bucket and s3 is not None:
        cached = _read_s3_cache(s3, bucket, key)
        if cached is not None:
            raw_cached, cached_at = cached
            if (now_utc - cached_at) <= CACHE_TTL:
                issued_at = cached_at.astimezone(IST).isoformat(timespec="seconds")
                return extract_night_forecast(
                    raw_cached,
                    date_str=date_str,
                    farm_lat=farm_lat,
                    farm_lon=farm_lon,
                    issued_at=issued_at,
                    source="open-meteo-cache",
                )
            stale_cache = cached

    try:
        raw_live = fetch_open_meteo(farm_lat, farm_lon, date_str, http_get=http_get, sleep=sleep)
        issued_at = now_utc.astimezone(IST).isoformat(timespec="seconds")
        parsed = extract_night_forecast(
            raw_live,
            date_str=date_str,
            farm_lat=farm_lat,
            farm_lon=farm_lon,
            issued_at=issued_at,
            source="open-meteo",
        )
        if bucket and s3 is not None:
            _write_s3_cache(s3, bucket, key, raw_live)
        return parsed
    except Exception as exc:
        if stale_cache is not None:
            raw_stale, stale_at = stale_cache
            logger.warning(
                "open-meteo fetch failed; falling back to stale S3 cache",
                extra={"key": key, "error": str(exc)},
            )
            return extract_night_forecast(
                raw_stale,
                date_str=date_str,
                farm_lat=farm_lat,
                farm_lon=farm_lon,
                issued_at=stale_at.astimezone(IST).isoformat(timespec="seconds"),
                source="open-meteo-cache",
            )
        raise


def _demo_forecast(farmer: dict[str, Any], date_str: str, mode: str) -> dict[str, Any]:
    night = DEMO_NIGHTS["mild"] if mode == "mild" else DEMO_NIGHTS["cold"]
    hours = night_timestamps(date_str)
    n = len(hours)
    return {
        "source": "demo",
        "issuedAt": f"{date_str}T14:00:00+05:30",
        "gridLat": float(farmer["lat"]),
        "gridLon": float(farmer["lon"]),
        "gridDistanceKm": 0.0,
        "hourly": {
            "time": hours,
            "temperature_2m": night["t"],
            "dew_point_2m": [round(t - 1.5, 1) for t in night["t"]],
            "relative_humidity_2m": night["rh"],
            "cloud_cover": [night["cloud"]] * n,
            "wind_speed_10m": [night["wind"]] * n,
            "soil_temperature_0cm": [round(t - 1.0, 1) for t in night["t"]],
        },
    }


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(
    event: dict[str, Any],
    context: Any,
    s3: Any = None,
    http_get: HttpGetFn | None = None,
) -> dict[str, Any]:
    farmer, date_str = event["farmer"], event["date"]
    # Farmer-level demoNight lets Judge mode run a fixed cold night on the live stack
    # without changing the forecast for anyone else.
    demo_mode = str(farmer.get("demoNight") or os.environ.get("DEMO_NIGHT", "")).strip().lower()
    if demo_mode in DEMO_NIGHTS:
        return _demo_forecast(farmer, date_str, demo_mode)

    bucket = config.load().data_bucket
    s3_client = s3 or (boto3.client("s3") if bucket else None)
    forecast = fetch_forecast(
        farmer,
        date_str,
        s3=s3_client,
        bucket=bucket,
        http_get=http_get,
    )
    logger.info(
        "forecast fetched",
        extra={
            "source": forecast["source"],
            "issuedAt": forecast["issuedAt"],
            "gridDistanceKm": forecast["gridDistanceKm"],
        },
    )
    return forecast
