import type { AccountabilityExample, ActionPlan, CompareResult, OscillationCache, Persona } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8010";

export async function sendChatMessage(message: string, persona: Persona, city: string): Promise<string> {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, persona, city }),
  });
  if (!res.ok) {
    throw new Error(`Chat request failed (${res.status})`);
  }
  const data = await res.json();
  return data.answer as string;
}

export async function fetchActionPlan(persona: Persona, city: string): Promise<ActionPlan> {
  const res = await fetch(`${API_BASE}/action-plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ persona, city }),
  });
  if (!res.ok) {
    throw new Error(`Action-plan request failed (${res.status})`);
  }
  return res.json();
}

export async function fetchAccountabilityExample(): Promise<AccountabilityExample> {
  const res = await fetch(`${API_BASE}/accountability`);
  if (!res.ok) {
    throw new Error(`Accountability request failed (${res.status})`);
  }
  return res.json();
}

// Returns null (not a throw) when the n8n weekly pull hasn't ever run yet
// (backend responds 404) or the backend is unreachable -- both are normal,
// expected states this app must degrade gracefully from, not errors to
// surface to the user.
export async function fetchOscillationCache(): Promise<OscillationCache | null> {
  try {
    const res = await fetch(`${API_BASE}/oscillation/cache`);
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export async function fetchCompare(question: string): Promise<CompareResult> {
  const res = await fetch(`${API_BASE}/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });
  if (!res.ok) {
    throw new Error(`Compare request failed (${res.status})`);
  }
  return res.json();
}
