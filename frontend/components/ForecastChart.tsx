"use client";

import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getClimatologyForLocation } from "@/lib/mockData";
import { fetchLocationWeather, isObservedDate, type LocationWeather } from "@/lib/weatherClient";
import type { GeoLocation } from "@/lib/types";

interface ForecastChartProps {
  location: GeoLocation;
  /** Slice to just the last N days (e.g. 10 for the city-duel compare view). Default: full 19-day series. */
  days?: number;
  /** Externally-fixed Y domain -- pass this when comparing two charts so they share one honest scale. */
  yDomain?: [number, number];
}

const CYAN_CHART = "#109fb8";
const EMBER = "#e8623c";
const GRID = "#2c3a5c";
const AXIS_INK = "#8b93a6";

function buildBridgedRows(weather: LocationWeather, days?: number) {
  let dates = weather.dailyDates;
  let values = weather.dailyMaxC;
  if (days) {
    dates = dates.slice(-days);
    values = values.slice(-days);
  }
  const lastObservedIdx = dates.map(isObservedDate).lastIndexOf(true);
  return dates.map((date, i) => {
    const observed = isObservedDate(date);
    return {
      date,
      label: new Date(date).toLocaleDateString(undefined, { month: "short", day: "numeric" }),
      observed: observed ? values[i] : undefined,
      forecast: !observed || i === lastObservedIdx ? values[i] : undefined,
    };
  });
}

interface ChartTooltipPayloadEntry {
  dataKey?: unknown;
  value?: unknown;
}

interface ChartTooltipProps {
  active?: boolean;
  label?: string | number;
  payload?: readonly ChartTooltipPayloadEntry[];
}

function ChartTooltip({ active, payload, label }: ChartTooltipProps) {
  if (!active || !payload || payload.length === 0) return null;
  return (
    <div className="rounded-md border border-border bg-slate-raised px-3 py-2 text-sm shadow-lg">
      <p className="mb-1 font-mono text-xs text-muted">{label}</p>
      {payload
        .filter((p) => p.value !== undefined && p.value !== null)
        .map((p) => (
          <div key={String(p.dataKey)} className="flex items-center gap-2">
            <span
              className="inline-block h-[2px] w-3"
              style={{ backgroundColor: p.dataKey === "observed" ? CYAN_CHART : EMBER }}
            />
            <span className="font-mono font-semibold text-parchment">{String(p.value)}&deg;C</span>
            <span className="text-muted">{p.dataKey === "observed" ? "observed" : "forecast"}</span>
          </div>
        ))}
    </div>
  );
}

export function ForecastChart({ location, days, yDomain }: ForecastChartProps) {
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

  const { heatwaveThresholdC } = getClimatologyForLocation(location);
  const title = days ? `${days}-day trend` : "14-day observed + 5-day forecast";

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-heading text-lg font-semibold">{title}</h2>
          <p className="text-sm text-muted">{location.name} surface temperature</p>
        </div>
        {/* legend: line-keys, not boxes */}
        <div className="flex items-center gap-4 text-xs text-muted">
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-[2px] w-4" style={{ backgroundColor: CYAN_CHART }} />
            Observed
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-[2px] w-4" style={{ backgroundColor: EMBER }} />
            Forecast
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-0 w-4 border-t-2 border-dashed" style={{ borderColor: EMBER }} />
            Heatwave threshold
          </span>
        </div>
      </div>

      {error ? <p className="text-sm text-ember">Couldn&apos;t reach Open-Meteo.</p> : null}
      {!error && !weather ? <p className="font-mono text-sm text-muted">Loading&hellip;</p> : null}

      {!error && weather ? (
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={buildBridgedRows(weather, days)} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid stroke={GRID} strokeDasharray="0" vertical={false} />
            <XAxis
              dataKey="label"
              tick={{ fill: AXIS_INK, fontSize: 12 }}
              axisLine={{ stroke: GRID }}
              tickLine={false}
              interval={days && days <= 10 ? 1 : 2}
            />
            <YAxis
              tick={{ fill: AXIS_INK, fontSize: 12 }}
              axisLine={false}
              tickLine={false}
              width={48}
              unit="°"
              domain={yDomain ?? ["dataMin - 2", "dataMax + 2"]}
            />
            <ReferenceLine y={heatwaveThresholdC} stroke={EMBER} strokeDasharray="4 4" strokeOpacity={0.6} />
            <Tooltip content={ChartTooltip} cursor={{ stroke: AXIS_INK, strokeWidth: 1 }} />
            <Line
              dataKey="observed"
              stroke={CYAN_CHART}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, strokeWidth: 2, stroke: "#1b2740" }}
              connectNulls
              isAnimationActive={false}
            />
            <Line
              dataKey="forecast"
              stroke={EMBER}
              strokeWidth={2}
              strokeDasharray="5 3"
              dot={false}
              activeDot={{ r: 4, strokeWidth: 2, stroke: "#1b2740" }}
              connectNulls
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      ) : null}
    </div>
  );
}
