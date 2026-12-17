import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it } from 'vitest';
import { LanguageProvider } from '../i18n/LanguageContext';
import { TonightPage } from './TonightPage';

describe('TonightPage farm map & search (#18)', () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.localStorage.setItem('paala_lang', 'hi');
  });

  it('allows searching for a village and selecting it', async () => {
    const user = userEvent.setup();
    render(
      <LanguageProvider>
        <MemoryRouter>
          <TonightPage />
        </MemoryRouter>
      </LanguageProvider>,
    );

    const searchInput = screen.getByRole('searchbox');
    await user.type(searchInput, 'Barwala');
    await user.click(screen.getByRole('button', { name: 'खोजें' }));

    const matches = await screen.findAllByRole('button', { name: /बरवाला \(Barwala\)/i });
    expect(matches.length).toBeGreaterThan(0);

    await user.click(matches[0]);
    expect(screen.getAllByTestId('risk-card-barwala')[0].className).toContain('ring-2');
  });

  it('updates spotlight card when clicking a village pin on the fallback map', async () => {
    const user = userEvent.setup();
    render(
      <LanguageProvider>
        <MemoryRouter>
          <TonightPage />
        </MemoryRouter>
      </LanguageProvider>,
    );

    const map = await screen.findByTestId('fallback-pin-map');
    const hansiPin = map.querySelector('button');
    expect(hansiPin).not.toBeNull();
    const agrohaPin = Array.from(map.querySelectorAll('button')).find((b) =>
      b.textContent?.includes('अग्रोहा'),
    );
    expect(agrohaPin).toBeDefined();
    await user.click(agrohaPin!);
    expect(screen.getAllByTestId('risk-card-agroha')[0].className).toContain('ring-2');
  });
});
