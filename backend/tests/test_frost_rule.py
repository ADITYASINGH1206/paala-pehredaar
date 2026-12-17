"""Table-driven and edge-case tests for the frost risk rule engine (issue #10)."""

from __future__ import annotations

import pytest

from rule import app as rule_app
from rule.frost import decide


def _make_forecast(
    temps: list[float],
    *,
    clouds: list[float] | float = 5.0,
    winds: list[float] | float = 1.0,
    soils: list[float | None] | float | None = None,
    issued_at: str = "2026-12-18T14:00:00+05:30",
    grid_distance_km: float = 3.2,
) -> dict:
    n = len(temps)
    hours = [f"2026-12-18T{h:02d}:00" for h in (22, 23)] + [
        f"2026-12-19T{h:02d}:00" for h in range(0, 7)
    ]
    if n <= len(hours):
        times = hours[len(hours) - n :]
    else:
        times = [f"2026-12-18T{i % 24:02d}:00" for i in range(n)]

    cloud_arr = [clouds] * n if isinstance(clouds, (int, float)) else clouds
    wind_arr = [winds] * n if isinstance(winds, (int, float)) else winds
    if soils is None:
        soil_arr = [round(t + 1.0, 1) for t in temps]
    elif isinstance(soils, (int, float)):
        soil_arr = [soils] * n
    else:
        soil_arr = soils

    return {
        "source": "open-meteo",
        "issuedAt": issued_at,
        "gridLat": 29.15,
        "gridLon": 75.75,
        "gridDistanceKm": grid_distance_km,
        "hourly": {
            "time": times,
            "temperature_2m": temps,
            "dew_point_2m": [round(t - 1.5, 1) for t in temps],
            "cloud_cover": cloud_arr,
            "wind_speed_10m": wind_arr,
            "soil_temperature_0cm": soil_arr,
        },
    }


