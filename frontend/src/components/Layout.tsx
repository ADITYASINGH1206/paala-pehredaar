import { Globe, History, MapPin, ShieldCheck, Sprout } from 'lucide-react';
import { NavLink, Outlet } from 'react-router-dom';
import { useLanguage } from '../i18n/useLanguage';

export function Layout() {
  const { lang, toggleLang, t } = useLanguage();

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    [
      'min-h-[44px] px-3 sm:px-4 rounded-xl inline-flex items-center justify-center gap-2 text-sm sm:text-base font-semibold transition-colors whitespace-nowrap',
      isActive
        ? 'bg-guard-900 text-white shadow-sm'
        : 'text-slate-700 hover:bg-guard-50 hover:text-guard-900',
    ].join(' ');

  return (
    <div className="min-h-screen flex flex-col bg-soil text-slate-900">
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-5xl mx-auto px-4 py-2.5 flex items-center justify-between gap-3">
          <NavLink
            to="/"
            className="min-h-[44px] inline-flex items-center gap-2.5 text-guard-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-guard-700 rounded-lg pr-2"
          >
            <span className="h-10 w-10 rounded-xl bg-guard-900 text-white inline-flex items-center justify-center shrink-0">
              <Sprout className="w-5 h-5" aria-hidden="true" />
            </span>
            <div className="leading-tight">
              <span className="block text-lg font-bold tracking-tight">{t.appName}</span>
              <span className="hidden sm:block text-xs text-slate-600">{t.tagline}</span>
            </div>
          </NavLink>

          <button
            type="button"
            onClick={toggleLang}
            aria-label={t.toggleLangLabel}
            data-testid="lang-toggle"
            className="min-h-[44px] min-w-[44px] px-3.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 active:bg-slate-100 text-slate-800 font-semibold text-sm inline-flex items-center gap-2 transition-colors shrink-0"
          >
            <Globe className="w-4 h-4 text-guard-800" aria-hidden="true" />
            <span>{t.toggleLangButton}</span>
            <span className="sr-only">({lang})</span>
          </button>
        </div>

        <nav
          aria-label="Primary"
          className="max-w-5xl mx-auto px-4 pb-2.5 flex items-center gap-1.5 overflow-x-auto"
        >
          <NavLink to="/" end className={navLinkClass}>
            <MapPin className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>{t.navTonight}</span>
          </NavLink>
          <NavLink to="/replay" className={navLinkClass}>
            <History className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>{t.navReplay}</span>
          </NavLink>
          <NavLink to="/console" className={navLinkClass}>
            <ShieldCheck className="w-4 h-4 shrink-0" aria-hidden="true" />
            <span>{t.navConsole}</span>
          </NavLink>
        </nav>
      </header>

      <main className="flex-1 max-w-5xl w-full mx-auto px-4 py-5 sm:py-7">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white/80 mt-8">
        <div className="max-w-5xl mx-auto px-4 py-5 text-xs sm:text-sm text-slate-600 space-y-1.5">
          <p className="font-medium text-slate-700">{t.footerLimits}</p>
          <p>{t.footerCredits}</p>
        </div>
      </footer>
    </div>
  );
}
