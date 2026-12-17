import { ArrowRight, BellRing, Clock, MapPin, RefreshCw, Volume2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useLanguage } from '../i18n/useLanguage';

export function HomePage() {
  const { t } = useLanguage();

  const loopSteps = [
    { icon: Clock, title: t.loopStep1Title, desc: t.loopStep1Desc },
    { icon: Volume2, title: t.loopStep2Title, desc: t.loopStep2Desc },
    { icon: BellRing, title: t.loopStep3Title, desc: t.loopStep3Desc },
    { icon: RefreshCw, title: t.loopStep4Title, desc: t.loopStep4Desc },
  ];

  return (
    <div className="space-y-6">
      <section className="rounded-2xl bg-gradient-to-br from-guard-900 via-guard-800 to-emerald-900 text-white p-5 sm:p-8 shadow-sm">
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/15 text-emerald-50 text-xs sm:text-sm font-medium">
          <MapPin className="w-3.5 h-3.5" aria-hidden="true" />
          {t.heroBadge}
        </span>

        <h1 className="mt-3 text-2xl sm:text-3xl font-bold leading-snug">{t.heroTitle}</h1>
        <p className="mt-2.5 text-emerald-50/95 text-sm sm:text-base leading-relaxed max-w-3xl">
          {t.heroSubtitle}
        </p>

        <div className="mt-5 flex flex-wrap gap-3">
          <Link
            to="/replay"
            className="min-h-[44px] px-4 py-2.5 rounded-xl bg-white text-guard-900 hover:bg-emerald-50 font-semibold text-sm sm:text-base inline-flex items-center gap-2 transition-colors"
          >
            <span>{t.ctaReplay}</span>
            <ArrowRight className="w-4 h-4" aria-hidden="true" />
          </Link>
          <Link
            to="/console"
            className="min-h-[44px] px-4 py-2.5 rounded-xl bg-white/15 hover:bg-white/25 text-white border border-white/25 font-semibold text-sm sm:text-base inline-flex items-center gap-2 transition-colors"
          >
            <span>{t.ctaConsole}</span>
          </Link>
        </div>
      </section>

      <section className="rounded-2xl border border-amber-200 bg-watch-50 p-4 sm:p-5">
        <h2 className="text-sm font-bold uppercase tracking-wide text-watch-700">
          {t.hardPartTitle}
        </h2>
        <p className="mt-1 text-sm sm:text-base text-slate-800 leading-relaxed">{t.hardPartBody}</p>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-lg font-bold text-slate-900">{t.mapScaffoldTitle}</h2>
        <p className="mt-1 text-sm text-slate-600">{t.mapScaffoldDesc}</p>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-bold text-slate-900">{t.loopTitle}</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          {loopSteps.map((step) => {
            const Icon = step.icon;
            return (
              <div
                key={step.title}
                className="rounded-2xl border border-slate-200 bg-white p-4 flex items-start gap-3.5 shadow-sm"
              >
                <span className="h-10 w-10 rounded-xl bg-guard-50 text-guard-800 inline-flex items-center justify-center shrink-0">
                  <Icon className="w-5 h-5" aria-hidden="true" />
                </span>
                <div>
                  <h3 className="font-bold text-slate-900 text-base">{step.title}</h3>
                  <p className="mt-0.5 text-sm text-slate-600 leading-relaxed">{step.desc}</p>
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
