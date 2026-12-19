import { render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { Reveal } from './Reveal';

type Cb = (entries: Partial<IntersectionObserverEntry>[]) => void;

function stubObserver() {
  let cb: Cb = () => undefined;
  class IO {
    constructor(c: Cb) {
      cb = c;
    }
    observe() {}
    disconnect() {}
  }
  vi.stubGlobal('IntersectionObserver', IO);
  return (entries: Partial<IntersectionObserverEntry>[]) => cb(entries);
}

describe('Reveal', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('stays hidden until it is near the viewport, then shows', async () => {
    const fire = stubObserver();
    render(<Reveal><p>hello</p></Reveal>);
    const box = screen.getByText('hello').parentElement!;
    expect(box.className).toContain('opacity-0');
    const { act } = await import('@testing-library/react');
    act(() => fire([{ isIntersecting: true, boundingClientRect: { bottom: 300 } as DOMRect }]));
    expect(box.className).toContain('opacity-100');
  });

  it('shows an element the page already scrolled past (anchor jump, fast drag)', async () => {
    const fire = stubObserver();
    render(<Reveal><p>skipped</p></Reveal>);
    const box = screen.getByText('skipped').parentElement!;
    const { act } = await import('@testing-library/react');
    act(() => fire([{ isIntersecting: false, boundingClientRect: { bottom: -40 } as DOMRect }]));
    expect(box.className).toContain('opacity-100');
  });
});
