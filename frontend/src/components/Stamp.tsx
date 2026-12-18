/** Rubber-stamp label that thumps in when a step finishes. */
export function Stamp({ label, tone }: { label: string; tone: 'ok' | 'warn' | 'bad' | 'info' }) {
  const color = {
    ok: 'text-emerald-700 border-emerald-600 dark:text-emerald-300 dark:border-emerald-300',
    warn: 'text-amber-700 border-amber-600 dark:text-amber-300 dark:border-amber-300',
    bad: 'text-rose-700 border-rose-600 dark:text-rose-300 dark:border-rose-300',
    info: 'text-sky-700 border-sky-600 dark:text-ice-300 dark:border-ice-300',
  }[tone];
  return (
    <span
      className={`inline-block -rotate-6 rounded-md border-2 px-2.5 py-0.5 font-display text-sm font-bold uppercase tracking-wide animate-stamp ${color}`}
    >
      {label}
    </span>
  );
}
