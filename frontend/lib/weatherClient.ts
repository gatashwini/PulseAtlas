import type { GeoLocation } from "./types";

export interface LocationWeather {
  currentC: number;
  currentTimeLocal: string; // ISO datetime in the location's own timezone, e.g. "2026-08-20T13:15"
  humidityPct: number;
  windSpeedKmh: number;
  windDirectionDeg: number; // meteorological convention: direction the wind blows FROM
  dailyDates: string[]; // ISO dates, oldest first, today inclusive
  dailyMaxC: number[]; // aligned with dailyDates
  dailyMinC: number[]; // aligned with dailyDates
  dailyUvIndexMax: number[]; // aligned with dailyDates
  dailySunrise: string[]; // ISO datetime, aligned with dailyDates
  dailySunset: string[]; // ISO datetime, aligned with dailyDates
}

interface OpenMeteoResponse {
  current?: {
    temperature_2m?: number;
    time?: string;
    relative_humidity_2m?: number;
    wind_speed_10m?: number;
    wind_direction_10m?: number;
  };
  daily?: {
    time?: string[];
    temperature_2m_max?: number[];
    temperature_2m_min?: number[];
    uv_index_max?: number[];
    sunrise?: string[];
    sunset?: string[];
  };
}

// past_days=13 returns 14 days ending today (today inclusive); forecast_days
// counts today as day 1 too, so the overlap at "today" is deduped by the API
// -- forecast_days=6 is what actually yields 5 NEW future days. Confirmed
// against the live API, not assumed: 13+6 -> 19 total dates, 14 up to today
// + 5 after. See PAST_DAYS/FORECAST_DAYS below.
const PAST_DAYS = 13;
const FORECAST_DAYS = 6;

const cache = new Map<string, Promise<LocationWeather>>();

function cacheKey(loc: GeoLocation): string {
  return `${loc.lat.toFixed(3)},${loc.lon.toFixed(3)}`;
}

/**
 * Real current temperature + a 14-observed/5-forecast daily-max series for
 * one location, via Open-Meteo (free, no API key). In-memory promise cache
 * so multiple components asking about the same location (e.g. the hero
 * readout and the chart) share one network request instead of duplicating it.
 */
export function fetchLocationWeather(loc: GeoLocation): Promise<LocationWeather> {
  const key = cacheKey(loc);
  const cached = cache.get(key);
  if (cached) return cached;

  const url =
    `https://api.open-meteo.com/v1/forecast?latitude=${loc.lat}&longitude=${loc.lon}` +
    `&current=temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m` +
    `&daily=temperature_2m_max,temperature_2m_min,uv_index_max,sunrise,sunset` +
    `&past_days=${PAST_DAYS}&forecast_days=${FORECAST_DAYS}&timezone=auto`;

  const promise = fetch(url)
    .then((res) => {
      if (!res.ok) throw new Error(`Open-Meteo request failed (${res.status})`);
      return res.json() as Promise<OpenMeteoResponse>;
    })
    .then((data) => ({
      currentC: data.current?.temperature_2m ?? NaN,
      currentTimeLocal: data.current?.time ?? new Date().toISOString().slice(0, 16),
      humidityPct: data.current?.relative_humidity_2m ?? NaN,
      windSpeedKmh: data.current?.wind_speed_10m ?? NaN,
      windDirectionDeg: data.current?.wind_direction_10m ?? 0,
      dailyDates: data.daily?.time ?? [],
      dailyMaxC: data.daily?.temperature_2m_max ?? [],
      dailyMinC: data.daily?.temperature_2m_min ?? [],
      dailyUvIndexMax: data.daily?.uv_index_max ?? [],
      dailySunrise: data.daily?.sunrise ?? [],
      dailySunset: data.daily?.sunset ?? [],
    }));

  // Don't cache a rejected promise -- let the next caller retry.
  promise.catch(() => cache.delete(key));
  cache.set(key, promise);
  return promise;
}

export function isObservedDate(dateIso: string): boolean {
  const today = new Date().toISOString().slice(0, 10);
  return dateIso <= today;
}

/** Index of "today" within dailyDates/dailyMaxC/etc., using the location's own local clock. */
export function todayIndex(weather: LocationWeather): number {
  const today = weather.currentTimeLocal.slice(0, 10);
  const idx = weather.dailyDates.indexOf(today);
  return idx === -1 ? weather.dailyDates.length - 1 : idx;
}
