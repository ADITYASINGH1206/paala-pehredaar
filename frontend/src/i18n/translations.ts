export type Lang = 'hi' | 'en';

export interface TranslationStrings {
  appName: string;
  tagline: string;
  navTonight: string;
  navReplay: string;
  navConsole: string;
  toggleLangLabel: string;
  toggleLangButton: string;
  heroBadge: string;
  heroTitle: string;
  heroSubtitle: string;
  hardPartTitle: string;
  hardPartBody: string;
  ctaReplay: string;
  ctaConsole: string;
  loopTitle: string;
  loopStep1Title: string;
  loopStep1Desc: string;
  loopStep2Title: string;
  loopStep2Desc: string;
  loopStep3Title: string;
  loopStep3Desc: string;
  loopStep4Title: string;
  loopStep4Desc: string;
  mapScaffoldTitle: string;
  mapScaffoldDesc: string;
  replayPlaceholderTitle: string;
  replayPlaceholderDesc: string;
  consolePlaceholderTitle: string;
  consolePlaceholderDesc: string;
  footerLimits: string;
  footerCredits: string;
  estimateTag: string;
  riskLabels: {
    NONE: string;
    WATCH: string;
    FROST: string;
  };
}

export const translations: Record<Lang, TranslationStrings> = {
  hi: {
    appName: 'पाला पहरेदार',
    tagline: 'आलू और सरसों की फसल के लिए रात का पाला सुरक्षा कवच',
    navTonight: 'आज की रात',
    navReplay: 'जनवरी 2023 रीप्ले',
    navConsole: 'केवीके कंसोल',
    toggleLangLabel: 'भाषा बदलें',
    toggleLangButton: 'English',
    heroBadge: 'हिसार, हरियाणा · शाम 5:30 और सुबह 7:00 IST',
    heroTitle: 'क्या आज रात आपके खेत में पाला पड़ेगा?',
    heroSubtitle:
      'शाम 5:30 बजे हर किसान को अपने खेत के लिए हिंदी वॉइस नोट मिलता है। सिंचाई न कर पाने पर पड़ोसी या केवीके को सूचना जाती है, और सुबह 7 बजे "पाला दिखा?" से गाँव का तापमान सुधार सीखा जाता है।',
    hardPartTitle: 'असली चुनौती',
    hardPartBody:
      'मौसम पूर्वानुमान का ग्रिड कई किलोमीटर चौड़ा होता है और निचले खेत अधिक ठंडे रहते हैं — इसलिए सुबह 7 बजे किसानों के जवाब से हर गाँव का पाला सुधार सीखा जाता है।',
    ctaReplay: 'जनवरी 2023 की रात चलाएं (बिना लॉगिन)',
    ctaConsole: 'केवीके स्वयंसेवक कंसोल',
    loopTitle: 'एक रात का पूरा चक्र',
    loopStep1Title: '5:30 PM · खेत का पूर्वानुमान व नियम',
    loopStep1Desc: 'Open-Meteo से रात का तापमान, ओस, बादल और हवा देखकर पाले का निर्णय (अनुमान)।',
    loopStep2Title: 'हिंदी वॉइस नोट · Telegram',
    loopStep2Desc: 'किसान को सरल हिंदी संदेश व ऑडियो: "सिंचाई कर दी" या "नहीं कर सकता"।',
    loopStep3Title: '45 मिनट प्रतीक्षा व सहायता',
    loopStep3Desc: 'जवाब न मिलने या असमर्थ होने पर Cedar नीति के तहत पड़ोसी या केवीके को अलर्ट।',
    loopStep4Title: '7:00 AM · गाँव का सुधार',
    loopStep4Desc: '"पाला दिखा?" के जवाब से गाँव का ऑफसेट ±0.5 °C में अपने-आप सुधरता है।',
    mapScaffoldTitle: 'गाँव मानचित्र और आज रात का जोखिम',
    mapScaffoldDesc: 'हिसार जिले के गाँवों का लाइव पाला जोखिम और डेटा ताज़गी कार्ड यहाँ दिखेगा।',
    replayPlaceholderTitle: 'जनवरी 2023 पाला रात रीप्ले',
    replayPlaceholderDesc: 'न्यायाधीशों और दर्शकों के लिए बिना लॉगिन घंटे-दर-घंटे रीप्ले प्लेयर।',
    consolePlaceholderTitle: 'केवीके स्वयंसेवक कंसोल',
    consolePlaceholderDesc: 'Cognito साइन-इन और Cedar नीति द्वारा सीमित आज की रात की सहायता सूची।',
    footerLimits:
      'यह IMD की आधिकारिक सलाह नहीं है। हर संख्या मॉडल अनुमान (अनुमान / estimate) है।',
    footerCredits: 'मौसम डेटा: Open-Meteo.com (CC BY 4.0) · AWS ap-south-1 पर निर्मित',
    estimateTag: 'अनुमान / estimate',
    riskLabels: {
      NONE: 'खतरा नहीं',
      WATCH: 'सावधानी',
      FROST: 'पाला खतरा',
    },
  },
  en: {
    appName: 'Paala Pehredaar',
    tagline: 'A frost-night guard for potato and mustard farmers',
    navTonight: 'Tonight',
    navReplay: 'Jan 2023 Replay',
    navConsole: 'KVK Console',
    toggleLangLabel: 'Switch language',
    toggleLangButton: 'हिन्दी',
    heroBadge: 'Hisar, Haryana · 17:30 & 07:00 IST',
    heroTitle: 'Is tonight a frost night for your field?',
    heroSubtitle:
      'At 5:30 PM a farmer gets a Hindi voice note for his field. If he cannot irrigate, a neighbour or KVK volunteer is alerted. At 7 AM, "Frost seen?" teaches each village’s local cold offset.',
    hardPartTitle: 'The hard part',
    hardPartBody:
      'Forecast grids are kilometres wide and low-lying fields run colder — so each village’s threshold correction is learned from the farmers’ 7 AM answers.',
    ctaReplay: 'Play Jan 2023 frost night (No login)',
    ctaConsole: 'KVK Volunteer Console',
    loopTitle: 'How one frost night runs',
    loopStep1Title: '5:30 PM · Field forecast & rule',
    loopStep1Desc: 'Deterministic frost rule over night temp, cloud, wind & soil temp (estimate).',
    loopStep2Title: 'Hindi voice note · Telegram',
    loopStep2Desc: 'Polly Kajal voice note + two clear buttons: "Irrigated" or "Cannot".',
    loopStep3Title: '45-min wait & escalation',
    loopStep3Desc: 'On timeout or "cannot", Cedar-checked alert reaches a neighbour or KVK.',
    loopStep4Title: '7:00 AM · Village calibration',
    loopStep4Desc: 'Morning ground-truth answers shift the village offset in 0.5 °C steps.',
    mapScaffoldTitle: 'Village map & tonight’s risk',
    mapScaffoldDesc: 'Interactive Hisar farm map and per-village freshness cards load here.',
    replayPlaceholderTitle: 'Jan 2023 Frost Night Replay',
    replayPlaceholderDesc: 'No-login hour-by-hour replay player for judges using as-issued forecasts.',
    consolePlaceholderTitle: 'KVK Volunteer Console',
    consolePlaceholderDesc: 'Cognito sign-in and Cedar-scoped escalations for your assigned village.',
    footerLimits:
      'Not an official IMD advisory. Every forecast figure is a grid estimate (अनुमान).',
    footerCredits: 'Weather data by Open-Meteo.com (CC BY 4.0) · Built on AWS ap-south-1',
    estimateTag: 'अनुमान / estimate',
    riskLabels: {
      NONE: 'NONE',
      WATCH: 'WATCH',
      FROST: 'FROST',
    },
  },
};
