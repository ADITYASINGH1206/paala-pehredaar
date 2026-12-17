import { createContext } from 'react';

export type Theme = 'night' | 'day';

export interface ThemeValue {
  theme: Theme;
  toggleTheme: () => void;
}

export const ThemeContext = createContext<ThemeValue | null>(null);
