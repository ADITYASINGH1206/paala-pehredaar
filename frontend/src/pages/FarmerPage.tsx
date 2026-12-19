import { useEffect, useRef, useState } from 'react';
import { EyeOff, Lock, Mic, Play, RotateCcw, Sunrise, TimerOff } from 'lucide-react';
import { TelegramPhone, type ChatMessage } from '../components/TelegramPhone';
import { useTr } from '../i18n/useTr';

/** States of infra/statemachine/frost_night.asl.json, in display order. */
const STATES = [
  'LoadFarmer',
  'FetchForecast',
  'DecideRisk',
  'IsThereRisk',
  'WordMessage',
  'SpeakMessage',
  'SendAndWait',
  'WhatDidTheySay',
  'Escalate',
  'RecordNight',
] as const;
type StateName = (typeof STATES)[number];

type Stage = 'idle' | 'waiting' | 'irrigated' | 'escalated' | 'morning' | 'calibrated';

interface LogLine {
  at: string;
  service: string;
  text: string;
}

const ALERT_HI =
  'आज रात पाला पड़ सकता है। बरवाला में रात 02:00 से 06:00 बजे तक तापमान लगभग 0.8°C तक जा सकता है। रात 10 बजे से पहले हल्की सिंचाई करें। (अनुमान, पूर्वानुमान 17:05 बजे का)';

const NEIGHBOUR_HI =
  'मदद सूचना · बरवाला: आज रात पाला खतरा (FROST) है। गाँव में एक किसान सिंचाई नहीं कर पा रहे हैं — यदि संभव हो तो सहायता करें। (अनुमान)';

function speakHindi(text: string, onEnd: () => void): boolean {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) return false;
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'hi-IN';
  u.rate = 0.95;
  u.onend = onEnd;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(u);
  return true;
}

