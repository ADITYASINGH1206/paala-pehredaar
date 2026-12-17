import { ShieldCheck } from 'lucide-react';
import { useLanguage } from '../i18n/useLanguage';

export function ConsolePage() {
  const { t } = useLanguage();

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-2">
      <div className="inline-flex items-center gap-2 text-guard-800 font-semibold text-sm">
        <ShieldCheck className="w-4 h-4" aria-hidden="true" />
        <span>/console</span>
      </div>
      <h1 className="text-xl sm:text-2xl font-bold text-slate-900">{t.consolePlaceholderTitle}</h1>
      <p className="text-sm sm:text-base text-slate-600">{t.consolePlaceholderDesc}</p>
    </section>
  );
}
