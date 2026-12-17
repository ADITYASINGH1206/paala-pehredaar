"""Deterministic frost risk rule engine (issue #10).

Implements the agro-meteorology rule from docs/ARCHITECTURE.md:

  adjMin     = min(temperature_2m) + village.offsetC
  clearSky   = mean(cloud_cover) <= 30 %
  calm       = mean(wind_speed_10m) <= 2.0 m/s
  groundCold = min(soil_temperature_0cm) <= 2.0 C

  FROST  if (adjMin <= 2.0 C and clearSky and calm)
         or (groundCold and clearSky)
  WATCH  if adjMin <= 4.0 C and (clearSky or calm)
  NONE   otherwise

Code decides; Bedrock only rewords `facts`. Every number shown to the farmer
must come from `facts` (docs/CONTRACTS.md).
"""

from __future__ import annotations

from typing import Any

FROST_TEMP_C = 2.0
WATCH_TEMP_C = 4.0
GROUND_COLD_C = 2.0
CLEAR_CLOUD_PCT = 30.0
CALM_WIND_MS = 2.0


def _numeric_values(seq: list[Any] | None) -> list[float]:
    if not seq:
        return []
    return [float(v) for v in seq if v is not None]


def _hhmm(timestamp: str) -> str:
    return timestamp[11:16] if len(timestamp) >= 16 else timestamp


def _build_reason(
    risk: str,
    *,
    min_temp: float,
    adj_min: float,
    offset_c: float,
    cloud_mean: int,
    wind_mean: float,
    soil_min: float | None,
    clear_sky: bool,
    calm: bool,
    air_frost: bool,
    ground_frost: bool,
) -> str:
    temp_detail = f"adjusted min {adj_min} C (forecast {min_temp} C, offset {offset_c:+.1f} C)"
    sky_detail = (
        f"clear sky ({cloud_mean}% <= {int(CLEAR_CLOUD_PCT)}%)"
        if clear_sky
        else f"cloudy ({cloud_mean}% > {int(CLEAR_CLOUD_PCT)}%)"
    )
    wind_detail = (
        f"calm wind ({wind_mean} m/s <= {CALM_WIND_MS} m/s)"
        if calm
        else f"windy ({wind_mean} m/s > {CALM_WIND_MS} m/s)"
    )

    if risk == "FROST":
        triggers: list[str] = []
        if air_frost:
            triggers.append(
                f"{temp_detail} <= {FROST_TEMP_C} C, {sky_detail}, {wind_detail}"
            )
        if ground_frost:
            ground_part = (
                f"ground cold (soil min {soil_min} C <= {GROUND_COLD_C} C), {sky_detail}"
            )
            if not air_frost:
                ground_part += f"; {temp_detail}, {wind_detail}"
            triggers.append(ground_part)
        return "FROST: " + "; ".join(triggers)

    if risk == "WATCH":
        return f"WATCH: {temp_detail} <= {WATCH_TEMP_C} C, {sky_detail}, {wind_detail}"

    soil_note = f", soil min {soil_min} C" if soil_min is not None else ""
    return f"NONE: {temp_detail}{soil_note}, {sky_detail}, {wind_detail}"


def _find_hours_at_risk(
    hourly: dict[str, Any],
    offset_c: float,
    clear_sky: bool,
) -> list[str]:
    times = hourly.get("time") or []
    temps = hourly.get("temperature_2m") or []
    soils = hourly.get("soil_temperature_0cm") or []

    hours: list[str] = []
    for idx, ts in enumerate(times):
        temp = temps[idx] if idx < len(temps) else None
        soil = soils[idx] if idx < len(soils) else None
        air_cold = temp is not None and (float(temp) + offset_c) <= WATCH_TEMP_C
        soil_cold = clear_sky and soil is not None and float(soil) <= GROUND_COLD_C
        if air_cold or soil_cold:
            hours.append(_hhmm(str(ts)))
    return hours


def decide(forecast: dict[str, Any], offset_c: float = 0.0) -> dict[str, Any]:
    """Evaluate a night forecast + village offset and return the frost decision."""
    hourly = forecast.get("hourly") or {}
    temps = _numeric_values(hourly.get("temperature_2m"))
    clouds = _numeric_values(hourly.get("cloud_cover"))
    winds = _numeric_values(hourly.get("wind_speed_10m"))
    soils = _numeric_values(hourly.get("soil_temperature_0cm"))

    if not temps:
        raise ValueError("forecast hourly.temperature_2m must not be empty")
    if not clouds:
        raise ValueError("forecast hourly.cloud_cover must not be empty")
    if not winds:
        raise ValueError("forecast hourly.wind_speed_10m must not be empty")

    offset = float(offset_c)
    min_temp = round(min(temps), 1)
    adj_min = round(min(temps) + offset, 1)
    cloud_mean = round(sum(clouds) / len(clouds))
    wind_mean = round(sum(winds) / len(winds), 1)
    soil_min = round(min(soils), 1) if soils else None

    clear_sky = cloud_mean <= CLEAR_CLOUD_PCT
    calm = wind_mean <= CALM_WIND_MS
    ground_cold = soil_min is not None and soil_min <= GROUND_COLD_C

    air_frost = adj_min <= FROST_TEMP_C and clear_sky and calm
    ground_frost = ground_cold and clear_sky

    if air_frost or ground_frost:
        risk = "FROST"
    elif adj_min <= WATCH_TEMP_C and (clear_sky or calm):
        risk = "WATCH"
    else:
        risk = "NONE"

    hours_at_risk = (
        [] if risk == "NONE" else _find_hours_at_risk(hourly, offset, clear_sky)
    )

    facts = {
        "minTempC": min_temp,
        "adjMinTempC": adj_min,
        "offsetC": round(offset, 1),
        "cloudMeanPct": cloud_mean,
        "windMeanMs": wind_mean,
        "soilMinC": soil_min,
        "startHour": hours_at_risk[0] if hours_at_risk else None,
        "endHour": hours_at_risk[-1] if hours_at_risk else None,
        "forecastIssuedAt": forecast.get("issuedAt"),
        "gridDistanceKm": forecast.get("gridDistanceKm"),
    }
    reason = _build_reason(
        risk,
        min_temp=min_temp,
        adj_min=adj_min,
        offset_c=round(offset, 1),
        cloud_mean=cloud_mean,
        wind_mean=wind_mean,
        soil_min=soil_min,
        clear_sky=clear_sky,
        calm=calm,
        air_frost=air_frost,
        ground_frost=ground_frost,
    )
    return {
        "risk": risk,
        "hoursAtRisk": hours_at_risk,
        "reason": reason,
        "facts": facts,
    }
