import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it } from 'vitest';
import { AppRoutes } from './App';
import { env } from './config/env';
import { LanguageProvider } from './i18n/LanguageContext';

function renderWithRoute(initialPath = '/') {
  return render(
    <LanguageProvider>
      <MemoryRouter initialEntries={[initialPath]}>
        <AppRoutes />
      </MemoryRouter>
    </LanguageProvider>,
  );
}

describe('Paala Pehredaar scaffold (#17)', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('defaults to Hindi and toggles cleanly to English and back', async () => {
    const user = userEvent.setup();
    renderWithRoute('/');

    expect(screen.getByText('पाला पहरेदार')).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('hi');

    const toggle = screen.getByTestId('lang-toggle');
    expect(toggle.className).toContain('min-h-[44px]');
    expect(toggle.className).toContain('min-w-[44px]');

    await user.click(toggle);
    expect(screen.getByText('Paala Pehredaar')).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('en');
    expect(window.localStorage.getItem('paala_lang')).toBe('en');

    await user.click(toggle);
    expect(screen.getByText('पाला पहरेदार')).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('hi');
  });

  it('navigates between tonight, replay, and console routes', async () => {
    const user = userEvent.setup();
    renderWithRoute('/');

    await user.click(screen.getByRole('link', { name: /जनवरी 2023 रीप्ले/i }));
    expect(screen.getByText('/replay')).toBeInTheDocument();

    await user.click(screen.getByRole('link', { name: /केवीके कंसोल/i }));
    expect(screen.getByText('/console')).toBeInTheDocument();
  });

  it('exposes safe default environment config', () => {
    expect(env.region).toBe('ap-south-1');
    expect(env.mapName).toBe('paala-map');
  });
});