RULE_CASES = [
    pytest.param(
        [6.0, 5.0, 3.0, 1.8, 1.5],
        0.0,
        5,
        1.0,
        [4.0, 3.0, 2.5, 1.8, 1.2],
        "FROST",
        id="clear-calm-cold-air-frost",
    ),
    pytest.param(
        [5.0, 4.0, 3.0, 2.4, 2.6],
        -0.5,
        10,
        1.2,
        [5.0, 4.5, 3.5, 3.0, 3.0],
        "FROST",
        id="negative-village-offset-pushes-watch-to-frost",
    ),
    pytest.param(
        [5.0, 4.0, 2.5, 1.8, 2.2],
        0.5,
        10,
        1.2,
        [5.0, 4.5, 3.5, 2.5, 3.0],
        "WATCH",
        id="positive-village-offset-lowers-frost-to-watch",
    ),
    pytest.param(
        [6.0, 5.0, 4.0, 3.6, 4.2],
        0.5,
        10,
        1.2,
        [6.0, 5.0, 4.5, 4.0, 4.5],
        "NONE",
        id="positive-village-offset-pushes-watch-to-none",
    ),
    pytest.param(
        [4.0, 3.0, 2.0, 1.5, 2.0],
        0.0,
        80,
        1.0,
        [3.0, 2.5, 1.5, 1.0, 1.5],
        "WATCH",
        id="cloudy-calm-cold-night-is-watch-not-frost",
    ),
    pytest.param(
        [4.0, 3.0, 2.0, 1.5, 2.0],
        0.0,
        80,
        3.5,
        [3.0, 2.5, 1.5, 1.0, 1.5],
        "NONE",
        id="cloudy-windy-cold-night-is-none",
    ),
    pytest.param(
        [4.0, 3.0, 2.0, 1.5, 2.0],
        0.0,
        10,
        3.5,
        [5.0, 4.5, 3.5, 3.0, 3.5],
        "WATCH",
        id="windy-clear-cold-air-warm-soil-is-watch",
    ),
    pytest.param(
        [7.0, 6.0, 5.5, 5.0, 5.5],
        0.0,
        15,
        3.0,
        [4.0, 3.0, 2.0, 1.2, 1.8],
        "FROST",
        id="ground-frost-only-with-clear-sky-and-wind",
    ),
    pytest.param(
        [7.0, 6.0, 5.5, 5.0, 5.5],
        0.0,
        60,
        3.0,
        [4.0, 3.0, 2.0, 1.0, 1.5],
        "NONE",
        id="ground-cold-blocked-by-clouds-is-none",
    ),
    pytest.param(
        [4.0, 3.0, 2.0, 2.5],
        0.0,
        30,
        2.0,
        [5.0, 5.0, 5.0, 5.0],
        "FROST",
        id="exact-boundary-2c-30pct-2ms-is-frost",
    ),
    pytest.param(
        [4.0, 3.0, 2.1, 2.5],
        0.0,
        30,
        2.0,
        [5.0, 5.0, 5.0, 5.0],
        "WATCH",
        id="exact-boundary-2.1c-is-watch",
    ),
    pytest.param(
        [6.0, 5.0, 4.0, 4.5],
        0.0,
        30,
        4.0,
        [6.0, 5.0, 5.0, 5.0],
        "WATCH",
        id="exact-boundary-4c-clear-windy-is-watch",
    ),
    pytest.param(
        [6.0, 5.0, 4.1, 4.5],
        0.0,
        0,
        0.5,
        [5.0, 4.0, 2.1, 3.0],
        "NONE",
        id="exact-boundary-4.1c-soil-2.1c-is-none",
    ),
    pytest.param(
        [6.0, 5.5, 5.0, 5.5],
        0.0,
        30,
        4.0,
        [4.0, 3.0, 2.0, 2.5],
        "FROST",
        id="exact-boundary-soil-2c-cloud-30pct-is-frost",
    ),
    pytest.param(
        [6.0, 5.5, 5.0, 5.5],
        0.0,
        31,
        1.0,
        [3.0, 2.0, 1.0, 1.5],
        "NONE",
        id="exact-boundary-cloud-31pct-warm-air-blocks-ground-frost",
    ),
    pytest.param(
        [12.0, 11.0, 10.0, 9.5, 10.2],
        -0.5,
        5,
        1.0,
        [10.0, 9.5, 9.0, 8.5, 9.0],
        "NONE",
        id="mild-night-is-none",
    ),
]


@pytest.mark.parametrize(
    ("temps", "offset", "clouds", "winds", "soils", "expected_risk"),
    RULE_CASES,
)
def test_rule_matrix(temps, offset, clouds, winds, soils, expected_risk):
    forecast = _make_forecast(temps, clouds=clouds, winds=winds, soils=soils)
    out = decide(forecast, offset_c=offset)
    assert out["risk"] == expected_risk
    assert out["reason"].startswith(expected_risk)


def test_ground_frost_only_populates_hours_at_risk():
    forecast = _make_forecast(
        [7.0, 6.0, 5.5, 5.0, 5.5],
        clouds=10,
        winds=3.0,
        soils=[4.0, 3.0, 1.8, 1.2, 2.5],
    )
    out = decide(forecast, offset_c=0.0)
    assert out["risk"] == "FROST"
    assert out["hoursAtRisk"] == ["04:00", "05:00"]
    assert out["facts"]["startHour"] == "04:00"
    assert out["facts"]["endHour"] == "05:00"
    assert "ground cold" in out["reason"]


def test_none_risk_clears_hours_at_risk():
    forecast = _make_forecast(
        [4.0, 3.0, 2.0, 1.5], clouds=80, winds=3.5, soils=[3.0, 2.0, 1.0, 1.5]
    )
    out = decide(forecast, offset_c=0.0)
    assert out["risk"] == "NONE"
    assert out["hoursAtRisk"] == []
    assert out["facts"]["startHour"] is None
    assert out["facts"]["endHour"] is None


