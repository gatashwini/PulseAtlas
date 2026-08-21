"use client";

import Link from "next/link";
import { useState } from "react";
import { AccountabilityCard } from "@/components/AccountabilityCard";
import { ActionPlanCard } from "@/components/ActionPlanCard";
import { ChatPanel } from "@/components/ChatPanel";
import { CityDuel } from "@/components/CityDuel";
import { DestinationsPanel } from "@/components/DestinationsPanel";
import { FilterBar } from "@/components/FilterBar";
import { ForecastChart } from "@/components/ForecastChart";
import { HumidityGauge } from "@/components/HumidityGauge";
import { LocationMap } from "@/components/LocationMap";
import { LocationPicker } from "@/components/LocationPicker";
import { OscillationWatchCard } from "@/components/OscillationWatchCard";
import { SunArc } from "@/components/SunArc";
import { TempAnomalyReadout } from "@/components/TempAnomalyReadout";
import { UvIndexGauge } from "@/components/UvIndexGauge";
import { WeeklyRangeChart } from "@/components/WeeklyRangeChart";
import { WindCompass } from "@/components/WindCompass";
import { QUICK_PICKS } from "@/lib/mockData";
import type { GeoLocation, Persona } from "@/lib/types";

const MAX_RECENT = 3;

// Name+country, not lat/lon -- see the matching comment in LocationMap.tsx.
// A geocoding search result and a hardcoded quick-pick/world-city entry for
// the same place rarely share the exact same float coordinates.
function sameLocation(a: GeoLocation, b: GeoLocation) {
  return a.name.trim().toLowerCase() === b.name.trim().toLowerCase() && a.country.trim().toLowerCase() === b.country.trim().toLowerCase();
}

export default function Home() {
  const [persona, setPersona] = useState<Persona>("General public");
  const [location, setLocation] = useState<GeoLocation>(QUICK_PICKS[0]);
  const [recent, setRecent] = useState<GeoLocation[]>(QUICK_PICKS.slice(1));
  const [compareMode, setCompareMode] = useState(false);
  const [compareLocation, setCompareLocation] = useState<GeoLocation>(QUICK_PICKS[1]);

  function handleLocationChange(next: GeoLocation) {
    if (sameLocation(next, location)) return;
    setRecent((prev) => {
      const merged = [location, ...prev].filter((loc) => !sameLocation(loc, next));
      const deduped: GeoLocation[] = [];
      for (const loc of merged) {
        if (!deduped.some((d) => sameLocation(d, loc))) deduped.push(loc);
      }
      return deduped.slice(0, MAX_RECENT);
    });
    setLocation(next);
  }

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-8">
      <header className="flex items-start justify-between">
        <div>
          <h1 className="font-heading text-2xl font-semibold">PulseAtlas</h1>
          <p className="text-sm text-muted">
            Personal risk assessment and action plan, grounded in ECMWF/Copernicus data.
          </p>
        </div>
        <Link href="/compare" className="font-mono text-xs text-cyan underline underline-offset-2">
          Compare pipelines &rarr;
        </Link>
      </header>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <FilterBar persona={persona} onPersonaChange={setPersona} />
        <div className="flex w-full flex-col gap-2 lg:max-w-md">
          <LocationPicker location={location} onLocationChange={handleLocationChange} />
          <button
            type="button"
            onClick={() => setCompareMode((v) => !v)}
            aria-pressed={compareMode}
            className={`self-start rounded-full border px-3 py-1 text-xs transition-colors ${
              compareMode
                ? "border-cyan bg-cyan/15 text-cyan"
                : "border-border text-parchment/70 hover:border-cyan/40 hover:text-parchment"
            }`}
          >
            Compare cities
          </button>
        </div>
      </div>

      {compareMode ? (
        <CityDuel
          locationA={location}
          locationB={compareLocation}
          onChangeA={handleLocationChange}
          onChangeB={setCompareLocation}
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <TempAnomalyReadout location={location} />
          <OscillationWatchCard />
        </div>
      )}

      <LocationMap current={location} recent={recent} onSelectLocation={handleLocationChange} />

      {compareMode ? null : <ForecastChart location={location} />}

      {compareMode ? null : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <UvIndexGauge location={location} />
          <HumidityGauge location={location} />
          <WindCompass location={location} />
        </div>
      )}

      {compareMode ? null : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <SunArc location={location} />
          <WeeklyRangeChart location={location} />
        </div>
      )}

      <DestinationsPanel onSelectLocation={handleLocationChange} />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <ActionPlanCard persona={persona} cityName={location.name} />
        <ChatPanel persona={persona} cityName={location.name} />
      </div>

      <AccountabilityCard />
    </div>
  );
}
