/**
 * Placeholder dashboard data. Step 9 of the project spec wires a live n8n
 * pull of observed temps + the Nino 3.4/IOD index into a cached JSON file
 * this dashboard would read instead -- until then, this fixture stands in
 * so the UI has something real-shaped to render. Oscillation figures below
 * are deliberately consistent with what's in the ingested corpus
 * (data/oscillation, data/accountability), not invented from nothing.
 */

import type { GeoLocation, HeatStressCategory, OscillationCache, OscillationStatus } from "./types";

export const QUICK_PICKS: GeoLocation[] = [
  { name: "Madrid", country: "Spain", lat: 40.4168, lon: -3.7038 },
  { name: "Paris", country: "France", lat: 48.8566, lon: 2.3522 },
  { name: "Rome", country: "Italy", lat: 41.9028, lon: 12.4964 },
];

// Fixed context pins for the world map -- real major cities spanning every
// continent, so the map always shows meaningful global context regardless of
// browsing history, not just whichever 2-3 places the user happened to visit.
export const MAJOR_WORLD_CITIES: GeoLocation[] = [
  { name: "New York", country: "USA", lat: 40.7128, lon: -74.006 },
  { name: "Los Angeles", country: "USA", lat: 34.0522, lon: -118.2437 },
  { name: "Chicago", country: "USA", lat: 41.8781, lon: -87.6298 },
  { name: "Toronto", country: "Canada", lat: 43.6532, lon: -79.3832 },
  { name: "Mexico City", country: "Mexico", lat: 19.4326, lon: -99.1332 },
  { name: "Sao Paulo", country: "Brazil", lat: -23.5505, lon: -46.6333 },
  { name: "Rio de Janeiro", country: "Brazil", lat: -22.9068, lon: -43.1729 },
  { name: "Buenos Aires", country: "Argentina", lat: -34.6037, lon: -58.3816 },
  { name: "Bogota", country: "Colombia", lat: 4.711, lon: -74.0721 },
  { name: "Lima", country: "Peru", lat: -12.0464, lon: -77.0428 },
  { name: "London", country: "UK", lat: 51.5072, lon: -0.1276 },
  { name: "Berlin", country: "Germany", lat: 52.52, lon: 13.405 },
  { name: "Amsterdam", country: "Netherlands", lat: 52.3676, lon: 4.9041 },
  { name: "Moscow", country: "Russia", lat: 55.7558, lon: 37.6173 },
  { name: "Istanbul", country: "Turkey", lat: 41.0082, lon: 28.9784 },
  { name: "Cairo", country: "Egypt", lat: 30.0444, lon: 31.2357 },
  { name: "Lagos", country: "Nigeria", lat: 6.5244, lon: 3.3792 },
  { name: "Nairobi", country: "Kenya", lat: -1.2921, lon: 36.8219 },
  { name: "Johannesburg", country: "South Africa", lat: -26.2041, lon: 28.0473 },
  { name: "Casablanca", country: "Morocco", lat: 33.5731, lon: -7.5898 },
  { name: "Dubai", country: "UAE", lat: 25.2048, lon: 55.2708 },
  { name: "Riyadh", country: "Saudi Arabia", lat: 24.7136, lon: 46.6753 },
  { name: "Tel Aviv", country: "Israel", lat: 32.0853, lon: 34.7818 },
  { name: "Mumbai", country: "India", lat: 19.076, lon: 72.8777 },
  { name: "Delhi", country: "India", lat: 28.7041, lon: 77.1025 },
  { name: "Dhaka", country: "Bangladesh", lat: 23.8103, lon: 90.4125 },
  { name: "Karachi", country: "Pakistan", lat: 24.8607, lon: 67.0011 },
  { name: "Beijing", country: "China", lat: 39.9042, lon: 116.4074 },
  { name: "Shanghai", country: "China", lat: 31.2304, lon: 121.4737 },
  { name: "Tokyo", country: "Japan", lat: 35.6762, lon: 139.6503 },
  { name: "Seoul", country: "South Korea", lat: 37.5665, lon: 126.978 },
  { name: "Hong Kong", country: "China", lat: 22.3193, lon: 114.1694 },
  { name: "Bangkok", country: "Thailand", lat: 13.7563, lon: 100.5018 },
  { name: "Jakarta", country: "Indonesia", lat: -6.2088, lon: 106.8456 },
  { name: "Singapore", country: "Singapore", lat: 1.3521, lon: 103.8198 },
  { name: "Manila", country: "Philippines", lat: 14.5995, lon: 120.9842 },
  { name: "Sydney", country: "Australia", lat: -33.8688, lon: 151.2093 },
  { name: "Melbourne", country: "Australia", lat: -37.8136, lon: 144.9631 },
  { name: "Auckland", country: "New Zealand", lat: -36.8485, lon: 174.7633 },
];

