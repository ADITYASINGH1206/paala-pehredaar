import { useCallback, useEffect, useRef, useState } from 'react';
import { ExternalLink, Loader2, Play, RotateCcw, TimerOff } from 'lucide-react';
import { Stamp } from '../components/Stamp';
import { isApiConfigured } from '../config/env';
import { useTr } from '../i18n/useTr';
import { getJudgeRun, replyJudgeRun, startJudgeRun, keepAudioLinks, type JudgeRun, type JudgeStep } from '../services/api';

type Tone = 'ok' | 'warn' | 'bad' | 'info';
type R = Record<string, unknown>;

const num = (v: unknown) => (typeof v === 'number' ? v : undefined);
const str = (v: unknown) => (typeof v === 'string' ? v : undefined);

function Sparkline({ temps }: { temps: number[] }) {
  if (temps.length < 2) return null;
  const min = Math.min(...temps, 0);
  const max = Math.max(...temps);
  const pts = temps
    .map((t, i) => `${(i / (temps.length - 1)) * 200},${50 - ((t - min) / (max - min || 1)) * 44}`)
    .join(' ');
  const zeroY = 50 - ((2 - min) / (max - min || 1)) * 44;
  return (
    <svg viewBox="0 0 200 56" className="w-full max-w-xs h-14" aria-hidden="true">
      <line x1="0" x2="200" y1={zeroY} y2={zeroY} strokeDasharray="3 3" className="stroke-rose-400/70" />
      <text x="198" y={zeroY - 3} textAnchor="end" className="fill-rose-500 text-[8px]">2 °C</text>
      <polyline points={pts} fill="none" strokeWidth="2.2" className="stroke-sky-600 dark:stroke-ice-300" />
    </svg>
  );
}

