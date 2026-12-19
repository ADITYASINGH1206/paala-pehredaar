import { render, screen } from '@testing-library/react';
import { describe, expect, it, beforeEach } from 'vitest';
import { SEEDED_VILLAGES_FALLBACK } from '../data/villagesFallback';
import { LanguageProvider } from '../i18n/LanguageContext';
import { RiskCard } from './RiskCard';

beforeEach(() => {
  window.localStorage.setItem('paala_lang', 'hi');
});

describe('RiskCard (#18)', () => {
  it('shows risk tier, temps, hours at risk, offset, and freshness line on every card', () => {
    render(
      <LanguageProvider>
        <div>
          {SEEDED_VILLAGES_FALLBACK.map((v) => (
            <RiskCard key={v.villageId} village={v} />
          ))}
        </div>
      </LanguageProvider>,
    );

    for (const v of SEEDED_VILLAGES_FALLBACK) {
      const card = screen.getByTestId(`risk-card-${v.villageId}`);
      expect(card).toHaveTextContent(v.risk);
      expect(card).toHaveTextContent(`${v.adjMinTempC!.toFixed(1)}°C`);

      const freshness = screen.getByTestId(`freshness-${v.villageId}`);
      expect(freshness).toHaveTextContent('14:00 IST');
      expect(freshness).toHaveTextContent(`${(v.gridDistanceKm as number).toFixed(1)} km`);
      expect(freshness).toHaveTextContent('अनुमान / estimate');
    }

    expect(screen.getByTestId('risk-card-hisar')).toHaveTextContent('-0.5 °C');
    expect(screen.getByTestId('risk-card-hisar')).toHaveTextContent('02:00 – 06:00');
  });
});

describe('RiskCard before the 17:30 forecast has run', () => {
  it('renders with null values from the API instead of crashing', () => {
    const empty = {
      ...SEEDED_VILLAGES_FALLBACK[0],
      risk: 'NONE' as const,
      minTempC: null,
      adjMinTempC: null,
      soilMinC: null,
      cloudMeanPct: null,
      windMeanMs: null,
      gridDistanceKm: null,
      forecastIssuedAt: '',
      hoursAtRisk: [],
      hasForecast: false,
    };
    render(
      <LanguageProvider>
        <RiskCard village={empty} />
      </LanguageProvider>,
    );
    expect(screen.getByTestId(`freshness-${empty.villageId}`)).toHaveTextContent('—');
  });
});
