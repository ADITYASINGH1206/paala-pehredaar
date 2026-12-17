import { useEffect, useState } from 'react';
import {
  ArrowRight,
  BellRing,
  Brain,
  Clock,
  Cloud,
  Database,
  Droplets,
  Gauge,
  History,
  Lock,
  MapPin,
  Mic,
  Radio,
  ShieldCheck,
  Smartphone,
  Snowflake,
  Sprout,
  ThermometerSnowflake,
  Timer,
  Users,
  Volume2,
  Workflow,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { BrandLink } from '../components/Brand';
import { FieldSilhouette, FrostFlakes, Moon, Starfield } from '../components/NightScene';
import { TelegramPhone, type ChatMessage } from '../components/TelegramPhone';
import { LanguageToggle, ThemeToggle } from '../components/Toggles';
import { useLanguage } from '../i18n/useLanguage';
import { useTr } from '../i18n/useTr';

const ALERT_HI =
  'आज रात पाला पड़ सकता है। बरवाला में रात 02:00 से 06:00 बजे तक तापमान लगभग 0.8°C तक जा सकता है। रात 10 बजे से पहले हल्की सिंचाई करें। (अनुमान, पूर्वानुमान 17:05 बजे का)';

/** Hero phone that plays the evening conversation on a loop. */
function HeroPhone() {
  const tr = useTr();
  const [step, setStep] = useState(0);
  useEffect(() => {
    const id = window.setInterval(() => setStep((s) => (s + 1) % 6), 2200);
    return () => window.clearInterval(id);
  }, []);

  const all: ChatMessage[] = [
    { id: 'v', from: 'bot', kind: 'voice', seconds: 14, time: '17:30', caption: 'Amazon Polly · hi-IN', playing: step === 1 },
    { id: 't', from: 'bot', kind: 'text', text: ALERT_HI, time: '17:30' },
    { id: 'r', from: 'farmer', kind: 'text', text: 'सिंचाई कर दी ✅', time: '17:42' },
    { id: 'a', from: 'bot', kind: 'text', text: 'सिंचाई दर्ज हो गई ✅ धन्यवाद!', time: '17:42' },
  ];
  const shown = all.slice(0, Math.min(all.length, step + 1));
  return (
    <TelegramPhone
      messages={shown}
      subtitle={tr('bot · Balwinder, Barwala', 'बॉट · बलविंदर, बरवाला')}
      buttons={step < 2 ? [{ label: 'सिंचाई कर दी ✅' }, { label: 'नहीं कर सकता ❌' }] : []}
    />
  );
}

function SectionTitle({ kicker, title, body }: { kicker: string; title: string; body?: string }) {
  return (
    <div className="max-w-3xl">
      <p className="text-xs font-bold uppercase tracking-[0.2em] text-sky-700 dark:text-ice-300">{kicker}</p>
      <h2 className="mt-2 font-display text-3xl sm:text-4xl font-bold leading-tight text-slate-900 dark:text-white">
        {title}
      </h2>
      {body && <p className="mt-3 text-base sm:text-lg text-slate-600 dark:text-slate-300 leading-relaxed">{body}</p>}
    </div>
  );
}

export function LandingPage() {
  const { t } = useLanguage();
  const tr = useTr();

  const problems = [
    {
      icon: ThermometerSnowflake,
      title: tr('One night can cost a season', 'एक रात में पूरी फ़सल'),
      body: tr(
        'On a clear, still winter night the air near the ground can drop below about 2 °C. Frost burns potato leaves and mustard flowers within hours.',
        'साफ़ और शांत सर्द रात में ज़मीन के पास हवा लगभग 2 °C से नीचे जा सकती है। पाला कुछ ही घंटों में आलू की पत्तियाँ और सरसों के फूल झुलसा देता है।',
      ),
    },
    {
      icon: Droplets,
      title: tr('The fix is cheap, but has to be on time', 'बचाव सस्ता है, पर समय पर'),
      body: tr(
        'A light irrigation before about 10 PM keeps the field warmer, because wet soil holds and releases heat. Water after midnight is too late.',
        'रात लगभग 10 बजे से पहले हल्की सिंचाई खेत को गर्म रखती है, क्योंकि गीली मिट्टी गर्मी रोककर छोड़ती है। आधी रात के बाद पानी देर से है।',
      ),
    },
    {
      icon: MapPin,
      title: tr('Forecasts are not about his field', 'पूर्वानुमान उसके खेत का नहीं'),
      body: tr(
        'Weather apps give a city or a grid cell several kilometres wide. Low-lying fields run colder than the forecast, so the farmer has to guess.',
        'मौसम ऐप शहर या कई किलोमीटर चौड़े ग्रिड का अनुमान देते हैं। निचले खेत ज़्यादा ठंडे रहते हैं, इसलिए किसान को अंदाज़ा लगाना पड़ता है।',
      ),
    },
  ];

  const night = [
    {
      time: '17:30',
      icon: Volume2,
      title: tr('A Hindi voice note for his field', 'उसके खेत के लिए हिंदी वॉइस नोट'),
      body: tr(
        'A fixed rule checks tonight\'s forecast for his village. If frost is likely, he hears it in Hindi, with the forecast time and the word "estimate".',
        'एक तय नियम उसके गाँव का आज रात का पूर्वानुमान जाँचता है। पाले की संभावना हो तो वह हिंदी में सुनता है, पूर्वानुमान के समय और "अनुमान" शब्द के साथ।',
      ),
      aws: 'EventBridge Scheduler · Lambda · Bedrock · Polly',
    },
    {
      time: '17:31',
      icon: Smartphone,
      title: tr('He taps a button or speaks', 'वह बटन दबाता है या बोलता है'),
      body: tr(
        '"Irrigated" or "Can\'t". A spoken Hindi reply works too, for farmers who do not type.',
        '"सिंचाई कर दी" या "नहीं कर सकता"। बोलकर हिंदी जवाब भी चलता है, उनके लिए जो टाइप नहीं करते।',
      ),
      aws: 'API Gateway · Transcribe hi-IN',
    },
    {
      time: '18:15',
      icon: BellRing,
      title: tr('If he can\'t, a neighbour is asked', 'वह न कर सके तो पड़ोसी को सूचना'),
      body: tr(
        'On "can\'t", or after 45 minutes of silence, a neighbour or KVK volunteer gets an alert. They see tonight\'s risk and the village, never his history or exact location.',
        '"नहीं कर सकता" पर, या 45 मिनट चुप्पी के बाद, पड़ोसी या KVK स्वयंसेवक को अलर्ट जाता है। उन्हें आज रात का खतरा और गाँव दिखता है, उसका इतिहास या सटीक लोकेशन कभी नहीं।',
      ),
      aws: 'Step Functions waitForTaskToken · Cedar',
    },
    {
      time: '07:00',
      icon: Sprout,
      title: tr('"Did you see frost?"', '"पाला दिखा?"'),
      body: tr(
        'Every morning each farmer answers yes or no. Those answers move the village\'s frost threshold, so the next warning fits his fields better.',
        'हर सुबह हर किसान हाँ या ना में जवाब देता है। इन जवाबों से गाँव की पाला सीमा बदलती है, ताकि अगली चेतावनी उसके खेतों पर बेहतर बैठे।',
      ),
      aws: 'DynamoDB · calibration Lambda',
    },
  ];

  const services = [
    { icon: Workflow, name: 'Step Functions', job: tr('One run per farmer per night; waits for his reply, then escalates', 'हर किसान की हर रात एक रन; जवाब का इंतज़ार, फिर सहायता') },
    { icon: Timer, name: 'EventBridge Scheduler', job: tr('17:30 and 07:00 in Asia/Kolkata time', 'Asia/Kolkata समय में 17:30 और 07:00') },
    { icon: Brain, name: 'Bedrock Nova Lite + Guardrail', job: tr('Rewords advice simply; a number check falls back to the template', 'सलाह को सरल शब्दों में; संख्या जाँच विफल हो तो टेम्पलेट') },
    { icon: Volume2, name: 'Amazon Polly', job: tr('Hindi voice note (Kajal, hi-IN)', 'हिंदी वॉइस नोट (Kajal, hi-IN)') },
    { icon: Mic, name: 'Amazon Transcribe', job: tr('Spoken Hindi reply into an intent', 'बोले गए हिंदी जवाब से इरादा') },
    { icon: Lock, name: 'Cedar', job: tr('Decides exactly what a helper may see', 'तय करता है कि सहायक क्या देख सकता है') },
    { icon: Users, name: 'Amazon Cognito', job: tr('Sign-in for KVK volunteers', 'KVK स्वयंसेवकों का साइन-इन') },
    { icon: MapPin, name: 'Amazon Location', job: tr('Village map and search', 'गाँव का नक्शा और खोज') },
    { icon: Database, name: 'DynamoDB + S3', job: tr('Farmers, nights, offsets, tokens; forecast cache and audio', 'किसान, रातें, ऑफ़सेट, टोकन; पूर्वानुमान कैश और ऑडियो') },
    { icon: Radio, name: 'API Gateway + Lambda', job: tr('Telegram webhook and the read API', 'Telegram वेबहुक और API') },
    { icon: Gauge, name: 'CloudWatch + X-Ray', job: tr('Dashboard, alarms and traces for every night', 'हर रात का डैशबोर्ड, अलार्म और ट्रेस') },
    { icon: Cloud, name: 'Amplify + SAM', job: tr('This site, and all infrastructure as code', 'यह साइट, और पूरा इन्फ्रा कोड के रूप में') },
  ];

  const tryCards = [
    { to: '/app', icon: MapPin, title: t.navTonight, body: tr('Map and risk card for every village', 'हर गाँव का नक्शा और जोखिम कार्ड') },
    { to: '/app/farmer', icon: Smartphone, title: tr("Farmer's phone", 'किसान का फ़ोन'), body: tr('Play one night and watch each AWS step light up', 'एक रात चलाएँ और हर AWS कदम देखें') },
    { to: '/app/replay', icon: History, title: t.navReplay, body: tr('A real Haryana frost night, no login', 'हरियाणा की असली पाला रात, बिना लॉगिन') },
    { to: '/app/console', icon: ShieldCheck, title: t.navConsole, body: tr('Volunteer view, scoped by Cedar', 'Cedar से सीमित स्वयंसेवक दृश्य') },
    { to: '/app/aws', icon: Cloud, title: tr('On AWS', 'AWS पर'), body: tr('Architecture, live health and cost', 'आर्किटेक्चर, लाइव हेल्थ और लागत') },
  ];

  return (
    <div className="min-h-screen bg-soil text-slate-900 dark:bg-night-950 dark:text-slate-100">
      {/* HERO */}
      <section className="relative overflow-hidden day-sky dark:night-sky">
        <Starfield />
        <Moon />
        <FrostFlakes />
        <header className="relative z-20 max-w-6xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
          <BrandLink />
          <nav className="hidden md:flex items-center gap-1 text-sm font-semibold text-slate-700 dark:text-slate-300">
            <a href="#problem" className="px-3 py-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/10">{tr('Problem', 'समस्या')}</a>
            <a href="#night" className="px-3 py-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/10">{tr('How it works', 'कैसे काम करता है')}</a>
            <a href="#aws" className="px-3 py-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/10">AWS</a>
          </nav>
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <LanguageToggle />
          </div>
        </header>

        <div className="relative z-10 max-w-6xl mx-auto px-4 pt-8 sm:pt-14 pb-44 sm:pb-56 grid lg:grid-cols-[1.15fr_1fr] gap-10 items-center">
          <div className="animate-rise">
            <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full glass text-xs sm:text-sm font-semibold text-sky-800 dark:text-ice-200">
              <Snowflake className="w-4 h-4" aria-hidden="true" />
              {tr('For potato and mustard farmers · Hisar, Haryana', 'आलू और सरसों के किसानों के लिए · हिसार, हरियाणा')}
            </span>
            <h1 className="mt-5 font-display text-4xl sm:text-5xl lg:text-6xl font-bold leading-[1.08] tracking-tight">
              {tr('One frosty night can take a whole season.', 'एक पाले की रात पूरी फ़सल ले सकती है।')}{' '}
              <span className="text-gradient">{tr('We warn the farmer by 5:30 PM.', 'हम शाम 5:30 तक किसान को बता देते हैं।')}</span>
            </h1>
            <p className="mt-5 text-lg text-slate-700 dark:text-slate-300 leading-relaxed max-w-xl">
              {tr(
                'Paala Pehredaar ("frost guard") sends a Hindi voice note telling each farmer whether tonight is a frost night for his field. If he can\'t water the field in time, a neighbour is asked to help. Every morning his answer makes the next warning better.',
                'पाला पहरेदार हर किसान को हिंदी वॉइस नोट भेजता है कि आज रात उसके खेत में पाला पड़ेगा या नहीं। अगर वह समय पर सिंचाई न कर सके, तो पड़ोसी से मदद माँगी जाती है। हर सुबह उसका जवाब अगली चेतावनी को बेहतर बनाता है।',
              )}
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link
                to="/app"
                data-testid="cta-open-app"
                className="min-h-[52px] px-6 rounded-2xl bg-slate-900 text-white dark:bg-ice-400 dark:text-night-950 font-bold text-base inline-flex items-center gap-2 shadow-lg shadow-sky-900/20 hover:-translate-y-0.5 transition-transform dark:animate-pulseRing"
              >
                {tr('Open the app', 'ऐप खोलें')}
                <ArrowRight className="w-5 h-5" aria-hidden="true" />
              </Link>
              <Link
                to="/app/replay"
                className="min-h-[52px] px-6 rounded-2xl glass font-bold text-base inline-flex items-center gap-2 hover:bg-white dark:hover:bg-white/10 transition-colors"
              >
                <History className="w-5 h-5" aria-hidden="true" />
                {tr('Replay a real frost night', 'असली पाला रात देखें')}
              </Link>
            </div>
            <dl className="mt-8 grid grid-cols-3 gap-3 max-w-lg">
              {[
                { k: '17:30', v: tr('evening alert', 'शाम की चेतावनी') },
                { k: '45 min', v: tr('then a neighbour', 'फिर पड़ोसी') },
                { k: '07:00', v: tr('morning check', 'सुबह की जाँच') },
              ].map((x) => (
                <div key={x.k} className="rounded-2xl glass px-3 py-3">
                  <dt className="font-display text-2xl font-bold text-sky-800 dark:text-ice-200">{x.k}</dt>
                  <dd className="text-xs sm:text-sm text-slate-600 dark:text-slate-400">{x.v}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div className="relative animate-rise [animation-delay:150ms]">
            <div className="absolute -inset-10 rounded-full bg-sky-400/20 dark:bg-ice-400/10 blur-3xl" aria-hidden="true" />
            <HeroPhone />
          </div>
        </div>
        <FieldSilhouette />
      </section>

      {/* PROBLEM */}
      <section id="problem" className="max-w-6xl mx-auto px-4 py-16 sm:py-24">
        <SectionTitle
          kicker={tr('The problem', 'समस्या')}
          title={tr('Frost is decided in one evening', 'पाले का फ़ैसला एक शाम में होता है')}
          body={tr(
            'Balwinder, 52, grows potato and mustard on 4 acres near Hisar. On a December evening he has to decide by 10 PM whether to run the tube-well. Today that is a guess.',
            'बलविंदर, 52, हिसार के पास 4 एकड़ में आलू और सरसों उगाते हैं। दिसंबर की शाम उन्हें रात 10 बजे तक तय करना है कि ट्यूबवेल चलाएँ या नहीं। आज यह अंदाज़ा है।',
          )}
        />
        <div className="mt-10 grid md:grid-cols-3 gap-4">
          {problems.map(({ icon: Icon, title, body }) => (
            <article key={title} className="rounded-3xl glass p-6 hover:-translate-y-1 transition-transform">
              <span className="h-12 w-12 rounded-2xl bg-sky-100 text-sky-700 dark:bg-ice-400/15 dark:text-ice-300 inline-flex items-center justify-center">
                <Icon className="w-6 h-6" aria-hidden="true" />
              </span>
              <h3 className="mt-4 text-xl font-bold">{title}</h3>
              <p className="mt-2 text-slate-600 dark:text-slate-300 leading-relaxed">{body}</p>
            </article>
          ))}
        </div>
      </section>

      {/* ONE NIGHT */}
      <section id="night" className="relative overflow-hidden border-y border-slate-200 dark:border-white/10 bg-white/60 dark:bg-night-900/60">
        <div className="max-w-6xl mx-auto px-4 py-16 sm:py-24">
          <SectionTitle
            kicker={tr('One night with Paala Pehredaar', 'पाला पहरेदार के साथ एक रात')}
            title={tr('From the forecast to the field, and back', 'पूर्वानुमान से खेत तक, और वापस')}
          />
          <ol className="mt-12 relative grid gap-6 md:grid-cols-4">
            <div aria-hidden="true" className="hidden md:block absolute top-7 left-[6%] right-[6%] h-px border-t-2 border-dashed border-sky-300 dark:border-ice-400/40" />
            {night.map(({ time, icon: Icon, title, body, aws }) => (
              <li key={time} className="relative">
                <div className="flex items-center gap-3">
                  <span className="relative z-10 h-14 w-14 rounded-2xl bg-slate-900 text-white dark:bg-ice-400 dark:text-night-950 inline-flex items-center justify-center shadow-lg">
                    <Icon className="w-6 h-6" aria-hidden="true" />
                  </span>
                  <span className="font-display text-2xl font-bold">{time}</span>
                </div>
                <h3 className="mt-4 text-lg font-bold">{title}</h3>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{body}</p>
                <p className="mt-3 inline-flex text-[11px] font-semibold px-2 py-1 rounded-lg bg-slate-100 text-slate-700 dark:bg-white/5 dark:text-ice-200">
                  {aws}
                </p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* HARD PART */}
      <section className="max-w-6xl mx-auto px-4 py-16 sm:py-24 grid lg:grid-cols-2 gap-10 items-center">
        <SectionTitle
          kicker={tr('The hard part', 'असली चुनौती')}
          title={tr('The forecast grid is kilometres wide. His field is not.', 'पूर्वानुमान का ग्रिड कई किलोमीटर चौड़ा है। उसका खेत नहीं।')}
          body={tr(
            'Cold air drains into low ground, so a field can be a degree or two colder than the forecast cell around it. We cannot put a sensor in every field. Instead, each village learns its own correction from the farmers\' 7 AM answers: half a degree at a time, never more than 3 °C.',
            'ठंडी हवा निचली ज़मीन में बैठती है, इसलिए खेत अपने ग्रिड से एक-दो डिग्री ज़्यादा ठंडा हो सकता है। हर खेत में सेंसर नहीं लग सकता। इसलिए हर गाँव सुबह 7 बजे किसानों के जवाब से अपना सुधार सीखता है: आधा डिग्री एक बार में, 3 °C से ज़्यादा कभी नहीं।',
          )}
        />
        <figure className="rounded-3xl glass p-5">
          <svg viewBox="0 0 420 270" className="w-full" role="img" aria-label={tr('Grid cell versus village field', 'ग्रिड बनाम गाँव का खेत')}>
            <rect x="20" y="20" width="380" height="180" rx="14" className="fill-sky-100/60 stroke-sky-400 dark:fill-ice-400/5 dark:stroke-ice-400/50" strokeDasharray="6 6" />
            <text x="34" y="44" className="fill-sky-800 dark:fill-ice-200 text-[13px] font-semibold">{tr('Forecast grid cell ≈ 10 km', 'पूर्वानुमान ग्रिड ≈ 10 किमी')}</text>
            <text x="34" y="64" className="fill-slate-600 dark:fill-slate-300 text-[12px]">{tr('forecast minimum 2.6 °C', 'पूर्वानुमान न्यूनतम 2.6 °C')}</text>
            <path d="M20 170 Q 140 120 220 168 T 400 150 V200 H20Z" className="fill-emerald-200 dark:fill-[#1d2f5c]" />
            <ellipse cx="225" cy="172" rx="62" ry="14" className="fill-sky-300/70 dark:fill-ice-300/40" />
            <text x="190" y="150" className="fill-slate-900 dark:fill-white text-[12px] font-bold">{tr('low field', 'निचला खेत')}</text>
            <text x="300" y="120" className="fill-rose-600 dark:fill-rose-300 text-[15px] font-bold">0.8 °C</text>
            <path d="M298 124 L 262 160" className="stroke-rose-500 dark:stroke-rose-300" strokeWidth="1.5" markerEnd="url(#hp-arrow)" />
            <defs>
              <marker id="hp-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M0 0 L10 5 L0 10z" className="fill-rose-500 dark:fill-rose-300" />
              </marker>
            </defs>
            <g transform="translate(20 222)">
              <text className="fill-slate-600 dark:fill-slate-300 text-[12px]">
                {tr('Village offset learned from mornings:', 'सुबह के जवाबों से सीखा गाँव ऑफ़सेट:')}
              </text>
              {[0, -0.5, -1, -1, -1.5, -1.5].map((v, i) => {
                const h = 4 + Math.abs(v) * 12;
                return (
                  <g key={i}>
                    <rect x={262 + i * 22} y={4 - h} width="16" height={h} rx="3" className="fill-sky-500 dark:fill-ice-300" />
                  </g>
                );
              })}
              <text x="262" y="20" className="fill-slate-500 dark:fill-slate-400 text-[10px]">
                {tr('0 → −1.5 °C over six frosty mornings', '6 पाले वाली सुबहों में 0 → −1.5 °C')}
              </text>
            </g>
          </svg>
          <figcaption className="mt-2 text-xs text-slate-500 dark:text-slate-400">
            {tr('Illustration with example numbers, not a measurement.', 'उदाहरण संख्याओं के साथ चित्र, माप नहीं।')}
          </figcaption>
        </figure>
      </section>

      {/* AWS */}
      <section id="aws" className="relative overflow-hidden night-sky text-slate-100">
        <Starfield count={40} />
        <div className="relative max-w-6xl mx-auto px-4 py-16 sm:py-24">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-ice-300">{tr('Built on AWS, ap-south-1', 'AWS पर बना, ap-south-1')}</p>
          <h2 className="mt-2 font-display text-3xl sm:text-4xl font-bold max-w-3xl">
            {tr('AWS is the product, not a wrapper around one AI call', 'AWS ही प्रोडक्ट है, एक AI कॉल का रैपर नहीं')}
          </h2>
          <p className="mt-3 max-w-3xl text-slate-300 text-lg">
            {tr(
              'The core is a Step Functions workflow that waits up to 45 minutes for a human and then escalates. Code decides the frost risk; AI only chooses the words.',
              'मूल हिस्सा एक Step Functions वर्कफ़्लो है जो इंसान का 45 मिनट तक इंतज़ार करता है और फिर सहायता बुलाता है। पाले का फ़ैसला कोड करता है; AI सिर्फ़ शब्द चुनता है।',
            )}
          </p>
          <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {services.map(({ icon: Icon, name, job }) => (
              <div key={name} className="rounded-2xl border border-white/10 bg-white/[0.04] p-4 flex gap-3 hover:bg-white/[0.08] transition-colors">
                <span className="h-10 w-10 rounded-xl bg-ice-400/15 text-ice-300 inline-flex items-center justify-center shrink-0">
                  <Icon className="w-5 h-5" aria-hidden="true" />
                </span>
                <div>
                  <p className="font-bold">{name}</p>
                  <p className="text-sm text-slate-300">{job}</p>
                </div>
              </div>
            ))}
          </div>
          <Link to="/app/aws" className="mt-8 min-h-[48px] px-5 rounded-2xl bg-ice-400 text-night-950 font-bold inline-flex items-center gap-2">
            {tr('See the architecture and live health', 'आर्किटेक्चर और लाइव हेल्थ देखें')}
            <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
        </div>
      </section>

      {/* TRY IT */}
      <section className="max-w-6xl mx-auto px-4 py-16 sm:py-24">
        <SectionTitle kicker={tr('Try it', 'आज़माएँ')} title={tr('Everything is one click from here', 'सब कुछ यहाँ से एक क्लिक पर')} />
        <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {tryCards.map(({ to, icon: Icon, title, body }) => (
            <Link key={to} to={to} className="group rounded-3xl glass p-5 hover:-translate-y-1 transition-transform">
              <Icon className="w-6 h-6 text-sky-700 dark:text-ice-300" aria-hidden="true" />
              <p className="mt-3 font-bold">{title}</p>
              <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">{body}</p>
              <ArrowRight className="mt-3 w-4 h-4 text-slate-400 group-hover:translate-x-1 transition-transform" aria-hidden="true" />
            </Link>
          ))}
        </div>
      </section>

      {/* LIMITS + FOOTER */}
      <footer className="border-t border-slate-200 dark:border-white/10">
        <div className="max-w-6xl mx-auto px-4 py-10 grid md:grid-cols-[2fr_1fr] gap-8 text-sm">
          <div>
            <p className="font-bold text-base flex items-center gap-2">
              <Clock className="w-4 h-4" aria-hidden="true" />
              {tr('Honest limits', 'ईमानदार सीमाएँ')}
            </p>
            <ul className="mt-3 space-y-1.5 text-slate-600 dark:text-slate-400 list-disc pl-5">
              <li>{tr('The forecast is a model grid, not a reading from his field.', 'पूर्वानुमान मॉडल ग्रिड है, उसके खेत की रीडिंग नहीं।')}</li>
              <li>{tr('Frost thresholds are rules of thumb, adjusted per village; they are not validated.', 'पाला सीमाएँ अनुभव पर आधारित हैं, गाँव के हिसाब से समायोजित; प्रमाणित नहीं।')}</li>
              <li>{tr('This is not an IMD advisory. Official IMD and KVK advice comes first.', 'यह IMD की सलाह नहीं है। IMD और KVK की आधिकारिक सलाह पहले।')}</li>
              <li>{tr('The demo uses Telegram; SMS in India needs DLT sender registration.', 'डेमो Telegram पर है; भारत में SMS के लिए DLT पंजीकरण चाहिए।')}</li>
            </ul>
          </div>
          <div className="text-slate-600 dark:text-slate-400 space-y-1.5">
            <p className="font-bold text-base text-slate-900 dark:text-white">{t.appName}</p>
            <p>WeMakeDevs × AWS Winter Hacks 2026</p>
            <p>Aditya Kumar Singh · Sharad Polackal Sunil · Aditya Raj Gupta</p>
            <p>{t.footerCredits}</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
