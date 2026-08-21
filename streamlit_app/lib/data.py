"""Static reference data -- ported 1:1 from frontend/lib/mockData.ts and
frontend/lib/destinations.ts so the Streamlit dashboard matches the Next.js
dashboard's numbers and behavior exactly, not just its layout."""

from __future__ import annotations

import math
from datetime import date
from typing import TypedDict


class GeoLocation(TypedDict):
    name: str
    country: str
    lat: float
    lon: float


QUICK_PICKS: list[GeoLocation] = [
    {"name": "Madrid", "country": "Spain", "lat": 40.4168, "lon": -3.7038},
    {"name": "Paris", "country": "France", "lat": 48.8566, "lon": 2.3522},
    {"name": "Rome", "country": "Italy", "lat": 41.9028, "lon": 12.4964},
]

MAJOR_WORLD_CITIES: list[GeoLocation] = [
    {"name": "New York", "country": "USA", "lat": 40.7128, "lon": -74.006},
    {"name": "Los Angeles", "country": "USA", "lat": 34.0522, "lon": -118.2437},
    {"name": "Chicago", "country": "USA", "lat": 41.8781, "lon": -87.6298},
    {"name": "Toronto", "country": "Canada", "lat": 43.6532, "lon": -79.3832},
    {"name": "Mexico City", "country": "Mexico", "lat": 19.4326, "lon": -99.1332},
    {"name": "Sao Paulo", "country": "Brazil", "lat": -23.5505, "lon": -46.6333},
    {"name": "Rio de Janeiro", "country": "Brazil", "lat": -22.9068, "lon": -43.1729},
    {"name": "Buenos Aires", "country": "Argentina", "lat": -34.6037, "lon": -58.3816},
    {"name": "Bogota", "country": "Colombia", "lat": 4.711, "lon": -74.0721},
    {"name": "Lima", "country": "Peru", "lat": -12.0464, "lon": -77.0428},
    {"name": "London", "country": "UK", "lat": 51.5072, "lon": -0.1276},
    {"name": "Berlin", "country": "Germany", "lat": 52.52, "lon": 13.405},
    {"name": "Amsterdam", "country": "Netherlands", "lat": 52.3676, "lon": 4.9041},
    {"name": "Moscow", "country": "Russia", "lat": 55.7558, "lon": 37.6173},
    {"name": "Istanbul", "country": "Turkey", "lat": 41.0082, "lon": 28.9784},
    {"name": "Cairo", "country": "Egypt", "lat": 30.0444, "lon": 31.2357},
    {"name": "Lagos", "country": "Nigeria", "lat": 6.5244, "lon": 3.3792},
    {"name": "Nairobi", "country": "Kenya", "lat": -1.2921, "lon": 36.8219},
    {"name": "Johannesburg", "country": "South Africa", "lat": -26.2041, "lon": 28.0473},
    {"name": "Casablanca", "country": "Morocco", "lat": 33.5731, "lon": -7.5898},
    {"name": "Dubai", "country": "UAE", "lat": 25.2048, "lon": 55.2708},
    {"name": "Riyadh", "country": "Saudi Arabia", "lat": 24.7136, "lon": 46.6753},
    {"name": "Tel Aviv", "country": "Israel", "lat": 32.0853, "lon": 34.7818},
    {"name": "Mumbai", "country": "India", "lat": 19.076, "lon": 72.8777},
    {"name": "Delhi", "country": "India", "lat": 28.7041, "lon": 77.1025},
    {"name": "Dhaka", "country": "Bangladesh", "lat": 23.8103, "lon": 90.4125},
    {"name": "Karachi", "country": "Pakistan", "lat": 24.8607, "lon": 67.0011},
    {"name": "Beijing", "country": "China", "lat": 39.9042, "lon": 116.4074},
    {"name": "Shanghai", "country": "China", "lat": 31.2304, "lon": 121.4737},
    {"name": "Tokyo", "country": "Japan", "lat": 35.6762, "lon": 139.6503},
    {"name": "Seoul", "country": "South Korea", "lat": 37.5665, "lon": 126.978},
    {"name": "Hong Kong", "country": "China", "lat": 22.3193, "lon": 114.1694},
    {"name": "Bangkok", "country": "Thailand", "lat": 13.7563, "lon": 100.5018},
    {"name": "Jakarta", "country": "Indonesia", "lat": -6.2088, "lon": 106.8456},
    {"name": "Singapore", "country": "Singapore", "lat": 1.3521, "lon": 103.8198},
    {"name": "Manila", "country": "Philippines", "lat": 14.5995, "lon": 120.9842},
    {"name": "Sydney", "country": "Australia", "lat": -33.8688, "lon": 151.2093},
    {"name": "Melbourne", "country": "Australia", "lat": -37.8136, "lon": 144.9631},
    {"name": "Auckland", "country": "New Zealand", "lat": -36.8485, "lon": 174.7633},
]

TOURIST_DESTINATIONS: list[GeoLocation] = [
    {"name": "Paris", "country": "France", "lat": 48.8566, "lon": 2.3522},
    {"name": "Rome", "country": "Italy", "lat": 41.9028, "lon": 12.4964},
    {"name": "Tokyo", "country": "Japan", "lat": 35.6762, "lon": 139.6503},
    {"name": "New York", "country": "USA", "lat": 40.7128, "lon": -74.006},
    {"name": "Dubai", "country": "UAE", "lat": 25.2048, "lon": 55.2708},
    {"name": "Sydney", "country": "Australia", "lat": -33.8688, "lon": 151.2093},
    {"name": "Cairo", "country": "Egypt", "lat": 30.0444, "lon": 31.2357},
    {"name": "Rio de Janeiro", "country": "Brazil", "lat": -22.9068, "lon": -43.1729},
    {"name": "Bali", "country": "Indonesia", "lat": -8.65, "lon": 115.2167},
    {"name": "Barcelona", "country": "Spain", "lat": 41.3874, "lon": 2.1686},
]

