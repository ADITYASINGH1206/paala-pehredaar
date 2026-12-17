import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { Providers } from '../App';
import { FarmerPage } from './FarmerPage';

function setup() {
  render(
    <Providers>
      <MemoryRouter>
        <FarmerPage />
      </MemoryRouter>
    </Providers>,
  );
}

describe('Farmer phone simulation', () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.useFakeTimers();
  });
  afterEach(() => vi.useRealTimers());

  const advance = (ms: number) => act(() => void vi.advanceTimersByTime(ms));

  it('walks the evening run to SendAndWait, then escalates on "cannot"', () => {
    setup();
    fireEvent.click(screen.getByTestId('sim-start'));
    advance(6000);
    expect(screen.getByText(/आज रात पाला पड़ सकता है/)).toBeInTheDocument();
    expect(screen.getByTestId('btn-cant')).toBeInTheDocument();

    fireEvent.click(screen.getByTestId('btn-cant'));
    advance(3000);
    expect(screen.getByText(/What Cedar keeps hidden/)).toBeInTheDocument();
    expect(screen.getAllByText('DENY')).toHaveLength(2);
    expect(screen.getByTestId('aws-log').textContent).toContain('Cedar');
  });

  it('morning "frost seen" moves the village offset by -0.5 °C', () => {
    setup();
    fireEvent.click(screen.getByTestId('sim-start'));
    advance(6000);
    fireEvent.click(screen.getByTestId('btn-irrigated'));
    advance(3000);
    fireEvent.click(screen.getByTestId('btn-morning'));
    fireEvent.click(screen.getByTestId('btn-frost-yes'));
    expect(screen.getByTestId('offset-value').textContent).toContain('-1.5');
  });
});
