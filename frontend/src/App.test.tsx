import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it } from 'vitest';
import { AppRoutes, Providers } from './App';
import { env } from './config/env';

function renderWithRoute(initialPath = '/') {
  return render(
    <Providers>
      <MemoryRouter initialEntries={[initialPath]}>
        <AppRoutes />
      </MemoryRouter>
    </Providers>,
  );
}

describe('Paala Pehredaar app shell', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.className = '';
  });

  it('defaults to English and toggles to Hindi and back', async () => {
    const user = userEvent.setup();
    renderWithRoute('/app');

    expect(screen.getByText('Paala Pehredaar')).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('en');

    const toggle = screen.getByTestId('lang-toggle');
    expect(toggle.className).toContain('min-h-[44px]');
    expect(toggle.className).toContain('min-w-[44px]');

    await user.click(toggle);
    expect(screen.getByText('पाला पहरेदार')).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('hi');
    expect(window.localStorage.getItem('paala_lang')).toBe('hi');

    await user.click(toggle);
    expect(document.documentElement.lang).toBe('en');
  });

  it('starts in night theme and switches to day', async () => {
    const user = userEvent.setup();
    renderWithRoute('/');
    expect(document.documentElement.classList.contains('dark')).toBe(true);
    await user.click(screen.getByTestId('theme-toggle'));
    expect(document.documentElement.classList.contains('dark')).toBe(false);
    expect(window.localStorage.getItem('paala_theme')).toBe('day');
  });

  it('goes from the landing page into the app and between sections', async () => {
    const user = userEvent.setup();
    renderWithRoute('/');

    expect(screen.getByRole('heading', { level: 1 }).textContent).toContain('One frosty night');
    await user.click(screen.getByTestId('cta-open-app'));
    expect(screen.getByRole('link', { name: /Jan 2023 Replay/i })).toBeInTheDocument();

    await user.click(screen.getByRole('link', { name: /Jan 2023 Replay/i }));
    expect(screen.getByText('/app/replay')).toBeInTheDocument();

    await user.click(screen.getByRole('link', { name: /On AWS/i }));
    expect(screen.getByTestId('health-panel')).toBeInTheDocument();
  });

  it('redirects old judge links', () => {
    renderWithRoute('/replay');
    expect(screen.getByText('/app/replay')).toBeInTheDocument();
  });

  it('exposes safe default environment config', () => {
    expect(env.region).toBe('ap-southeast-2');
    expect(env.mapName).toBe('paala-map');
  });
});
