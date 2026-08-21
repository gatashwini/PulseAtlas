export const PERSONAS = ["General public", "Event organizer", "Outdoor worker", "Grower"] as const;
export type Persona = (typeof PERSONAS)[number];

export interface GeoLocation {
  name: string;
  country: string;
  lat: number;
  lon: number;
}

export type OscillationPhase = "calm" | "watch" | "alert";

export type HeatStressCategory = "calm" | "elevated" | "intense";

export interface OscillationStatus {
  label: string;
  indexName: string;
  value: number;
  unit: string;
  phase: OscillationPhase;
  note: string;
  asOf: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface ActionPlan {
  summary: string;
  action_items: string[];
  grounded_in: string;
  graph_fact: string;
}

export interface AccountabilityExample {
  statement: string;
  outcome: string;
  verdict: string;
  source: string;
}

export interface CompareResult {
  naive_rag: string;
  full_agent: string;
  graph_only: string;
}

// Written by the n8n "Weekly Nino 3.4 / IOD Pull" workflow via
// POST /oscillation/cache, read back via GET /oscillation/cache.
export interface OscillationCache {
  nino34: { anomalyC: number; raw: string };
  iod: { dmiC: number; raw: string };
  updated_at: string;
}
