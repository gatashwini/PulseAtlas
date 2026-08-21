"use client";

import { useEffect, useState } from "react";
import { fetchLocationWeather, todayIndex, type LocationWeather } from "@/lib/weatherClient";
import type { GeoLocation } from "@/lib/types";

function minutesSinceMidnight(iso: string): number {
  const timePart = iso.split("T")[1] ?? "00:00";
  const [h, m] = timePart.split(":").map(Number);
  return h * 60 + m;
}

function formatClock(iso: string): string {
  const timePart = iso.split("T")[1] ?? "00:00";
  const [hStr, mStr] = timePart.split(":");
  const h = Number(hStr);
  const suffix = h >= 12 ? "PM" : "AM";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${mStr} ${suffix}`;
}

const WIDTH = 220;
const HEIGHT = 100;
const CX = WIDTH / 2;
const BASELINE = 78;
const RX = 96;
const RY = 56;

export function SunArc({ location }: { location: GeoLocation }) {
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
      <div className="rounded-xl border border-border bg-slate p-6">
        <h2 className="font-heading text-lg font-semibold">Sun position</h2>
        <p className="mt-2 text-sm text-muted">Loading&hellip;</p>
      </div>
    );
  }

  const idx = todayIndex(weather);
  const sunrise = weather.dailySunrise[idx];
  const sunset = weather.dailySunset[idx];
  const sunriseMin = minutesSinceMidnight(sunrise);
  const sunsetMin = minutesSinceMidnight(sunset);
  const nowMin = minutesSinceMidnight(weather.currentTimeLocal);
  const isDaytime = nowMin >= sunriseMin && nowMin <= sunsetMin;
  const progress = Math.min(1, Math.max(0, (nowMin - sunriseMin) / (sunsetMin - sunriseMin)));

  const theta = progress * Math.PI;
  const sunX = CX - RX * Math.cos(theta);
  const sunY = BASELINE - RY * Math.sin(theta);

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <h2 className="font-heading text-lg font-semibold">Sun position</h2>
      <p className="text-sm text-muted">{location.name}</p>
      <svg width="100%" height="120" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="mt-2" aria-hidden>
        <line x1="6" y1={BASELINE} x2={WIDTH - 6} y2={BASELINE} stroke="var(--border-hairline)" strokeWidth="1" />
        <path
          d={`M ${CX - RX} ${BASELINE} A ${RX} ${RY} 0 0 1 ${CX + RX} ${BASELINE}`}
          fill="none"
          stroke="var(--border-hairline)"
          strokeWidth="1.5"
          strokeDasharray="3 4"
        />
        <circle cx={sunX} cy={sunY} r="6" fill={isDaytime ? "var(--amber)" : "var(--muted)"} />
        <text x={CX - RX} y={BASELINE + 16} textAnchor="start" fontSize="10" fill="var(--muted)">
          {formatClock(sunrise)}
        </text>
        <text x={CX + RX} y={BASELINE + 16} textAnchor="end" fontSize="10" fill="var(--muted)">
          {formatClock(sunset)}
        </text>
      </svg>
      <p className="text-center text-xs text-muted">
        {isDaytime ? "Sun is up" : "Sun is down"} &middot; sunrise {formatClock(sunrise)}, sunset {formatClock(sunset)}
      </p>
    </div>
  );
}
