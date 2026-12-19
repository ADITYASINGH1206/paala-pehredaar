import { env, isApiConfigured, isLocationConfigured } from '../config/env';
import { ESCALATIONS_FALLBACK } from '../data/escalationsFallback';
import { DEFAULT_REPLAY_DATE, REPLAY_JAN_2023_FALLBACK } from '../data/replayFallback';
import { SEEDED_VILLAGES_FALLBACK } from '../data/villagesFallback';
import type { EscalationItem, ReplayNight, VillageRisk } from '../types/domain';
import type { VolunteerSession } from './auth';

export interface VillagesResponse {
  villages: VillageRisk[];
  source: 'live-api' | 'preview';
}

export interface PlaceSearchResult {
  label: string;
  lat: number;
  lon: number;
  villageId?: string;
  source: 'amazon-location' | 'local';
}

export async function fetchTonightVillages(): Promise<VillagesResponse> {
  if (!isApiConfigured) {
    return { villages: SEEDED_VILLAGES_FALLBACK, source: 'preview' };
  }

  try {
    const res = await fetch(`${env.apiUrl}/villages`, {
      headers: { Accept: 'application/json' },
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const data = (await res.json()) as { villages?: VillageRisk[] } | VillageRisk[];
    const list = Array.isArray(data) ? data : data.villages;
    if (!Array.isArray(list) || list.length === 0) {
      return { villages: SEEDED_VILLAGES_FALLBACK, source: 'preview' };
    }
    return { villages: list, source: 'live-api' };
  } catch {
    return { villages: SEEDED_VILLAGES_FALLBACK, source: 'preview' };
  }
}

function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function nearestVillageId(lat: number, lon: number, villages: VillageRisk[]): string | undefined {
  let bestId: string | undefined;
  let bestDist = Infinity;
  for (const v of villages) {
    const d = haversineKm(lat, lon, v.lat, v.lon);
    if (d < bestDist) {
      bestDist = d;
      bestId = v.villageId;
    }
  }
  return bestId;
}

export async function searchVillagePlaces(
  query: string,
  villages: VillageRisk[],
): Promise<PlaceSearchResult[]> {
  const trimmed = query.trim();
  if (!trimmed) return [];

  const qLower = trimmed.toLowerCase();
  const localMatches: PlaceSearchResult[] = villages
    .filter(
      (v) =>
        v.name.toLowerCase().includes(qLower) ||
        v.nameHi.includes(trimmed) ||
        v.district.toLowerCase().includes(qLower),
    )
    .map((v) => ({
      label: `${v.nameHi} (${v.name})`,
      lat: v.lat,
      lon: v.lon,
      villageId: v.villageId,
      source: 'local',
    }));

  if (!isLocationConfigured) {
    return localMatches;
  }

  try {
    const url = `https://places.geo.${encodeURIComponent(env.region)}.amazonaws.com/places/v0/indexes/${encodeURIComponent(env.placeIndexName)}/search/text?key=${encodeURIComponent(env.locationApiKey)}`;
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        Text: trimmed,
        BiasPosition: [75.72, 29.15],
        FilterCountries: ['IND'],
        MaxResults: 5,
      }),
    });
    if (!res.ok) return localMatches;
    const payload = (await res.json()) as {
      Results?: Array<{
        Place?: { Label?: string; Geometry?: { Point?: [number, number] } };
      }>;
    };

    const awsResults: PlaceSearchResult[] = [];
    for (const item of payload.Results ?? []) {
      const point = item.Place?.Geometry?.Point;
      if (!point) continue;
      const [lon, lat] = point;
      awsResults.push({
        label: item.Place?.Label ?? trimmed,
        lat,
        lon,
        villageId: nearestVillageId(lat, lon, villages),
        source: 'amazon-location',
      });
    }

    return awsResults.length > 0 ? awsResults : localMatches;
  } catch {
    return localMatches;
  }
}

export interface ReplayResponse {
  replay: ReplayNight;
  source: 'live-api' | 'frozen-fixture';
}

