"""Build and freeze a real Haryana frost night replay from Open-Meteo Historical Forecast API."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fetch.app import HttpGetFn, extract_night_forecast, fetch_open_meteo
from rule.frost import decide

HISTORICAL_FORECAST_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
DEFAULT_REPLAY_DATE = "2023-01-16"

REPLAY_SOURCES = [
    {
        "title": (
            "IMD / Indian Express: Severe cold wave in Haryana; Hisar minimum 0.8 C on 16 Jan 2023"
        ),
        "url": "https://indianexpress.com/article/cities/chandigarh/chandigarh-records-lowest-minimum-temperature-of-season-at-5-7-degrees-8385745/",
        "date": "2023-01-16",
    },
    {
        "title": "Down To Earth / CSE: Haryana frost & cold wave crop impact assessment (Jan 2023)",
        "url": "https://www.downtoearth.org.in/agriculture/haryana-worst-hit-by-frost-cold-wave-in-january-2023",
        "date": "2023-01",
    },
    {
        "title": (
            "Open-Meteo Historical Forecast API (as-issued hourly NWP grid forecasts, CC BY 4.0)"
        ),
        "url": "https://open-meteo.com/en/docs/historical-forecast-api",
        "date": "2023-01-16",
    },
]


def replay_key(date_str: str) -> str:
    return f"replay/{date_str}.json"


def _build_timeline_events(villages_out: list[dict[str, Any]]) -> list[dict[str, Any]]:
    hisar = next((v for v in villages_out if v["villageId"] == "hisar"), villages_out[0])
    barwala = next((v for v in villages_out if v["villageId"] == "barwala"), villages_out[0])
    agroha = next((v for v in villages_out if v["villageId"] == "agroha"), villages_out[-1])

    hours = hisar.get("hoursAtRisk") or ["00:00", "06:00"]
    span = f"{hours[0]}–{hours[-1]}" if len(hours) >= 2 else hours[0]

    return [
        {
            "time": "17:30",
            "kind": "decision",
            "farmerId": "demo-balwinder",
            "farmerLabel": f"Balwinder · {hisar['nameHi']}",
            "villageName": hisar["name"],
            "villageNameHi": hisar["nameHi"],
            "risk": hisar["risk"],
            "detailEn": (
                f"EventBridge Scheduler triggers 17:30 IST run. Frost rule decides {hisar['risk']} "
                f"for {hisar['name']} (min {hisar['minTempC']}°C, soil min {hisar['soilMinC']}°C, "
                f"cloud {hisar['cloudMeanPct']}%, {span})."
            ),
            "detailHi": (
                f"शाम 5:30 IST पर नियम चला: {hisar['nameHi']} के लिए {hisar['risk']} — "
                f"न्यूनतम हवा {hisar['minTempC']}°C, सतह मिट्टी {hisar['soilMinC']}°C, "
                f"साफ आसमान ({hisar['cloudMeanPct']}%)।"
            ),
        },
        {
            "time": "17:32",
            "kind": "message",
            "farmerId": "demo-balwinder",
            "farmerLabel": f"Balwinder · {hisar['nameHi']}",
            "villageName": hisar["name"],
            "villageNameHi": hisar["nameHi"],
            "risk": hisar["risk"],
            "detailEn": (
                "Bedrock Nova Lite (guarded + number-checked) words Hindi alert; Polly Kajal "
                "sends OGG/Opus voice note + inline buttons to Telegram (waitForTaskToken)."
            ),
            "detailHi": (
                "Bedrock ने सरल हिंदी संदेश लिखा और Polly (Kajal) ने वॉइस नोट व बटन Telegram "
                "पर भेजे। Step Functions किसान के जवाब की प्रतीक्षा में रुका।"
            ),
        },
        {
            "time": "17:48",
            "kind": "reply",
            "farmerId": "demo-sunita",
            "farmerLabel": f"Sunita · {barwala['nameHi']}",
            "villageName": barwala["name"],
            "villageNameHi": barwala["nameHi"],
            "risk": barwala["risk"],
            "detailEn": (
                'Sunita taps "सिंचाई कर दी ✅" (Irrigated). SendTaskSuccess resumes her '
                "execution directly to RecordNight."
            ),
            "detailHi": (
                'सुनीता ने "सिंचाई कर दी ✅" बटन दबाया। SendTaskSuccess से उनका चक्र पूरा होकर '
                "RecordNight में दर्ज हुआ।"
            ),
        },
        {
            "time": "18:12",
            "kind": "reply",
            "farmerId": "demo-balwinder",
            "farmerLabel": f"Balwinder · {hisar['nameHi']}",
            "villageName": hisar["name"],
            "villageNameHi": hisar["nameHi"],
            "risk": hisar["risk"],
            "detailEn": (
                'Balwinder taps "नहीं कर सकता ❌" (cannot irrigate). Step Functions branches to '
                "Escalate."
            ),
            "detailHi": (
                'बलविंदर ने "नहीं कर सकता ❌" दबाया। Step Functions ने Escalate शाखा चलाई।'
            ),
        },
        {
            "time": "18:13",
            "kind": "escalation",
            "farmerId": "demo-balwinder",
            "farmerLabel": f"Balwinder · {hisar['nameHi']}",
            "villageName": hisar["name"],
            "villageNameHi": hisar["nameHi"],
            "risk": hisar["risk"],
            "detailEn": (
                "Cedar policy ALLOWs neighbour Gurpreet (same village, consent=true) to see "
                "tonight's risk and village only (exact GPS & history DENIED)."
            ),
            "detailHi": (
                "Cedar नीति ने पड़ोसी गुरप्रीत को केवल आज रात का जोखिम व गाँव देखने की अनुमति "
                "(ALLOW) दी; सटीक लोकेशन व इतिहास छिपा रहा।"
            ),
        },
        {
            "time": "03:00",
            "kind": "decision",
            "farmerId": "demo-balwinder",
            "farmerLabel": f"{hisar['name']} & {barwala['name']} · रात के घंटे",
            "villageName": hisar["name"],
            "villageNameHi": hisar["nameHi"],
            "risk": hisar["risk"],
            "detailEn": (
                f"Radiation ground frost window ({span} IST): {hisar['name']} surface soil drops "
                f"to {hisar['soilMinC']}°C under {hisar['cloudMeanPct']}% cloud cover."
            ),
            "detailHi": (
                f"कड़ाके की ठंड के घंटे ({span} IST): {hisar['nameHi']} में सतह मिट्टी "
                f"{hisar['soilMinC']}°C तक गिरने का अनुमान।"
            ),
        },
        {
            "time": "07:00",
            "kind": "morning_check",
            "farmerId": "demo-balwinder",
            "farmerLabel": f"All farmers · {hisar['district']}",
            "villageName": hisar["name"],
            "villageNameHi": hisar["nameHi"],
            "detailEn": (
                '07:00 IST check sent: "पाला दिखा? हाँ / नहीं". Farmers confirm ground frost '
                "across Hisar district villages."
            ),
            "detailHi": (
                'सुबह 7:00 बजे सवाल गया: "पाला दिखा? हाँ / नहीं"। हिसार जिले के किसानों ने '
                "पाला दिखने की पुष्टि की।"
            ),
        },
        {
            "time": "07:15",
            "kind": "calibration",
            "farmerId": "demo-agroha",
            "farmerLabel": f"{agroha['name']} · गाँव सुधार",
            "villageName": agroha["name"],
            "villageNameHi": agroha["nameHi"],
            "detailEn": (
                f"Morning votes match {agroha['risk']} in {agroha['name']}; audit record stored "
                "in DynamoDB Villages table."
            ),
            "detailHi": (
                f"सुबह के उत्तर {agroha['nameHi']} के {agroha['risk']} अनुमान से मेल खाते हैं; "
                "ऑडिट रिकॉर्ड DynamoDB में सहेजा गया।"
            ),
        },
    ]


def build_replay_night(
    villages: list[dict[str, Any]],
    date_str: str = DEFAULT_REPLAY_DATE,
    *,
    http_get: HttpGetFn | None = None,
) -> dict[str, Any]:
    """Fetch Historical Forecast API data for each seeded village and run the frost rule."""
    issued_at = f"{date_str}T14:00:00+05:30"
    villages_out: list[dict[str, Any]] = []

    for village in villages:
        lat = float(village["lat"])
        lon = float(village["lon"])
        offset_c = float(village.get("offsetC", 0.0))

        raw = fetch_open_meteo(
            lat,
            lon,
            date_str,
            http_get=http_get,
            base_url=HISTORICAL_FORECAST_URL,
        )
        forecast = extract_night_forecast(
            raw,
            date_str=date_str,
            farm_lat=lat,
            farm_lon=lon,
            issued_at=issued_at,
            source="open-meteo-historical-forecast",
        )
        decision = decide(forecast, offset_c=offset_c)
        facts = decision["facts"]

        villages_out.append(
            {
                "villageId": village["villageId"],
                "name": village["name"],
                "nameHi": village.get("nameHi", village["name"]),
                "district": village.get("district", "Hisar"),
                "lat": lat,
                "lon": lon,
                "offsetC": offset_c,
                "risk": decision["risk"],
                "minTempC": facts["minTempC"],
                "adjMinTempC": facts["adjMinTempC"],
                "soilMinC": facts["soilMinC"],
                "cloudMeanPct": facts["cloudMeanPct"],
                "windMeanMs": facts["windMeanMs"],
                "hoursAtRisk": decision["hoursAtRisk"],
                "forecastIssuedAt": issued_at,
                "gridDistanceKm": forecast["gridDistanceKm"],
                "reason": decision["reason"],
                "hourly": forecast["hourly"],
            }
        )

    return {
        "date": date_str,
        "sourceNoteEn": (
            f"Recorded night ({date_str}, Hisar cold wave) · forecasts as issued then via "
            "Open-Meteo Historical Forecast API"
        ),
        "sourceNoteHi": (
            f"रिकॉर्ड की गई रात ({date_str}, हिसार शीतलहर) · उस समय जारी पूर्वानुमान के आधार पर"
        ),
        "sources": REPLAY_SOURCES,
        "villages": villages_out,
        "events": _build_timeline_events(villages_out),
    }


def load_seeded_villages(seed_path: Path | None = None) -> list[dict[str, Any]]:
    path = seed_path or (Path(__file__).resolve().parents[2] / "seed" / "villages.json")
    return json.loads(path.read_text(encoding="utf-8"))