// Rough global heuristic, not real climatology -- so an arbitrary searched
// location still gets a believable baseline rather than nothing. Real
// per-city normals are Step 9's job. Includes a seasonal term (bigger swing
// at higher latitudes, phased by hemisphere) -- without it, an August
// reading in a temperate city gets compared against something closer to an
// annual average, which reads as "intense" for perfectly ordinary summer
// weather. This is still a coarse approximation, not real climatology.
function estimateNormalC(lat: number, date: Date = new Date()): number {
  const base = 31 - Math.abs(lat) * 0.42;
  const dayOfYear = Math.floor(
    (date.getTime() - new Date(date.getFullYear(), 0, 0).getTime()) / 86400000
  );
  const amplitude = Math.abs(lat) * 0.2; // ~0 at the equator, larger at high latitudes
  const hemisphereSign = lat >= 0 ? 1 : -1; // north peaks in July, south in January
  const seasonalPhase = Math.cos(((dayOfYear - 202) / 365) * 2 * Math.PI); // day 202 ~= July 21
  const seasonal = hemisphereSign * amplitude * seasonalPhase;
  return Math.max(-10, Math.min(base + seasonal, 45));
}

export function getClimatologyForLocation(location: GeoLocation): { normalC: number; heatwaveThresholdC: number } {
  const normal = estimateNormalC(location.lat);
  return {
    normalC: Math.round(normal * 10) / 10,
    heatwaveThresholdC: Math.round((normal + 7) * 10) / 10,
  };
}

// Position of a reading between the seasonal normal (0) and the heatwave
// threshold (1) determines the mood category -- relative to each location's
// own baseline rather than a fixed degree cutoff, so it stays meaningful
// whether the normal is 8degC or 40degC. Takes currentC explicitly so real
// fetched temperatures (e.g. the destinations panel's Open-Meteo data) can
// be categorized against the same mock climatology, not just our own series.
export function categorizeHeatStress(
  currentC: number,
  normalC: number,
  heatwaveThresholdC: number
): { category: HeatStressCategory; label: string } {
  const span = heatwaveThresholdC - normalC || 1;
  const fraction = (currentC - normalC) / span;

  if (fraction >= 0.85) return { category: "intense", label: "Feels intense" };
  if (fraction >= 0.4) return { category: "elevated", label: "Feels elevated" };
  return { category: "calm", label: "Feels calm" };
}

// Short, deterministic (no backend call) blurb combining a location's mood
// label with the current global oscillation state -- used by the city-duel
// compare view, which needs something faster than a per-city agent call just
// to render a side-by-side numeric comparison. Takes the mood label as a
// param (from categorizeHeatStress against real fetched temps) rather than
// deriving it internally, so this stays decoupled from any one data source.
export function getOscillationRiskSummary(moodLabel: string): string {
  const parts = [`${moodLabel}.`];
  const elNino = OSCILLATION_STATUS.find((o) => o.indexName === "Nino 3.4");
  const iod = OSCILLATION_STATUS.find((o) => o.indexName === "DMI");
  const sam = OSCILLATION_STATUS.find((o) => o.indexName === "SAM");
  if (elNino?.phase === "alert") {
    parts.push("Background El Nino is active, historically raising heat/drought risk in many regions.");
  }
  if (iod && (iod.phase === "watch" || iod.phase === "alert")) {
    parts.push("A developing Indian Ocean Dipole may compound this in IOD-sensitive regions.");
  }
  if (sam?.phase === "alert") {
    parts.push("A strongly positive Southern Annular Mode is reinforcing drought/fire-weather risk across the Southern Hemisphere.");
  }
  return parts.join(" ");
}

