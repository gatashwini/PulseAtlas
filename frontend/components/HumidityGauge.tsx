"use client";

import { useEffect, useState } from "react";
import { GaugeBar, GaugeBarSkeleton } from "@/components/GaugeBar";
import { fetchLocationWeather, type LocationWeather } from "@/lib/weatherClient";
import type { GeoLocation } from "@/lib/types";

const SEGMENTS = [
  { upTo: 30, color: "var(--amber)" }, // dry
  { upTo: 65, color: "var(--cyan)" }, // comfortable
  { upTo: 85, color: "var(--amber)" }, // humid
  { upTo: 100, color: "var(--ember)" }, // very humid
];

function humidityCategory(pct: number): { label: string; color: string } {
  if (pct < 30) return { label: "Dry", color: "var(--amber)" };
  if (pct < 65) return { label: "Comfortable", color: "var(--cyan)" };
  if (pct < 85) return { label: "Humid", color: "var(--amber)" };
  return { label: "Very humid", color: "var(--ember)" };
}

export function HumidityGauge({ location }: { location: GeoLocation }) {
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

  if (!weather) return <GaugeBarSkeleton title="Humidity" />;

  const { label, color } = humidityCategory(weather.humidityPct);

  return (
    <GaugeBar
      title="Humidity"
      valueLabel={`${Math.round(weather.humidityPct)}%`}
      value={weather.humidityPct}
      max={100}
      segments={SEGMENTS}
      categoryLabel={label}
      categoryColor={color}
    />
  );
}
