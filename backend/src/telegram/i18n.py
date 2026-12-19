# ruff: noqa: E501
"""Bot texts in Hindi (default) and English.

A farmer picks a language with /lang (or the buttons under the first /start message).
It is stored as farmer["lang"] ("hi" or "en"). Anything unknown falls back to Hindi.
Voice notes stay Hindi (Polly hi-IN, Transcribe hi-IN), so English farmers get text and buttons.
"""

from __future__ import annotations

from typing import Any

LANGS = ("hi", "en")
DEFAULT_LANG = "hi"

TEXTS: dict[str, dict[str, str]] = {
    "welcome": {
        "hi": "नमस्ते! पाला पहरेदार में आपका स्वागत है 🌾\nकृपया अपना पूरा नाम लिखें:",
        "en": "Hello! Welcome to Paala Pehredaar 🌾\nPlease write your full name:",
    },
    "lang_prompt": {
        "hi": "भाषा चुनें · Choose your language",
        "en": "भाषा चुनें · Choose your language",
    },
    "lang_set": {
        "hi": "भाषा हिन्दी कर दी गई ✅",
        "en": "Language set to English ✅",
    },
    "lang_voice_note": {
        "hi": "",
        "en": "Voice notes and spoken replies stay in Hindi; in English you get text and buttons.",
    },
    "need_start": {
        "hi": "कृपया पहले /start लिखकर पंजीकरण करें।",
        "en": "Please register first by sending /start.",
    },
    "finish_registration": {
        "hi": "पहले पंजीकरण पूरा करें। /start से फिर शुरू कर सकते हैं।",
        "en": "Please finish registration first. You can restart with /start.",
    },
    "ask_village": {
        "hi": "धन्यवाद {name} जी! नीचे से अपना गाँव चुनें (या नाम लिखें):\n{names}",
        "en": "Thank you, {name}! Pick your village below (or type its name):\n{names}",
    },
    "village_unknown": {
        "hi": "यह गाँव सूची में नहीं मिला। कृपया इनमें से एक गाँव लिखें:\n{names}",
        "en": "That village is not on the list. Please write one of these:\n{names}",
    },
    "ask_crops": {
        "hi": "गाँव {village} चुना गया। आप कौन सी फसल उगाते हैं? (जैसे: आलू, सरसों)",
        "en": "Village {village} selected. Which crops do you grow? (for example: potato, mustard)",
    },
    "ask_neighbour": {
        "hi": (
            "सिंचाई न कर पाने पर मदद के लिए अपने पड़ोसी का ID लिखें, या 'नहीं' लिखें। "
            "बाद में /invite से पड़ोसी को लिंक भेज सकते हैं।"
        ),
        "en": (
            "If you cannot irrigate, who should be asked to help? Write your neighbour's ID, or "
            "'no'. You can send your neighbour a link later with /invite."
        ),
    },
    "neighbour_unknown": {
        "hi": (
            "यह ID किसी पंजीकृत किसान की नहीं मिली। सही ID लिखें, या 'नहीं' लिखें "
            "और बाद में /invite से पड़ोसी को लिंक भेजें।"
        ),
        "en": (
            "No registered farmer has that ID. Write the correct ID, or 'no' and send your "
            "neighbour a link later with /invite."
        ),
    },
    "ask_consent": {
        "hi": (
            "यदि आप सिंचाई न कर पाएं या 45 मिनट में जवाब न दें, तो क्या हम आपके पड़ोसी "
            "या KVK स्वयंसेवक को आज रात की चेतावनी भेज सकते हैं? (हाँ / नहीं)"
        ),
        "en": (
            "If you cannot irrigate, or do not reply within 45 minutes, may we send tonight's "
            "warning to your neighbour or a KVK volunteer? (yes / no)"
        ),
    },
    "consent_retry": {
        "hi": "कृपया केवल 'हाँ' या 'नहीं' में उत्तर दें।",
        "en": "Please answer only 'yes' or 'no'.",
    },
    "registered": {
        "hi": (
            "आपका पंजीकरण पूरा हो गया है ✅\n"
            "अब हर शाम 5:30 बजे आपको खेत के पाले की सूचना मिलेगी।\n\n"
            "/aaj — अभी आज रात का खतरा · /invite — पड़ोसी को सहायक बनाएँ · /madad — मदद"
        ),
        "en": (
            "You are registered ✅\n"
            "Every evening at 5:30 PM you will get the frost warning for your field.\n\n"
            "/aaj — tonight's risk now · /invite — add your helper · /madad — help · /lang — language"
        ),
    },
    "already_registered": {
        "hi": "आपका पंजीकरण पहले से पूरा है। नया पंजीकरण करने के लिए /start लिखें।",
        "en": "You are already registered. To register again, send /start.",
    },
    "stale_button": {
        "hi": "यह बटन अब मान्य नहीं है।",
        "en": "This button is no longer valid.",
    },
    "bad_button": {"hi": "अमान्य बटन।", "en": "Invalid button."},
    "bad_answer": {"hi": "अमान्य उत्तर।", "en": "Invalid answer."},
    "already_recorded": {
        "hi": "यह जवाब पहले ही दर्ज हो चुका है।",
        "en": "This answer is already recorded.",
    },
    "ack_irrigated": {
        "hi": "सिंचाई दर्ज हो गई ✅ धन्यवाद!",
        "en": "Irrigation recorded ✅ Thank you!",
    },
    "ack_cant": {
        "hi": "सूचना मिल गई। पड़ोसी / KVK को मदद के लिए संदेश भेजा जा रहा है।",
        "en": "Noted. A message is being sent to your neighbour / KVK for help.",
    },
    "ack_frost_yes": {
        "hi": "धन्यवाद! 'पाला दिखा' दर्ज किया गया।",
        "en": "Thank you! 'Frost seen' recorded.",
    },
    "ack_frost_no": {
        "hi": "धन्यवाद! 'पाला नहीं दिखा' दर्ज किया गया।",
        "en": "Thank you! 'No frost' recorded.",
    },
    "no_open_alert": {
        "hi": "अभी आपका कोई अलर्ट उत्तर के लिए प्रतीक्षारत नहीं है।",
        "en": "You have no alert waiting for a reply right now.",
    },
    "voice_unclear": {
        "hi": "आपकी आवाज़ स्पष्ट समझ नहीं आई। कृपया नीचे दिए गए बटन दबाएं:",
        "en": "I could not understand your voice note. Please press a button below:",
    },
    "voice_listening": {"hi": "आवाज़ सुन रहा हूँ… 🎙️", "en": "Listening to your voice note… 🎙️"},
    "stopped": {
        "hi": "ठीक है, शाम की चेतावनी बंद कर दी गई है। फिर शुरू करने के लिए /start लिखें।",
        "en": "Okay, evening warnings are off. To start again, send /start.",
    },
    "invite": {
        "hi": (
            "यह लिंक अपने पड़ोसी को भेजें। वह जुड़ते ही आपका सहायक बन जाएगा, "
            "और आप सिंचाई न कर पाएं तो उसे संदेश जाएगा:\n{link}"
        ),
        "en": (
            "Send this link to your neighbour. Once they join they become your helper, and "
            "they get a message if you cannot irrigate:\n{link}"
        ),
    },
    "fallback": {
        "hi": (
            "पाला पहरेदार: /aaj से आज रात का खतरा देखें, /madad से सब विकल्प, "
            "या चेतावनी संदेश के बटन दबाएं। नया पंजीकरण: /start"
        ),
        "en": (
            "Paala Pehredaar: /aaj shows tonight's risk, /madad lists everything, or press the "
            "buttons on the warning message. New registration: /start"
        ),
    },
    "help": {
        "hi": (
            "🌙 पाला पहरेदार आपके लिए:\n"
            "• हर शाम 5:30 बजे: आज रात पाले की चेतावनी (आवाज़ + संदेश)\n"
            '• बटन दबाएँ या बोलकर जवाब दें: "सिंचाई कर दी" / "नहीं कर सकता"\n'
            "• जवाब न मिले तो आपके पड़ोसी को मदद के लिए संदेश\n"
            '• हर सुबह 7 बजे: "पाला दिखा?" — आपके जवाब से गाँव का अनुमान सुधरता है\n\n'
            "आदेश:\n"
            "/aaj — अभी आज रात का खतरा देखें\n"
            "/invite — पड़ोसी को अपना सहायक बनाएँ\n"
            "/lang — भाषा बदलें (हिन्दी / English)\n"
            "/stop — चेतावनी बंद करें\n"
            "/start — फिर से पंजीकरण\n\n"
            "यह IMD की आधिकारिक सलाह नहीं है; हर संख्या अनुमान है।"
        ),
        "en": (
            "🌙 Paala Pehredaar for you:\n"
            "• Every evening at 5:30 PM: tonight's frost warning (text; Hindi voice if you use Hindi)\n"
            '• Press a button to reply: "Irrigated" / "Can\'t irrigate"\n'
            "• If there is no reply, your neighbour is asked to help\n"
            '• Every morning at 7: "Did you see frost?" — your answer improves the village estimate\n\n'
            "Commands:\n"
            "/aaj — tonight's frost risk right now\n"
            "/invite — make your neighbour your helper\n"
            "/lang — change language (हिन्दी / English)\n"
            "/stop — stop warnings\n"
            "/start — register again\n\n"
            "This is not official IMD advice; every number is an estimate."
        ),
    },
    # Frost risk card (/aaj)
    "risk_title": {
        "hi": "🌙 आज रात {village}: {head}",
        "en": "🌙 Tonight in {village}: {head}",
    },
    "risk_frost": {"hi": "पाला खतरा ❄️", "en": "Frost danger ❄️"},
    "risk_watch": {"hi": "सावधानी ⚠️", "en": "Be careful ⚠️"},
    "risk_none": {"hi": "पाले का खतरा नहीं दिखता ✅", "en": "No frost danger expected ✅"},
    "advice_frost": {
        "hi": "रात 10 बजे से पहले हल्की सिंचाई करें।",
        "en": "Give a light irrigation before 10 PM.",
    },
    "advice_watch": {
        "hi": "खेत पर नज़र रखें; हो सके तो हल्की सिंचाई करें।",
        "en": "Keep an eye on the field; irrigate lightly if you can.",
    },
    "risk_min": {"hi": "न्यूनतम लगभग {t}°C", "en": "minimum about {t}°C"},
    "risk_hours_range": {"hi": "{a}–{b} बजे", "en": "{a}–{b} h"},
    "risk_hours_one": {"hi": "{a} बजे", "en": "{a} h"},
    "risk_issued": {"hi": "पूर्वानुमान {hhmm} बजे का", "en": "forecast issued {hhmm}"},
    "risk_estimate": {"hi": "(अनुमान{issued})", "en": "(estimate{issued})"},
    "risk_fetch_failed": {
        "hi": "माफ़ कीजिए, अभी पूर्वानुमान नहीं मिल पाया। शाम 5:30 बजे की चेतावनी ज़रूर आएगी।",
        "en": "Sorry, the forecast is not available right now. The 5:30 PM warning will still come.",
    },
    # Helper (neighbour) messages
    "helper_button": {"hi": "मैं मदद करूँगा 🤝", "en": "I will help 🤝"},
    "helper_invalid": {
        "hi": "यह मदद अनुरोध अब मान्य नहीं है।",
        "en": "This help request is no longer valid.",
    },
    "helper_already": {
        "hi": "धन्यवाद! मदद पहले ही दर्ज है।",
        "en": "Thank you! Help is already recorded.",
    },
    "helper_thanks": {
        "hi": "धन्यवाद! किसान को बता दिया गया है 🤝",
        "en": "Thank you! The farmer has been told 🤝",
    },
    "helper_coming": {
        "hi": "🤝 {who} जी आज रात सिंचाई में मदद के लिए आ रहे हैं।",
        "en": "🤝 {who} is coming to help with irrigation tonight.",
    },
    "helper_default_name": {"hi": "आपके पड़ोसी", "en": "Your neighbour"},
    "helper_linked": {
        "hi": "🤝 {who} जी अब आपके सहायक हैं। आप सिंचाई न कर पाएं तो उन्हें संदेश जाएगा।",
        "en": "🤝 {who} is now your helper. They get a message if you cannot irrigate.",
    },
    # Escalation alert to the neighbour (Cedar-safe: village and tonight's risk only)
    "esc_risk_FROST": {"hi": "पाला पड़ने का खतरा", "en": "danger of frost"},
    "esc_risk_WATCH": {
        "hi": "कड़ाके की ठंड / पाले की संभावना",
        "en": "very cold, frost possible",
    },
    "esc_risk_NONE": {"hi": "सामान्य", "en": "normal"},
    "esc_alert": {
        "hi": (
            "मदद सूचना · {village}{date}: आज रात {risk} ({code}) है। "
            "गाँव में एक किसान सिंचाई नहीं कर पा रहे हैं — यदि संभव हो तो सहायता करें। (अनुमान)"
        ),
        "en": (
            "Help request · {village}{date}: tonight is {risk} ({code}). "
            "A farmer in the village cannot irrigate — please help if you can. (Estimate)"
        ),
    },
    # 07:00 check
    "morning": {
        "hi": "सुप्रभात {name} जी! कल रात ({date}) क्या आपके खेत में पाला दिखा?",
        "en": "Good morning {name}! Did you see frost in your field last night ({date})?",
    },
    "morning_default_name": {"hi": "किसान", "en": "farmer"},
    # Buttons
    "btn_yes": {"hi": "हाँ ✅", "en": "Yes ✅"},
    "btn_no": {"hi": "नहीं", "en": "No"},
    "btn_irrigated": {"hi": "सिंचाई कर दी ✅", "en": "I irrigated ✅"},
    "btn_cant": {"hi": "नहीं कर सकता ❌", "en": "I can't ❌"},
    "btn_frost_yes": {"hi": "हाँ, पाला दिखा", "en": "Yes, I saw frost"},
    "btn_frost_no": {"hi": "नहीं दिखा", "en": "No frost"},
}

