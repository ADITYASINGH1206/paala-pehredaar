import { useLanguage } from './useLanguage';

/** Inline bilingual strings for the landing and showcase pages: tr('English', 'हिंदी'). */
export function useTr() {
  const { lang } = useLanguage();
  return (en: string, hi: string) => (lang === 'hi' ? hi : en);
}
