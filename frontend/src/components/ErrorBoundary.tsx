import { Component, type ErrorInfo, type ReactNode } from 'react';

interface Props {
  children: ReactNode;
  /** Changing this (for example the route) clears an earlier error. */
  resetKey?: string;
}

/** One broken page must never blank the whole app: show a message and a way back instead. */
export class ErrorBoundary extends Component<Props, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Page crashed', error, info.componentStack);
  }

  componentDidUpdate(prev: Props) {
    if (this.state.failed && prev.resetKey !== this.props.resetKey) this.setState({ failed: false });
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="alert" className="glass rounded-3xl p-6 text-center text-slate-800 dark:text-slate-100">
        <p className="font-display text-xl font-bold">Something went wrong on this page · इस पेज में गड़बड़ी हुई</p>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">The rest of the app still works. Try another tab, or reload.</p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="mt-4 min-h-[44px] rounded-xl bg-slate-900 px-5 text-sm font-bold text-white dark:bg-ice-300 dark:text-night-950"
        >
          Reload · फिर से खोलें
        </button>
      </div>
    );
  }
}