COMMAND_DESCRIPTIONS: dict[str, dict[str, str]] = {
    "aaj": {"hi": "आज रात पाले का खतरा", "en": "Tonight's frost risk"},
    "madad": {"hi": "बॉट क्या कर सकता है", "en": "What the bot can do"},
    "invite": {"hi": "पड़ोसी को सहायक बनाएँ", "en": "Make your neighbour your helper"},
    "lang": {"hi": "भाषा बदलें · Language", "en": "Language · भाषा बदलें"},
    "stop": {"hi": "चेतावनी बंद करें", "en": "Stop warnings"},
    "start": {"hi": "पंजीकरण शुरू करें", "en": "Start registration"},
}
COMMAND_ORDER = ("aaj", "madad", "invite", "lang", "stop", "start")


def normalise(lang: Any) -> str:
    return lang if lang in LANGS else DEFAULT_LANG


def lang_of(farmer: dict[str, Any] | None) -> str:
    return normalise((farmer or {}).get("lang"))


def t(key: str, lang: Any = DEFAULT_LANG, **kwargs: Any) -> str:
    text = TEXTS[key][normalise(lang)]
    return text.format(**kwargs) if kwargs else text


def bot_commands(lang: str) -> list[dict[str, str]]:
    lang = normalise(lang)
    return [{"command": c, "description": COMMAND_DESCRIPTIONS[c][lang]} for c in COMMAND_ORDER]


def lang_keyboard() -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {"text": "हिन्दी", "callback_data": "l:hi"},
                {"text": "English", "callback_data": "l:en"},
            ]
        ]
    }
