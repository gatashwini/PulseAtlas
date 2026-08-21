"""The four PulseAtlas retrieval tools -- one per data spoke/Pinecone namespace.

Each docstring is the router: the agent picks a tool by matching the user's
question against what the docstring says is inside. Keep them specific about
scope and explicit about what's *out* of scope, so the agent doesn't call the
wrong spoke for a similar-sounding question.
"""

from __future__ import annotations

from langchain_core.tools import tool

from app.retrieval import search_namespace
from app import graph as graph_module
from app.live_weather import fetch_city_weather


@tool
def search_ifs_docs(query: str) -> str:
    """Search ECMWF's IFS/SEAS5/AIFS technical documentation and papers.

    Contains: the SEAS5 seasonal forecasting system paper and user guide, the
    AIFS (Artificial Intelligence Forecasting System) paper, thermal stress
    index methodology, heat-wave forecast skill studies, marine heatwave
    predictability research, and a SEAS5/AIFS system overview.

    Use for: questions about how ECMWF's forecast models and indices work
    technically -- model architecture, methodology, skill/validation studies,
    what a system is designed to predict and how.

    Do NOT use for: current oscillation index readings (use
    search_oscillation_data), past-forecast-vs-outcome comparisons (use
    search_accountability_records), or blog-style explainer content (use
    search_science_blog).
    """
    text, _ = search_namespace("ifs_docs", query)
    return text


@tool
def search_science_blog(query: str) -> str:
    """Search ECMWF science-blog-style articles on thermal stress and heat.

    Contains: articles on the IFS Assistant and "thermal trace" concept,
    operational use of the thermal stress index (2026), and analysis of the
    2023 European heatwave's heat-stress impact.

    Use for: accessible, narrative explanations of how ECMWF's heat/thermal
    stress tools are used in practice, and retrospective write-ups of specific
    heat events.

    Do NOT use for: raw technical methodology (use search_ifs_docs), current
    oscillation index values (use search_oscillation_data), or
    forecast-accuracy track records (use search_accountability_records).
    """
    text, _ = search_namespace("science_blog", query)
    return text


@tool
def search_oscillation_data(query: str) -> str:
    """Search current/recent climate oscillation index data and forecasts.

    Contains: El Nino/ENSO forecast confidence and relative Nino index
    readings (2026); Indian Ocean Dipole status (2026); North Atlantic
    Oscillation (NAO) and Arctic Oscillation (AO) winter outlooks (2026);
    Pacific Decadal Oscillation (PDO) phase and how it modulates ENSO (2026);
    Southern Annular Mode (SAM) status for the Southern Hemisphere (2026);
    and Madden-Julian Oscillation (MJO) phase/amplitude tracking (2026).

    Use for: "what is the current/forecast state of" any of El Nino/ENSO, the
    Indian Ocean Dipole, the NAO, the AO, the PDO, the SAM, or the MJO -- or
    questions about oscillation-driven regional risk (e.g. drought, storm
    track shifts, cold-air outbreaks, monsoon bursts) tied to a live index
    reading.

    Do NOT use for: whether a *past* oscillation forecast turned out to be
    right (use search_accountability_records), or general model methodology
    (use search_ifs_docs).
    """
    text, _ = search_namespace("oscillation", query)
    return text


@tool
def search_accountability_records(query: str) -> str:
    """Search paired forecast-statement-vs-actual-outcome records.

    Contains: El Nino 2026 prediction vs. confirmed outcome, ENSO evolution
    through 2025-2026, heat-wave forecast track record, and an in-progress IOD
    (Indian Ocean Dipole) forecast awaiting confirmation.

    Use for: "was this forecast right", "how accurate has ECMWF been about
    X", or any question about trust/track record in a past prediction.

    Do NOT use for: what a forecast currently says (use
    search_oscillation_data or search_ifs_docs) -- this tool is specifically
    about forecast-vs-reality comparisons, not current forecasts themselves.
    """
    text, _ = search_namespace("accountability", query)
    return text


