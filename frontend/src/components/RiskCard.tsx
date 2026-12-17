import { Clock, Compass, Info, Thermometer } from 'lucide-react';
import { useLanguage } from '../i18n/useLanguage';
import type { RiskLevel, VillageRisk } from '../types/domain';

interface RiskCardProps {
  village: VillageRisk;
  selected?: boolean;
  onSelect?: (villageId: string) => void;
}

const RISK_STYLES: Record<
  RiskLevel,
  { border: string; badge: string; dot: string; adviceBg: string }
> = {
  FROST: {
    border: 'border-frost-600/40 bg-white',
    badge: 'bg-frost-100 text-frost-700 border-frost-600/30',
    dot: 'bg-frost-600',
    adviceBg: 'bg-frost-50 text-frost-700 border-frost-100',
  },
  WATCH: {
    border: 'border-watch-600/40 bg-white',
    badge: 'bg-watch-100 text-watch-700 border-watch-600/30',
    dot: 'bg-watch-600',
    adviceBg: 'bg-watch-50 text-watch-700 border-watch-100',
  },
  NONE: {
    border: 'border-guard-700/30 bg-white',
    badge: 'bg-guard-100 text-guard-800 border-guard-700/20',
    dot: 'bg-guard-700',
    adviceBg: 'bg-guard-50 text-guard-900 border-guard-100',
  },
};

function formatOffset(offsetC: number): string {
  const sign = offsetC > 0 ? '+' : '';
  return `${sign}${offsetC.toFixed(1)} °C`;
}

function formatIssuedTime(iso: string): string {
  if (!iso) return '—';
  const match = iso.match(/T(\d{2}:\d{2})/);
  return match ? `${match[1]} IST` : iso;
}

function formatHoursRange(hours: string[], emptyLabel: string): string {
  if (hours.length === 0) return emptyLabel;
  if (hours.length === 1) return hours[0];
  return `${hours[0]} – ${hours[hours.length - 1]}`;
}

export function RiskCard({ village, selected = false, onSelect }: RiskCardProps) {
  const { lang, t } = useLanguage();
  const style = RISK_STYLES[village.risk];

  const advice =
    village.risk === 'FROST'
      ? t.adviceFrost
      : village.risk === 'WATCH'
        ? t.adviceWatch
        : t.adviceNone;

  const badgeText =
    lang === 'hi' ? `${t.riskLabels[village.risk]} (${village.risk})` : village.risk;

  const displayName = lang === 'hi' ? `${village.nameHi} (${village.name})` : village.name;

  return (
    <article
      data-testid={`risk-card-${village.villageId}`}
      className={[
        'rounded-2xl border p-4 sm:p-5 shadow-sm transition-all flex flex-col justify-between gap-3.5',
        style.border,
        selected ? 'ring-2 ring-guard-800 shadow-md' : '',
      ].join(' ')}
    >
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <div>
            {onSelect ? (
              <button
                type="button"
                onClick={() => onSelect(village.villageId)}
                className="min-h-[44px] text-left font-bold text-lg text-slate-900 hover:text-guard-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-guard-700 rounded-lg pr-2 inline-flex items-center gap-2"
              >
                <span className={`h-2.5 w-2.5 rounded-full shrink-0 ${style.dot}`} />
                <span>{displayName}</span>
              </button>
            ) : (
              <h3 className="font-bold text-lg text-slate-900 inline-flex items-center gap-2">
                <span className={`h-2.5 w-2.5 rounded-full shrink-0 ${style.dot}`} />
                <span>{displayName}</span>
              </h3>
            )}
            <p className="text-xs text-slate-500">
              {village.district} · {village.lat.toFixed(2)}°N, {village.lon.toFixed(2)}°E
            </p>
          </div>

          <span
            className={`px-2.5 py-1 rounded-full border text-xs font-bold whitespace-nowrap ${style.badge}`}
          >
            {badgeText}
          </span>
        </div>

        <div className="grid grid-cols-3 gap-2 text-center bg-slate-50 rounded-xl p-2.5 border border-slate-100">
          <div>
            <span className="block text-[11px] text-slate-500">{t.minTempLabel}</span>
            <span className="text-lg font-bold text-slate-900 inline-flex items-center gap-0.5">
              <Thermometer className="w-4 h-4 text-slate-500" aria-hidden="true" />
              {village.adjMinTempC.toFixed(1)}°C
            </span>
            <span className="block text-[11px] text-slate-500">
              {t.rawForecastLabel}: {village.minTempC.toFixed(1)}°C
            </span>
          </div>

          <div className="border-x border-slate-200 px-1">
            <span className="block text-[11px] text-slate-500">{t.hoursAtRiskLabel}</span>
            <span className="text-sm sm:text-base font-bold text-slate-900 inline-flex items-center gap-1 mt-0.5">
              <Clock className="w-3.5 h-3.5 text-slate-500 shrink-0" aria-hidden="true" />
              {formatHoursRange(village.hoursAtRisk, t.noRiskHours)}
            </span>
            <span className="block text-[11px] text-slate-500">
              {t.soilTempLabel}: {village.soilMinC.toFixed(1)}°C
            </span>
          </div>

          <div>
            <span className="block text-[11px] text-slate-500">{t.villageOffsetLabel}</span>
            <span className="text-base font-bold text-slate-900 block mt-0.5">
              {formatOffset(village.offsetC)}
            </span>
            <span className="block text-[10px] text-slate-500 leading-tight">
              {t.calibratedHint}
            </span>
          </div>
        </div>

        <p className={`text-xs sm:text-sm font-medium rounded-xl border px-3 py-2 ${style.adviceBg}`}>
          {advice}
        </p>
      </div>

      <div
        data-testid={`freshness-${village.villageId}`}
        className="pt-2.5 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600"
      >
        <span className="inline-flex items-center gap-1.5">
          <Compass className="w-3.5 h-3.5 text-slate-400 shrink-0" aria-hidden="true" />
          <span>
            {t.freshnessPrefix}: <strong>{formatIssuedTime(village.forecastIssuedAt)}</strong> ·{' '}
            <strong>{village.gridDistanceKm.toFixed(1)} km</strong> ({t.gridDistanceUnit})
          </span>
        </span>
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-slate-100 text-slate-700 font-semibold">
          <Info className="w-3 h-3" aria-hidden="true" />
          {t.estimateTag}
        </span>
      </div>
    </article>
  );
}
