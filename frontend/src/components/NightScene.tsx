import { useMemo } from 'react';

/** Deterministic pseudo-random so the sky looks the same on every render and in tests. */
function seeded(n: number) {
  let x = n * 9301 + 49297;
  return () => {
    x = (x * 9301 + 49297) % 233280;
    return x / 233280;
  };
}

export function Starfield({ count = 70 }: { count?: number }) {
  const stars = useMemo(() => {
    const r = seeded(7);
    return Array.from({ length: count }, (_, i) => ({
      id: i,
      left: r() * 100,
      top: r() * 70,
      size: r() < 0.85 ? 1.5 : 2.5,
      delay: r() * 3,
    }));
  }, [count]);
  return (
    <div aria-hidden="true" className="absolute inset-0 opacity-0 dark:opacity-100 transition-opacity">
      {stars.map((s) => (
        <span
          key={s.id}
          className="absolute rounded-full bg-white animate-twinkle"
          style={{
            left: `${s.left}%`,
            top: `${s.top}%`,
            width: s.size,
            height: s.size,
            animationDelay: `${s.delay}s`,
          }}
        />
      ))}
    </div>
  );
}

export function FrostFlakes({ count = 18 }: { count?: number }) {
  const flakes = useMemo(() => {
    const r = seeded(13);
    return Array.from({ length: count }, (_, i) => ({
      id: i,
      left: r() * 100,
      size: 8 + r() * 10,
      duration: 14 + r() * 16,
      delay: -r() * 30,
    }));
  }, [count]);
  return (
    <div aria-hidden="true" className="absolute inset-0 overflow-hidden pointer-events-none">
      {flakes.map((f) => (
        <svg
          key={f.id}
          viewBox="0 0 24 24"
          className="absolute top-0 animate-drift text-sky-400/50 dark:text-ice-200/60"
          style={{
            left: `${f.left}%`,
            width: f.size,
            height: f.size,
            animationDuration: `${f.duration}s`,
            animationDelay: `${f.delay}s`,
          }}
        >
          <path
            d="M12 2v20M3.3 7l17.4 10M3.3 17L20.7 7M12 2l-2 2m2-2 2 2m-2 18-2-2m2 2 2-2"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
            fill="none"
          />
        </svg>
      ))}
    </div>
  );
}

export function Moon() {
  return (
    <div aria-hidden="true" className="hidden sm:block absolute right-[3%] top-28">
      <div className="relative h-16 w-16 sm:h-24 sm:w-24 animate-floaty">
        <div className="absolute inset-0 rounded-full bg-moon shadow-[0_0_80px_20px_rgba(246,231,184,0.25)] dark:block hidden" />
        <div className="absolute inset-0 rounded-full bg-amber-300 shadow-[0_0_80px_20px_rgba(251,191,36,0.35)] dark:hidden" />
        <div className="absolute left-[58%] top-[22%] h-3 w-3 rounded-full bg-black/5 dark:block hidden" />
        <div className="absolute left-[30%] top-[55%] h-4 w-4 rounded-full bg-black/5 dark:block hidden" />
      </div>
    </div>
  );
}

/** Field rows, a farmhouse and a tube-well, with frost glints on the crop tips. */
export function FieldSilhouette() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 1440 220"
      preserveAspectRatio="none"
      className="absolute bottom-0 left-0 w-full h-[140px] sm:h-[200px]"
    >
      <defs>
        <linearGradient id="fs-ground" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" className="[stop-color:#1f6f45] dark:[stop-color:#141D3A]" />
          <stop offset="1" className="[stop-color:#14532d] dark:[stop-color:#060A1C]" />
        </linearGradient>
      </defs>
      <path d="M0 120 C 240 90, 480 140, 720 112 S 1200 90, 1440 118 V220 H0Z" fill="url(#fs-ground)" />
      {Array.from({ length: 6 }, (_, row) => (
        <path
          key={row}
          d={`M0 ${140 + row * 14} Q 720 ${126 + row * 14} 1440 ${140 + row * 14}`}
          className="stroke-emerald-950/30 dark:stroke-ice-300/15"
          strokeWidth="2"
          fill="none"
        />
      ))}
      {Array.from({ length: 48 }, (_, i) => {
        const x = 20 + i * 30;
        const y = 128 + ((i * 37) % 22);
        return (
          <g key={i}>
            <path
              d={`M${x} ${y + 12} q -6 -10 0 -18 q 6 8 0 18`}
              className="fill-emerald-700 dark:fill-[#22335f]"
            />
            <circle
              cx={x}
              cy={y - 6}
              r="1.6"
              className="fill-transparent dark:fill-ice-200 animate-twinkle"
              style={{ animationDelay: `${(i % 7) * 0.4}s` }}
            />
          </g>
        );
      })}
      <g transform="translate(1120 70)" className="fill-emerald-950/70 dark:fill-[#0a1026]">
        <rect x="0" y="22" width="70" height="38" />
        <path d="M-6 24 L35 0 L76 24Z" />
        <rect x="26" y="38" width="16" height="22" className="fill-amber-200/80 dark:fill-amber-300/80" />
      </g>
      <g transform="translate(260 82)" className="fill-emerald-950/70 dark:fill-[#0a1026]">
        <rect x="0" y="0" width="6" height="40" />
        <rect x="-14" y="6" width="34" height="4" />
      </g>
    </svg>
  );
}
