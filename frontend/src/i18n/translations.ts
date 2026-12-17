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
  searchPlaceholder: string;
  searchButton: string;
  searchNoResults: string;
  mapSourceAws: string;
  mapSourceFallback: string;
  dataSourceLive: string;
  dataSourcePreview: string;
  minTempLabel: string;
  rawForecastLabel: string;
  soilTempLabel: string;
  hoursAtRiskLabel: string;
  noRiskHours: string;
  villageOffsetLabel: string;
  calibratedHint: string;
  adviceFrost: string;
  adviceWatch: string;
  adviceNone: string;
  freshnessPrefix: string;
  gridDistanceUnit: string;
  allVillagesTitle: string;
  replayPlaceholderTitle: string;
  replayPlaceholderDesc: string;
  replayHonestLabel: string;
  replayNoLoginBadge: string;
  replayPlay: string;
  replayPause: string;
  replayPrev: string;
  replayNext: string;
  replayReset: string;
  replayTimelineTitle: string;
  replayVillagesTitle: string;
  replayStepKinds: {
    decision: string;
    message: string;
    reply: string;
    escalation: string;
    morning_check: string;
    calibration: string;
  };
  consolePlaceholderTitle: string;
  consolePlaceholderDesc: string;
  consoleCognitoBadge: string;
  consoleDemoBadge: string;
  consoleSignInTitle: string;
  consoleUsernameLabel: string;
  consolePasswordLabel: string;
  consoleNewPasswordLabel: string;
  consoleSignInButton: string;
  consoleFillDemoButton: string;
  consoleConfirmNewPasswordButton: string;
  consoleSignOutButton: string;
  consoleAssignedVillage: string;
  consoleCedarTitle: string;
  consoleCedarDesc: string;
  consoleCedarDenyButton: string;
  consoleCedarDenyResult: string;
  consoleEmptyEscalations: string;
  consoleAckButton: string;
  consoleAckedBadge: string;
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
    mapScaffoldDesc: 'किसी भी गाँव के पिन पर टैप करें या नीचे नाम खोजें।',
    searchPlaceholder: 'गाँव खोजें (जैसे Hisar, बरवाला, हांसी)...',
    searchButton: 'खोजें',
    searchNoResults: 'कोई मिलता गाँव नहीं मिला।',
    mapSourceAws: 'Amazon Location मानचित्र',
    mapSourceFallback: 'स्थानीय हिसार क्षेत्र दृश्य',
    dataSourceLive: 'लाइव API डेटा',
    dataSourcePreview: 'प्रीव्यू डेटा (API कनेक्शन के बाद लाइव होगा)',
    minTempLabel: 'समायोजित न्यूनतम तापमान',
    rawForecastLabel: 'ग्रिड पूर्वानुमान',
    soilTempLabel: 'मिट्टी (0 cm)',
    hoursAtRiskLabel: 'जोखिम के घंटे',
    noRiskHours: 'कोई जोखिम घंटा नहीं',
    villageOffsetLabel: 'गाँव सुधार ऑफसेट',
    calibratedHint: 'सुबह 7 बजे के उत्तरों से समायोजित',
    adviceFrost: 'रात 10 बजे से पहले हल्की सिंचाई करें।',
    adviceWatch: 'खेत पर नज़र रखें, हो सके तो हल्की सिंचाई करें।',
    adviceNone: 'आज रात सिंचाई की आवश्यकता नहीं है।',
    freshnessPrefix: 'पूर्वानुमान जारी',
    gridDistanceUnit: 'किमी दूर ग्रिड',
    allVillagesTitle: 'सभी निगरानी वाले गाँव',
    replayPlaceholderTitle: 'जनवरी 2023 पाला रात रीप्ले (17:30 → 07:00 IST)',
    replayPlaceholderDesc:
      'यह वास्तविक 16–17 जनवरी 2023 की पाला रात का बिना-लॉगिन घंटा-दर-घंटा रीप्ले है।',
    replayHonestLabel: 'रिकॉर्ड की गई रात, उस समय जारी पूर्वानुमान (recorded night, forecasts as issued then)',
    replayNoLoginBadge: 'जज / डेमो पथ · बिना लॉगिन',
    replayPlay: 'चलाएं (Play)',
    replayPause: 'रोकें (Pause)',
    replayPrev: 'पिछला चरण',
    replayNext: 'अगला चरण',
    replayReset: 'रीसेट',
    replayTimelineTitle: '17:30 → 07:00 समयरेखा',
    replayVillagesTitle: 'उस रात का गाँववार पूर्वानुमान',
    replayStepKinds: {
      decision: 'नियम निर्णय',
      message: 'संदेश व वॉइस',
      reply: 'किसान उत्तर',
      escalation: 'सहायता अलर्ट',
      morning_check: '07:00 जाँच',
      calibration: 'ऑफसेट सुधार',
    },
    consolePlaceholderTitle: 'केवीके स्वयंसेवक कंसोल',
    consolePlaceholderDesc: 'Cognito साइन-इन और Cedar नीति द्वारा सीमित आज की रात की सहायता सूची।',
    consoleCognitoBadge: 'Amazon Cognito User Pool सक्रिय',
    consoleDemoBadge: 'डेमो प्रीव्यू साइन-इन (Cognito env सेट होने पर लाइव)',
    consoleSignInTitle: 'स्वयंसेवक लॉगिन (उदा. kvk-hisar)',
    consoleUsernameLabel: 'उपयोगकर्ता नाम (Username)',
    consolePasswordLabel: 'पासवर्ड (Password)',
    consoleNewPasswordLabel: 'नया पासवर्ड सेट करें',
    consoleSignInButton: 'साइन इन करें',
    consoleFillDemoButton: 'डेमो यूज़र kvk-hisar भरें',
    consoleConfirmNewPasswordButton: 'नया पासवर्ड सहेजें',
    consoleSignOutButton: 'साइन आउट',
    consoleAssignedVillage: 'नियत गाँव (Cedar द्वारा सीमित)',
    consoleCedarTitle: 'Cedar गोपनीयता नीति सक्रिय',
    consoleCedarDesc:
      'ALLOW: केवल आपके गाँव के आज रात के अलर्ट व स्वीकृति। DENY: किसान का इतिहास या सटीक GPS लोकेशन।',
    consoleCedarDenyButton: 'किसान इतिहास मांगें (Cedar Deny जाँच)',
    consoleCedarDenyResult:
      'DENY (403) — Cedar नीति forbid ViewFarmerHistory & ViewExactLocation जब principal.role == "kvk"',
    consoleEmptyEscalations: 'आपके गाँव में आज रात कोई लंबित सहायता अलर्ट नहीं है।',
    consoleAckButton: 'सहायता स्वीकार करें (Acknowledge)',
    consoleAckedBadge: 'स्वीकृत',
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
    mapScaffoldDesc: 'Tap any village pin or search by name below.',
    searchPlaceholder: 'Search village (e.g. Hisar, Barwala, Hansi)...',
    searchButton: 'Search',
    searchNoResults: 'No matching village found.',
    mapSourceAws: 'Amazon Location Map',
    mapSourceFallback: 'Local Hisar sector view',
    dataSourceLive: 'Live API data',
    dataSourcePreview: 'Preview data (switches to live once API URL is set)',
    minTempLabel: 'Adjusted min temp',
    rawForecastLabel: 'Grid forecast',
    soilTempLabel: 'Soil (0 cm)',
    hoursAtRiskLabel: 'Hours at risk',
    noRiskHours: 'No risk hours',
    villageOffsetLabel: 'Village offset',
    calibratedHint: 'Calibrated from 7 AM farmer answers',
    adviceFrost: 'Give light irrigation before 10 PM.',
    adviceWatch: 'Watch the field; irrigate lightly if possible.',
    adviceNone: 'No frost irrigation needed tonight.',
    freshnessPrefix: 'Forecast issued',
    gridDistanceUnit: 'km grid distance',
    allVillagesTitle: 'All monitored villages',
    replayPlaceholderTitle: 'Jan 2023 Frost Night Replay (17:30 → 07:00 IST)',
    replayPlaceholderDesc:
      'Play the real 16–17 Jan 2023 frost night hour by hour without signing in.',
    replayHonestLabel: 'recorded night, forecasts as issued then',
    replayNoLoginBadge: 'Judge path · No login required',
    replayPlay: 'Play',
    replayPause: 'Pause',
    replayPrev: 'Prev',
    replayNext: 'Next',
    replayReset: 'Reset',
    replayTimelineTitle: '17:30 → 07:00 Timeline',
    replayVillagesTitle: 'As-issued village forecasts for that night',
    replayStepKinds: {
      decision: 'Rule decision',
      message: 'Message & voice',
      reply: 'Farmer reply',
      escalation: 'Escalation',
      morning_check: '07:00 check',
      calibration: 'Calibration',
    },
    consolePlaceholderTitle: 'KVK Volunteer Console',
    consolePlaceholderDesc: 'Cognito sign-in and Cedar-scoped escalations for your assigned village.',
    consoleCognitoBadge: 'Amazon Cognito User Pool active',
    consoleDemoBadge: 'Demo preview sign-in (switches to Cognito when pool env vars are set)',
    consoleSignInTitle: 'Volunteer Sign-In (e.g. kvk-hisar)',
    consoleUsernameLabel: 'Username',
    consolePasswordLabel: 'Password',
    consoleNewPasswordLabel: 'Set new password',
    consoleSignInButton: 'Sign in',
    consoleFillDemoButton: 'Fill demo user kvk-hisar',
    consoleConfirmNewPasswordButton: 'Save new password',
    consoleSignOutButton: 'Sign out',
    consoleAssignedVillage: 'Assigned village (Cedar-scoped)',
    consoleCedarTitle: 'Cedar privacy policy enforced',
    consoleCedarDesc:
      'ALLOW: Tonight’s alerts & acknowledge for your village only. DENY: Farmer history & exact GPS.',
    consoleCedarDenyButton: 'Request farmer history (Cedar Deny demo)',
    consoleCedarDenyResult:
      'DENY (403) — Cedar policy forbids ViewFarmerHistory & ViewExactLocation for principal.role == "kvk"',
    consoleEmptyEscalations: 'No pending escalations for your village tonight.',
    consoleAckButton: 'Acknowledge',
    consoleAckedBadge: 'Acknowledged',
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
