import { Mic, Pause, Play } from 'lucide-react';
import type { ReactNode } from 'react';

export type ChatMessage =
  | { id: string; from: 'bot' | 'farmer'; kind: 'text'; text: string; time: string; note?: string }
  | {
      id: string;
      from: 'bot' | 'farmer';
      kind: 'voice';
      seconds: number;
      time: string;
      caption?: string;
      playing?: boolean;
      onPlay?: () => void;
    };

interface TelegramPhoneProps {
  messages: ChatMessage[];
  buttons?: { label: string; onClick?: () => void; testId?: string }[];
  title?: string;
  subtitle?: string;
  footer?: ReactNode;
  className?: string;
}

function Waveform({ active }: { active: boolean }) {
  const bars = [5, 9, 14, 8, 16, 11, 6, 13, 9, 15, 7, 12, 5, 10, 14, 8, 6, 11];
  return (
    <span className="flex items-center gap-[2px] h-5" aria-hidden="true">
      {bars.map((h, i) => (
        <span
          key={i}
          className={`w-[3px] rounded-full bg-sky-500/80 origin-center ${active ? 'animate-wave' : ''}`}
          style={{ height: h, animationDelay: `${i * 0.06}s` }}
        />
      ))}
    </span>
  );
}

function Bubble({ m }: { m: ChatMessage }) {
  const mine = m.from === 'farmer';
  const base = mine
    ? 'ml-auto bg-[#e1ffc7] text-slate-900 rounded-2xl rounded-br-md'
    : 'mr-auto bg-white text-slate-900 rounded-2xl rounded-bl-md';
  return (
    <div className={`max-w-[85%] px-3 py-2 shadow-sm animate-rise ${base}`}>
      {m.kind === 'text' ? (
        <>
          <p className="text-[13.5px] leading-snug whitespace-pre-line">{m.text}</p>
          {m.note && <p className="mt-1 text-[11px] text-slate-500">{m.note}</p>}
        </>
      ) : (
        <div className="space-y-1">
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={m.onPlay}
              aria-label={m.playing ? 'Pause voice note' : 'Play voice note'}
              className="h-9 w-9 rounded-full bg-sky-500 text-white inline-flex items-center justify-center shrink-0"
            >
              {m.playing ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 ml-0.5" />}
            </button>
            <Waveform active={Boolean(m.playing)} />
            <span className="text-[11px] text-slate-500">0:{String(m.seconds).padStart(2, '0')}</span>
          </div>
          {m.caption && <p className="text-[11px] text-slate-500">{m.caption}</p>}
        </div>
      )}
      <p className="text-right text-[10px] text-slate-400 mt-0.5">{m.time}</p>
    </div>
  );
}

export function TelegramPhone({
  messages,
  buttons = [],
  title = 'पाला पहरेदार',
  subtitle = 'bot',
  footer,
  className = '',
}: TelegramPhoneProps) {
  return (
    <div
      className={`relative mx-auto w-[300px] sm:w-[320px] rounded-[44px] bg-slate-900 p-3 shadow-2xl shadow-sky-900/30 ring-1 ring-white/10 ${className}`}
    >
      <div className="absolute left-1/2 top-3 -translate-x-1/2 h-6 w-28 rounded-b-2xl bg-slate-900 z-10" />
      <div className="rounded-[34px] overflow-hidden bg-[#c9dcb5] dark:bg-[#1b2a3f] h-[560px] flex flex-col">
        <div className="bg-[#517da2] text-white px-4 pt-8 pb-2.5 flex items-center gap-2.5">
          <span className="h-9 w-9 rounded-full bg-night-800 inline-flex items-center justify-center text-sm">
            🌙
          </span>
          <div className="leading-tight">
            <p className="font-bold text-sm">{title}</p>
            <p className="text-[11px] text-sky-100">{subtitle}</p>
          </div>
        </div>
        <div
          className="flex-1 overflow-y-auto px-3 py-3 space-y-2 bg-[url('data:image/svg+xml;utf8,<svg xmlns=%22http://www.w3.org/2000/svg%22 width=%2240%22 height=%2240%22><circle cx=%222%22 cy=%222%22 r=%221%22 fill=%22%23ffffff22%22/></svg>')]"
          data-testid="phone-chat"
        >
          {messages.map((m) => (
            <Bubble key={m.id} m={m} />
          ))}
        </div>
        {buttons.length > 0 && (
          <div className="grid grid-cols-2 gap-1.5 px-2 pt-2 bg-transparent">
            {buttons.map((b) => (
              <button
                key={b.label}
                type="button"
                onClick={b.onClick}
                data-testid={b.testId}
                className="min-h-[44px] rounded-xl bg-white/90 hover:bg-white text-[#2a6aa0] text-sm font-bold shadow-sm transition-colors"
              >
                {b.label}
              </button>
            ))}
          </div>
        )}
        <div className="m-2 rounded-full bg-white px-3 py-2 flex items-center justify-between text-slate-400 text-sm">
          <span>Message</span>
          <Mic className="w-4 h-4 text-sky-500" aria-hidden="true" />
        </div>
        {footer}
      </div>
    </div>
  );
}
