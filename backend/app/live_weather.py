"""Live current/forecast weather for the compare_city_weather tool.

Deliberately separate from retrieval.py: this hits Open-Meteo's free API in
real time rather than searching the ingested/indexed Pinecone corpus, so it
has nothing to do with document search, chunking, or embeddings.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
FORECAST_DAYS = 6


def _fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "PulseAtlas/1.0 (research assistant)"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def _geocode_city(name: str) -> dict | None:
    query = urllib.parse.urlencode({"name": name, "count": 1})
    data = _fetch_json(f"{GEOCODE_URL}?{query}")
    results = data.get("results") or []
    if not results:
        return None
    r = results[0]
    return {"name": r["name"], "country": r.get("country", ""), "lat": r["latitude"], "lon": r["longitude"]}


def fetch_city_weather(name: str) -> dict | None:
    """Geocode `name` then fetch its current conditions + short forecast.

    Returns None if the city can't be resolved or either API call fails --
    callers treat that as "no data", not as a value to fall back/guess from.
    """
    try:
        loc = _geocode_city(name)
        if not loc:
            return None
        params = urllib.parse.urlencode(
            {
                "latitude": loc["lat"],
                "longitude": loc["lon"],
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                "daily": "temperature_2m_max,temperature_2m_min,uv_index_max,precipitation_probability_max",
                "forecast_days": FORECAST_DAYS,
                "timezone": "auto",
            }
        )
        data = _fetch_json(f"{FORECAST_URL}?{params}")
        return {"location": loc, "current": data.get("current", {}), "daily": data.get("daily", {})}
    except Exception:
        return None
