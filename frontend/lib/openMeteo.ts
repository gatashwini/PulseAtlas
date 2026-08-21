import type { GeoLocation } from "./types";

export interface DestinationWeather {
  currentC: number;
  dailyMaxC: number[]; // trailing days, oldest first
}

interface OpenMeteoResponse {
  current?: { temperature_2m?: number };
  daily?: { temperature_2m_max?: number[] };
}

/**
 * One batched request for every location's current temp + trailing daily
 * max, using Open-Meteo's comma-separated multi-location support -- confirmed
 * live: passing N lat/lon pairs returns an N-length JSON array in the same
 * order, not N separate round trips. Free, no API key.
 */
export async function fetchBatchForecast(locations: GeoLocation[], trailingDays = 10): Promise<DestinationWeather[]> {
  if (locations.length === 0) return [];

  const latitude = locations.map((l) => l.lat).join(",");
  const longitude = locations.map((l) => l.lon).join(",");
  const url =
    `https://api.open-meteo.com/v1/forecast?latitude=${latitude}&longitude=${longitude}` +
    `&current=temperature_2m&daily=temperature_2m_max&past_days=${trailingDays - 1}&forecast_days=1&timezone=auto`;

  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Open-Meteo request failed (${res.status})`);
  }
  const data: OpenMeteoResponse | OpenMeteoResponse[] = await res.json();
  const rows = Array.isArray(data) ? data : [data];

  return rows.map((row) => ({
    currentC: row.current?.temperature_2m ?? NaN,
    dailyMaxC: row.daily?.temperature_2m_max ?? [],
  }));
}
