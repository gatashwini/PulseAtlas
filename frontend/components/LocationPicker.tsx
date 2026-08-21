"use client";

import { useEffect, useRef, useState } from "react";
import { searchLocations, type GeocodeResult } from "@/lib/geocoding";
import { QUICK_PICKS } from "@/lib/mockData";
import type { GeoLocation } from "@/lib/types";

interface LocationPickerProps {
  location: GeoLocation;
  onLocationChange: (loc: GeoLocation) => void;
}

export function LocationPicker({ location, onLocationChange }: LocationPickerProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<GeocodeResult[]>([]);
  const [open, setOpen] = useState(false);
  const [searching, setSearching] = useState(false);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    const q = query.trim();
    if (q.length < 2) {
      setResults([]);
      return;
    }
    debounceRef.current = setTimeout(async () => {
      setSearching(true);
      try {
        const found = await searchLocations(q);
        setResults(found);
        setOpen(true);
        setError(null);
      } catch {
        setError("Couldn't reach the geocoding service.");
      } finally {
        setSearching(false);
      }
    }, 350);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [query]);

  function pick(loc: GeoLocation) {
    onLocationChange(loc);
    setQuery("");
    setResults([]);
    setOpen(false);
  }

  function useMyLocation() {
    if (!("geolocation" in navigator)) {
      setError("Geolocation isn't available in this browser.");
      return;
    }
    setLocating(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        pick({ name: "My location", country: "", lat: pos.coords.latitude, lon: pos.coords.longitude });
        setLocating(false);
      },
      () => {
        setError("Couldn't get your location -- check your browser's location permission.");
        setLocating(false);
      },
      { timeout: 10000 }
    );
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-2">
        <div className="relative flex-1">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onFocus={() => results.length > 0 && setOpen(true)}
            onBlur={() => setTimeout(() => setOpen(false), 150)}
            placeholder={`Search any city (current: ${location.name})`}
            className="w-full rounded-md border border-border bg-slate px-3 py-1.5 text-sm text-parchment placeholder:text-muted focus:border-cyan focus:outline-none"
          />
          {open && (results.length > 0 || searching) ? (
            <ul className="absolute z-20 mt-1 w-full overflow-hidden rounded-md border border-border bg-slate-raised shadow-lg">
              {searching ? <li className="px-3 py-2 text-xs text-muted">Searching&hellip;</li> : null}
              {results.map((r, i) => (
                <li key={`${r.name}-${r.lat}-${r.lon}-${i}`}>
                  <button
                    type="button"
                    onMouseDown={(e) => e.preventDefault()}
                    onClick={() => pick(r)}
                    className="block w-full px-3 py-2 text-left text-sm text-parchment hover:bg-cyan/10"
                  >
                    {r.name}
                    <span className="ml-1 text-xs text-muted">{[r.admin1, r.country].filter(Boolean).join(", ")}</span>
                  </button>
                </li>
              ))}
            </ul>
          ) : null}
        </div>
        <button
          type="button"
          onClick={useMyLocation}
          disabled={locating}
          className="whitespace-nowrap rounded-md border border-border px-3 py-1.5 text-sm text-parchment/80 transition-colors hover:border-cyan/40 hover:text-parchment disabled:cursor-not-allowed disabled:opacity-50"
        >
          {locating ? "Locating…" : "Use my location"}
        </button>
      </div>

      {error ? <p className="text-xs text-ember">{error}</p> : null}

      <div className="flex flex-wrap items-center gap-1.5">
        <span className="font-mono text-[10px] uppercase tracking-wider text-muted">Quick picks</span>
        {QUICK_PICKS.map((c) => (
          <button
            key={c.name}
            type="button"
            onClick={() => pick(c)}
            aria-pressed={location.name === c.name}
            className={`rounded-full border px-2.5 py-1 text-xs transition-colors ${
              location.name === c.name
                ? "border-cyan bg-cyan/15 text-cyan"
                : "border-border text-parchment/70 hover:border-cyan/40 hover:text-parchment"
            }`}
          >
            {c.name}
          </button>
        ))}
      </div>
    </div>
  );
}
