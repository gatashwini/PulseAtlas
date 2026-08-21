"use client";

import { useEffect, useState } from "react";
import { Sparkline } from "@/components/Sparkline";
import { TOURIST_DESTINATIONS } from "@/lib/destinations";
import { categorizeHeatStress, getClimatologyForLocation } from "@/lib/mockData";
import { fetchBatchForecast, type DestinationWeather } from "@/lib/openMeteo";
import type { GeoLocation, HeatStressCategory } from "@/lib/types";

interface DestinationsPanelProps {
  onSelectLocation: (loc: GeoLocation) => void;
}

const CATEGORY_COLOR: Record<HeatStressCategory, string> = {
  calm: "#5ec8d8",
  elevated: "#f2a93c",
  intense: "#e8623c",
};

const CATEGORY_CLASS: Record<HeatStressCategory, string> = {
  calm: "text-cyan",
  elevated: "text-amber",
  intense: "text-ember",
};

export function DestinationsPanel({ onSelectLocation }: DestinationsPanelProps) {
  const [weather, setWeather] = useState<DestinationWeather[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchBatchForecast(TOURIST_DESTINATIONS, 10)
      .then((result) => {
        if (!cancelled) setWeather(result);
      })
      .catch(() => {
        if (!cancelled) setError("Couldn't reach Open-Meteo.");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <div className="mb-4">
        <h2 className="font-heading text-lg font-semibold">Famous destinations</h2>
        <p className="text-sm text-muted">Live conditions, one batched request for all {TOURIST_DESTINATIONS.length}</p>
      </div>

      {error ? <p className="text-sm text-ember">{error}</p> : null}
      {!weather && !error ? <p className="font-mono text-sm text-muted">Loading destinations&hellip;</p> : null}

      {weather ? (
        <div className="flex gap-4 overflow-x-auto pb-2">
          {TOURIST_DESTINATIONS.map((dest, i) => {
            const w = weather[i];
            if (!w || Number.isNaN(w.currentC)) return null;
            const { normalC, heatwaveThresholdC } = getClimatologyForLocation(dest);
            const { category, label } = categorizeHeatStress(w.currentC, normalC, heatwaveThresholdC);
            const color = CATEGORY_COLOR[category];

            return (
              <button
                key={dest.name}
                type="button"
                onClick={() => onSelectLocation(dest)}
                className="flex w-40 shrink-0 flex-col gap-2 rounded-lg border border-border bg-slate-raised p-4 text-left transition-colors hover:border-cyan/40"
              >
                <div>
                  <p className="font-heading text-sm font-semibold text-parchment">{dest.name}</p>
                  <p className="font-mono text-[10px] uppercase tracking-wider text-muted">{dest.country}</p>
                </div>
                <p className="font-heading text-2xl font-semibold text-parchment">{Math.round(w.currentC)}&deg;C</p>
                <Sparkline values={w.dailyMaxC} color={color} width={128} height={28} />
                <p className={`text-xs font-medium ${CATEGORY_CLASS[category]}`}>{label}</p>
              </button>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