PERSONAS = ["General public", "Event organizer", "Outdoor worker", "Grower"]


class OscillationStatus(TypedDict):
    label: str
    indexName: str
    value: float
    unit: str
    phase: str  # "calm" | "watch" | "alert"
    note: str
    asOf: str


# Consistent with backend/data/oscillation/*_status_2026.md -- see the
# PulseAtlas Architecture doc for how these tie into the chat agent's
# search_oscillation_data tool.
OSCILLATION_STATUS: list[OscillationStatus] = [
    {
        "label": "El Nino / ENSO", "indexName": "Nino 3.4", "value": 1.8, "unit": "degC anomaly",
        "phase": "alert", "note": "Confirmed strong El Nino (>90% probability), persisting through late 2026.",
        "asOf": "2026-08-11",
    },
    {
        "label": "Indian Ocean Dipole", "indexName": "DMI", "value": 0.41, "unit": "degC",
        "phase": "watch",
        "note": "Weekly index at/above +0.4 degC threshold for a third straight week; still officially 'neutral' pending sustained confirmation.",
        "asOf": "2026-08-09",
    },
    {
        "label": "Southern Annular Mode", "indexName": "SAM", "value": 1.4, "unit": "index",
        "phase": "alert",
        "note": "Persistently positive through SH winter, reinforcing the El Nino/IOD-driven dry outlook for southern and eastern Australia.",
        "asOf": "2026-08-09",
    },
    {
        "label": "Pacific Decadal Oscillation", "indexName": "PDO", "value": 1.1, "unit": "index",
        "phase": "watch",
        "note": "Warm phase since early-mid 2025, expected to reinforce (not dampen) El Nino's usual Pacific-coast impacts this winter.",
        "asOf": "2026-08-09",
    },
    {
        "label": "Madden-Julian Oscillation", "indexName": "MJO", "value": 1.2, "unit": "amplitude, Phase 4-5",
        "phase": "watch",
        "note": "Active and propagating toward the Western Pacific; may raise tropical cyclone genesis odds there over the next 1-2 weeks.",
        "asOf": "2026-08-09",
    },
    {
        "label": "North Atlantic Oscillation", "indexName": "NAO", "value": -0.2, "unit": "index",
        "phase": "watch",
        "note": "Weak/neutral summer signal, but early model agreement (~55%) favors a negative tendency by Nov-Dec 2026.",
        "asOf": "2026-08-11",
    },
    {
        "label": "Arctic Oscillation", "indexName": "AO", "value": 0, "unit": "index",
        "phase": "calm", "note": "Near-neutral summer state; too early for meaningful confidence on the winter 2026-27 phase.",
        "asOf": "2026-08-11",
    },
]


def estimate_normal_c(lat: float, on: date | None = None) -> float:
    """Seasonal-normal heuristic: latitude baseline + a cosine seasonal term,
    phased by hemisphere. Not a real climatology dataset -- a stand-in so the
    dashboard has a believable "normal" to compare live temps against.
    Amplitude/phase tuned against real cities during development (see
    frontend/lib/mockData.ts's estimateNormalC for the same function)."""
    on = on or date.today()
    base = 31 - abs(lat) * 0.42
    day_of_year = on.timetuple().tm_yday
    amplitude = abs(lat) * 0.2
    hemisphere_sign = 1 if lat >= 0 else -1
    seasonal_phase = math.cos(((day_of_year - 202) / 365) * 2 * math.pi)  # day 202 ~= July 21
    seasonal = hemisphere_sign * amplitude * seasonal_phase
    return max(-10.0, min(base + seasonal, 45.0))


def get_climatology_for_location(loc: GeoLocation) -> tuple[float, float]:
    """Returns (normal_c, heatwave_threshold_c)."""
    normal = estimate_normal_c(loc["lat"])
    normal_c = round(normal * 10) / 10
    return normal_c, round((normal + 7) * 10) / 10


def categorize_heat_stress(current_c: float, normal_c: float, heatwave_threshold_c: float) -> tuple[str, str]:
    """Returns (category, label). Position between normal (0) and the
    heatwave threshold (1) determines the mood -- relative to each
    location's own baseline, not a fixed degree cutoff."""
    span = (heatwave_threshold_c - normal_c) or 1
    fraction = (current_c - normal_c) / span
    if fraction >= 0.85:
        return "intense", "Feels intense"
    if fraction >= 0.4:
        return "elevated", "Feels elevated"
    return "calm", "Feels calm"


def get_oscillation_risk_summary(mood_label: str) -> str:
    parts = [f"{mood_label}."]
    by_index = {o["indexName"]: o for o in OSCILLATION_STATUS}
    el_nino = by_index.get("Nino 3.4")
    iod = by_index.get("DMI")
    sam = by_index.get("SAM")
    if el_nino and el_nino["phase"] == "alert":
        parts.append("Background El Nino is active, historically raising heat/drought risk in many regions.")
    if iod and iod["phase"] in ("watch", "alert"):
        parts.append("A developing Indian Ocean Dipole may compound this in IOD-sensitive regions.")
    if sam and sam["phase"] == "alert":
        parts.append("A strongly positive Southern Annular Mode is reinforcing drought/fire-weather risk across the Southern Hemisphere.")
    return " ".join(parts)
