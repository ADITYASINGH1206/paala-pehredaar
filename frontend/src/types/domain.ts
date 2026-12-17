export type RiskLevel = 'NONE' | 'WATCH' | 'FROST';

export interface VillageRisk {
  villageId: string;
  name: string;
  nameHi: string;
  district: string;
  lat: number;
  lon: number;
  offsetC: number;
  risk: RiskLevel;
  minTempC: number;
  adjMinTempC: number;
  soilMinC: number;
  cloudMeanPct: number;
  windMeanMs: number;
  hoursAtRisk: string[];
  forecastIssuedAt: string;
  gridDistanceKm: number;
  reason: string;
  lastUpdated?: string;
}

export interface ReplayStepEvent {
  time: string;
  kind: 'decision' | 'message' | 'reply' | 'escalation' | 'morning_check' | 'calibration';
  farmerId: string;
  farmerLabel: string;
  villageName: string;
  villageNameHi: string;
  risk?: RiskLevel;
  detailEn: string;
  detailHi: string;
}

export interface ReplayNight {
  date: string;
  sourceNoteEn: string;
  sourceNoteHi: string;
  villages: VillageRisk[];
  events: ReplayStepEvent[];
}

export interface EscalationItem {
  escalationId: string;
  farmerId: string;
  farmerAlias: string;
  villageId: string;
  villageName: string;
  villageNameHi: string;
  date: string;
  risk: RiskLevel;
  reason: string;
  escalatedAt: string;
  acknowledged: boolean;
  acknowledgedAt?: string;
  acknowledgedBy?: string;
  cedarDecision: 'ALLOW' | 'DENY';
}