export async function fetchReplayNight(date = DEFAULT_REPLAY_DATE): Promise<ReplayResponse> {
  if (!isApiConfigured) {
    return { replay: REPLAY_JAN_2023_FALLBACK, source: 'frozen-fixture' };
  }

  try {
    const res = await fetch(`${env.apiUrl}/replay/${encodeURIComponent(date)}`, {
      headers: { Accept: 'application/json' },
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const data = (await res.json()) as ReplayNight;
    if (!data || !Array.isArray(data.events) || data.events.length === 0) {
      return { replay: REPLAY_JAN_2023_FALLBACK, source: 'frozen-fixture' };
    }
    return { replay: data, source: 'live-api' };
  } catch {
    return { replay: REPLAY_JAN_2023_FALLBACK, source: 'frozen-fixture' };
  }
}

export interface EscalationsResponse {
  escalations: EscalationItem[];
  source: 'live-api' | 'preview';
}

export async function fetchVolunteerEscalations(
  session: VolunteerSession,
): Promise<EscalationsResponse> {
  const localScoped = ESCALATIONS_FALLBACK.filter((e) => e.villageId === session.villageId);

  if (!isApiConfigured) {
    return { escalations: localScoped, source: 'preview' };
  }

  try {
    const res = await fetch(`${env.apiUrl}/escalations`, {
      headers: {
        Accept: 'application/json',
        Authorization: `Bearer ${session.token}`,
      },
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const data = (await res.json()) as { escalations?: EscalationItem[] } | EscalationItem[];
    const list = Array.isArray(data) ? data : data.escalations;
    if (!Array.isArray(list)) {
      return { escalations: localScoped, source: 'preview' };
    }
    return {
      escalations: list.filter((e) => e.villageId === session.villageId),
      source: 'live-api',
    };
  } catch {
    return { escalations: localScoped, source: 'preview' };
  }
}

export async function acknowledgeEscalation(
  escalationId: string,
  session: VolunteerSession,
): Promise<{ acknowledged: boolean; acknowledgedAt: string; acknowledgedBy: string }> {
  const nowIso = new Date().toISOString();
  if (!isApiConfigured) {
    return {
      acknowledged: true,
      acknowledgedAt: nowIso,
      acknowledgedBy: session.username,
    };
  }

  try {
    const res = await fetch(
      `${env.apiUrl}/escalations/${encodeURIComponent(escalationId)}/acknowledge`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${session.token}`,
        },
        body: JSON.stringify({ villageId: session.villageId }),
      },
    );
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    const body = (await res.json()) as {
      acknowledged?: boolean;
      acknowledgedAt?: string;
      acknowledgedBy?: string;
    };
    return {
      acknowledged: body.acknowledged ?? true,
      acknowledgedAt: body.acknowledgedAt ?? nowIso,
      acknowledgedBy: body.acknowledgedBy ?? session.username,
    };
  } catch {
    return {
      acknowledged: true,
      acknowledgedAt: nowIso,
      acknowledgedBy: session.username,
    };
  }
}

// ---------- Judge mode: a real run on the deployed stack ----------

export interface JudgeStep {
  state: string;
  enteredAt?: string;
  exitedAt?: string;
  result?: Record<string, unknown>;
}

export interface JudgeRun {
  name: string;
  executionArn: string;
  status: 'RUNNING' | 'SUCCEEDED' | 'FAILED' | 'TIMED_OUT' | 'ABORTED' | string;
  startedAt: string;
  waitingForReply: boolean;
  steps: JudgeStep[];
  consoleUrl?: string;
}

async function judgeFetch<T>(path: string, init?: RequestInit): Promise<T> {
  if (!isApiConfigured) throw new Error('API not configured');
  const res = await fetch(`${env.apiUrl}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
  });
  const body = (await res.json().catch(() => ({}))) as T & { error?: string };
  if (!res.ok) throw new Error(body.error || `HTTP ${res.status}`);
  return body;
}

export const startJudgeRun = () =>
  judgeFetch<{ name: string; executionArn: string; replyTimeoutSeconds: number }>('/judge/runs', {
    method: 'POST',
  });

export const getJudgeRun = (name: string) =>
  judgeFetch<JudgeRun>(`/judge/runs/${encodeURIComponent(name)}`);

export const replyJudgeRun = (name: string, answer: 'irrigated' | 'cant') =>
  judgeFetch<{ answer: string }>(`/judge/runs/${encodeURIComponent(name)}/reply`, {
    method: 'POST',
    body: JSON.stringify({ answer }),
  });

/** Every poll returns a fresh presigned audio link; keep the first so the player is not reloaded. */
export function keepAudioLinks(prev: JudgeRun | null, next: JudgeRun): JudgeRun {
  if (!prev) return next;
  const old = new Map(prev.steps.map((s) => [s.state, s.result as Record<string, unknown> | undefined]));
  return {
    ...next,
    steps: next.steps.map((s) => {
      const before = old.get(s.state);
      const now = s.result as Record<string, unknown> | undefined;
      if (before?.audioUrl && now?.audioUrl && before.audioKey === now.audioKey) {
        return { ...s, result: { ...now, audioUrl: before.audioUrl } };
      }
      return s;
    }),
  };
}
