"use client";

import { useEffect, useState } from "react";
import { ForecastChart } from "@/components/ForecastChart";
import { LocationPicker } from "@/components/LocationPicker";
import { TempAnomalyReadout } from "@/components/TempAnomalyReadout";
import { categorizeHeatStress, getClimatologyForLocation, getOscillationRiskSummary } from "@/lib/mockData";
import { fetchLocationWeather } from "@/lib/weatherClient";
import type { GeoLocation } from "@/lib/types";

interface CityDuelProps {
  locationA: GeoLocation;
  locationB: GeoLocation;
  onChangeA: (loc: GeoLocation) => void;
  onChangeB: (loc: GeoLocation) => void;
}

const COMPARE_DAYS = 10;

function RiskSummary({ location }: { location: GeoLocation }) {
  const [currentC, setCurrentC] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    setCurrentC(null);
    fetchLocationWeather(location).then((w) => {
      if (!cancelled) setCurrentC(w.currentC);
    });
    return () => {
      cancelled = true;
    };
  }, [location]);

  if (currentC === null) return <p className="text-sm text-muted">Loading&hellip;</p>;

  const { normalC, heatwaveThresholdC } = getClimatologyForLocation(location);
  const { label } = categorizeHeatStress(currentC, normalC, heatwaveThresholdC);
  return <p className="text-sm text-parchment/80">{getOscillationRiskSummary(label)}</p>;
}

export function CityDuel({ locationA, locationB, onChangeA, onChangeB }: CityDuelProps) {
  const [domain, setDomain] = useState<[number, number] | null>(null);

  useEffect(() => {
    let cancelled = false;
    setDomain(null);
    Promise.all([fetchLocationWeather(locationA), fetchLocationWeather(locationB)])
      .then(([wa, wb]) => {
        if (cancelled) return;
        const values = [...wa.dailyMaxC.slice(-COMPARE_DAYS), ...wb.dailyMaxC.slice(-COMPARE_DAYS)];
        const min = Math.min(...values);
        const max = Math.max(...values);
        setDomain([Math.floor(min - 2), Math.ceil(max + 2)]);
      })
      .catch(() => {
        if (!cancelled) setDomain(null);
      });
    return () => {
      cancelled = true;
    };
  }, [locationA, locationB]);

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <div className="mb-4">
        <h2 className="font-heading text-lg font-semibold">City duel</h2>
        <p className="text-sm text-muted">Side by side, same temperature scale for an honest comparison</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="flex flex-col gap-4">
          <LocationPicker location={locationA} onLocationChange={onChangeA} />
          <TempAnomalyReadout location={locationA} />
          <RiskSummary location={locationA} />
          {domain ? <ForecastChart location={locationA} days={COMPARE_DAYS} yDomain={domain} /> : null}
        </div>
        <div className="flex flex-col gap-4">
          <LocationPicker location={locationB} onLocationChange={onChangeB} />
          <TempAnomalyReadout location={locationB} />
          <RiskSummary location={locationB} />
          {domain ? <ForecastChart location={locationB} days={COMPARE_DAYS} yDomain={domain} /> : null}
        </div>
      </div>
    </div>
  );
}
