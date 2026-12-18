import { useMemo } from 'react';
import { BellRing, Droplets, Moon as MoonIcon, Snowflake, Sprout, Sunrise, Volume2 } from 'lucide-react';
import { useScrollProgress } from '../hooks/useScrollProgress';
import { useTr } from '../i18n/useTr';

/** Minutes after 17:30 → air temperature near the ground for an example frost night (°C). */
const CURVE: [number, number][] = [
  [0, 9.5], [90, 7.5], [270, 4.6], [390, 3.1], [510, 1.8], [630, 1.1], [720, 0.8], [780, 1.0], [810, 1.6],
];
const TOTAL = 810;

function tempAt(m: number) {
  for (let i = 1; i < CURVE.length; i++) {
    const [m0, t0] = CURVE[i - 1];
    const [m1, t1] = CURVE[i];
    if (m <= m1) return t0 + ((t1 - t0) * (m - m0)) / (m1 - m0);
  }
  return CURVE[CURVE.length - 1][1];
}

function clock(m: number) {
  const total = (17 * 60 + 30 + Math.round(m)) % (24 * 60);
  return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`;
}

const clamp = (x: number) => Math.min(1, Math.max(0, x));

function Field({ frost, watered, label, sub }: { frost: number; watered: boolean; label: string; sub: string }) {
  const plants = useMemo(() => Array.from({ length: 22 }, (_, i) => ({ x: 14 + (i % 11) * 26, y: i < 11 ? 70 : 104 })), []);
  return (
    <figure className="rounded-3xl border border-white/10 bg-white/[0.04] p-3 backdrop-blur-sm">
      <svg viewBox="0 0 300 140" className="w-full" aria-hidden="true">
        <defs>
          <linearGradient id={`soil-${label}`} x1="0" x2="0" y1="0" y2="1">
            <stop offset="0" stopColor={watered ? '#2b2a3f' : '#2a2638'} />
            <stop offset="1" stopColor="#120f1e" />
          </linearGradient>
        </defs>
        <rect x="0" y="40" width="300" height="100" rx="14" fill={`url(#soil-${label})`} />
        {watered && (
          <g opacity="0.55">
            {[0, 1, 2].map((i) => (
              <path key={i} d={`M0 ${86 + i * 18} Q 150 ${80 + i * 18} 300 ${86 + i * 18}`} stroke="#6CC7F5" strokeWidth="2" fill="none" strokeDasharray="5 7" className="animate-dash" />
            ))}
            <rect x="0" y="40" width="300" height="100" rx="14" fill="#9BDCFF" opacity={0.06 + frost * 0.08} />
          </g>
        )}
        {plants.map((p, i) => {
          const hit = watered ? 0 : frost;
          const green = `rgb(${Math.round(52 + hit * 170)}, ${Math.round(160 + hit * 70)}, ${Math.round(90 + hit * 160)})`;
          return (
            <g key={i} transform={`translate(${p.x} ${p.y}) rotate(${hit * (i % 2 ? 18 : -18)})`} style={{ transition: 'transform .3s' }}>
              <path d="M0 0 q -9 -14 0 -26 q 9 12 0 26" fill={green} />
              <path d="M0 0 q 10 -8 14 -18 q -12 2 -14 18" fill={green} opacity="0.85" />
              {hit > 0.15 && (
                <g fill="#ffffff" opacity={hit}>
                  <circle cx="-2" cy="-22" r="1.4" />
                  <circle cx="9" cy="-14" r="1.1" />
                  <circle cx="2" cy="-10" r="0.9" />
                </g>
              )}
            </g>
          );
        })}
        {!watered && frost > 0 && (
          <rect x="0" y="40" width="300" height="100" rx="14" fill="#e0f2fe" opacity={frost * 0.28} />
        )}
      </svg>
      <figcaption className="mt-2 flex items-center justify-between gap-2 px-1">
        <span className="text-sm font-bold text-white">{label}</span>
        <span className={`text-xs font-semibold ${watered ? 'text-emerald-300' : frost > 0.3 ? 'text-rose-300' : 'text-slate-400'}`}>{sub}</span>
      </figcaption>
    </figure>
  );
}