export function JudgePage() {
  const tr = useTr();
  const [run, setRun] = useState<JudgeRun | null>(null);
  const [name, setName] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [startedAt, setStartedAt] = useState<number | null>(null);
  const [now, setNow] = useState(Date.now());
  const poll = useRef<number | null>(null);

  const stopPoll = () => {
    if (poll.current) window.clearInterval(poll.current);
    poll.current = null;
  };

  const refresh = useCallback(async (n: string) => {
    try {
      const r = await getJudgeRun(n);
      // Every poll returns a freshly presigned audio link; keep the first one for each step,
      // otherwise the <audio> element reloads and cuts the voice note off mid-play.
      setRun((prev) => keepAudioLinks(prev, r));
      if (r.status !== 'RUNNING') stopPoll();
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);

  useEffect(() => () => stopPoll(), []);
  const ticking = Boolean(startedAt) && (!run || run.status === 'RUNNING');
  useEffect(() => {
    if (!ticking) return;
    setNow(Date.now());
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [ticking]);

  const start = async () => {
    setBusy(true);
    setError(null);
    setRun(null);
    stopPoll();
    try {
      const r = await startJudgeRun();
      setName(r.name);
      setStartedAt(Date.now());
      poll.current = window.setInterval(() => void refresh(r.name), 1500);
      void refresh(r.name);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const answer = async (a: 'irrigated' | 'cant') => {
    if (!name) return;
    setBusy(true);
    try {
      await replyJudgeRun(name, a);
      if (!poll.current) poll.current = window.setInterval(() => void refresh(name), 1500);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const step = (s: string): JudgeStep | undefined => run?.steps.find((x) => x.state === s);
  const res = (s: string): R => (step(s)?.result ?? {}) as R;
  const done = (s: string) => Boolean(step(s)?.exitedAt);

  const waitStart = step('SendAndWait')?.enteredAt;
  const left = waitStart ? Math.max(0, 60 - Math.floor((now - Date.parse(waitStart)) / 1000)) : null;
  const elapsed = startedAt ? ((now - startedAt) / 1000).toFixed(0) : null;

  const reply = res('WhatDidTheySay');
  const noReply = done('NoReply');
  const esc = res('Escalate');
  const decided = res('DecideRisk');
  const fetched = res('FetchForecast');
  const worded = res('WordMessage');
  const spoken = res('SpeakMessage');

  const cards: {
    n: number;
    state: string;
    title: string;
    desc: string;
    show: boolean;
    stamp?: [string, Tone];
    body?: React.ReactNode;
  }[] = [
    {
      n: 1,
      state: 'FetchForecast',
      title: tr('Fetch the forecast', 'पूर्वानुमान लाना'),
      desc: tr('Lambda reads the night forecast for the judge farmer\'s village.', 'Lambda जज किसान के गाँव का रात का पूर्वानुमान पढ़ता है।'),
      show: done('FetchForecast'),
      stamp: [tr('Fetched', 'मिला'), 'info'],
      body: (
        <>
          <Sparkline temps={(fetched.hourlyTemps as number[]) ?? []} />
          <Rows rows={[
            [tr('Source', 'स्रोत'), `${str(fetched.source) ?? '—'}${str(fetched.source) === 'demo' ? tr(' (fixed cold night for judging)', ' (जाँच के लिए तय ठंडी रात)') : ''}`],
            [tr('Issued', 'जारी'), str(fetched.issuedAt) ?? '—'],
          ]} />
        </>
      ),
    },
    {
      n: 2,
      state: 'DecideRisk',
      title: tr('Decide the risk (code, not AI)', 'खतरा तय करना (कोड, AI नहीं)'),
      desc: tr('A tested Python rule plus the village offset.', 'टेस्ट किया हुआ Python नियम और गाँव का ऑफ़सेट।'),
      show: done('DecideRisk'),
      stamp: [str(decided.risk) ?? '—', decided.risk === 'FROST' ? 'bad' : decided.risk === 'WATCH' ? 'warn' : 'ok'],
      body: (
        <Rows rows={[
          [tr('Adjusted minimum', 'समायोजित न्यूनतम'), num(decided.adjMinTempC) !== undefined ? `${num(decided.adjMinTempC)} °C` : '—'],
          [tr('Hours at risk', 'जोखिम के घंटे'), ((decided.hoursAtRisk as string[]) ?? []).join(', ') || '—'],
          [tr('Reason', 'कारण'), str(decided.reason) ?? '—'],
        ]} />
      ),
    },
    {
      n: 3,
      state: 'WordMessage',
      title: tr('Word it in Hindi', 'हिंदी में शब्द'),
      desc: tr('Bedrock Nova Lite behind a Guardrail; any new number sends the template instead.', 'Guardrail के पीछे Bedrock Nova Lite; कोई नई संख्या हो तो टेम्पलेट जाता है।'),
      show: done('WordMessage'),
      stamp: worded.usedTemplate ? [tr('Template', 'टेम्पलेट'), 'warn'] : [tr('Bedrock', 'Bedrock'), 'ok'],
      body: <p className="text-base leading-relaxed">{str(worded.text)}</p>,
    },
    {
      n: 4,
      state: 'SpeakMessage',
      title: tr('Speak it', 'आवाज़ बनाना'),
      desc: tr('Amazon Polly, voice Kajal, hi-IN. This is the real file from S3.', 'Amazon Polly, आवाज़ Kajal, hi-IN। यह S3 की असली फ़ाइल है।'),
      show: done('SpeakMessage'),
      stamp: spoken.audioUrl ? [tr('Spoken', 'बोला'), 'ok'] : [tr('Text only', 'सिर्फ़ टेक्स्ट'), 'warn'],
      body: spoken.audioUrl ? (
        <audio controls src={str(spoken.audioUrl)} className="w-full max-w-md" data-testid="judge-audio" />
      ) : null,
    },
    {
      n: 5,
      state: 'SendAndWait',
      title: tr('Wait for Balwinder', 'बलविंदर का इंतज़ार'),
      desc: tr('Step Functions pauses on a task token. Answer for him, or let it time out (60 s here, 45 min for real farmers).', 'Step Functions टास्क टोकन पर रुकता है। उसकी ओर से जवाब दें, या टाइमआउट होने दें (यहाँ 60 s, असली किसानों के लिए 45 मिनट)।'),
      show: Boolean(step('SendAndWait')),
      stamp: reply.answer
        ? [reply.answer === 'irrigated' ? tr('Irrigated', 'सिंचाई') : tr("Can't", 'नहीं कर सकता'), reply.answer === 'irrigated' ? 'ok' : 'warn']
        : noReply
          ? [tr('No reply', 'जवाब नहीं'), 'warn']
          : undefined,
      body: run?.waitingForReply ? (
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" disabled={busy} onClick={() => void answer('irrigated')} data-testid="judge-irrigated" className="min-h-[44px] px-4 rounded-xl bg-emerald-600 text-white font-bold">
            सिंचाई कर दी ✅
          </button>
          <button type="button" disabled={busy} onClick={() => void answer('cant')} data-testid="judge-cant" className="min-h-[44px] px-4 rounded-xl bg-rose-600 text-white font-bold">
            नहीं कर सकता ❌
          </button>
          <span className="inline-flex items-center gap-1.5 text-sm text-slate-600 dark:text-slate-300">
            <TimerOff className="w-4 h-4" aria-hidden="true" />
            {tr(`or wait ${left ?? 60}s for the timeout`, `या टाइमआउट के लिए ${left ?? 60}s रुकें`)}
          </span>
        </div>
      ) : null,
    },
    {
      n: 6,
      state: 'Escalate',
      title: tr('Ask a neighbour (Cedar-checked)', 'पड़ोसी से मदद (Cedar जाँच)'),
      desc: tr('Only on "can\'t" or silence. Cedar allows tonight\'s alert and forbids history and exact location.', 'सिर्फ़ "नहीं कर सकता" या चुप्पी पर। Cedar आज रात की चेतावनी की अनुमति देता है, इतिहास और सटीक लोकेशन नहीं।'),
      show: done('Escalate'),
      stamp: esc.escalated ? [tr('Escalated', 'सहायता भेजी'), 'warn'] : [tr('Denied', 'मना'), 'bad'],
      body: <Rows rows={[[tr('To', 'किसे'), str(esc.to) ?? '—'], [tr('Reason', 'कारण'), str(esc.reason) ?? '—']]} />,
    },
    {
      n: 7,
      state: 'RecordNight',
      title: tr('Record the night', 'रात दर्ज करना'),
      desc: tr('DynamoDB row and CloudWatch metrics. Tomorrow 07:00 asks "पाला दिखा?".', 'DynamoDB पंक्ति और CloudWatch मेट्रिक। कल 07:00 पर "पाला दिखा?"।'),
      show: done('RecordNight'),
      stamp: [tr('Recorded', 'दर्ज'), 'ok'],
    },
  ];

  const progress = run ? Math.min(100, (run.steps.filter((s) => s.exitedAt).length / 10) * 100) : 0;

  return (
    <div className="space-y-6">
      <header className="max-w-3xl">
        <p className="text-xs font-bold uppercase tracking-[0.2em] text-sky-700 dark:text-ice-300">
          {tr('Judge mode · live on AWS', 'जज मोड · AWS पर लाइव')}
        </p>
        <h1 className="mt-2 font-display text-4xl sm:text-5xl font-bold">{tr('Run one frost night, for real', 'एक पाले की रात, असली में चलाएँ')}</h1>
        <p className="mt-3 text-lg text-slate-600 dark:text-slate-300">
          {tr(
            'This starts a real Step Functions execution on the deployed stack. Every stamp below comes back from AWS: the rule\'s decision, the Bedrock wording, the Polly audio, the Cedar decision. The judge farmer uses a fixed cold night and has no phone, so no real farmer is messaged.',
            'यह चल रहे सिस्टम पर असली Step Functions execution शुरू करता है। नीचे हर मुहर AWS से आती है: नियम का फ़ैसला, Bedrock के शब्द, Polly की आवाज़, Cedar का फ़ैसला। जज किसान तय ठंडी रात इस्तेमाल करता है और उसका फ़ोन नहीं है, इसलिए किसी असली किसान को संदेश नहीं जाता।',
          )}
        </p>
        <div className="mt-5 flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => void start()}
            disabled={busy || !isApiConfigured || run?.status === 'RUNNING'}
            data-testid="judge-start"
            className="min-h-[52px] px-6 rounded-2xl bg-slate-900 text-white dark:bg-ice-400 dark:text-night-950 font-bold inline-flex items-center gap-2 disabled:opacity-50"
          >
            {busy ? <Loader2 className="w-5 h-5 animate-spin" /> : run ? <RotateCcw className="w-5 h-5" /> : <Play className="w-5 h-5" />}
            {run ? tr('Run it again', 'फिर चलाएँ') : tr('Start the run', 'रन शुरू करें')}
          </button>
          {run && (
            <span className="text-sm text-slate-600 dark:text-slate-300">
              <b>{run.status}</b> · {elapsed}s · <code className="text-xs break-all">{run.name}</code>
            </span>
          )}
          {!isApiConfigured && (
            <span className="text-sm text-amber-700 dark:text-amber-300">{tr('Set VITE_API_URL to use Judge mode.', 'जज मोड के लिए VITE_API_URL सेट करें।')}</span>
          )}
        </div>
        {error && <p className="mt-3 text-sm text-rose-600 dark:text-rose-300" role="alert">{error}</p>}
      </header>

      <div className="h-1 rounded-full bg-slate-200 dark:bg-white/10 overflow-hidden" aria-hidden="true">
        <div className="h-full bg-sky-600 dark:bg-ice-300 transition-all duration-700" style={{ width: `${progress}%` }} />
      </div>

      <ol className="space-y-3" data-testid="judge-steps">
        {cards.map((c) => (
          <li
            key={c.state}
            data-done={c.show}
            className={`rounded-3xl glass p-5 sm:p-6 transition-all duration-500 ${c.show ? 'opacity-100' : 'opacity-40 saturate-0'}`}
          >
            <div className="flex items-start gap-4">
              <span className="font-display text-3xl font-bold text-sky-700 dark:text-ice-300 w-8 shrink-0">{c.n}</span>
              <div className="flex-1 min-w-0 space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-bold">{c.title}</h2>
                    <p className="text-sm text-slate-600 dark:text-slate-400">{c.desc}</p>
                  </div>
                  {c.show && c.stamp && <Stamp label={c.stamp[0]} tone={c.stamp[1]} />}
                </div>
                {c.show && c.body}
              </div>
            </div>
          </li>
        ))}
        {run?.status === 'RUNNING' && !run.waitingForReply && (
          <li className="rounded-3xl border border-dashed border-slate-300 dark:border-white/15 p-5 text-sm text-slate-500 dark:text-slate-400 inline-flex items-center gap-2 w-full">
            <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
            {tr('AWS is working on the next step…', 'AWS अगला कदम चला रहा है…')}
          </li>
        )}
      </ol>

      {run && run.status !== 'RUNNING' && (
        <section className="rounded-3xl glass p-5 animate-rise">
          <p className="font-bold">{tr('Done. Check it yourself:', 'हो गया। ख़ुद जाँचें:')}</p>
          <p className="mt-1 text-sm break-all"><code>{run.executionArn}</code></p>
          {run.consoleUrl && (
            <a href={run.consoleUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1.5 text-sky-700 dark:text-ice-300 font-semibold">
              {tr('Open in the Step Functions console (account sign-in needed)', 'Step Functions कंसोल में खोलें (अकाउंट साइन-इन चाहिए)')}
              <ExternalLink className="w-4 h-4" aria-hidden="true" />
            </a>
          )}
        </section>
      )}
    </div>
  );
}

function Rows({ rows }: { rows: [string, string][] }) {
  return (
    <dl className="grid grid-cols-[minmax(110px,auto)_1fr] gap-x-6 gap-y-1 text-sm">
      {rows.map(([k, v]) => (
        <div key={k} className="contents">
          <dt className="text-slate-500 dark:text-slate-400">{k}</dt>
          <dd className="text-slate-800 dark:text-slate-100 break-words">{v}</dd>
        </div>
      ))}
    </dl>
  );
}