// Consistent with data/oscillation + data/accountability corpus content
// (relative_nino_indices_2026.pdf, indian_ocean_dipole_2026.pdf, and the
// nao/mjo/pdo/ao/sam_status_2026.md docs added alongside this array).
export const OSCILLATION_STATUS: OscillationStatus[] = [
  {
    label: "El Nino / ENSO",
    indexName: "Nino 3.4",
    value: 1.8,
    unit: "degC anomaly",
    phase: "alert",
    note: "Confirmed strong El Nino (>90% probability), persisting through late 2026.",
    asOf: "2026-08-11",
  },
  {
    label: "Indian Ocean Dipole",
    indexName: "DMI",
    value: 0.41,
    unit: "degC",
    phase: "watch",
    note: "Weekly index at/above +0.4 degC threshold for a third straight week; still officially 'neutral' pending sustained confirmation.",
    asOf: "2026-08-09",
  },
  {
    label: "Southern Annular Mode",
    indexName: "SAM",
    value: 1.4,
    unit: "index",
    phase: "alert",
    note: "Persistently positive through SH winter, reinforcing the El Nino/IOD-driven dry outlook for southern and eastern Australia.",
    asOf: "2026-08-09",
  },
  {
    label: "Pacific Decadal Oscillation",
    indexName: "PDO",
    value: 1.1,
    unit: "index",
    phase: "watch",
    note: "Warm phase since early-mid 2025, expected to reinforce (not dampen) El Nino's usual Pacific-coast impacts this winter.",
    asOf: "2026-08-09",
  },
  {
    label: "Madden-Julian Oscillation",
    indexName: "MJO",
    value: 1.2,
    unit: "amplitude, Phase 4-5",
    phase: "watch",
    note: "Active and propagating toward the Western Pacific; may raise tropical cyclone genesis odds there over the next 1-2 weeks.",
    asOf: "2026-08-09",
  },
  {
    label: "North Atlantic Oscillation",
    indexName: "NAO",
    value: -0.2,
    unit: "index",
    phase: "watch",
    note: "Weak/neutral summer signal, but early model agreement (~55%) favors a negative tendency by Nov-Dec 2026.",
    asOf: "2026-08-11",
  },
  {
    label: "Arctic Oscillation",
    indexName: "AO",
    value: 0,
    unit: "index",
    phase: "calm",
    note: "Near-neutral summer state; too early for meaningful confidence on the winter 2026-27 phase.",
    asOf: "2026-08-11",
  },
];

// Same "crossed the threshold" cutoffs the n8n oscillation-threshold-alert
// workflow itself uses (|Nino 3.4| >= 1.5, DMI >= 0.4), with a "watch" tier
// added below that so a live reading isn't just a binary alert/calm switch.
function classifyNino34(anomalyC: number): OscillationStatus["phase"] {
  const abs = Math.abs(anomalyC);
  if (abs >= 1.5) return "alert";
  if (abs >= 0.5) return "watch";
  return "calm";
}

function classifyDmi(dmiC: number): OscillationStatus["phase"] {
  const abs = Math.abs(dmiC);
  if (abs >= 0.6) return "alert";
  if (abs >= 0.4) return "watch";
  return "calm";
}

/**
 * Overlays live Nino 3.4 / DMI readings (from the n8n weekly pull, via
 * GET /oscillation/cache) onto the static OSCILLATION_STATUS list. The other
 * 5 oscillations aren't covered by that workflow, so they pass through
 * unchanged. `cache` is null whenever the workflow has never run or the
 * backend is unreachable -- the static values stand in for that case, same
 * as everywhere else in this app that degrades to a fixture on fetch failure.
 */
export function mergeLiveOscillationCache(
  status: OscillationStatus[],
  cache: OscillationCache | null
): OscillationStatus[] {
  if (!cache) return status;
  const updatedDate = cache.updated_at.slice(0, 10);

  return status.map((o) => {
    if (o.indexName === "Nino 3.4" && cache.nino34.anomalyC != null) {
      return {
        ...o,
        value: cache.nino34.anomalyC,
        phase: classifyNino34(cache.nino34.anomalyC),
        note: `Live NOAA ONI reading: ${cache.nino34.raw}.`,
        asOf: updatedDate,
      };
    }
    if (o.indexName === "DMI" && cache.iod.dmiC != null) {
      return {
        ...o,
        value: cache.iod.dmiC,
        phase: classifyDmi(cache.iod.dmiC),
        note: `Live NOAA PSL DMI reading: ${cache.iod.raw}.`,
        asOf: updatedDate,
      };
    }
    return o;
  });
}
