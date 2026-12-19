import { useCallback, useEffect, useState } from 'react';
import { Activity, CheckCircle2, CircleDashed, IndianRupee, RefreshCw, XCircle } from 'lucide-react';
import { env, isApiConfigured, isCognitoConfigured, isLocationConfigured } from '../config/env';
import { useTr } from '../i18n/useTr';

type Health = { state: 'idle' | 'ok' | 'down' | 'not-configured'; ms?: number; body?: string };

/** Where each service is defined. Keep this honest: "template" = in infra/template.yaml. */
type Where = 'template' | 'console' | 'planned';

const NODES = [
  { id: 'eb', x: 20, y: 30, label: 'EventBridge', sub: 'Scheduler 17:30 · 07:00' },
  { id: 'fo', x: 20, y: 130, label: 'Lambda', sub: 'fan-out' },
  { id: 'sf', x: 230, y: 80, label: 'Step Functions', sub: 'waitForTaskToken', big: true },
  { id: 'fc', x: 470, y: 10, label: 'Lambda + S3', sub: 'Open-Meteo forecast' },
  { id: 'br', x: 470, y: 80, label: 'Bedrock', sub: 'Nova Lite + Guardrail' },
  { id: 'po', x: 470, y: 150, label: 'Polly', sub: 'hi-IN voice' },
  { id: 'tg', x: 680, y: 80, label: 'Telegram', sub: 'farmer phone' },
  { id: 'ap', x: 680, y: 190, label: 'API Gateway', sub: 'webhook · read API' },
  { id: 'tr', x: 470, y: 230, label: 'Transcribe', sub: 'hi-IN reply' },
  { id: 'ce', x: 230, y: 230, label: 'Cedar', sub: 'escalation scope' },
  { id: 'db', x: 20, y: 230, label: 'DynamoDB', sub: 'farmers · nights · offsets' },
];

const EDGES: [string, string][] = [
  ['eb', 'fo'], ['fo', 'sf'], ['sf', 'fc'], ['sf', 'br'], ['sf', 'po'], ['po', 'tg'],
  ['tg', 'ap'], ['ap', 'tr'], ['ap', 'sf'], ['sf', 'ce'], ['sf', 'db'],
];

function center(id: string) {
  const n = NODES.find((x) => x.id === id)!;
  const w = n.big ? 170 : 150;
  return { x: n.x + w / 2, y: n.y + 26 };
}

