"use client";

import { useEffect, useState } from "react";
import { GaugeBar, GaugeBarSkeleton } from "@/components/GaugeBar";
import { fetchLocationWeather, todayIndex, type LocationWeather } from "@/lib/weatherClient";
import type { GeoLocation } from "@/lib/types";

const MAX_UV = 12;
const SEGMENTS = [
  { upTo: 3, color: "var(--cyan)" },
  { upTo: 6, color: "var(--amber)" },
  { upTo: MAX_UV, color: "var(--ember)" },
];

function uvCategory(uv: number): { label: string; color: string } {
  if (uv < 3) return { label: "Low", color: "var(--cyan)" };
  if (uv < 6) return { label: "Moderate", color: "var(--amber)" };
  return { label: "High", color: "var(--ember)" };
}

export function UvIndexGauge({ location }: { location: GeoLocation }) {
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

  if (!weather) return <GaugeBarSkeleton title="UV index" />;

  const uv = weather.dailyUvIndexMax[todayIndex(weather)] ?? 0;
  const { label, color } = uvCategory(uv);

  return (
    <GaugeBar
      title="UV index"
      valueLabel={uv.toFixed(1)}
      value={uv}
      max={MAX_UV}
      segments={SEGMENTS}
      categoryLabel={label}
      categoryColor={color}
    />
  );
}
