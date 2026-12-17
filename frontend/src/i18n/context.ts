import { createContext } from 'react';
import type { Lang, TranslationStrings } from './translations';

export interface LanguageContextValue {
  lang: Lang;
  setLang: (next: Lang) => void;
  toggleLang: () => void;
  t: TranslationStrings;
}

export const LanguageContext = createContext<LanguageContextValue | null>(null);
