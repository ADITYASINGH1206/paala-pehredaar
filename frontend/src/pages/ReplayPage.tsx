import { useEffect, useState } from 'react';
import {
  BellRing,
  CheckCircle2,
  Clock,
  History,
  Info,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  SkipBack,
  SkipForward,
  Volume2,
} from 'lucide-react';
import { RiskCard } from '../components/RiskCard';
import { DEFAULT_REPLAY_DATE, REPLAY_JAN_2023_FALLBACK } from '../data/replayFallback';
import { useLanguage } from '../i18n/useLanguage';
import { fetchReplayNight } from '../services/api';
import type { ReplayNight, ReplayStepEvent } from '../types/domain';

const KIND_ICON: Record<ReplayStepEvent['kind'], typeof Clock> = {
  decision: Clock,
  message: Volume2,
  reply: CheckCircle2,
  escalation: BellRing,
  morning_check: History,
  calibration: RefreshCw,
};

const KIND_BADGE: Record<ReplayStepEvent['kind'], string> = {
  decision: 'bg-frost-100 text-frost-700',
  message: 'bg-emerald-100 text-guard-900',
  reply: 'bg-sky-100 text-sky-800',
  escalation: 'bg-amber-100 text-watch-700',
  morning_check: 'bg-indigo-100 text-indigo-800',
  calibration: 'bg-purple-100 text-purple-800',
};

