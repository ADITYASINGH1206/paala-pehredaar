import { Link } from 'react-router-dom';
import { useLanguage } from '../i18n/useLanguage';

/** Moon-and-sprout mark used in both the landing page and the app shell. */
export function BrandMark({ className = 'h-10 w-10' }: { className?: string }) {
  return (
    <svg viewBox="0 0 40 40" className={className} aria-hidden="true">
      <defs>
        <linearGradient id="bm-bg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#1E2A4D" />
          <stop offset="1" stopColor="#060A1C" />
        </linearGradient>
      </defs>
      <rect width="40" height="40" rx="11" fill="url(#bm-bg)" />
      <circle cx="27" cy="12" r="5.5" fill="#F6E7B8" />
      <circle cx="29.5" cy="10.5" r="5" fill="#1A2546" />
      <path d="M20 31V20" stroke="#6CC7F5" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M20 23c-4.5 0-7-2.6-7-6.5 4 0 7 2.4 7 6.5Z" fill="#6CC7F5" />
      <path d="M20 26c4 0 6.5-2.3 6.5-5.8-3.6 0-6.5 2.1-6.5 5.8Z" fill="#9BDCFF" />
      <path d="M9 32h22" stroke="#9BDCFF" strokeOpacity=".5" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export function BrandLink({ to = '/' }: { to?: string }) {
  const { t, lang } = useLanguage();
  return (
    <Link
      to={to}
      className="min-h-[44px] inline-flex items-center gap-2.5 rounded-lg pr-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-400"
    >
      <BrandMark />
      <span className="leading-tight">
        <span className="block text-lg font-extrabold tracking-tight text-slate-900 dark:text-white">
          {t.appName}
        </span>
        <span className="hidden sm:block text-xs text-slate-500 dark:text-slate-400">
          {lang === 'hi' ? 'Paala Pehredaar' : 'पाला पहरेदार · frost-night guard'}
        </span>
      </span>
    </Link>
  );
}
