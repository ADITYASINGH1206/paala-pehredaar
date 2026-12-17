import { Languages, Moon, Sun } from 'lucide-react';
import { useLanguage } from '../i18n/useLanguage';
import { useTheme } from '../theme/useTheme';

const pill =
  'min-h-[44px] min-w-[44px] px-3 rounded-xl border text-sm font-semibold inline-flex items-center gap-2 transition-colors ' +
  'border-slate-300 bg-white/80 text-slate-800 hover:bg-white dark:border-white/15 dark:bg-white/5 dark:text-slate-100 dark:hover:bg-white/10';

export function LanguageToggle() {
  const { lang, toggleLang, t } = useLanguage();
  return (
    <button
      type="button"
      onClick={toggleLang}
      aria-label={t.toggleLangLabel}
      data-testid="lang-toggle"
      className={pill}
    >
      <Languages className="w-4 h-4 text-sky-600 dark:text-ice-300" aria-hidden="true" />
      <span>{t.toggleLangButton}</span>
      <span className="sr-only">({lang})</span>
    </button>
  );
}

export function ThemeToggle() {
  const { theme, toggleTheme } = useTheme();
  const { lang } = useLanguage();
  const night = theme === 'night';
  const label = night
    ? lang === 'hi'
      ? 'दिन मोड'
      : 'Day mode'
    : lang === 'hi'
      ? 'रात मोड'
      : 'Night mode';
  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={label}
      title={label}
      data-testid="theme-toggle"
      className={pill}
    >
      {night ? (
        <Sun className="w-4 h-4 text-amber-300" aria-hidden="true" />
      ) : (
        <Moon className="w-4 h-4 text-indigo-600" aria-hidden="true" />
      )}
      <span className="hidden sm:inline">{label}</span>
    </button>
  );
}