export function ScrollNight() {
  const tr = useTr();
  const { ref, progress } = useScrollProgress<HTMLElement>();
  const m = progress * TOTAL;
  const t = tempAt(m);
  const frost = clamp((m - 480) / 220);

  const events = [
    { at: 0, icon: Volume2, title: tr('Voice note arrives', 'वॉइस नोट आता है'), body: tr('"Frost is likely tonight. Water lightly before 10 PM." EventBridge → Step Functions → Bedrock → Polly → Telegram.', '"आज रात पाला पड़ सकता है। रात 10 बजे से पहले हल्की सिंचाई करें।" EventBridge → Step Functions → Bedrock → Polly → Telegram।') },
    { at: 12, icon: Droplets, title: tr('Balwinder starts the tube-well', 'बलविंदर ट्यूबवेल चलाते हैं'), body: tr('He taps "सिंचाई कर दी". The waiting execution resumes and records it.', 'वह "सिंचाई कर दी" दबाते हैं। रुका हुआ execution आगे बढ़ता है और दर्ज करता है।') },
    { at: 45, icon: BellRing, title: tr('Next door, no answer', 'बगल में, कोई जवाब नहीं'), body: tr('After 45 minutes of silence, a neighbour is asked to help. Cedar lets him see tonight\'s alert, nothing more.', '45 मिनट चुप्पी के बाद पड़ोसी से मदद माँगी जाती है। Cedar उसे सिर्फ़ आज रात की चेतावनी दिखाने देता है।') },
    { at: 270, icon: MoonIcon, title: tr('22:00, the last good hour', '22:00, आख़िरी सही समय'), body: tr('Wet soil holds the day\'s heat and gives it back through the night.', 'गीली मिट्टी दिन की गर्मी रोकती है और रात भर लौटाती है।') },
    { at: 510, icon: Snowflake, title: tr('02:00, below 2 °C at the ground', '02:00, ज़मीन पर 2 °C से नीचे'), body: tr('Ice forms on the leaves of the dry field.', 'सूखे खेत की पत्तियों पर बर्फ़ जमती है।') },
    { at: 720, icon: Snowflake, title: tr('05:30, the coldest moment', '05:30, सबसे ठंडा पल'), body: tr('About 0.8 °C in the low field, colder than the forecast grid around it.', 'निचले खेत में लगभग 0.8 °C, आसपास के पूर्वानुमान ग्रिड से ठंडा।') },
    { at: 790, icon: Sunrise, title: tr('07:00, "पाला दिखा?"', '07:00, "पाला दिखा?"'), body: tr('Every farmer answers yes or no, and the village learns how much colder its fields run.', 'हर किसान हाँ या ना कहता है, और गाँव सीखता है कि उसके खेत कितने ज़्यादा ठंडे रहते हैं।') },
  ];
  const current = [...events].reverse().find((e) => m >= e.at) ?? events[0];

  const W = 1200;
  const curvePts = CURVE.map(([mm, tt]) => `${(mm / TOTAL) * W},${120 - (tt / 10) * 110}`).join(' ');
  const dusk = clamp(1 - progress / 0.12);
  const dawn = clamp((progress - 0.86) / 0.14);
  const moonX = 22 + progress * 56;
  const moonY = 9 - Math.sin(progress * Math.PI) * 6;

  return (
    <section ref={ref} className="relative h-[460vh]" aria-label={tr('One frost night, as you scroll', 'स्क्रॉल के साथ एक पाले की रात')}>
      <div className="sticky top-0 h-screen overflow-hidden text-white">
        <div className="absolute inset-0 night-sky" />
        <div className="absolute inset-0 bg-gradient-to-b from-[#3b2a5a] via-[#a34d4d] to-[#f2a65a]" style={{ opacity: dusk * 0.85 }} />
        <div className="absolute inset-0 bg-gradient-to-b from-[#1e3a6e] via-[#7aa7d9] to-[#f6d8a8]" style={{ opacity: dawn * 0.8 }} />
        <div className="absolute h-14 w-14 rounded-full bg-moon shadow-[0_0_80px_20px_rgba(246,231,184,0.25)]" style={{ left: `${moonX}%`, top: `${moonY}%`, opacity: 1 - dawn }} />

        <div className="relative z-10 mx-auto flex h-full max-w-6xl flex-col justify-center gap-6 px-4 py-20">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-ice-200">{tr('Scroll through one night', 'एक रात में स्क्रॉल करें')}</p>
              <p className="font-display text-6xl sm:text-8xl font-bold tabular-nums leading-none mt-2" data-testid="night-clock">{clock(m)}</p>
            </div>
            <div className="text-right">
              <p className="text-xs uppercase tracking-wider text-slate-300">{tr('Air near the ground', 'ज़मीन के पास हवा')}</p>
              <p className={`font-display text-5xl sm:text-6xl font-bold tabular-nums ${t < 2 ? 'text-rose-300' : t < 4 ? 'text-amber-200' : 'text-white'}`}>{t.toFixed(1)}°C</p>
            </div>
          </div>

          <svg viewBox="0 0 1200 128" className="w-full" aria-hidden="true">
            <line x1="0" x2="1200" y1={120 - 0.2 * 110} y2={120 - 0.2 * 110} stroke="#fda4af" strokeOpacity=".6" strokeDasharray="4 4" />
            <text x="1196" y={120 - 0.2 * 110 - 4} textAnchor="end" className="fill-rose-300 text-[13px]">2 °C</text>
            <polyline points={curvePts} fill="none" stroke="white" strokeOpacity=".18" strokeWidth="2" />
            <polyline points={curvePts} fill="none" stroke="#9BDCFF" strokeWidth="3" strokeLinecap="round" pathLength={1} strokeDasharray="1" strokeDashoffset={1 - progress} />
            <circle cx={(m / TOTAL) * W} cy={120 - (t / 10) * 110} r="7" fill="white" className="drop-shadow-[0_0_8px_rgba(155,220,255,0.9)]" />
          </svg>

          <div className="grid lg:grid-cols-[1fr_1fr_0.9fr] gap-4 items-stretch">
            <Field frost={frost} watered label={tr('Balwinder · warned, watered', 'बलविंदर · चेतावनी मिली, सिंचाई')} sub={frost > 0.3 ? tr('safe', 'सुरक्षित') : tr('watered 17:42', 'सिंचाई 17:42')} />
            <Field frost={frost} watered={false} label={tr('A field with no warning', 'बिना चेतावनी का खेत')} sub={frost > 0.3 ? tr('frost damage', 'पाले से नुकसान') : tr('dry soil', 'सूखी मिट्टी')} />
            <div key={current.at} className="rounded-3xl border border-white/15 bg-night-950/60 p-5 backdrop-blur-md animate-rise" data-testid="night-event">
              <div className="flex items-center gap-2 text-ice-200">
                <current.icon className="w-5 h-5" aria-hidden="true" />
                <span className="font-display text-xl font-bold">{clock(current.at)}</span>
              </div>
              <p className="mt-2 text-lg font-bold">{current.title}</p>
              <p className="mt-1 text-sm text-slate-300 leading-relaxed">{current.body}</p>
              <div className="mt-4 flex gap-1" aria-hidden="true">
                {events.map((e) => (
                  <span key={e.at} className={`h-1 flex-1 rounded-full transition-colors ${m >= e.at ? 'bg-ice-300' : 'bg-white/15'}`} />
                ))}
              </div>
            </div>
          </div>
          <p className="text-xs text-slate-300/80 flex items-center gap-1.5">
            <Sprout className="w-3.5 h-3.5" aria-hidden="true" />
            {tr('Illustration of an example night. Real numbers come from the forecast and the replay.', 'एक उदाहरण रात का चित्र। असली संख्याएँ पूर्वानुमान और रीप्ले से आती हैं।')}
          </p>
        </div>
      </div>
    </section>
  );
}
