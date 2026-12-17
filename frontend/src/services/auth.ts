import { Amplify } from 'aws-amplify';
import {
  confirmSignIn,
  fetchAuthSession,
  getCurrentUser,
  signIn,
  signOut,
} from 'aws-amplify/auth';
import { env, isCognitoConfigured } from '../config/env';

export interface VolunteerSession {
  username: string;
  villageId: string;
  token: string;
  mode: 'cognito' | 'demo';
}

export type SignInOutcome =
  | { status: 'signed_in'; session: VolunteerSession }
  | { status: 'new_password_required' };

const DEMO_SESSION_KEY = 'paala_demo_volunteer';
let configured = false;

export function ensureAmplifyConfigured(): boolean {
  if (!isCognitoConfigured) return false;
  if (!configured) {
    Amplify.configure({
      Auth: {
        Cognito: {
          userPoolId: env.userPoolId,
          userPoolClientId: env.userPoolClientId,
        },
      },
    });
    configured = true;
  }
  return true;
}

export function deriveVillageFromUsername(username: string): string {
  const cleaned = username.trim().toLowerCase();
  const match = cleaned.match(/^kvk-([a-z0-9-]+)$/);
  return match ? match[1] : 'hisar';
}

export async function getCurrentVolunteerSession(): Promise<VolunteerSession | null> {
  if (ensureAmplifyConfigured()) {
    try {
      const user = await getCurrentUser();
      const session = await fetchAuthSession();
      const idToken = session.tokens?.idToken;
      const jwt = idToken?.toString() ?? session.tokens?.accessToken?.toString() ?? '';
      if (!jwt) return null;
      const claimVillage = idToken?.payload?.['custom:villageId'];
      const villageId =
        typeof claimVillage === 'string' && claimVillage
          ? claimVillage
          : deriveVillageFromUsername(user.username);
      return {
        username: user.username,
        villageId,
        token: jwt,
        mode: 'cognito',
      };
    } catch {
      return null;
    }
  }

  try {
    const raw = window.sessionStorage.getItem(DEMO_SESSION_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as VolunteerSession;
  } catch {
    return null;
  }
}

export async function signInVolunteer(
  username: string,
  password: string,
): Promise<SignInOutcome> {
  const cleanUser = username.trim();
  if (!cleanUser) {
    throw new Error('Username is required');
  }

  if (ensureAmplifyConfigured()) {
    const res = await signIn({ username: cleanUser, password });
    if (res.nextStep?.signInStep === 'CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED') {
      return { status: 'new_password_required' };
    }
    const session = await getCurrentVolunteerSession();
    if (!session) {
      throw new Error('Failed to load Cognito session after sign-in');
    }
    return { status: 'signed_in', session };
  }

  if (!password.trim()) {
    throw new Error('Password is required');
  }

  const demoSession: VolunteerSession = {
    username: cleanUser,
    villageId: deriveVillageFromUsername(cleanUser),
    token: `demo-jwt-${cleanUser}`,
    mode: 'demo',
  };
  try {
    window.sessionStorage.setItem(DEMO_SESSION_KEY, JSON.stringify(demoSession));
  } catch {
    // Ignore storage errors
  }
  return { status: 'signed_in', session: demoSession };
}

export async function completeNewPasswordChallenge(newPassword: string): Promise<VolunteerSession> {
  if (!ensureAmplifyConfigured()) {
    throw new Error('Cognito is not configured');
  }
  await confirmSignIn({ challengeResponse: newPassword });
  const session = await getCurrentVolunteerSession();
  if (!session) {
    throw new Error('Failed to load Cognito session after password change');
  }
  return session;
}

export async function signOutVolunteer(): Promise<void> {
  if (ensureAmplifyConfigured()) {
    await signOut();
    return;
  }
  try {
    window.sessionStorage.removeItem(DEMO_SESSION_KEY);
  } catch {
    // Ignore storage errors
  }
}