export function FarmerPage() {
  const tr = useTr();
  const [stage, setStage] = useState<Stage>('idle');
  const [done, setDone] = useState<StateName[]>([]);
  const [active, setActive] = useState<StateName | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [log, setLog] = useState<LogLine[]>([]);
  const [playing, setPlaying] = useState(false);
  const [offset, setOffset] = useState(-1.0);
  const timers = useRef<number[]>([]);

  useEffect(
    () => () => {
      timers.current.forEach((id) => window.clearTimeout(id));
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    },
    [],
  );

  const later = (ms: number, fn: () => void) => {
    timers.current.push(window.setTimeout(fn, ms));
  };
  const addLog = (at: string, service: string, text: string) =>
    setLog((l) => [...l, { at, service, text }]);
  const push = (m: ChatMessage) => setMessages((ms) => [...ms, m]);

  /** Walk states one by one with a short delay each. */
  const walk = (states: StateName[], logs: Record<string, [string, string, string]>, then?: () => void) => {
    states.forEach((s, i) => {
      later(i * 550, () => {
        setActive(s);
        if (logs[s]) addLog(...logs[s]);
        if (i > 0) setDone((d) => [...d, states[i - 1]]);
      });
    });
    later(states.length * 550, () => {
      then?.();
    });
  };

  const reset = () => {
    timers.current.forEach((id) => window.clearTimeout(id));
    timers.current = [];
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    setStage('idle');
    setDone([]);
    setActive(null);
    setMessages([]);
    setLog([]);
    setPlaying(false);
    setOffset(-1.0);
  };

  const start = () => {
    reset();
    addLog('17:30:00', 'EventBridge Scheduler', tr('paala-evening fires in Asia/Kolkata; fan-out starts one execution per farmer', 'paala-evening Asia/Kolkata में चला; हर किसान का एक execution'));
    walk(
      ['LoadFarmer', 'FetchForecast', 'DecideRisk', 'IsThereRisk', 'WordMessage', 'SpeakMessage', 'SendAndWait'],
      {
        LoadFarmer: ['17:30:01', 'DynamoDB', tr('read farmer demo-balwinder and village barwala (offset −1.0 °C)', 'किसान demo-balwinder और गाँव barwala पढ़ा (ऑफ़सेट −1.0 °C)')],
        FetchForecast: ['17:30:02', 'Lambda + S3', tr('Open-Meteo hourly forecast, issued 17:05, cached in S3; grid point 3.2 km away', 'Open-Meteo घंटेवार पूर्वानुमान, 17:05 का, S3 में कैश; ग्रिड 3.2 किमी दूर')],
        DecideRisk: ['17:30:02', 'Lambda (rule)', tr('min 1.8 °C + offset −1.0 → 0.8 °C, clear sky, calm → FROST', 'न्यूनतम 1.8 °C + ऑफ़सेट −1.0 → 0.8 °C, साफ़ आसमान, शांत हवा → FROST')],
        WordMessage: ['17:30:03', 'Bedrock Nova Lite', tr('rewords the template behind the Guardrail; number check passed', 'Guardrail के पीछे शब्द बदले; संख्या जाँच पास')],
        SpeakMessage: ['17:30:04', 'Amazon Polly', tr('Kajal, hi-IN, neural → OGG voice note in S3', 'Kajal, hi-IN, neural → S3 में OGG वॉइस नोट')],
        SendAndWait: ['17:30:05', 'Step Functions', tr('waitForTaskToken: paused for up to 45 minutes', 'waitForTaskToken: 45 मिनट तक रुका')],
      },
      () => {
        push({ id: 'v1', from: 'bot', kind: 'voice', seconds: 14, time: '17:30', caption: 'Amazon Polly · Kajal · hi-IN' });
        push({ id: 't1', from: 'bot', kind: 'text', text: ALERT_HI, time: '17:30' });
        setStage('waiting');
      },
    );
  };

  const finish = (path: StateName[], logs: Record<string, [string, string, string]>, next: Stage) => {
    setDone((d) => [...d, 'SendAndWait']);
    walk(path, logs, () => {
      setDone((d) => [...d, path[path.length - 1]]);
      setActive(null);
      setStage(next);
    });
  };

  const irrigated = (spoken: boolean) => {
    if (spoken) {
      push({ id: 'fv', from: 'farmer', kind: 'voice', seconds: 3, time: '17:41', caption: '"मैंने पानी लगा दिया"' });
      addLog('17:41:10', 'Amazon Transcribe (simulated)', tr('hi-IN job: "मैंने पानी लगा दिया" → intent irrigated', 'hi-IN जॉब: "मैंने पानी लगा दिया" → इरादा irrigated'));
    } else {
      push({ id: 'fr', from: 'farmer', kind: 'text', text: 'सिंचाई कर दी ✅', time: '17:41' });
    }
    addLog('17:41:11', 'API Gateway → Lambda', tr('webhook claims the single-use token and resumes the task', 'वेबहुक ने एक-बार टोकन लिया और टास्क फिर शुरू किया'));
    push({ id: 'ack', from: 'bot', kind: 'text', text: 'सिंचाई दर्ज हो गई ✅ धन्यवाद!', time: '17:41' });
    finish(['WhatDidTheySay', 'RecordNight'], {
      RecordNight: ['17:41:12', 'DynamoDB + CloudWatch', tr('night saved; metric Replies +1', 'रात सहेजी; मेट्रिक Replies +1')],
    }, 'irrigated');
  };

  const cannot = (timeout: boolean) => {
    if (timeout) {
      addLog('18:15:05', 'Step Functions', tr('TimeoutSecondsPath reached: no reply in 45 minutes', 'TimeoutSecondsPath पूरा: 45 मिनट में जवाब नहीं'));
    } else {
      push({ id: 'fc', from: 'farmer', kind: 'text', text: 'नहीं कर सकता ❌', time: '17:44' });
      push({ id: 'ack2', from: 'bot', kind: 'text', text: 'सूचना मिल गई। पड़ोसी / KVK को मदद के लिए संदेश भेजा जा रहा है।', time: '17:44' });
    }
    finish(['WhatDidTheySay', 'Escalate', 'RecordNight'], {
      Escalate: [timeout ? '18:15:06' : '17:44:02', 'Cedar + Telegram', tr('policy permits ViewTonightsAlert (consent + assigned neighbour), forbids ViewFarmerHistory and ViewExactLocation; neighbour alerted', 'नीति ViewTonightsAlert (सहमति + नियत पड़ोसी) की अनुमति देती है, ViewFarmerHistory और ViewExactLocation मना; पड़ोसी को सूचना')],
      RecordNight: [timeout ? '18:15:07' : '17:44:03', 'DynamoDB + CloudWatch', tr('night saved; metric Escalations +1', 'रात सहेजी; मेट्रिक Escalations +1')],
    }, 'escalated');
  };

  const morning = () => {
    addLog('07:00:00', 'EventBridge Scheduler', tr('paala-morning fires; "पाला दिखा?" sent to every farmer', 'paala-morning चला; हर किसान को "पाला दिखा?"'));
    push({ id: 'm1', from: 'bot', kind: 'text', text: 'सुप्रभात बलविंदर जी! कल रात क्या आपके खेत में पाला दिखा?', time: '07:00' });
    setStage('morning');
  };

  const answerMorning = (seen: boolean) => {
    push({ id: 'm2', from: 'farmer', kind: 'text', text: seen ? 'हाँ, पाला दिखा' : 'नहीं दिखा', time: '07:06' });
    const next = Math.max(-3, Math.min(3, offset + (seen ? -0.5 : 0.5)));
    addLog('07:06:20', 'Lambda (calibrate) + DynamoDB', tr(
      `village barwala offset ${offset.toFixed(1)} → ${next.toFixed(1)} °C (±0.5 step, clamped to ±3)`,
      `गाँव barwala ऑफ़सेट ${offset.toFixed(1)} → ${next.toFixed(1)} °C (±0.5 कदम, ±3 तक सीमित)`,
    ));
    setOffset(next);
    push({ id: 'm3', from: 'bot', kind: 'text', text: 'धन्यवाद! आपके जवाब से गाँव का अनुमान बेहतर होगा।', time: '07:06' });
    setStage('calibrated');
  };

  const playVoice = () => {
    setPlaying(true);
    const ok = speakHindi(ALERT_HI, () => setPlaying(false));
    if (!ok) later(2500, () => setPlaying(false));
  };

  const shown = messages.map((m) =>
    m.id === 'v1' && m.kind === 'voice' ? { ...m, playing, onPlay: playVoice } : m,
  );

  const buttons =
    stage === 'waiting'
      ? [
          { label: 'सिंचाई कर दी ✅', onClick: () => irrigated(false), testId: 'btn-irrigated' },
          { label: 'नहीं कर सकता ❌', onClick: () => cannot(false), testId: 'btn-cant' },
        ]
      : stage === 'morning'
        ? [
            { label: 'हाँ, पाला दिखा', onClick: () => answerMorning(true), testId: 'btn-frost-yes' },
            { label: 'नहीं दिखा', onClick: () => answerMorning(false), testId: 'btn-frost-no' },
          ]
        : [];

  const stateClass = (s: StateName) => {
    if (active === s)
      return s === 'SendAndWait' && stage === 'waiting'
        ? 'border-sky-400 bg-sky-50 text-sky-900 animate-pulseRing dark:bg-ice-400/15 dark:text-ice-100 dark:border-ice-300'
        : 'border-sky-500 bg-sky-100 text-sky-900 dark:bg-ice-400/20 dark:text-white dark:border-ice-300';
    if (stage === 'waiting' && s === 'SendAndWait')
      return 'border-sky-400 bg-sky-50 text-sky-900 animate-pulseRing dark:bg-ice-400/15 dark:text-ice-100 dark:border-ice-300';
    if (done.includes(s))
      return 'border-emerald-300 bg-emerald-50 text-emerald-900 dark:border-emerald-400/40 dark:bg-emerald-400/10 dark:text-emerald-200';
    return 'border-slate-200 bg-white text-slate-500 dark:border-white/10 dark:bg-white/[0.03] dark:text-slate-500';
  };

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-bold">{tr("Balwinder's phone, one frost night", 'बलविंदर का फ़ोन, एक पाले की रात')}</h1>
          <p className="mt-1 text-slate-600 dark:text-slate-300 max-w-2xl">
            {tr(
              'Press start, then answer on the phone as Balwinder would. The right side shows the real state machine and each AWS call. This page is a guided simulation of the deployed flow; the live bot runs on Telegram.',
              'स्टार्ट दबाएँ, फिर बलविंदर की तरह फ़ोन पर जवाब दें। दाईं ओर असली स्टेट मशीन और हर AWS कॉल दिखती है। यह पेज चल रहे सिस्टम का गाइडेड सिमुलेशन है; असली बॉट Telegram पर चलता है।',
            )}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={start} data-testid="sim-start" className="min-h-[44px] px-5 rounded-xl bg-slate-900 text-white dark:bg-ice-400 dark:text-night-950 font-bold inline-flex items-center gap-2">
            <Play className="w-4 h-4" aria-hidden="true" />
            {tr('Start 17:30 run', '17:30 रन शुरू करें')}
          </button>
          <button type="button" onClick={reset} className="min-h-[44px] px-4 rounded-xl border border-slate-300 dark:border-white/15 font-semibold inline-flex items-center gap-2 hover:bg-slate-50 dark:hover:bg-white/10">
            <RotateCcw className="w-4 h-4" aria-hidden="true" />
            {tr('Reset', 'रीसेट')}
          </button>
        </div>
      </header>

      <div className="grid lg:grid-cols-[auto_1fr] gap-6 items-start">
        <div className="space-y-3">
          <TelegramPhone
            messages={shown}
            buttons={buttons}
            subtitle={tr('bot · Balwinder, Barwala', 'बॉट · बलविंदर, बरवाला')}
          />
          <div className="grid gap-2 w-[300px] sm:w-[320px] mx-auto">
            {stage === 'waiting' && (
              <>
                <button type="button" onClick={() => irrigated(true)} className="min-h-[44px] rounded-xl border border-slate-300 dark:border-white/15 font-semibold inline-flex items-center justify-center gap-2 hover:bg-slate-50 dark:hover:bg-white/10">
                  <Mic className="w-4 h-4" aria-hidden="true" />
                  {tr('Reply by voice instead', 'बोलकर जवाब दें')}
                </button>
                <button type="button" onClick={() => cannot(true)} data-testid="btn-timeout" className="min-h-[44px] rounded-xl border border-slate-300 dark:border-white/15 font-semibold inline-flex items-center justify-center gap-2 hover:bg-slate-50 dark:hover:bg-white/10">
                  <TimerOff className="w-4 h-4" aria-hidden="true" />
                  {tr('Stay silent (skip 45 min)', 'चुप रहें (45 मिनट आगे)')}
                </button>
              </>
            )}
            {(stage === 'irrigated' || stage === 'escalated') && (
              <button type="button" onClick={morning} data-testid="btn-morning" className="min-h-[44px] rounded-xl bg-amber-400 text-night-950 font-bold inline-flex items-center justify-center gap-2">
                <Sunrise className="w-4 h-4" aria-hidden="true" />
                {tr('Next morning, 07:00', 'अगली सुबह, 07:00')}
              </button>
            )}
            <p className="text-[11px] text-center text-slate-500 dark:text-slate-400">
              {tr('The play button uses your browser\'s Hindi voice as a preview. The real note is Amazon Polly.', 'प्ले बटन ब्राउज़र की हिंदी आवाज़ से झलक देता है। असली नोट Amazon Polly है।')}
            </p>
          </div>
        </div>

        <div className="space-y-4 min-w-0">
          <section className="rounded-3xl glass p-5">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-bold">Step Functions · FrostNightStateMachine</h2>
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">demo-balwinder-2026-12-17-evening</span>
            </div>
            <ol className="mt-4 grid grid-cols-2 sm:grid-cols-5 gap-2" data-testid="state-list">
              {STATES.map((s) => (
                <li key={s} data-state={s} className={`rounded-xl border px-2.5 py-2 text-xs font-bold transition-all ${stateClass(s)}`}>
                  {s}
                  {s === 'SendAndWait' && stage === 'waiting' && (
                    <span className="block font-medium text-[10px] mt-0.5">{tr('waiting for reply…', 'जवाब का इंतज़ार…')}</span>
                  )}
                </li>
              ))}
            </ol>
          </section>

          {stage === 'escalated' && (
            <section className="rounded-3xl border border-amber-300 bg-amber-50 dark:border-amber-400/30 dark:bg-amber-400/10 p-5 grid sm:grid-cols-2 gap-4 animate-rise">
              <div>
                <h3 className="font-bold text-amber-900 dark:text-amber-100 inline-flex items-center gap-2">
                  <Lock className="w-4 h-4" aria-hidden="true" />
                  {tr('What the neighbour receives', 'पड़ोसी को क्या मिलता है')}
                </h3>
                <p className="mt-2 rounded-2xl bg-white dark:bg-night-900 p-3 text-sm leading-relaxed">{NEIGHBOUR_HI}</p>
              </div>
              <div>
                <h3 className="font-bold text-amber-900 dark:text-amber-100 inline-flex items-center gap-2">
                  <EyeOff className="w-4 h-4" aria-hidden="true" />
                  {tr('What Cedar keeps hidden', 'Cedar क्या छिपाता है')}
                </h3>
                <ul className="mt-2 space-y-1.5 text-sm">
                  {[
                    ['ViewTonightsAlert', true],
                    ['ViewFarmerHistory', false],
                    ['ViewExactLocation', false],
                  ].map(([a, ok]) => (
                    <li key={a as string} className="flex items-center justify-between rounded-xl bg-white dark:bg-night-900 px-3 py-2">
                      <code className="text-xs">{a as string}</code>
                      <span className={`text-xs font-bold ${ok ? 'text-emerald-700 dark:text-emerald-300' : 'text-rose-600 dark:text-rose-300'}`}>
                        {ok ? 'ALLOW' : 'DENY'}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            </section>
          )}

          {(stage === 'morning' || stage === 'calibrated') && (
            <section className="rounded-3xl glass p-5 animate-rise">
              <h3 className="font-bold">{tr('Village calibration · Barwala', 'गाँव सुधार · बरवाला')}</h3>
              <div className="mt-3 flex items-center gap-4">
                <div className="relative flex-1 h-3 rounded-full bg-gradient-to-r from-sky-500 via-slate-200 to-amber-400 dark:via-white/20">
                  <span
                    className="absolute -top-1.5 h-6 w-6 rounded-full bg-white border-4 border-slate-900 dark:border-ice-300 transition-all duration-700"
                    style={{ left: `calc(${((offset + 3) / 6) * 100}% - 12px)` }}
                  />
                </div>
                <span className="font-display text-2xl font-bold w-24 text-right" data-testid="offset-value">
                  {offset > 0 ? '+' : ''}
                  {offset.toFixed(1)} °C
                </span>
              </div>
              <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                {tr('−3 °C (colder than grid) … +3 °C. Moves 0.5 °C per morning answer.', '−3 °C (ग्रिड से ठंडा) … +3 °C। हर सुबह के जवाब पर 0.5 °C।')}
              </p>
            </section>
          )}

          <section className="rounded-3xl glass p-5">
            <h2 className="font-bold">{tr('Try the real bot on Telegram', 'Telegram पर असली बॉट आज़माएँ')}</h2>
            <div className="mt-3 grid sm:grid-cols-2 gap-2 text-sm">
              {[
                ['/start', tr('Sign up with buttons: name, village, crops, consent', 'बटनों से पंजीकरण: नाम, गाँव, फ़सल, सहमति')],
                ['/aaj', tr("Tonight's frost risk for my village, right now", 'अभी मेरे गाँव का आज रात का खतरा')],
                ['/invite', tr('A link that makes my neighbour my helper', 'पड़ोसी को सहायक बनाने का लिंक')],
                ['/lang', tr('Switch the bot between Hindi and English', 'बॉट की भाषा हिन्दी / English')],
                ['/madad', tr('Everything the bot can do', 'बॉट क्या-क्या कर सकता है')],
                ['/stop', tr('Stop evening alerts', 'शाम की चेतावनी बंद')],
                ['🎙️', tr('Voice reply in Hindi (built; Transcribe is blocked in our AWS account, so the real bot uses buttons)', 'हिंदी में बोलकर जवाब (कोड तैयार; हमारे AWS खाते में Transcribe रुका है, असली बॉट में बटन)')],
                ['🤝', tr('Neighbour taps "मैं मदद करूँगा"; the farmer is told who is coming', 'पड़ोसी "मैं मदद करूँगा" दबाता है; किसान को बताया जाता है')],
                ['07:00', tr('"पाला दिखा?" with हाँ / नहीं buttons', '"पाला दिखा?" हाँ / नहीं बटन')],
              ].map(([k, v]) => (
                <div key={k} className="flex gap-3 rounded-xl bg-slate-50 dark:bg-white/5 px-3 py-2">
                  <code className="font-bold text-sky-700 dark:text-ice-300 shrink-0 w-14">{k}</code>
                  <span className="text-slate-700 dark:text-slate-300">{v}</span>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-3xl glass p-5">
            <h2 className="font-bold">{tr('What AWS did', 'AWS ने क्या किया')}</h2>
            {log.length === 0 ? (
              <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">{tr('Press "Start 17:30 run".', '"17:30 रन शुरू करें" दबाएँ।')}</p>
            ) : (
              <ol className="mt-3 space-y-2 font-mono text-xs" data-testid="aws-log">
                {log.map((l, i) => (
                  <li key={i} className="flex gap-3 animate-rise">
                    <span className="text-slate-400 shrink-0">{l.at}</span>
                    <span className="font-bold text-sky-700 dark:text-ice-300 shrink-0 w-40 truncate">{l.service}</span>
                    <span className="text-slate-700 dark:text-slate-300">{l.text}</span>
                  </li>
                ))}
              </ol>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
