"use client";

import "leaflet/dist/leaflet.css";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Map as LeafletMap, LayerGroup } from "leaflet";
import { getClimatologyForLocation, MAJOR_WORLD_CITIES } from "@/lib/mockData";
import { fetchBatchForecast } from "@/lib/openMeteo";
import type { GeoLocation } from "@/lib/types";

interface LocationMapProps {
  current: GeoLocation;
  recent: GeoLocation[]; // excludes current
  onSelectLocation: (loc: GeoLocation) => void;
}

const TILE_URL = "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png";
const TILE_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors ' +
  '&copy; <a href="https://carto.com/attributions">CARTO</a>';

// The visible dot stays small (map stays legible with 40+ pins), but it sits
// centered inside a much bigger invisible box -- Leaflet's clickable/hover
// area is the full divIcon size, not just the visible dot, so this makes the
// pins far more forgiving to click without changing how the map looks.
const PRIMARY_ICON_HTML =
  '<span style="display:flex;align-items:center;justify-content:center;width:32px;height:32px;">' +
  '<span style="display:block;width:14px;height:14px;border-radius:9999px;background:#e8623c;' +
  'border:2px solid #f1eee6;box-shadow:0 0 0 4px rgba(232,98,60,0.25);"></span></span>';

const SECONDARY_ICON_HTML =
  '<span style="display:flex;align-items:center;justify-content:center;width:26px;height:26px;">' +
  '<span style="display:block;width:9px;height:9px;border-radius:9999px;background:#5ec8d8;' +
  'border:1.5px solid #1b2740;opacity:0.7;"></span></span>';

// Compare by name+country, not lat/lon -- a live geocoding search result and
// our hardcoded MAJOR_WORLD_CITIES entry for the same city rarely share the
// exact same float (e.g. search returns 19.07283,72.88261 for Mumbai vs our
// hardcoded 19.076,72.8777), so an exact-coordinate check let the same city
// render as two separate, nearly-overlapping markers.
function sameLocation(a: GeoLocation, b: GeoLocation): boolean {
  return a.name.trim().toLowerCase() === b.name.trim().toLowerCase() && a.country.trim().toLowerCase() === b.country.trim().toLowerCase();
}

// The always-shown world-cities set plus whatever the user has personally
// visited, deduped against each other and against the current pin.
function buildSecondaryPins(current: GeoLocation, recent: GeoLocation[]): GeoLocation[] {
  const combined = [...recent, ...MAJOR_WORLD_CITIES];
  const result: GeoLocation[] = [];
  for (const loc of combined) {
    if (sameLocation(loc, current)) continue;
    if (result.some((r) => sameLocation(r, loc))) continue;
    result.push(loc);
  }
  return result;
}

function escapeHtml(text: string): string {
  return text.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
}

function popupHtml(loc: GeoLocation, currentC: number): string {
  const { normalC } = getClimatologyForLocation(loc);
  const anomalyC = Math.round((currentC - normalC) * 10) / 10;
  const sign = anomalyC > 0 ? "+" : "";
  const color = anomalyC > 0 ? "var(--ember)" : "var(--cyan)";
  return (
    `<p class="pulse-popup-label">${escapeHtml(loc.name)}</p>` +
    `<p class="pulse-popup-value" style="color:${color}">${sign}${anomalyC}&deg;C</p>` +
    `<p class="pulse-popup-sub">vs. seasonal normal</p>` +
    `<button type="button" class="pulse-popup-select" ` +
    `data-name="${escapeHtml(loc.name)}" data-country="${escapeHtml(loc.country)}" ` +
    `data-lat="${loc.lat}" data-lon="${loc.lon}">View this city &rarr;</button>`
  );
}

interface MapCanvasProps {
  current: GeoLocation;
  secondary: GeoLocation[];
  heightClassName: string;
  onSelect: (loc: GeoLocation) => void;
}

