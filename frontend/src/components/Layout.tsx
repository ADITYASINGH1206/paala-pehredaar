import { Cloud, Gavel, History, MapPin, ShieldCheck, Smartphone } from 'lucide-react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { ErrorBoundary } from './ErrorBoundary';
import { ApiStatusPill } from './ApiStatus';
import { useLanguage } from '../i18n/useLanguage';
import { useTr } from '../i18n/useTr';
import { BrandLink } from './Brand';
import { LanguageToggle, ThemeToggle } from './Toggles';

export function Layout() {
  const { t } = useLanguage();
  const tr = useTr();
  const location = useLocation();

  const links = [
    { to: '/app', end: true, icon: MapPin, label: t.navTonight },
    { to: '/app/farmer', icon: Smartphone, label: tr("Farmer's phone", 'किसान का फ़ोन') },
    { to: '/app/replay', icon: History, label: t.navReplay },
    { to: '/app/console', icon: ShieldCheck, label: t.navConsole },
    { to: '/app/aws', icon: Cloud, label: tr('On AWS', 'AWS पर') },
    { to: '/app/judge', icon: Gavel, label: tr('Judge mode', 'जज मोड') },
  ];

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    [
      'min-h-[44px] px-3 sm:px-4 rounded-xl inline-flex items-center justify-center gap-2 text-sm sm:text-base font-semibold transition-colors whitespace-nowrap',
      isActive
        ? 'bg-slate-900 text-white shadow-sm dark:bg-ice-400 dark:text-night-950'
        : 'text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-white/10 dark:hover:text-white',
    ].join(' ');

  return (
    <div className="min-h-screen flex flex-col bg-soil text-slate-900 dark:bg-night-950 dark:text-slate-100">
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-x-0 top-0 h-[420px] opacity-0 dark:opacity-100 transition-opacity bg-[radial-gradient(900px_380px_at_85%_-10%,rgba(108,199,245,0.16),transparent_60%),radial-gradient(700px_320px_at_0%_0%,rgba(99,102,241,0.14),transparent_60%)]"
      />
      <header className="sticky top-0 z-30 bg-white/90 dark:bg-night-950/75 backdrop-blur-md border-b border-slate-200 dark:border-white/10">
        <div className="max-w-6xl mx-auto px-4 py-2.5 flex items-center justify-between gap-3">
          <BrandLink />
          <div className="flex items-center gap-2">
            <ApiStatusPill />
            <ThemeToggle />
            <LanguageToggle />
          </div>
        </div>
        <nav
          aria-label="Primary"
          className="max-w-6xl mx-auto px-4 pb-2.5 flex items-center gap-1.5 overflow-x-auto"
        >
          {links.map(({ to, end, icon: Icon, label }) => (
            <NavLink key={to} to={to} end={end} className={navLinkClass}>
              <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </header>

      <main className="relative flex-1 max-w-6xl w-full mx-auto px-4 py-5 sm:py-7">
        <div key={location.pathname} className="animate-rise">
          <ErrorBoundary resetKey={location.pathname}>
            <Outlet />
          </ErrorBoundary>
        </div>
      </main>

      <footer className="relative border-t border-slate-200 dark:border-white/10 bg-white/70 dark:bg-night-950/80 mt-8">
        <div className="max-w-6xl mx-auto px-4 py-5 text-xs sm:text-sm text-slate-600 dark:text-slate-400 space-y-1.5">
          <p className="font-medium text-slate-700 dark:text-slate-300">{t.footerLimits}</p>
          <p>{t.footerCredits}</p>
        </div>
      </footer>
    </div>
  );
}
