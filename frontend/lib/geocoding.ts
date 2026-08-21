import type { GeoLocation } from "./types";

export interface GeocodeResult extends GeoLocation {
  admin1?: string; // state/region, when available
}

interface OpenMeteoGeocodeRow {
  name: string;
  country?: string;
  admin1?: string;
  latitude: number;
  longitude: number;
}

/** Open-Meteo's free geocoding search -- no API key required. */
export async function searchLocations(query: string): Promise<GeocodeResult[]> {
  const trimmed = query.trim();
  if (trimmed.length < 2) return [];

  const url = `https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(trimmed)}&count=6&language=en&format=json`;
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Geocoding request failed (${res.status})`);
  }
  const data: { results?: OpenMeteoGeocodeRow[] } = await res.json();

  return (data.results ?? []).map((r) => ({
    name: r.name,
    country: r.country ?? "",
    admin1: r.admin1,
    lat: r.latitude,
    lon: r.longitude,
  }));
}
