"""Open-Meteo fetching -- ported from frontend/lib/weatherClient.ts and
frontend/lib/openMeteo.ts. Free API, no key needed. Streamlit reruns the
whole script on every interaction, so everything here is st.cache_data'd
with a short TTL -- otherwise a single button click would refire every
open-meteo call on the page.
"""

from __future__ import annotations

from datetime import date, datetime

import requests
import streamlit as st

from .data import GeoLocation

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Same boundary math verified against the live API during development of the
# Next.js dashboard: past_days=13 + forecast_days=6 -> 19 dates, 14 up to and
# including today, 5 after (forecast_days counts today too, so it's N+1 not N
# to get N *new* future days).
PAST_DAYS = 13
FORECAST_DAYS = 6
CACHE_TTL = 300  # seconds


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def geocode_city(name: str) -> GeoLocation | None:
    if not name.strip():
        return None
    resp = requests.get(GEOCODE_URL, params={"name": name, "count": 1}, timeout=10)
    resp.raise_for_status()
    results = resp.json().get("results") or []
    if not results:
        return None
    r = results[0]
    return {"name": r["name"], "country": r.get("country", ""), "lat": r["latitude"], "lon": r["longitude"]}


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def geocode_suggestions(name: str, count: int = 5) -> list[GeoLocation]:
    if not name.strip():
        return []
    resp = requests.get(GEOCODE_URL, params={"name": name, "count": count}, timeout=10)
    resp.raise_for_status()
    results = resp.json().get("results") or []
    return [
        {"name": r["name"], "country": r.get("country", ""), "lat": r["latitude"], "lon": r["longitude"]}
        for r in results
    ]


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_location_weather(lat: float, lon: float) -> dict:
    """Full single-location fetch: current conditions + a 19-day daily
    series (14 observed incl. today, 5 forecast) with max/min/UV/rain, plus
    today's sunrise/sunset. Mirrors weatherClient.ts's LocationWeather."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m",
        "daily": "temperature_2m_max,temperature_2m_min,uv_index_max,precipitation_probability_max,sunrise,sunset",
        "past_days": PAST_DAYS,
        "forecast_days": FORECAST_DAYS,
        "timezone": "auto",
    }
    resp = requests.get(FORECAST_URL, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    current = data.get("current", {})
    daily = data.get("daily", {})
    return {
        "current_c": current.get("temperature_2m"),
        "current_time_local": current.get("time", datetime.now().isoformat()),
        "humidity_pct": current.get("relative_humidity_2m"),
        "wind_speed_kmh": current.get("wind_speed_10m"),
        "wind_direction_deg": current.get("wind_direction_10m", 0),
        "dates": daily.get("time", []),
        "max_c": daily.get("temperature_2m_max", []),
        "min_c": daily.get("temperature_2m_min", []),
        "uv_index_max": daily.get("uv_index_max", []),
        "rain_prob_pct": daily.get("precipitation_probability_max", []),
        "sunrise": daily.get("sunrise", []),
        "sunset": daily.get("sunset", []),
    }


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_batch_forecast(locations: tuple[tuple[str, str, float, float], ...], trailing_days: int = 10) -> list[dict]:
    """One batched request for every location's current temp + trailing daily
    max -- Open-Meteo's comma-separated multi-location support returns one
    JSON array entry per location, in order, not N round trips.

    `locations` is a tuple of (name, country, lat, lon) tuples rather than a
    list of dicts -- st.cache_data needs hashable args.
    """
    if not locations:
        return []
    lat = ",".join(str(loc[2]) for loc in locations)
    lon = ",".join(str(loc[3]) for loc in locations)
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m",
        "daily": "temperature_2m_max",
        "past_days": trailing_days - 1,
        "forecast_days": 1,
        "timezone": "auto",
    }
    resp = requests.get(FORECAST_URL, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    rows = data if isinstance(data, list) else [data]
    return [
        {
            "current_c": row.get("current", {}).get("temperature_2m"),
            "daily_max_c": row.get("daily", {}).get("temperature_2m_max", []),
        }
        for row in rows
    ]


def today_index(dates: list[str], current_time_local: str) -> int:
    today = current_time_local[:10]
    if today in dates:
        return dates.index(today)
    return len(dates) - 1


def is_observed_date(date_iso: str) -> bool:
    return date_iso <= date.today().isoformat()
