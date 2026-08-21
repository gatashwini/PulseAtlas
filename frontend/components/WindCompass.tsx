"use client";

import { useEffect, useState } from "react";
import { fetchLocationWeather, type LocationWeather } from "@/lib/weatherClient";
import type { GeoLocation } from "@/lib/types";

const COMPASS_POINTS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];

function compassPoint(deg: number): string {
  const idx = Math.round(deg / 22.5) % 16;
  return COMPASS_POINTS[idx];
}

export function WindCompass({ location }: { location: GeoLocation }) {
  const [weather, setWeather] = useState<LocationWeather | null>(null);

  useEffect(() => {
    let cancelled = false;
    setWeather(null);
    fetchLocationWeather(location).then((w) => {
      if (!cancelled) setWeather(w);
    });
    return () => {
      cancelled = true;
    };
  }, [location]);

  if (!weather) {
    return (
      <div className="rounded-lg border border-border bg-slate-raised/40 p-3">
        <p className="font-mono text-[11px] uppercase tracking-wider text-muted">Wind</p>
        <p className="mt-2 text-sm text-muted">Loading&hellip;</p>
      </div>
    );
  }

  const { windSpeedKmh, windDirectionDeg } = weather;
  // Meteorological data gives the direction the wind blows FROM; the arrow is
  // drawn pointing where it blows TO (rotate 180) since that's the reading
  // most consumer weather UIs use -- the "from" label stays unambiguous.
  const arrowRotation = windDirectionDeg + 180;
  const point = compassPoint(windDirectionDeg);
  const strokeWidth = 2 + Math.min(2, windSpeedKmh / 25);

  return (
    <div className="rounded-lg border border-border bg-slate-raised/40 p-3">
      <p className="font-mono text-[11px] uppercase tracking-wider text-muted">Wind</p>
      <div className="mt-1 flex items-center gap-3">
        <svg width="56" height="56" viewBox="0 0 56 56" aria-hidden>
          <circle cx="28" cy="28" r="24" fill="none" stroke="var(--border-hairline)" strokeWidth="1" />
          <text x="28" y="8" textAnchor="middle" fontSize="7" fill="var(--muted)">N</text>
          <text x="50" y="31" textAnchor="middle" fontSize="7" fill="var(--muted)">E</text>
          <text x="28" y="53" textAnchor="middle" fontSize="7" fill="var(--muted)">S</text>
          <text x="6" y="31" textAnchor="middle" fontSize="7" fill="var(--muted)">W</text>
          <g transform={`rotate(${arrowRotation} 28 28)`}>
            <line x1="28" y1="28" x2="28" y2="10" stroke="var(--cyan)" strokeWidth={strokeWidth} strokeLinecap="round" />
            <path d="M 28 6 L 24 14 L 32 14 Z" fill="var(--cyan)" />
          </g>
          <circle cx="28" cy="28" r="2.5" fill="var(--cyan)" />
        </svg>
        <div>
          <p className="font-heading text-xl font-semibold text-parchment">
            {Math.round(windSpeedKmh)}
            <span className="text-sm font-normal text-muted"> km/h</span>
          </p>
          <p className="text-xs text-muted">from {point}</p>
        </div>
      </div>
    </div>
  );
}
