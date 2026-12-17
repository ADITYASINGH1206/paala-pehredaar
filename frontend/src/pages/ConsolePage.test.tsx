import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import { LanguageProvider } from '../i18n/LanguageContext';
import { ConsolePage } from './ConsolePage';

describe('ConsolePage (#20)', () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.localStorage.setItem('paala_lang', 'hi');
    window.sessionStorage.clear();
  });

  it('signs in demo user kvk-hisar, scopes escalations to Hisar only, and records acknowledge', async () => {
    const user = userEvent.setup();
    render(
      <LanguageProvider>
        <ConsolePage />
      </LanguageProvider>,
    );

    await user.click(await screen.findByTestId('kvk-fill-demo'));
    expect(screen.getByLabelText(/उपयोगकर्ता नाम/i)).toHaveValue('kvk-hisar');

    await user.click(screen.getByTestId('kvk-signin-btn'));

    // Sees Hisar escalations, never Barwala
    expect(await screen.findByTestId('escalation-esc-hisar-balwinder-20261217')).toBeInTheDocument();
    expect(screen.queryByTestId('escalation-esc-barwala-sunita-20261217')).not.toBeInTheDocument();

    // Acknowledge records cleanly
    const ackBtn = screen.getByTestId('ack-btn-esc-hisar-balwinder-20261217');
    expect(ackBtn.className).toContain('min-h-[44px]');
    await user.click(ackBtn);

    expect(await screen.findByTestId('acked-esc-hisar-balwinder-20261217')).toHaveTextContent(
      'kvk-hisar',
    );

    // Cedar deny demo shows explicit DENY for farmer history / exact location
    await user.click(screen.getByTestId('cedar-deny-demo'));
    expect(screen.getByTestId('cedar-deny-output')).toHaveTextContent('DENY (403)');
  });
});