function MapCanvas({ current, secondary, heightClassName, onSelect }: MapCanvasProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<LeafletMap | null>(null);
  const layerRef = useRef<LayerGroup | null>(null);
  const resizeObserverRef = useRef<ResizeObserver | null>(null);
  // Popup content is raw HTML (not React), so its button click isn't wired
  // through React's synthetic events -- bind it once via Leaflet's own
  // 'popupopen' delegation and read the latest onSelect through a ref, so a
  // changing callback identity across renders never leaves a stale listener.
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;

  useEffect(() => {
    let cancelled = false;

    import("leaflet").then((L) => {
      if (cancelled || !containerRef.current) return;

      if (!mapRef.current) {
        mapRef.current = L.map(containerRef.current, { zoomControl: true });
        mapRef.current.zoomControl.setPosition("bottomright");
        L.tileLayer(TILE_URL, { attribution: TILE_ATTRIBUTION, maxZoom: 20, detectRetina: true }).addTo(
          mapRef.current
        );
        layerRef.current = L.layerGroup().addTo(mapRef.current);

        mapRef.current.on("popupopen", (e) => {
          const btn = e.popup.getElement()?.querySelector<HTMLButtonElement>(".pulse-popup-select");
          if (!btn) return;
          btn.onclick = () => {
            const { name, country, lat, lon } = btn.dataset;
            if (!name || !lat || !lon) return;
            onSelectRef.current({ name, country: country ?? "", lat: Number(lat), lon: Number(lon) });
            mapRef.current?.closePopup();
          };
        });

        // A single requestAnimationFrame isn't always enough to catch the
        // container's final size -- inside the expand-to-fullscreen modal
        // (and now with a taller page below it), layout can still be
        // settling a frame or two later, which previously left Leaflet's
        // internal canvas baked in at a stale, smaller size than its DOM
        // container. A ResizeObserver re-measures on every actual size
        // change instead of guessing a frame count, so it self-corrects
        // regardless of how long layout takes to settle.
        resizeObserverRef.current = new ResizeObserver(() => {
          mapRef.current?.invalidateSize();
        });
        resizeObserverRef.current.observe(containerRef.current);
      }

      const map = mapRef.current;
      const layer = layerRef.current!;
      layer.clearLayers();

      const primaryIcon = L.divIcon({ className: "", html: PRIMARY_ICON_HTML, iconSize: [32, 32], iconAnchor: [16, 16] });
      const secondaryIcon = L.divIcon({ className: "", html: SECONDARY_ICON_HTML, iconSize: [26, 26], iconAnchor: [13, 13] });
      const popupOptions = { autoPan: true, autoPanPadding: [24, 24] as [number, number] };

      // One batched request for every pin's real current temp -- not 40
      // separate calls. Popups render once this resolves; the map/tiles are
      // already visible in the meantime.
      const allLocations = [current, ...secondary];
      fetchBatchForecast(allLocations)
        .then((weatherList) => {
          if (cancelled) return;
          allLocations.forEach((loc, i) => {
            const currentC = weatherList[i]?.currentC;
            if (currentC === undefined || Number.isNaN(currentC)) return;
            const icon = i === 0 ? primaryIcon : secondaryIcon;
            L.marker([loc.lat, loc.lon], { icon }).addTo(layer).bindPopup(popupHtml(loc, currentC), popupOptions);
          });
        })
        .catch(() => {
          // Leave the map usable (tiles + pan/zoom) even if the batch weather
          // fetch fails -- just without popup temps this time.
        });

      // Critical ordering: invalidateSize() BEFORE fitBounds/setView, not after.
      // fitBounds computes its zoom/center against Leaflet's cached container
      // size, so it must run after at least one re-measure -- the
      // ResizeObserver above keeps that measure correct on an ongoing basis,
      // this is just the initial kick so the first fitBounds isn't racing it.
      requestAnimationFrame(() => {
        if (cancelled) return;
        map.invalidateSize();
        // With ~35 world cities always in the pin set, bounds settle near a
        // global view most of the time -- that's the point (a world map with
        // the current city highlighted), not a tight zoom into just it.
        const bounds = L.latLngBounds([current, ...secondary].map((loc): [number, number] => [loc.lat, loc.lon]));
        map.fitBounds(bounds.pad(0.12), { maxZoom: 6 });
      });
    });

    return () => {
      cancelled = true;
    };
  }, [current, secondary]);

  useEffect(
    () => () => {
      resizeObserverRef.current?.disconnect();
      resizeObserverRef.current = null;
      mapRef.current?.remove();
      mapRef.current = null;
    },
    []
  );

  return (
    <div className="location-map h-full w-full overflow-hidden rounded-lg">
      <div ref={containerRef} className={`w-full ${heightClassName}`} />
    </div>
  );
}

function ExpandIcon() {
  return (
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M8 3H5a2 2 0 0 0-2 2v3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M3 16v3a2 2 0 0 0 2 2h3" />
    </svg>
  );
}

function CloseIcon() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M18 6 6 18M6 6l12 12" />
    </svg>
  );
}

export function LocationMap({ current, recent, onSelectLocation }: LocationMapProps) {
  const [expanded, setExpanded] = useState(false);
  const secondary = useMemo(() => buildSecondaryPins(current, recent), [current, recent]);

  useEffect(() => {
    if (!expanded) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") setExpanded(false);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [expanded]);

  return (
    <div className="rounded-xl border border-border bg-slate p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-heading text-lg font-semibold">Location context</h2>
          <p className="text-sm text-muted">{current.name} and {secondary.length} major world cities</p>
        </div>
        <button
          type="button"
          onClick={() => setExpanded(true)}
          aria-label="Expand map"
          className="rounded-md border border-border p-1.5 text-muted transition-colors hover:border-cyan/40 hover:text-cyan"
        >
          <ExpandIcon />
        </button>
      </div>

      <MapCanvas current={current} secondary={secondary} heightClassName="h-[420px]" onSelect={onSelectLocation} />

      {expanded ? (
        <div
          className="fixed inset-0 z-[2000] flex items-center justify-center bg-navy/97 p-4 backdrop-blur-md"
          onClick={() => setExpanded(false)}
        >
          <div
            className="relative flex h-[90vh] w-[95vw] max-w-[1400px] flex-col rounded-xl border border-border bg-slate p-4 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="mb-2 flex items-center justify-between px-1">
              <p className="font-heading text-sm font-semibold">Location context</p>
              <button
                type="button"
                onClick={() => setExpanded(false)}
                aria-label="Close map"
                className="rounded-md border border-border p-1 text-muted transition-colors hover:border-ember/40 hover:text-ember"
              >
                <CloseIcon />
              </button>
            </div>
            <div className="min-h-0 flex-1">
              <MapCanvas current={current} secondary={secondary} heightClassName="h-full" onSelect={onSelectLocation} />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