function ArchitectureDiagram() {
  return (
    <svg viewBox="0 0 850 290" className="w-full min-w-[720px]" role="img" aria-label="Paala Pehredaar architecture on AWS">
      {EDGES.map(([a, b]) => {
        const p = center(a);
        const q = center(b);
        return (
          <line
            key={`${a}-${b}`}
            x1={p.x}
            y1={p.y}
            x2={q.x}
            y2={q.y}
            strokeDasharray="6 6"
            className="stroke-sky-500/70 dark:stroke-ice-300/60 animate-dash"
            strokeWidth="1.6"
          />
        );
      })}
      {NODES.map((n) => {
        const w = n.big ? 170 : 150;
        return (
          <g key={n.id} transform={`translate(${n.x} ${n.y})`}>
            <rect
              width={w}
              height="52"
              rx="12"
              className={n.big ? 'fill-slate-900 dark:fill-ice-400' : 'fill-white stroke-slate-200 dark:fill-night-800 dark:stroke-white/15'}
            />
            <text x="12" y="22" className={`text-[13px] font-bold ${n.big ? 'fill-white dark:fill-night-950' : 'fill-slate-900 dark:fill-white'}`}>
              {n.label}
            </text>
            <text x="12" y="40" className={`text-[11px] ${n.big ? 'fill-slate-300 dark:fill-night-800' : 'fill-slate-500 dark:fill-slate-400'}`}>
              {n.sub}
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export function AwsPage() {
  const tr = useTr();
  const [health, setHealth] = useState<Health>({ state: isApiConfigured ? 'idle' : 'not-configured' });

  const check = useCallback(async () => {
    if (!isApiConfigured) {
      setHealth({ state: 'not-configured' });
      return;
    }
    const t0 = performance.now();
    try {
      const res = await fetch(`${env.apiUrl}/health`);
      const body = await res.text();
      setHealth({ state: res.ok ? 'ok' : 'down', ms: Math.round(performance.now() - t0), body: body.slice(0, 200) });
    } catch {
      setHealth({ state: 'down', ms: Math.round(performance.now() - t0) });
    }
  }, []);

  useEffect(() => {
    void check();
  }, [check]);

  const services: { name: string; job: string; without: string; where: Where; live?: boolean }[] = [
    { name: 'Step Functions (Standard)', job: tr('One execution per farmer; waits for his reply with a 45-minute timeout; escalation branch', 'हर किसान का एक execution; 45 मिनट टाइमआउट के साथ जवाब का इंतज़ार; सहायता शाखा'), without: tr('A 45-minute human wait would need a server', '45 मिनट के इंतज़ार के लिए सर्वर चाहिए होता'), where: 'template' },
    { name: 'EventBridge Scheduler', job: tr('17:30 and 07:00 in Asia/Kolkata', 'Asia/Kolkata में 17:30 और 07:00'), without: tr('No nightly trigger', 'रात का ट्रिगर नहीं'), where: 'template' },
    { name: 'Lambda (Python 3.12, arm64)', job: tr('Forecast, rule, wording, voice, webhook, escalation, calibration', 'पूर्वानुमान, नियम, शब्द, आवाज़, वेबहुक, सहायता, सुधार'), without: tr('No compute', 'कंप्यूट नहीं'), where: 'template' },
    { name: 'Amazon Bedrock (Nova Lite) + Guardrail', job: tr('Rewords decided advice; a number check falls back to the template', 'तय सलाह के शब्द; संख्या जाँच पर टेम्पलेट'), without: tr('Plain template only', 'सिर्फ़ टेम्पलेट'), where: 'template' },
    { name: 'Amazon Polly (hi-IN)', job: tr('Hindi voice note', 'हिंदी वॉइस नोट'), without: tr('Text only', 'सिर्फ़ टेक्स्ट'), where: 'template' },
    { name: 'Amazon Transcribe (hi-IN)', job: tr('Spoken reply into an intent (built; blocked by our account policy)', 'बोले गए जवाब से इरादा (कोड तैयार; खाते की नीति से रुका)'), without: tr('Buttons only', 'सिर्फ़ बटन'), where: 'template' },
    { name: 'Cedar (AWS open source)', job: tr('What a neighbour or volunteer may see', 'पड़ोसी या स्वयंसेवक क्या देख सकता है'), without: tr('Escalation would leak data', 'सहायता में डेटा लीक'), where: 'template' },
    { name: 'Amazon Cognito', job: tr('KVK volunteer sign-in', 'KVK स्वयंसेवक साइन-इन'), without: tr('No safe volunteer access', 'सुरक्षित पहुँच नहीं'), where: 'template', live: isCognitoConfigured },
    { name: 'Amazon Location Service', job: tr('Village map and search', 'गाँव का नक्शा और खोज'), without: tr('Farmers type coordinates', 'निर्देशांक टाइप करने पड़ते'), where: 'template', live: isLocationConfigured },
    { name: 'API Gateway (HTTP API)', job: tr('Telegram webhook, villages, replay, escalations', 'Telegram वेबहुक, गाँव, रीप्ले, सहायता'), without: tr('No way in', 'अंदर आने का रास्ता नहीं'), where: 'template', live: health.state === 'ok' },
    { name: 'DynamoDB + S3', job: tr('Farmers, villages, nights, tokens; forecast cache, audio, replay', 'किसान, गाँव, रातें, टोकन; कैश, ऑडियो, रीप्ले'), without: tr('No memory or calibration', 'याद या सुधार नहीं'), where: 'template' },
    { name: 'CloudWatch + X-Ray + Powertools', job: tr('Dashboard, alarms, traces, metrics', 'डैशबोर्ड, अलार्म, ट्रेस, मेट्रिक'), without: tr('No proof it runs', 'चलने का सबूत नहीं'), where: 'template' },
    { name: 'Amplify Hosting', job: tr('This web app', 'यह वेब ऐप'), without: tr('Judges cannot try it', 'जज आज़मा नहीं सकते'), where: 'console' },
    { name: 'AWS Budgets', job: tr('Spend alarm at $20', '$20 पर खर्च अलार्म'), without: tr('Credits could vanish', 'क्रेडिट ख़त्म हो सकते'), where: 'console' },
    { name: 'AWS SAM CLI', job: tr('All infrastructure in one template', 'पूरा इन्फ्रा एक टेम्पलेट में'), without: tr('Manual deploys', 'हाथ से डिप्लॉय'), where: 'template' },
  ];

  const whereLabel: Record<Where, string> = {
    template: tr('SAM template', 'SAM टेम्पलेट'),
    console: tr('AWS console', 'AWS कंसोल'),
    planned: tr('planned', 'योजना'),
  };

  const metrics = ['AlertsSent', 'Replies', 'RepliesReceived', 'Escalations', 'WordingFallbacks', 'NightsRecorded', 'NightsFailed'];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-3xl font-bold">{tr('How it runs on AWS', 'यह AWS पर कैसे चलता है')}</h1>
        <p className="mt-1 text-slate-600 dark:text-slate-300 max-w-3xl">
          {tr(
            'Region ap-southeast-2 (Sydney). Everything below is deployed from infra/template.yaml with one sam deploy, except Amplify and Budgets, which are set up in the console.',
            'रीजन ap-southeast-2 (सिडनी)। नीचे सब कुछ infra/template.yaml से एक sam deploy में बनता है, सिवाय Amplify और Budgets के, जो कंसोल में सेट होते हैं।',
          )}
        </p>
      </header>

      <div className="grid lg:grid-cols-3 gap-4">
        <section className="rounded-3xl glass p-5" data-testid="health-panel">
          <div className="flex items-center justify-between">
            <h2 className="font-bold inline-flex items-center gap-2">
              <Activity className="w-4 h-4" aria-hidden="true" />
              {tr('Live health', 'लाइव हेल्थ')}
            </h2>
            <button type="button" onClick={() => void check()} aria-label={tr('Check again', 'फिर जाँचें')} className="min-h-[44px] min-w-[44px] rounded-xl hover:bg-slate-100 dark:hover:bg-white/10 inline-flex items-center justify-center">
              <RefreshCw className="w-4 h-4" aria-hidden="true" />
            </button>
          </div>
          <p className="mt-3 text-2xl font-extrabold">
            {health.state === 'ok' && <span className="text-emerald-600 dark:text-emerald-300">{tr('API is up', 'API चालू है')}</span>}
            {health.state === 'down' && <span className="text-rose-600 dark:text-rose-300">{tr('API not reachable', 'API नहीं मिल रहा')}</span>}
            {health.state === 'idle' && <span className="text-slate-500">{tr('Checking…', 'जाँच रहे हैं…')}</span>}
            {health.state === 'not-configured' && <span className="text-slate-500">{tr('Not deployed yet', 'अभी डिप्लॉय नहीं')}</span>}
          </p>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 break-all">
            {isApiConfigured ? `GET ${env.apiUrl}/health${health.ms !== undefined ? ` · ${health.ms} ms` : ''}` : tr('Set VITE_API_URL to the SAM output ApiUrl.', 'VITE_API_URL में SAM आउटपुट ApiUrl डालें।')}
          </p>
          {health.body && <pre className="mt-2 text-[11px] rounded-xl bg-slate-100 dark:bg-white/5 p-2 overflow-x-auto">{health.body}</pre>}
        </section>

        <section className="rounded-3xl glass p-5">
          <h2 className="font-bold inline-flex items-center gap-2">
            <IndianRupee className="w-4 h-4" aria-hidden="true" />
            {tr('Cost per farmer per night', 'प्रति किसान प्रति रात लागत')}
          </h2>
          <p className="mt-3 font-display text-4xl font-bold text-sky-700 dark:text-ice-300">≈ ₹0.33</p>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            {tr('Button reply on a frost night. About ₹0.53 with a voice reply, ₹0.02 on a no-frost night.', 'पाले की रात बटन जवाब पर। बोलकर जवाब पर लगभग ₹0.53, बिना पाले की रात ₹0.02।')}
          </p>
          <p className="mt-2 text-[11px] text-slate-500 dark:text-slate-400">{tr('Estimate from published AWS prices (worked out with Mumbai rates; Sydney differs slightly); see docs/COST.md.', 'AWS की प्रकाशित कीमतों से अनुमान; docs/COST.md देखें।')}</p>
        </section>

        <section className="rounded-3xl glass p-5">
          <h2 className="font-bold">{tr('CloudWatch metrics', 'CloudWatch मेट्रिक')}</h2>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            {tr('Namespace PaalaPehredaar · dashboard paala-night', 'Namespace PaalaPehredaar · डैशबोर्ड paala-night')}
          </p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {metrics.map((m) => (
              <code key={m} className="text-xs px-2 py-1 rounded-lg bg-slate-100 dark:bg-white/5">{m}</code>
            ))}
          </div>
          <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
            {tr('Alarms: failed executions, Lambda errors, more than 5 escalations in a night.', 'अलार्म: विफल execution, Lambda त्रुटि, एक रात में 5 से ज़्यादा सहायता।')}
          </p>
        </section>
      </div>

      <section className="rounded-3xl glass p-5">
        <h2 className="font-bold">{tr('Architecture', 'आर्किटेक्चर')}</h2>
        <div className="mt-4 overflow-x-auto">
          <ArchitectureDiagram />
        </div>
        <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
          {tr('Code decides, AI only words: the frost rule is plain Python with tests. Bedrock may only use numbers that are already in the facts, or the template is sent.', 'फ़ैसला कोड करता है, AI सिर्फ़ शब्द: पाले का नियम टेस्ट के साथ साधारण Python है। Bedrock वही संख्याएँ इस्तेमाल कर सकता है जो तथ्यों में हैं, वरना टेम्पलेट जाता है।')}
        </p>
      </section>

      <section className="rounded-3xl glass p-5 overflow-x-auto">
        <h2 className="font-bold">{tr('Every service, and what happens without it', 'हर सेवा, और उसके बिना क्या होता')}</h2>
        <table className="mt-3 w-full text-sm min-w-[640px]">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
              <th className="py-2 pr-3">{tr('Service', 'सेवा')}</th>
              <th className="py-2 pr-3">{tr('Job', 'काम')}</th>
              <th className="py-2 pr-3">{tr('Without it', 'इसके बिना')}</th>
              <th className="py-2">{tr('Defined in', 'कहाँ')}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-white/10">
            {services.map((s) => (
              <tr key={s.name}>
                <td className="py-2.5 pr-3 font-semibold whitespace-nowrap">{s.name}</td>
                <td className="py-2.5 pr-3 text-slate-600 dark:text-slate-300">{s.job}</td>
                <td className="py-2.5 pr-3 text-slate-500 dark:text-slate-400">{s.without}</td>
                <td className="py-2.5 whitespace-nowrap">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold">
                    {s.live === true ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-500" aria-hidden="true" />
                    ) : s.live === false ? (
                      <XCircle className="w-4 h-4 text-slate-400" aria-hidden="true" />
                    ) : (
                      <CircleDashed className="w-4 h-4 text-sky-500" aria-hidden="true" />
                    )}
                    {whereLabel[s.where]}
                    {s.live === true && <span className="text-emerald-600 dark:text-emerald-300">· {tr('connected', 'जुड़ा')}</span>}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
