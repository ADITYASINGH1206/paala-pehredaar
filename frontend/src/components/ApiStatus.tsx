import { useEffect, useState } from 'react';
import { env, isApiConfigured } from '../config/env';
import { useTr } from '../i18n/useTr';

type State = 'checking' | 'live' | 'down' | 'preview';

/** Small "AWS live" pill: a real GET /health every 30 seconds. */
export function ApiStatusPill({ className = '' }: { className?: string }) {
  const tr = useTr();
  const [state, setState] = useState<State>(isApiConfigured ? 'checking' : 'preview');
  const [ms, setMs] = useState<number | null>(null);

  useEffect(() => {
    if (!isApiConfigured) return;
    let alive = true;
    const check = async () => {
      const t0 = performance.now();
      try {
        const r = await fetch(`${env.apiUrl}/health`);
        if (!alive) return;
        setState(r.ok ? 'live' : 'down');
        setMs(Math.round(performance.now() - t0));
      } catch {
        if (alive) setState('down');
      }
    };
    void check();
    const id = window.setInterval(check, 30000);
    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, []);

  const dot = {
    checking: 'bg-slate-400',
    live: 'bg-emerald-500',
    down: 'bg-rose-500',
    preview: 'bg-amber-400',
  }[state];
  const label = {
    checking: tr('Checking AWS…', 'AWS जाँच…'),
    live: tr(`AWS live${ms !== null ? ` · ${ms} ms` : ''}`, `AWS लाइव${ms !== null ? ` · ${ms} ms` : ''}`),
    down: tr('AWS unreachable', 'AWS नहीं मिला'),
    preview: tr('Preview data', 'प्रीव्यू डेटा'),
  }[state];

  return (
    <span
      data-testid="api-status"
      title={isApiConfigured ? `GET ${env.apiUrl}/health` : 'VITE_API_URL not set'}
      className={`hidden sm:inline-flex min-h-[32px] items-center gap-2 rounded-full border border-slate-300 bg-white/70 px-3 text-xs font-semibold text-slate-700 dark:border-white/15 dark:bg-white/5 dark:text-slate-200 ${className}`}
    >
      <span className="relative flex h-2 w-2">
        {state === 'live' && <span className={`absolute inline-flex h-full w-full rounded-full ${dot} opacity-60 animate-ping`} />}
        <span className={`relative inline-flex h-2 w-2 rounded-full ${dot}`} />
      </span>
      {label}
    </span>
  );
}
