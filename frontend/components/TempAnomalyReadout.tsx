"use client";

import { useEffect, useState } from "react";
import { getClimatologyForLocation } from "@/lib/mockData";
import { fetchLocationWeather } from "@/lib/weatherClient";
import { WeatherMood } from "@/components/WeatherMood";
import type { GeoLocation } from "@/lib/types";

interface TempAnomalyReadoutProps {
  location: GeoLocation;
}

export function TempAnomalyReadout({ location }: TempAnomalyReadoutProps) {
  const [currentC, setCurrentC] = useState<number | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setCurrentC(null);
    setError(false);
    fetchLocationWeather(location)
      .then((w) => {
        if (!cancelled) setCurrentC(w.currentC);
      })
      .catch(() => {
        if (!cancelled) setError(true);
      });
    return () => {
      cancelled = true;
    };
  }, [location]);

  const { normalC, heatwaveThresholdC } = getClimatologyForLocation(location);

  return (
    <div className="isobar-field relative overflow-hidden rounded-xl border border-border bg-slate p-6">
      <p className="font-mono text-xs uppercase tracking-wider text-muted">
        {location.name} &middot; temperature anomaly
      </p>

      {error ? <p className="mt-2 text-sm text-ember">Couldn&apos;t reach Open-Meteo.</p> : null}

      {!error && currentC === null ? <p className="mt-2 font-mono text-sm text-muted">Loading&hellip;</p> : null}

      {!error && currentC !== null ? (
        (() => {
          const anomalyC = Math.round((currentC - normalC) * 10) / 10;
          const isHot = anomalyC > 0;
          const deltaColor = isHot ? "text-ember" : "text-cyan";
          const sign = anomalyC > 0 ? "+" : "";
          return (
            <>
              <div className="mt-2 flex items-baseline gap-3">
                <span className={`font-heading text-6xl font-semibold ${deltaColor}`}>
                  {sign}
                  {anomalyC}&deg;C
                </span>
                <span className="text-sm text-muted">vs. seasonal normal ({normalC}&deg;C)</span>
              </div>
              <WeatherMood location={location} currentC={currentC} />
              <p className="mt-3 text-sm text-parchment/80">
                Currently observed: <span className="font-mono">{Math.round(currentC * 10) / 10}&deg;C</span>
                {isHot && currentC >= heatwaveThresholdC ? (
                  <span className="ml-2 rounded-full border border-ember/40 bg-ember/10 px-2 py-0.5 text-xs text-ember">
                    Heatwave threshold crossed
                  </span>
                ) : null}
              </p>
            </>
          );
        })()
      ) : null}
    </div>
  );
}