def test_facts_contract_and_reason_include_inputs():
    forecast = _make_forecast(
        [5.0, 4.0, 3.0, 2.2, 2.5],
        clouds=[0, 10, 10, 5, 5],
        winds=[1.0, 1.0, 1.2, 0.8, 1.0],
        soils=[4.0, 3.0, 2.0, 1.5, 2.0],
        issued_at="2026-12-18T14:00:00+05:30",
        grid_distance_km=2.8,
    )
    out = decide(forecast, offset_c=-0.5)
    assert set(out["facts"]) == {
        "minTempC",
        "adjMinTempC",
        "offsetC",
        "cloudMeanPct",
        "windMeanMs",
        "soilMinC",
        "startHour",
        "endHour",
        "forecastIssuedAt",
        "gridDistanceKm",
    }
    facts = out["facts"]
    assert facts["minTempC"] == 2.2
    assert facts["adjMinTempC"] == 1.7
    assert facts["offsetC"] == -0.5
    assert facts["cloudMeanPct"] == 6
    assert facts["windMeanMs"] == 1.0
    assert facts["soilMinC"] == 1.5
    assert facts["forecastIssuedAt"] == "2026-12-18T14:00:00+05:30"
    assert facts["gridDistanceKm"] == 2.8
    assert "1.7 C" in out["reason"] and "6%" in out["reason"] and "1.0 m/s" in out["reason"]


def test_missing_soil_temperature_falls_back_to_air_rule():
    forecast = _make_forecast([4.0, 3.0, 1.5], clouds=5, winds=1.0, soils=[None, None, None])
    out = decide(forecast, offset_c=0.0)
    assert out["risk"] == "FROST"
    assert out["facts"]["soilMinC"] is None


def test_jan_2023_hisar_replay_night_is_frost():
    """Recorded Open-Meteo Historical Forecast values for Hisar (2023-01-16 night)."""
    hisar_jan_2023 = {
        "source": "open-meteo-historical-forecast",
        "issuedAt": "2023-01-16T14:00:00+05:30",
        "gridLat": 29.15,
        "gridLon": 75.72,
        "gridDistanceKm": 0.0,
        "hourly": {
            "time": [
                "2023-01-16T22:00",
                "2023-01-16T23:00",
                "2023-01-17T00:00",
                "2023-01-17T01:00",
                "2023-01-17T02:00",
                "2023-01-17T03:00",
                "2023-01-17T04:00",
                "2023-01-17T05:00",
                "2023-01-17T06:00",
            ],
            "temperature_2m": [5.4, 4.7, 4.3, 3.7, 3.1, 2.8, 2.7, 2.4, 1.8],
            "dew_point_2m": [2.2, 1.9, 1.7, 1.5, 1.2, 0.8, 0.5, 0.7, 0.2],
            "cloud_cover": [0, 0, 0, 0, 0, 0, 0, 0, 0],
            "wind_speed_10m": [2.91, 2.80, 2.55, 2.28, 2.28, 2.20, 1.98, 1.92, 2.62],
            "soil_temperature_0cm": [3.3, 1.1, 0.4, -0.3, -0.8, -1.3, -1.6, -1.6, -2.0],
        },
    }
    out = decide(hisar_jan_2023, offset_c=0.0)
    assert out["risk"] == "FROST"
    assert out["facts"]["minTempC"] == 1.8
    assert out["facts"]["soilMinC"] == -2.0
    assert out["facts"]["cloudMeanPct"] == 0
    assert out["hoursAtRisk"] == [
        "23:00",
        "00:00",
        "01:00",
        "02:00",
        "03:00",
        "04:00",
        "05:00",
        "06:00",
    ]


def test_empty_series_raises_value_error():
    forecast = _make_forecast([2.0, 1.5])
    forecast["hourly"]["temperature_2m"] = []
    with pytest.raises(ValueError, match="temperature_2m"):
        decide(forecast, 0.0)


def test_lambda_handler_defaults_missing_village_offset(lambda_context):
    forecast = _make_forecast([4.0, 2.0, 1.5], clouds=5, winds=1.0)
    out = rule_app.handler({"forecast": forecast, "village": None}, lambda_context)
    assert out["risk"] == "FROST"
    assert out["facts"]["offsetC"] == 0.0
