import { act, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../config/env', () => ({
  env: { apiUrl: 'https://api.test', region: 'ap-southeast-2' },
  isApiConfigured: true,
  isCognitoConfigured: false,
  isLocationConfigured: false,
}));

import { Providers } from '../App';
import { keepAudioLinks } from '../services/api';
import { JudgePage } from './JudgePage';

const steps = [
  { state: 'FetchForecast', enteredAt: '2026-12-18T13:00:01Z', exitedAt: '2026-12-18T13:00:02Z', result: { source: 'demo', hourlyTemps: [6, 4, 2, 1] } },
  { state: 'DecideRisk', enteredAt: '2026-12-18T13:00:02Z', exitedAt: '2026-12-18T13:00:03Z', result: { risk: 'FROST', adjMinTempC: 0.8 } },
  { state: 'SpeakMessage', enteredAt: '2026-12-18T13:00:04Z', exitedAt: '2026-12-18T13:00:05Z', result: { audioUrl: 'https://signed/x.ogg' } },
  { state: 'SendAndWait', enteredAt: '2026-12-18T13:00:05Z' },
];

describe('Judge mode', () => {
  const calls: string[] = [];
  beforeEach(() => {
    window.localStorage.clear();
    calls.length = 0;
    vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
      calls.push(`${init?.method ?? 'GET'} ${url}`);
      const body = url.endsWith('/judge/runs')
        ? { name: 'judge-2026-12-18-1', executionArn: 'arn:x', replyTimeoutSeconds: 60 }
        : url.endsWith('/reply')
          ? { answer: 'cant' }
          : { name: 'judge-2026-12-18-1', executionArn: 'arn:aws:states:x:execution:sm:judge-2026-12-18-1', status: 'RUNNING', startedAt: '2026-12-18T13:00:00Z', waitingForReply: true, steps };
      return new Response(JSON.stringify(body), { status: url.endsWith('/judge/runs') ? 202 : 200 });
    }));
  });
  afterEach(() => vi.unstubAllGlobals());

  it('starts a real run, shows stamps and the Polly audio, and replies for the farmer', async () => {
    render(<Providers><MemoryRouter><JudgePage /></MemoryRouter></Providers>);
    await act(async () => {
      fireEvent.click(screen.getByTestId('judge-start'));
    });
    expect(await screen.findByText('FROST')).toBeInTheDocument();
    expect(screen.getByTestId('judge-audio').getAttribute('src')).toBe('https://signed/x.ogg');
    await act(async () => {
      fireEvent.click(screen.getByTestId('judge-cant'));
    });
    expect(calls).toContain('POST https://api.test/judge/runs');
    expect(calls).toContain('POST https://api.test/judge/runs/judge-2026-12-18-1/reply');
  });
});

describe('keepAudioLinks', () => {
  const step = (url: string) => ({ state: 'SpeakMessage', result: { audioKey: 'a/1.mp3', audioUrl: url } });
  const run = (url: string) =>
    ({ name: 'n', executionArn: 'x', status: 'RUNNING', startedAt: '', waitingForReply: false, steps: [step(url)] }) as never;

  it('keeps the first presigned link while the audio file is the same', () => {
    const merged = keepAudioLinks(run('https://s3/first?sig=1'), run('https://s3/first?sig=2'));
    expect((merged.steps[0].result as { audioUrl: string }).audioUrl).toBe('https://s3/first?sig=1');
  });

  it('takes the new link when there was no previous run', () => {
    const merged = keepAudioLinks(null, run('https://s3/x?sig=9'));
    expect((merged.steps[0].result as { audioUrl: string }).audioUrl).toBe('https://s3/x?sig=9');
  });
});