export function ReplayPage() {
  const { lang, t } = useLanguage();
  const [replay, setReplay] = useState<ReplayNight>(REPLAY_JAN_2023_FALLBACK);
  const [stepIndex, setStepIndex] = useState(0);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    let active = true;
    fetchReplayNight(DEFAULT_REPLAY_DATE).then((res) => {
      if (!active) return;
      setReplay(res.replay);
      setStepIndex(0);
    });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => {
      setStepIndex((prev) => {
        if (prev >= replay.events.length - 1) {
          setPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, 1800);
    return () => window.clearInterval(timer);
  }, [playing, replay.events.length]);

  const currentEvent = replay.events[stepIndex] ?? replay.events[0];
  const visibleEvents = replay.events.slice(0, stepIndex + 1);

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-guard-50 text-guard-900 text-xs font-bold">
            <History className="w-3.5 h-3.5" aria-hidden="true" />
            <span>{t.replayNoLoginBadge}</span>
            <span className="text-slate-400">·</span>
            <span>/replay</span>
          </div>
          <span className="text-xs font-semibold text-slate-600">{replay.date}</span>
        </div>

        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-900">{t.replayPlaceholderTitle}</h1>
          <p className="mt-1 text-sm sm:text-base text-slate-600">{t.replayPlaceholderDesc}</p>
        </div>

        <div
          data-testid="replay-honest-banner"
          className="rounded-xl border border-amber-200 bg-watch-50 px-3.5 py-2.5 flex items-start gap-2.5 text-xs sm:text-sm text-amber-900 font-medium"
        >
          <Info className="w-4 h-4 shrink-0 mt-0.5 text-watch-700" aria-hidden="true" />
          <div>
            <p className="font-bold">{t.replayHonestLabel}</p>
            <p className="text-amber-800/90 mt-0.5">
              {lang === 'hi' ? replay.sourceNoteHi : replay.sourceNoteEn}
            </p>
          </div>
        </div>

        {/* Playback Controls */}
        <div className="flex flex-wrap items-center gap-2 pt-1">
          <button
            type="button"
            onClick={() => {
              if (!playing && stepIndex >= replay.events.length - 1) {
                setStepIndex(0);
              }
              setPlaying((p) => !p);
            }}
            data-testid="replay-play-toggle"
            className="min-h-[44px] px-5 rounded-xl bg-guard-900 hover:bg-guard-800 text-white font-semibold text-sm inline-flex items-center gap-2 transition-colors"
          >
            {playing ? (
              <>
                <Pause className="w-4 h-4" aria-hidden="true" />
                <span>{t.replayPause}</span>
              </>
            ) : (
              <>
                <Play className="w-4 h-4" aria-hidden="true" />
                <span>{t.replayPlay}</span>
              </>
            )}
          </button>

          <button
            type="button"
            onClick={() => {
              setPlaying(false);
              setStepIndex((i) => Math.max(0, i - 1));
            }}
            disabled={stepIndex === 0}
            className="min-h-[44px] min-w-[44px] px-3.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-40 text-slate-800 font-semibold text-sm inline-flex items-center gap-1.5"
          >
            <SkipBack className="w-4 h-4" aria-hidden="true" />
            <span>{t.replayPrev}</span>
          </button>

          <button
            type="button"
            onClick={() => {
              setPlaying(false);
              setStepIndex((i) => Math.min(replay.events.length - 1, i + 1));
            }}
            disabled={stepIndex >= replay.events.length - 1}
            data-testid="replay-next"
            className="min-h-[44px] min-w-[44px] px-3.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 disabled:opacity-40 text-slate-800 font-semibold text-sm inline-flex items-center gap-1.5"
          >
            <span>{t.replayNext}</span>
            <SkipForward className="w-4 h-4" aria-hidden="true" />
          </button>

          <button
            type="button"
            onClick={() => {
              setPlaying(false);
              setStepIndex(0);
            }}
            className="min-h-[44px] min-w-[44px] px-3.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 font-semibold text-sm inline-flex items-center gap-1.5"
          >
            <RotateCcw className="w-4 h-4" aria-hidden="true" />
            <span>{t.replayReset}</span>
          </button>
        </div>

        {/* Clickable Timeline Scrubber */}
        <div className="space-y-2">
          <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
            {t.replayTimelineTitle} ({stepIndex + 1}/{replay.events.length})
          </p>
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
            {replay.events.map((ev, idx) => {
              const isCurrent = idx === stepIndex;
              const isPast = idx < stepIndex;
              return (
                <button
                  key={`${ev.time}-${ev.farmerId}-${idx}`}
                  type="button"
                  onClick={() => {
                    setPlaying(false);
                    setStepIndex(idx);
                  }}
                  className={[
                    'min-h-[44px] px-3 rounded-xl border text-xs font-bold whitespace-nowrap transition-colors shrink-0',
                    isCurrent
                      ? 'bg-guard-900 text-white border-guard-900 shadow-sm'
                      : isPast
                        ? 'bg-guard-50 text-guard-900 border-guard-100'
                        : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50',
                  ].join(' ')}
                >
                  {ev.time} IST
                </button>
              );
            })}
          </div>
        </div>

        {/* Active Step Card */}
        {currentEvent && (
          <div
            data-testid="replay-active-event"
            className="rounded-2xl border-2 border-guard-800/30 bg-guard-50/40 p-4 sm:p-5 space-y-2"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="inline-flex items-center gap-2">
                <span className="text-base font-bold text-slate-900">{currentEvent.time} IST</span>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${KIND_BADGE[currentEvent.kind]}`}
                >
                  {t.replayStepKinds[currentEvent.kind]}
                </span>
              </div>
              <span className="text-xs font-semibold text-slate-600">
                {currentEvent.farmerLabel}
              </span>
            </div>
            <p className="text-sm sm:text-base text-slate-900 leading-relaxed">
              {lang === 'hi' ? currentEvent.detailHi : currentEvent.detailEn}
            </p>
          </div>
        )}

        {/* Progressive Event Log */}
        <ol className="space-y-2.5">
          {visibleEvents.map((ev, idx) => {
            const Icon = KIND_ICON[ev.kind];
            return (
              <li
                key={`log-${ev.time}-${idx}`}
                className="rounded-xl border border-slate-200 bg-white px-3.5 py-3 flex items-start gap-3"
              >
                <span className="h-8 w-8 rounded-lg bg-slate-100 text-slate-700 inline-flex items-center justify-center shrink-0 mt-0.5">
                  <Icon className="w-4 h-4" aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="font-bold text-slate-900">{ev.time} IST</span>
                    <span
                      className={`px-2 py-0.5 rounded-full font-semibold ${KIND_BADGE[ev.kind]}`}
                    >
                      {t.replayStepKinds[ev.kind]}
                    </span>
                    <span className="text-slate-500">{ev.farmerLabel}</span>
                  </div>
                  <p className="mt-1 text-sm text-slate-700 leading-relaxed">
                    {lang === 'hi' ? ev.detailHi : ev.detailEn}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-bold text-slate-900">{t.replayVillagesTitle}</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3.5">
          {replay.villages.map((v) => (
            <RiskCard key={v.villageId} village={v} />
          ))}
        </div>
      </section>
    </div>
  );
}