@tool
def query_climate_graph(query: str, region: str = "", persona: str = "") -> str:
    """Search PulseAtlas's Neo4j climate knowledge graph: forecast systems,
    variables, Copernicus services, oscillation phenomena, regions, and the
    impact chains connecting oscillations/weather patterns to regional risk
    (e.g. El Nino -> DroughtRisk -> a region, a heat dome -> HeatRisk -> a
    region).

    Use for: "why" and "how are things connected" questions -- e.g. why an
    oscillation matters for a specific region, what a forecast system feeds
    into, or what risk chain grounds a recommendation for a place.

    Do NOT use for: raw current index readings (use search_oscillation_data)
    or narrative/technical text (use the other search_* tools) -- this tool
    returns graph facts (entity -[:RELATIONSHIP]-> entity), not prose.

    Args:
        query: what you're trying to connect or understand.
        region: the user's location/region if known from context (e.g. a
            city like "Delhi" or "Nairobi", or a region name) -- always pass
            this when the conversation states a location, so the impact
            chain for that specific region is included.
        persona: the user's stated persona if known from context (e.g.
            "Grower", "Outdoor worker") -- passing this narrows the facts to
            what's relevant to that persona.
    """
    return graph_module.query_climate_graph(query, region=region or None, persona=persona or None)


def _format_city_weather(city_name: str) -> str:
    result = fetch_city_weather(city_name)
    if not result:
        return f"{city_name}: could not fetch live weather (city not found or Open-Meteo unavailable)."

    loc, current, daily = result["location"], result["current"], result["daily"]
    dates = daily.get("time", [])
    highs = daily.get("temperature_2m_max", [])
    lows = daily.get("temperature_2m_min", [])
    uv = daily.get("uv_index_max", [])
    rain = daily.get("precipitation_probability_max", [])

    lines = [
        f"{loc['name']}, {loc['country']}",
        f"Current: {current.get('temperature_2m', '?')}°C, "
        f"humidity {current.get('relative_humidity_2m', '?')}%, "
        f"wind {current.get('wind_speed_10m', '?')} km/h",
    ]
    for i, date in enumerate(dates):
        parts = [date]
        if i < len(highs) and i < len(lows):
            parts.append(f"{highs[i]}°C/{lows[i]}°C")
        if i < len(uv):
            parts.append(f"UV {uv[i]}")
        if i < len(rain):
            parts.append(f"rain chance {rain[i]}%")
        lines.append(" | ".join(parts))
    return "\n".join(lines)


@tool
def compare_city_weather(cities: list[str]) -> str:
    """Fetch REAL current conditions + 6-day forecast (temperature, UV,
    rain chance) for one or more named cities -- for live comparison /
    travel-suitability questions, e.g. "which city is better to visit this
    week", "is Rome or Paris hotter right now", "where should I travel in the
    next few days". This is live Open-Meteo data fetched in real time, NOT
    from the ingested ECMWF documentation corpus.

    Always pair this with search_oscillation_data (and query_climate_graph,
    passing each city as region) when the question concerns upcoming risk or
    travel timing, so the answer weighs background oscillation state (e.g. an
    active El Nino raising heat/drought odds) alongside the raw forecast
    numbers, not the numbers in isolation.

    Do NOT use this for model methodology, forecast-accuracy history, or
    generic oscillation background -- use the other search_* tools for that.

    Args:
        cities: one or more city names to fetch and compare, e.g.
            ["Paris", "Rome"] or ["Tokyo"].
    """
    blocks = [_format_city_weather(name) for name in cities]
    # No embedding-similarity concept applies to a live API fetch -- reuse
    # the same "Best match similarity" line the refusal gate already parses
    # (see agent._best_score_from_run) as a binary found/not-found signal,
    # so a city that can't be resolved still triggers a refusal rather than
    # letting the model guess at numbers.
    found_any = any("could not fetch" not in b for b in blocks)
    score = 1.0 if found_any else 0.0
    return f"Best match similarity: {score:.3f}\n\n" + "\n\n---\n\n".join(blocks)


ALL_TOOLS = [
    search_ifs_docs,
    search_science_blog,
    search_oscillation_data,
    search_accountability_records,
    query_climate_graph,
    compare_city_weather,
]
