import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import { LanguageProvider } from '../i18n/LanguageContext';
import { ReplayPage } from './ReplayPage';

describe('ReplayPage (#19)', () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.localStorage.setItem('paala_lang', 'hi');
  });

  it('renders without login with honest recorded-night label and plays through timeline steps', async () => {
    const user = userEvent.setup();
    render(
      <LanguageProvider>
        <ReplayPage />
      </LanguageProvider>,
    );

    expect(screen.getByTestId('replay-honest-banner')).toHaveTextContent(
      'recorded night, forecasts as issued then',
    );
    expect(screen.getByTestId('replay-active-event')).toHaveTextContent('17:30 IST');

    // Step through to message sent, replies, escalation, and 07:15 calibration
    const nextBtn = screen.getByTestId('replay-next');
    await user.click(nextBtn);
    expect(screen.getByTestId('replay-active-event')).toHaveTextContent('17:32 IST');

    // Jump straight to 07:00 IST morning check via timeline button
    await user.click(screen.getByRole('button', { name: '07:00 IST' }));
    expect(screen.getByTestId('replay-active-event')).toHaveTextContent('पाला दिखा?');

    // Play/Pause button toggles cleanly and meets 44px touch target
    const playBtn = screen.getByTestId('replay-play-toggle');
    expect(playBtn.className).toContain('min-h-[44px]');
    await user.click(playBtn);
    expect(playBtn).toHaveTextContent(/रोकें|Pause/);
    await user.click(playBtn);
    expect(playBtn).toHaveTextContent(/चलाएं|Play/);
  });
});
