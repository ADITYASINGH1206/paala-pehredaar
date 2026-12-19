"""Plain message templates. Always safe: they only use numbers from the facts.

Bedrock (#5) may reword these, but if its wording fails the number check the
template text is what the farmer gets.
"""

from __future__ import annotations

from typing import Any


def _hhmm(value: str | None) -> str:
    return value or "?"


def _issued(facts: dict[str, Any]) -> str:
    issued = facts.get("forecastIssuedAt") or ""
    return issued[11:16] if len(issued) >= 16 else "?"


def render(risk: str, facts: dict[str, Any], village_name_hi: str, village_name: str):
    t = facts.get("adjMinTempC")
    start, end, issued = _hhmm(facts.get("startHour")), _hhmm(facts.get("endHour")), _issued(facts)
    if risk == "FROST":
        hi = (
            f"आज रात पाला पड़ सकता है। {village_name_hi} में रात {start} से {end} बजे तक "
            f"तापमान लगभग {t}°C तक जा सकता है। रात 10 बजे से पहले हल्की सिंचाई करें। "
            f"(अनुमान, पूर्वानुमान {issued} बजे का)"
        )
        en = (
            f"Frost is likely tonight. In {village_name} the temperature may fall to about "
            f"{t}°C between {start} and {end}. Give a light irrigation before 10 PM. "
            f"(Estimate, forecast issued {issued})"
        )
    elif risk == "WATCH":
        hi = (
            f"आज रात कड़ाके की ठंड रहेगी, पाला पड़ने की संभावना है। {village_name_hi} में "
            f"तापमान लगभग {t}°C तक जा सकता है। खेत पर नज़र रखें, हो सके तो हल्की सिंचाई करें। "
            f"(अनुमान, पूर्वानुमान {issued} बजे का)"
        )
        en = (
            f"A very cold night; frost is possible. In {village_name} the temperature may "
            f"fall to about {t}°C. Watch the field and irrigate lightly if you can. "
            f"(Estimate, forecast issued {issued})"
        )
    else:
        hi = f"आज रात पाले का खतरा नहीं है। (अनुमान, पूर्वानुमान {issued} बजे का)"
        en = f"No frost risk tonight. (Estimate, forecast issued {issued})"
    return hi, en


BUTTONS = {
    "evening": [("irrigated", "सिंचाई कर दी ✅"), ("cant", "नहीं कर सकता ❌")],
    "morning": [("frost_yes", "हाँ, पाला दिखा"), ("frost_no", "नहीं दिखा")],
}

BUTTONS_EN = {
    "evening": [("irrigated", "I irrigated ✅"), ("cant", "I can't ❌")],
    "morning": [("frost_yes", "Yes, I saw frost"), ("frost_no", "No frost")],
}
