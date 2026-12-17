import { useEffect, useState } from 'react';
import { ArrowRight, BellRing, Clock, MapPin, RefreshCw, Volume2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { RiskCard } from '../components/RiskCard';
import { VillageMap } from '../components/VillageMap';
import { SEEDED_VILLAGES_FALLBACK } from '../data/villagesFallback';
import { useLanguage } from '../i18n/useLanguage';
import { useTr } from '../i18n/useTr';
import { fetchTonightVillages } from '../services/api';
import type { VillageRisk } from '../types/domain';

export function TonightPage() {
  const { t } = useLanguage();
  const tr = useTr();
  const [villages, setVillages] = useState<VillageRisk[]>(SEEDED_VILLAGES_FALLBACK);
  const [dataSource, setDataSource] = useState<'live-api' | 'preview'>('preview');
  const [selectedId, setSelectedId] = useState<string>(SEEDED_VILLAGES_FALLBACK[0].villageId);

  useEffect(() => {
    let active = true;
    fetchTonightVillages().then((res) => {
      if (!active) return;
      setVillages(res.villages);
      setDataSource(res.source);
      if (res.villages.length > 0) {
        setSelectedId((prev) =>
          res.villages.some((v) => v.villageId === prev) ? prev : res.villages[0].villageId,
        );
      }
    });
    return () => {
      active = false;
    };
  }, []);

  const counts = { FROST: 0, WATCH: 0, NONE: 0 };
  for (const v of villages) counts[v.risk] += 1;
  const temps = villages.map((v) => v.adjMinTempC).filter((x): x is number => typeof x === 'number');
  const coldest = temps.length ? Math.min(...temps) : null;

  const selectedVillage = villages.find((v) => v.villageId === selectedId) ?? villages[0];

  const loopSteps = [
    { icon: Clock, title: t.loopStep1Title, desc: t.loopStep1Desc },
    { icon: Volume2, title: t.loopStep2Title, desc: t.loopStep2Desc },
    { icon: BellRing, title: t.loopStep3Title, desc: t.loopStep3Desc },
    { icon: RefreshCw, title: t.loopStep4Title, desc: t.loopStep4Desc },
  ];

  return (
    <div className="space-y-6">
      <section className="relative overflow-hidden rounded-3xl border border-slate-200 bg-white p-5 sm:p-7 shadow-sm dark:border-white/10 dark:bg-gradient-to-br dark:from-night-800 dark:to-night-900">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-sky-100 text-sky-800 text-xs font-semibold dark:bg-ice-400/15 dark:text-ice-200">
              <MapPin className="w-3.5 h-3.5" aria-hidden="true" />
              {t.heroBadge}
            </span>
            <h1 className="mt-3 text-2xl sm:text-3xl font-extrabold leading-snug">{t.heroTitle}</h1>
            <p className="mt-1.5 text-sm sm:text-base text-slate-600 dark:text-slate-300 max-w-2xl">
              {tr(
                'Tonight\'s decision for every monitored village. The rule decides; each number shows when it was forecast and how far the grid point is.',
                'हर गाँव के लिए आज रात का निर्णय। फ़ैसला नियम करता है; हर संख्या के साथ पूर्वानुमान का समय और ग्रिड की दूरी दिखती है।',
              )}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/app/farmer"
              className="min-h-[44px] px-4 rounded-xl bg-slate-900 text-white hover:bg-slate-800 dark:bg-ice-400 dark:text-night-950 dark:hover:bg-ice-300 font-semibold text-sm inline-flex items-center gap-2 transition-colors"
            >
              <span>{tr('See the farmer\'s phone', 'किसान का फ़ोन देखें')}</span>
              <ArrowRight className="w-4 h-4" aria-hidden="true" />
            </Link>
            <Link
              to="/app/replay"
              className="min-h-[44px] px-4 rounded-xl border border-slate-300 hover:bg-slate-50 dark:border-white/15 dark:hover:bg-white/10 font-semibold text-sm inline-flex items-center gap-2 transition-colors"
            >
              {t.ctaReplay}
            </Link>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-2.5">
          {[
            { label: tr('Frost risk', 'पाला खतरा'), value: counts.FROST, tone: 'text-rose-600 dark:text-rose-300' },
            { label: tr('Watch', 'सावधानी'), value: counts.WATCH, tone: 'text-amber-600 dark:text-amber-300' },
            { label: tr('Safe', 'सुरक्षित'), value: counts.NONE, tone: 'text-emerald-700 dark:text-emerald-300' },
            {
              label: tr('Coldest (adjusted)', 'सबसे ठंडा (समायोजित)'),
              value: coldest == null ? '—' : `${coldest.toFixed(1)}°C`,
              tone: 'text-sky-700 dark:text-ice-300',
            },
          ].map((s) => (
            <div
              key={s.label}
              className="rounded-2xl border border-slate-200 bg-slate-50 px-3.5 py-3 dark:border-white/10 dark:bg-white/5"
            >
              <p className="text-xs font-semibold text-slate-500 dark:text-slate-400">{s.label}</p>
              <p className={`mt-0.5 text-2xl font-extrabold ${s.tone}`}>{s.value}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-6 shadow-sm space-y-4 dark:border-white/10 dark:bg-night-900/70">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-50">{t.mapScaffoldTitle}</h2>
            <p className="text-sm text-slate-600 dark:text-slate-300">{t.mapScaffoldDesc}</p>
          </div>
          <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 text-xs font-semibold dark:bg-white/10 dark:text-slate-200">
            {dataSource === 'live-api' ? t.dataSourceLive : t.dataSourcePreview}
          </span>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
          <div className="lg:col-span-7">
            <VillageMap
              villages={villages}
              selectedId={selectedId}
              onSelectVillage={setSelectedId}
            />
          </div>
          <div className="lg:col-span-5">
            {selectedVillage && <RiskCard village={selectedVillage} selected />}
          </div>
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-bold text-slate-900 dark:text-slate-50">{t.allVillagesTitle}</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
          {villages.map((village) => (
            <RiskCard
              key={village.villageId}
              village={village}
              selected={village.villageId === selectedId}
              onSelect={setSelectedId}
            />
          ))}
        </div>
      </section>

      <section className="rounded-2xl border border-amber-200 bg-watch-50 p-4 sm:p-5 dark:border-amber-400/30 dark:bg-amber-400/10">
        <h2 className="text-sm font-bold uppercase tracking-wide text-watch-700 dark:text-amber-300">
          {t.hardPartTitle}
        </h2>
        <p className="mt-1 text-sm sm:text-base text-slate-800 leading-relaxed dark:text-slate-100">{t.hardPartBody}</p>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-bold text-slate-900 dark:text-slate-50">{t.loopTitle}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          {loopSteps.map((step) => {
            const Icon = step.icon;
            return (
              <div
                key={step.title}
                className="rounded-2xl border border-slate-200 bg-white p-4 flex items-start gap-3.5 shadow-sm dark:border-white/10 dark:bg-night-900/70"
              >
                <span className="h-10 w-10 rounded-xl bg-guard-50 text-guard-800 inline-flex items-center justify-center shrink-0 dark:bg-emerald-400/10 dark:text-emerald-300">
                  <Icon className="w-5 h-5" aria-hidden="true" />
                </span>
                <div>
                  <h3 className="font-bold text-slate-900 text-base dark:text-slate-50">{step.title}</h3>
                  <p className="mt-0.5 text-sm text-slate-600 leading-relaxed dark:text-slate-300">{step.desc}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
