import { useEffect, useRef, useState } from 'react';

/** 0 → 1 as a tall element scrolls through the viewport (sticky-scene pattern). */
export function useScrollProgress<T extends HTMLElement>() {
  const ref = useRef<T | null>(null);
  const [progress, setProgress] = useState(0);
  useEffect(() => {
    let frame = 0;
    const update = () => {
      frame = 0;
      const el = ref.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const total = rect.height - window.innerHeight;
      const p = total > 0 ? -rect.top / total : 0;
      const next = Math.min(1, Math.max(0, p));
      // Skip sub-minute changes: no re-render of the whole night scene for an invisible difference.
      setProgress((prev) => (Math.abs(prev - next) < 0.0006 ? prev : next));
    };
    const onScroll = () => {
      if (!frame) frame = window.requestAnimationFrame(update);
    };
    update();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    return () => {
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
      if (frame) window.cancelAnimationFrame(frame);
    };
  }, []);
  return { ref, progress };
}

/**
 * True once the element has been near the viewport. It also turns true for an element the page
 * has already scrolled past (anchor jump, scroll restore, a fast drag), so nothing stays blank.
 */
export function useReveal<T extends HTMLElement>() {
  const ref = useRef<T | null>(null);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const el = ref.current;
    const reduced = typeof window.matchMedia === 'function' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!el || reduced || typeof IntersectionObserver === 'undefined') {
      setVisible(true);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        if (entries.some((e) => e.isIntersecting || e.boundingClientRect.bottom < 0)) {
          setVisible(true);
          io.disconnect();
        }
      },
      // A huge top margin counts everything above the screen as visible, so a jump past an element
      // (anchor link, scroll restore, dragging the scrollbar) still reveals it.
      { threshold: 0, rootMargin: '100000px 0px 12% 0px' },
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return { ref, visible };
}
