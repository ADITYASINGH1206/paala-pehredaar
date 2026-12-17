"""Forecast fetch step.

PLACEHOLDER until #9 (Open-Meteo fetch with S3 cache). The real version must
keep this output contract (docs/CONTRACTS.md):

  in:  {farmer: {lat, lon, ...}, date: "YYYY-MM-DD"}
  out: {source, issuedAt, gridLat, gridLon, gridDistanceKm,
        hourly: {time: [...], temperature_2m: [...], dew_point_2m: [...],
                 cloud_cover: [...], wind_speed_10m: [...], soil_temperature_0cm: [...]}}

The placeholder returns a fixed clear, calm, cold night so the loop can be
exercised end to end before the real fetch lands. Set DEMO_NIGHT=mild to get
a night with no frost risk.
"""

from __future__ import annotations

import os
from typing import Any

from common.obs import logger, tracer

COLD = {"t": [6.0, 5.0, 4.0, 3.0, 2.0, 1.5, 1.0, 0.8, 1.2], "cloud": 5, "wind": 1.0}
MILD = {"t": [12.0, 11.5, 11.0, 10.5, 10.0, 9.8, 9.5, 9.6, 10.0], "cloud": 80, "wind": 3.5}


@logger.inject_lambda_context
@tracer.capture_lambda_handler
def handler(event: dict[str, Any], context) -> dict[str, Any]:
    farmer, date = event["farmer"], event["date"]
    night = MILD if os.environ.get("DEMO_NIGHT") == "mild" else COLD
    hours = [f"{date}T{h:02d}:00" for h in (22, 23)] + [f"{date}T{h:02d}:00" for h in range(0, 7)]
    n = len(hours)
    return {
        "source": "placeholder",
        "issuedAt": f"{date}T14:00:00+05:30",
        "gridLat": farmer["lat"],
        "gridLon": farmer["lon"],
        "gridDistanceKm": 0.0,
        "hourly": {
            "time": hours,
            "temperature_2m": night["t"],
            "dew_point_2m": [t - 1.5 for t in night["t"]],
            "cloud_cover": [night["cloud"]] * n,
            "wind_speed_10m": [night["wind"]] * n,
            "soil_temperature_0cm": [t - 1.0 for t in night["t"]],
        },
    }
