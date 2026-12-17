import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Lock,
  LogOut,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
} from 'lucide-react';
import { isCognitoConfigured } from '../config/env';
import { useLanguage } from '../i18n/useLanguage';
import { acknowledgeEscalation, fetchVolunteerEscalations } from '../services/api';
import {
  completeNewPasswordChallenge,
  getCurrentVolunteerSession,
  signInVolunteer,
  signOutVolunteer,
  type VolunteerSession,
} from '../services/auth';
import type { EscalationItem } from '../types/domain';

export function ConsolePage() {
  const { lang, t } = useLanguage();
  const [session, setSession] = useState<VolunteerSession | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [needsNewPassword, setNeedsNewPassword] = useState(false);
  const [authError, setAuthError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [escalations, setEscalations] = useState<EscalationItem[]>([]);
  const [dataSource, setDataSource] = useState<'live-api' | 'preview'>('preview');
  const [ackingId, setAckingId] = useState<string | null>(null);
  const [cedarDenyShown, setCedarDenyShown] = useState(false);

  useEffect(() => {
    let active = true;
    getCurrentVolunteerSession()
      .then((s) => {
        if (active) setSession(s);
      })
      .finally(() => {
        if (active) setCheckingAuth(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!session) return;
    let active = true;
    fetchVolunteerEscalations(session).then((res) => {
      if (!active) return;
      setEscalations(res.escalations);
      setDataSource(res.source);
    });
    return () => {
      active = false;
    };
  }, [session]);

  async function handleSignIn(e: React.FormEvent) {
    e.preventDefault();
    setAuthError('');
    setSubmitting(true);
    try {
      const res = await signInVolunteer(username, password);
      if (res.status === 'new_password_required') {
        setNeedsNewPassword(true);
      } else {
        setSession(res.session);
      }
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : 'Sign-in failed');
    } finally {
      setSubmitting(false);
    }
  }

  async function handleNewPassword(e: React.FormEvent) {
    e.preventDefault();
    setAuthError('');
    setSubmitting(true);
    try {
      const nextSession = await completeNewPasswordChallenge(newPassword);
      setNeedsNewPassword(false);
      setSession(nextSession);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : 'Password update failed');
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSignOut() {
    await signOutVolunteer();
    setSession(null);
    setEscalations([]);
    setCedarDenyShown(false);
  }

  async function handleAcknowledge(id: string) {
    if (!session) return;
    setAckingId(id);
    try {
      const result = await acknowledgeEscalation(id, session);
      setEscalations((prev) =>
        prev.map((item) =>
          item.escalationId === id
            ? {
                ...item,
                acknowledged: result.acknowledged,
                acknowledgedAt: result.acknowledgedAt,
                acknowledgedBy: result.acknowledgedBy,
              }
            : item,
        ),
      );
    } finally {
      setAckingId(null);
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="inline-flex items-center gap-2 text-guard-800 font-semibold text-sm">
            <ShieldCheck className="w-4 h-4" aria-hidden="true" />
            <span>/console</span>
          </div>
          <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 text-xs font-semibold">
            {isCognitoConfigured ? t.consoleCognitoBadge : t.consoleDemoBadge}
          </span>
        </div>

        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-slate-900">
            {t.consolePlaceholderTitle}
          </h1>
          <p className="mt-1 text-sm sm:text-base text-slate-600">{t.consolePlaceholderDesc}</p>
        </div>

        {checkingAuth ? (
          <div className="py-6 text-sm text-slate-500">Loading...</div>
        ) : !session ? (
          <div className="max-w-md rounded-2xl border border-slate-200 bg-soil p-4 sm:p-5 space-y-4">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-bold text-slate-900 text-base inline-flex items-center gap-2">
                <Lock className="w-4 h-4 text-guard-800" aria-hidden="true" />
                <span>{t.consoleSignInTitle}</span>
              </h2>
            </div>

            {!needsNewPassword ? (
              <form onSubmit={handleSignIn} className="space-y-3">
                <div>
                  <label
                    htmlFor="kvk-username"
                    className="block text-xs font-bold text-slate-700 mb-1"
                  >
                    {t.consoleUsernameLabel}
                  </label>
                  <input
                    id="kvk-username"
                    type="text"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="kvk-hisar"
                    autoComplete="username"
                    className="w-full min-h-[44px] px-3 rounded-xl border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-guard-700"
                    required
                  />
                </div>

                <div>
                  <label
                    htmlFor="kvk-password"
                    className="block text-xs font-bold text-slate-700 mb-1"
                  >
                    {t.consolePasswordLabel}
                  </label>
                  <input
                    id="kvk-password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    autoComplete="current-password"
                    className="w-full min-h-[44px] px-3 rounded-xl border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-guard-700"
                    required
                  />
                </div>

                {authError && (
                  <p role="alert" className="text-xs font-semibold text-frost-700">
                    {authError}
                  </p>
                )}

                <div className="flex flex-wrap gap-2 pt-1">
                  <button
                    type="submit"
                    disabled={submitting}
                    data-testid="kvk-signin-btn"
                    className="min-h-[44px] px-5 rounded-xl bg-guard-900 hover:bg-guard-800 disabled:opacity-60 text-white font-semibold text-sm transition-colors"
                  >
                    {t.consoleSignInButton}
                  </button>

                  {!isCognitoConfigured && (
                    <button
                      type="button"
                      onClick={() => {
                        setUsername('kvk-hisar');
                        setPassword('Temp#2026x');
                      }}
                      data-testid="kvk-fill-demo"
                      className="min-h-[44px] px-4 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 font-semibold text-sm transition-colors"
                    >
                      {t.consoleFillDemoButton}
                    </button>
                  )}
                </div>
              </form>
            ) : (
              <form onSubmit={handleNewPassword} className="space-y-3">
                <div>
                  <label
                    htmlFor="kvk-new-password"
                    className="block text-xs font-bold text-slate-700 mb-1"
                  >
                    {t.consoleNewPasswordLabel}
                  </label>
                  <input
                    id="kvk-new-password"
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="w-full min-h-[44px] px-3 rounded-xl border border-slate-300 bg-white text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-guard-700"
                    required
                  />
                </div>

                {authError && (
                  <p role="alert" className="text-xs font-semibold text-frost-700">
                    {authError}
                  </p>
                )}

                <button
                  type="submit"
                  disabled={submitting}
                  className="min-h-[44px] px-5 rounded-xl bg-guard-900 hover:bg-guard-800 disabled:opacity-60 text-white font-semibold text-sm"
                >
                  {t.consoleConfirmNewPasswordButton}
                </button>
              </form>
            )}
          </div>
        ) : (
          <div className="space-y-5">
            <div className="rounded-2xl border border-guard-100 bg-guard-50 p-4 flex flex-wrap items-center justify-between gap-3">
              <div className="space-y-0.5">
                <div className="inline-flex items-center gap-2 text-guard-900 font-bold text-base">
                  <UserCheck className="w-4 h-4" aria-hidden="true" />
                  <span>{session.username}</span>
                  <span className="px-2 py-0.5 rounded-full bg-white text-guard-900 text-xs border border-guard-100">
                    {dataSource === 'live-api' ? t.dataSourceLive : t.dataSourcePreview}
                  </span>
                </div>
                <p className="text-xs sm:text-sm text-guard-800">
                  {t.consoleAssignedVillage}: <strong className="uppercase">{session.villageId}</strong>
                </p>
              </div>

              <button
                type="button"
                onClick={handleSignOut}
                className="min-h-[44px] px-4 rounded-xl border border-slate-300 bg-white hover:bg-slate-50 text-slate-800 font-semibold text-sm inline-flex items-center gap-2"
              >
                <LogOut className="w-4 h-4" aria-hidden="true" />
                <span>{t.consoleSignOutButton}</span>
              </button>
            </div>

            {/* Cedar Privacy Notice + Explicit Deny Demo */}
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-bold text-slate-900 text-sm inline-flex items-center gap-1.5">
                  <ShieldAlert className="w-4 h-4 text-guard-800" aria-hidden="true" />
                  <span>{t.consoleCedarTitle}</span>
                </h2>
                <button
                  type="button"
                  onClick={() => setCedarDenyShown((v) => !v)}
                  data-testid="cedar-deny-demo"
                  className="min-h-[44px] px-3.5 rounded-xl border border-slate-300 bg-white hover:bg-slate-100 text-slate-800 text-xs font-semibold"
                >
                  {t.consoleCedarDenyButton}
                </button>
              </div>
              <p className="text-xs sm:text-sm text-slate-700">{t.consoleCedarDesc}</p>
              {cedarDenyShown && (
                <div
                  data-testid="cedar-deny-output"
                  className="rounded-xl border border-frost-600/30 bg-frost-50 px-3 py-2 text-xs font-mono text-frost-700"
                >
                  {t.consoleCedarDenyResult}
                </div>
              )}
            </div>

            {/* Village-scoped Escalations */}
            {escalations.length === 0 ? (
              <p className="text-sm text-slate-600 py-4">{t.consoleEmptyEscalations}</p>
            ) : (
              <div className="space-y-3">
                {escalations.map((item) => (
                  <article
                    key={item.escalationId}
                    data-testid={`escalation-${item.escalationId}`}
                    className="rounded-2xl border border-slate-200 bg-white p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-sm"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="px-2.5 py-0.5 rounded-full bg-frost-100 text-frost-700 text-xs font-bold inline-flex items-center gap-1">
                          <AlertTriangle className="w-3.5 h-3.5" aria-hidden="true" />
                          {item.risk}
                        </span>
                        <span className="font-bold text-slate-900 text-base">
                          {lang === 'hi' ? item.villageNameHi : item.villageName} ·{' '}
                          {item.farmerAlias}
                        </span>
                      </div>
                      <p className="text-sm text-slate-700">{item.reason}</p>
                      <p className="text-xs text-slate-500">
                        {item.date} · Cedar: <strong>{item.cedarDecision}</strong>
                      </p>
                    </div>

                    <div className="shrink-0">
                      {item.acknowledged ? (
                        <div
                          data-testid={`acked-${item.escalationId}`}
                          className="min-h-[44px] px-4 rounded-xl bg-guard-50 border border-guard-100 text-guard-900 font-semibold text-sm inline-flex items-center gap-2"
                        >
                          <CheckCircle2 className="w-4 h-4 text-guard-700" aria-hidden="true" />
                          <span>
                            {t.consoleAckedBadge}
                            {item.acknowledgedBy ? ` (${item.acknowledgedBy})` : ''}
                          </span>
                        </div>
                      ) : (
                        <button
                          type="button"
                          onClick={() => handleAcknowledge(item.escalationId)}
                          disabled={ackingId === item.escalationId}
                          data-testid={`ack-btn-${item.escalationId}`}
                          className="min-h-[44px] px-5 rounded-xl bg-guard-900 hover:bg-guard-800 disabled:opacity-60 text-white font-semibold text-sm transition-colors"
                        >
                          {t.consoleAckButton}
                        </button>
                      )}
                    </div>
                  </article>
                ))}
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
