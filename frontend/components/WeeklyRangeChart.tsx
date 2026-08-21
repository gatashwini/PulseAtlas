"use client";

import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fetchLocationWeather, isObservedDate, type LocationWeather } from "@/lib/weatherClient";
import type { GeoLocation } from "@/lib/types";

const CYAN_CHART = "#109fb8";
const EMBER = "#e8623c";
const GRID = "#2c3a5c";
const AXIS_INK = "#8b93a6";
const RANGE_DAYS = 10;

interface RangeRow {
  date: string;
  label: string;
  min: number;
  max: number;
  base: number;
  range: number;
  observed: boolean;
}

function buildRows(weather: LocationWeather): RangeRow[] {
  const dates = weather.dailyDates.slice(-RANGE_DAYS);
  const mins = weather.dailyMinC.slice(-RANGE_DAYS);
  const maxs = weather.dailyMaxC.slice(-RANGE_DAYS);
  return dates.map((date, i) => ({
    date,
    label: new Date(date).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
    min: mins[i],
    max: maxs[i],
    base: mins[i],
    range: maxs[i] - mins[i],
    observed: isObservedDate(date),
  }));
}

interface RangeTooltipPayloadEntry {
  payload?: RangeRow;
}

function RangeTooltip({ active, payload }: { active?: boolean; payload?: readonly RangeTooltipPayloadEntry[] }) {
  if (!active || !payload || payload.length === 0) return null;
  const row = payload[0]?.payload;
  if (!row) return null;
  return (
    <div className="rounded-md border border-border bg-slate-raised px-3 py-2 text-sm shadow-lg">
      <p className="mb-1 font-mono text-xs text-muted">{row.label}</p>
      <p className="font-mono font-semibold text-parchment">
        {row.max}&deg; <span className="text-muted">/</span> {row.min}&deg;
      </p>
      <p className="text-xs text-muted">{row.observed ? "observed" : "forecast"}</p>
    </div>
  );
}

export function WeeklyRangeChart({ location }: { location: GeoLocation }) {
  const [weather, setWeather] = useState<LocationWeather | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setWeather(null);
    setError(false);
    fetchLocationWeather(location)
      .then((w) => {
        if (!cancelled) setWeather(w);
      })
      .catch(() => {
        if (!cancelled) setError(true);
      });
    return () => {
      cancelled = true;
    };
  }, [location]);

  const rows = weather ? buildRows(weather) : [];

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-heading text-lg font-semibold">10-day high / low</h2>
          <p className="text-sm text-muted">{location.name} daily range</p>
        </div>
        <div className="flex items-center gap-4 text-xs text-muted">
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2 w-2 rounded-full" style={{ backgroundColor: CYAN_CHART }} />
            Observed
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2 w-2 rounded-full" style={{ backgroundColor: EMBER }} />
            Forecast
          </span>
        </div>
      </div>

      {error ? <p className="text-sm text-ember">Couldn&apos;t reach Open-Meteo.</p> : null}
      {!error && !weather ? <p className="font-mono text-sm text-muted">Loading&hellip;</p> : null}

      {!error && weather ? (
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid stroke={GRID} strokeDasharray="0" vertical={false} />
            <XAxis dataKey="label" tick={{ fill: AXIS_INK, fontSize: 12 }} axisLine={{ stroke: GRID }} tickLine={false} />
            <YAxis
              tick={{ fill: AXIS_INK, fontSize: 12 }}
              axisLine={false}
              tickLine={false}
              width={40}
              unit="°"
              domain={["dataMin - 2", "dataMax + 2"]}
            />
            <Tooltip content={RangeTooltip} cursor={{ fill: "rgba(241,238,230,0.05)" }} />
            <Bar dataKey="base" stackId="range" fill="transparent" isAnimationActive={false} />
            <Bar dataKey="range" stackId="range" radius={[4, 4, 4, 4]} isAnimationActive={false}>
              {rows.map((row) => (
                <Cell key={row.date} fill={row.observed ? CYAN_CHART : EMBER} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      ) : null}
    </div>
  );
}
