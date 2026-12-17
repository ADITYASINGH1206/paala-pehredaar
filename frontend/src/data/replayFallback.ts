import type { ReplayNight } from '../types/domain';

export const DEFAULT_REPLAY_DATE = '2023-01-16';

export const REPLAY_JAN_2023_FALLBACK: ReplayNight = {
  date: '2023-01-16',
  sourceNoteEn:
    'Recorded night (16–17 Jan 2023, Hisar cold wave) · forecasts as issued then via Open-Meteo Historical Forecast API',
  sourceNoteHi:
    'रिकॉर्ड की गई रात (16–17 जनवरी 2023, हिसार शीतलहर) · उस समय जारी पूर्वानुमान के आधार पर',
  villages: [
    {
      villageId: 'hisar',
      name: 'Hisar',
      nameHi: 'हिसार',
      district: 'Hisar',
      lat: 29.15,
      lon: 75.72,
      offsetC: -0.5,
      risk: 'FROST',
      minTempC: 1.4,
      adjMinTempC: 0.9,
      soilMinC: 0.5,
      cloudMeanPct: 6,
      windMeanMs: 1.0,
      hoursAtRisk: ['02:00', '03:00', '04:00', '05:00', '06:00'],
      forecastIssuedAt: '2023-01-16T14:00:00+05:30',
      gridDistanceKm: 3.2,
      reason: 'Adjusted min 0.9°C, clear sky (6%), calm wind (1.0 m/s)',
    },
    {
      villageId: 'barwala',
      name: 'Barwala',
      nameHi: 'बरवाला',
      district: 'Hisar',
      lat: 29.37,
      lon: 75.9,
      offsetC: 0.0,
      risk: 'FROST',
      minTempC: 1.8,
      adjMinTempC: 1.8,
      soilMinC: 1.1,
      cloudMeanPct: 9,
      windMeanMs: 1.2,
      hoursAtRisk: ['03:00', '04:00', '05:00', '06:00'],
      forecastIssuedAt: '2023-01-16T14:00:00+05:30',
      gridDistanceKm: 2.8,
      reason: 'Adjusted min 1.8°C, clear sky (9%), calm wind (1.2 m/s)',
    },
    {
      villageId: 'hansi',
      name: 'Hansi',
      nameHi: 'हांसी',
      district: 'Hisar',
      lat: 29.1,
      lon: 75.97,
      offsetC: 0.0,
      risk: 'WATCH',
      minTempC: 2.9,
      adjMinTempC: 2.9,
      soilMinC: 2.2,
      cloudMeanPct: 18,
      windMeanMs: 1.7,
      hoursAtRisk: ['04:00', '05:00'],
      forecastIssuedAt: '2023-01-16T14:00:00+05:30',
      gridDistanceKm: 3.9,
      reason: 'Adjusted min 2.9°C, mostly clear sky (18%)',
    },
  ],
  events: [
    {
      time: '17:30',
      kind: 'decision',
      farmerId: 'demo-balwinder',
      farmerLabel: 'Balwinder · हिसार',
      villageName: 'Hisar',
      villageNameHi: 'हिसार',
      risk: 'FROST',
      detailEn:
        'EventBridge Scheduler triggers 17:30 IST run. Frost rule decides FROST (adj min 0.9°C, clear sky 6%, calm wind 1.0 m/s, 02:00–06:00).',
      detailHi:
        'शाम 5:30 IST पर नियम चला: हिसार के लिए पाला खतरा (FROST) — समायोजित न्यूनतम 0.9°C, साफ आसमान (6%), शांत हवा (1.0 m/s)।',
    },
    {
      time: '17:32',
      kind: 'message',
      farmerId: 'demo-balwinder',
      farmerLabel: 'Balwinder · हिसार',
      villageName: 'Hisar',
      villageNameHi: 'हिसार',
      risk: 'FROST',
      detailEn:
        'Bedrock Nova Lite (guarded + number-checked) words Hindi alert; Polly Kajal sends 19s voice note + buttons to Telegram. Execution pauses at waitForTaskToken.',
      detailHi:
        'Bedrock ने सरल हिंदी संदेश लिखा और Polly (Kajal) ने 19 सेकंड का वॉइस नोट Telegram पर भेजा। Step Functions जवाब की प्रतीक्षा में रुका।',
    },
    {
      time: '17:48',
      kind: 'reply',
      farmerId: 'demo-sunita',
      farmerLabel: 'Sunita · बरवाला',
      villageName: 'Barwala',
      villageNameHi: 'बरवाला',
      risk: 'FROST',
      detailEn:
        'Sunita taps "सिंचाई कर दी ✅" (Irrigated). SendTaskSuccess resumes her execution directly to RecordNight.',
      detailHi:
        'सुनीता ने "सिंचाई कर दी ✅" बटन दबाया। SendTaskSuccess से उनका चक्र पूरा होकर रिकॉर्ड हो गया।',
    },
    {
      time: '18:12',
      kind: 'reply',
      farmerId: 'demo-balwinder',
      farmerLabel: 'Balwinder · हिसार',
      villageName: 'Hisar',
      villageNameHi: 'हिसार',
      risk: 'FROST',
      detailEn:
        'Balwinder replies by Hindi voice note ("आज ट्यूबवेल की लाइट नहीं है, नहीं कर सकता"). Transcribe hi-IN parses intent: cant.',
      detailHi:
        'बलविंदर ने बोलकर जवाब दिया: "आज ट्यूबवेल की लाइट नहीं है, नहीं कर सकता"। Transcribe (hi-IN) ने इसे "cant" पहचाना।',
    },
    {
      time: '18:13',
      kind: 'escalation',
      farmerId: 'demo-balwinder',
      farmerLabel: 'Balwinder · हिसार',
      villageName: 'Hisar',
      villageNameHi: 'हिसार',
      risk: 'FROST',
      detailEn:
        'Cedar policy ALLOWs neighbour Gurpreet (same village, consent=true) to see tonight’s risk only (exact GPS & history DENIED). Escalation alert sent.',
      detailHi:
        'Cedar नीति ने पड़ोसी गुरप्रीत को केवल आज रात का जोखिम व गाँव देखने की अनुमति (ALLOW) दी; सटीक लोकेशन व इतिहास छिपा रहा।',
    },
    {
      time: '03:00',
      kind: 'decision',
      farmerId: 'demo-balwinder',
      farmerLabel: 'Hisar & Barwala · रात के घंटे',
      villageName: 'Hisar',
      villageNameHi: 'हिसार',
      risk: 'FROST',
      detailEn:
        'Peak radiation cooling window (02:00–06:00 IST): air temp drops to 1.4°C, surface soil temp near 0.5°C across low-lying Hisar fields.',
      detailHi:
        'अधिकतम ठंड के घंटे (02:00–06:00 IST): हवा का तापमान 1.4°C और सतह मिट्टी ~0.5°C पर दर्ज अनुमान।',
    },
    {
      time: '07:00',
      kind: 'morning_check',
      farmerId: 'demo-balwinder',
      farmerLabel: 'All farmers · हिसार',
      villageName: 'Hisar',
      villageNameHi: 'हिसार',
      detailEn:
        '07:00 IST check sent: "पाला दिखा? हाँ / नहीं". Farmers in Hisar and Agroha report ground frost seen ("हाँ").',
      detailHi:
        'सुबह 7:00 बजे हर किसान को सवाल गया: "पाला दिखा? हाँ / नहीं"। हिसार व अग्रोहा से "हाँ" उत्तर मिले।',
    },
    {
      time: '07:15',
      kind: 'calibration',
      farmerId: 'demo-agroha',
      farmerLabel: 'Agroha · गाँव सुधार',
      villageName: 'Agroha',
      villageNameHi: 'अग्रोहा',
      detailEn:
        'Calibration Lambda shifts Agroha village offset by −0.5°C (0.0°C → −0.5°C) with audit entry stored in DynamoDB for tomorrow night.',
      detailHi:
        'Calibration Lambda ने अग्रोहा का गाँव ऑफसेट −0.5°C (0.0°C → −0.5°C) किया और ऑडिट रिकॉर्ड DynamoDB में सहेजा।',
    },
  ],
};
