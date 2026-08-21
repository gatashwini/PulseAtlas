"""PulseAtlas -- Streamlit deployment.

Ports the Next.js dashboard's dashboard (map, chart, gauges, destinations)
to Streamlit, and reuses the FastAPI backend's actual agent/retrieval code
for the chat/action-plan/accountability features (imported directly, no
HTTP hop needed -- Streamlit apps are just Python).

Key deployment decision: the deployer's own Pinecone/HuggingFace/Neo4j keys
(retrieval infra -- cheap, not the cost driver) live in st.secrets as usual.
The Anthropic key that actually pays for every chat/action-plan/
accountability call is NOT baked in here -- each visitor enters their own in
the sidebar, kept only in st.session_state for that browser session. See
app.agent.get_agent()'s api_key param for why this is safe in a shared,
multi-user server process (no global caching of a caller-supplied key).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env")  # local dev convenience; no-op if the file doesn't exist (e.g. on Streamlit Cloud)

from lib.data import (  # noqa: E402
    MAJOR_WORLD_CITIES,
    OSCILLATION_STATUS,
    PERSONAS,
    QUICK_PICKS,
    TOURIST_DESTINATIONS,
    categorize_heat_stress,
    get_climatology_for_location,
    get_oscillation_risk_summary,
)
from lib.weather import (  # noqa: E402
    fetch_batch_forecast,
    fetch_location_weather,
    geocode_city,
    is_observed_date,
    today_index,
)

st.set_page_config(page_title="PulseAtlas", page_icon="\U0001f30d", layout="wide")

# --- deployer secrets -> env vars, so backend/app's os.environ.get() calls
# (Pinecone, embeddings, Neo4j) work unchanged. The Anthropic key is
# deliberately NOT sourced from st.secrets -- see module docstring.
# st.secrets raises StreamlitSecretNotFoundError outright when no
# secrets.toml exists at all (e.g. plain local dev off backend/.env) --
# not just a missing key -- so this has to be try/except, not `in`.
try:
    _secrets = dict(st.secrets)
except Exception:  # noqa: BLE001 -- st.secrets errors when no secrets file exists anywhere
    _secrets = {}
for key in (
    "PINECONE_API_KEY", "EMBEDDING_PROVIDER", "HUGGINGFACE_API_KEY", "OPENAI_API_KEY",
    "NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD", "AGENT_MODEL",
):
    if key in _secrets and key not in os.environ:
        os.environ[key] = str(_secrets[key])

CYAN = "#5ec8d8"
CYAN_CHART = "#109fb8"
AMBER = "#f2a93c"
EMBER = "#e8623c"
NAVY = "#10182b"
SLATE = "#1b2740"
PARCHMENT = "#f1eee6"
MUTED = "#8b93a6"

PHASE_COLOR = {"calm": CYAN, "watch": MUTED, "alert": EMBER}
CATEGORY_COLOR = {"calm": CYAN, "elevated": AMBER, "intense": EMBER}

st.markdown(
    f"""
    <style>
      /* Streamlit's default text colors assume a light background -- setting
         .stApp's background to navy without also setting a matching light
         text color leaves body text, headings, and (critically) markdown
         tables in the chat answers rendering near-black on navy: unreadable.
         This covers the app broadly, not just the custom .pa-card divs. */
      .stApp, .stApp p, .stApp li, .stApp span, .stApp label,
      .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp .stMarkdown {{
        color: {PARCHMENT};
      }}
      .stApp {{ background-color: {NAVY}; }}
      .stApp table {{ color: {PARCHMENT}; border-color: rgba(241,238,230,0.16); }}
      .stApp th {{ background-color: {SLATE}; color: {PARCHMENT}; border-color: rgba(241,238,230,0.16); }}

      /* The sidebar is a separate container that does NOT inherit .stApp's
         navy background -- it keeps Streamlit's own default light
         background unless set explicitly, which left the light text above
         nearly invisible (pale text on white). Also darken its text inputs,
         which likewise default to a white fill. */
      [data-testid="stSidebar"] {{ background-color: {SLATE}; }}

      /* Every input-style widget (text_input, chat_input, textarea,
         selectbox, ...) is its own container with its own default light
         fill, same issue as the sidebar above -- covering the whole family
         at once here instead of patching each one as it turns up pale-on-
         white. Their placeholder text needs a separate (dimmer) rule since
         browsers style ::placeholder independently of color. */
      .stApp input, .stApp textarea, .stApp select,
      [data-testid="stChatInput"], [data-testid="stChatInput"] div, [data-testid="stChatInput"] textarea,
      [data-testid="stTextInput"] input, [data-testid="stTextInput"] div {{
        background-color: {NAVY} !important; color: {PARCHMENT} !important;
        border-color: rgba(241,238,230,0.2) !important;
      }}
      /* ...but not the send button -- the broad rule above would otherwise
         paint it navy-on-navy, hiding the send icon entirely. */
      [data-testid="stChatInputSubmitButton"] {{ background-color: {EMBER} !important; }}
      .stApp input::placeholder, .stApp textarea::placeholder {{ color: {MUTED} !important; opacity: 1; }}
      .stApp td {{ border-color: rgba(241,238,230,0.16); }}
      .stApp a {{ color: {CYAN}; }}
      div[data-testid="stMetric"] {{ background-color: {SLATE}; padding: 14px 16px; border-radius: 10px; }}
      .pa-card {{ background-color: {SLATE}; border-radius: 12px; padding: 18px 20px; margin-bottom: 8px; }}
      .pa-label {{ color: {MUTED}; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em; }}
      .stButton button[kind="secondary"] {{
        background-color: {SLATE}; color: {PARCHMENT}; border: 1px solid rgba(241,238,230,0.16);
      }}
      .stButton button[kind="secondary"]:hover {{ border-color: {CYAN}; color: {CYAN}; }}
      .stButton button[kind="primary"] {{ background-color: {CYAN}; border-color: {CYAN}; color: {NAVY}; }}
    </style>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# Session state
# --------------------------------------------------------------------------
if "location" not in st.session_state:
    st.session_state.location = QUICK_PICKS[0]
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "persona" not in st.session_state:
    st.session_state.persona = PERSONAS[0]

loc = st.session_state.location

# --------------------------------------------------------------------------
# Sidebar -- persona + the user's own Anthropic key
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### PulseAtlas")
    st.session_state.persona = st.radio("Persona", PERSONAS, index=PERSONAS.index(st.session_state.persona))

    st.markdown("---")
    st.markdown("**Ask PulseAtlas** uses Claude to answer from ECMWF/Copernicus documents, "
                "a knowledge graph, and live weather. Bring your own Anthropic API key -- "
                "it's used only for your session's chat/action-plan calls and is never stored.")
    user_api_key = st.text_input("Your Anthropic API key", type="password", key="anthropic_key")
    if not user_api_key:
        st.caption("Get one at console.anthropic.com. Without it, the chat/action-plan/"
                   "accountability sections below stay disabled -- the weather dashboard "
                   "works regardless.")

# --------------------------------------------------------------------------
# Header: city search
# --------------------------------------------------------------------------
st.title("PulseAtlas")
st.caption("Personal risk assessment and action plan, grounded in ECMWF/Copernicus data.")

search_col, quick_col = st.columns([2, 3])
with search_col:
    search_text = st.text_input("Search any city", placeholder=f"current: {loc['name']}", label_visibility="collapsed")
    if search_text:
        found = geocode_city(search_text)
        if found and (found["name"], found["lat"]) != (loc["name"], loc["lat"]):
            st.session_state.location = found
            st.rerun()
with quick_col:
    cols = st.columns(len(QUICK_PICKS))
    for i, qp in enumerate(QUICK_PICKS):
        if cols[i].button(qp["name"], key=f"qp-{qp['name']}", type="primary" if qp["name"] == loc["name"] else "secondary"):
            st.session_state.location = qp
            st.rerun()

loc = st.session_state.location

# --------------------------------------------------------------------------
# Hero (temperature anomaly) + Oscillation Watch
# --------------------------------------------------------------------------
weather = None
try:
    weather = fetch_location_weather(loc["lat"], loc["lon"])
except Exception as exc:  # noqa: BLE001
    st.error(f"Couldn't reach Open-Meteo: {exc}")

hero_col, osc_col = st.columns(2)

with hero_col:
    st.markdown('<div class="pa-card">', unsafe_allow_html=True)
    st.markdown(f'<p class="pa-label">{loc["name"]} &middot; temperature anomaly</p>', unsafe_allow_html=True)
    if weather and weather["current_c"] is not None:
        normal_c, heatwave_c = get_climatology_for_location(loc)
        current_c = weather["current_c"]
        anomaly = round((current_c - normal_c) * 10) / 10
        category, mood_label = categorize_heat_stress(current_c, normal_c, heatwave_c)
        color = EMBER if anomaly > 0 else CYAN
        sign = "+" if anomaly > 0 else ""
        st.markdown(
            f'<span style="font-size:3rem;font-weight:700;color:{color}">{sign}{anomaly}&deg;C</span> '
            f'<span style="color:{MUTED}">vs. seasonal normal ({normal_c}&deg;C)</span>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<span style="border:1px solid {CATEGORY_COLOR[category]};color:{CATEGORY_COLOR[category]};'
            f'border-radius:999px;padding:3px 12px;font-size:0.85rem;">{mood_label}</span>',
            unsafe_allow_html=True,
        )
        crossed = " &nbsp;**Heatwave threshold crossed**" if current_c >= heatwave_c else ""
        st.markdown(f"Currently observed: **{round(current_c * 10) / 10}&deg;C**{crossed}", unsafe_allow_html=True)
    else:
        st.markdown("Loading...")
    st.markdown("</div>", unsafe_allow_html=True)

with osc_col:
    st.markdown('<div class="pa-card">', unsafe_allow_html=True)
    st.markdown("**Climate Oscillation Watch**")
    st.caption("Live index state, not a this-week forecast")
    for o in OSCILLATION_STATUS[:3]:
        color = PHASE_COLOR[o["phase"]]
        sign = "+" if o["value"] > 0 else ""
        st.markdown(
            f'<div style="border-top:1px solid rgba(241,238,230,0.12);padding:8px 0;">'
            f'<b>{o["label"]}</b> <span style="color:{MUTED};font-size:0.8rem">({o["indexName"]})</span><br/>'
            f'<span style="font-size:1.3rem;font-weight:600;">{sign}{o["value"]} <span style="color:{MUTED};font-size:0.85rem">{o["unit"]}</span></span> '
            f'<span style="color:{color};font-size:0.8rem;border:1px solid {color};border-radius:999px;padding:1px 8px;">{o["phase"]}</span><br/>'
            f'<span style="color:{PARCHMENT};font-size:0.85rem;">{o["note"]}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with st.expander(f"+{len(OSCILLATION_STATUS) - 3} more oscillations"):
        for o in OSCILLATION_STATUS[3:]:
            color = PHASE_COLOR[o["phase"]]
            sign = "+" if o["value"] > 0 else ""
            st.markdown(f"**{o['label']}** ({o['indexName']}): {sign}{o['value']} {o['unit']} — *{o['phase']}*  \n{o['note']}")
    st.markdown("</div>", unsafe_allow_html=True)

# --------------------------------------------------------------------------
# Map
# --------------------------------------------------------------------------
st.markdown("### Location context")
try:
    import folium
    from streamlit_folium import st_folium

    fmap = folium.Map(location=[loc["lat"], loc["lon"]], zoom_start=3, tiles="CartoDB dark_matter")
    folium.CircleMarker(
        [loc["lat"], loc["lon"]], radius=8, color=EMBER, fill=True, fill_color=EMBER, fill_opacity=0.9,
        popup=loc["name"], tooltip=loc["name"],
    ).add_to(fmap)
    for city in MAJOR_WORLD_CITIES:
        if city["name"] == loc["name"]:
            continue
        folium.CircleMarker(
            [city["lat"], city["lon"]], radius=4, color=CYAN, fill=True, fill_color=CYAN, fill_opacity=0.7,
            popup=city["name"], tooltip=city["name"],
        ).add_to(fmap)

    map_state = st_folium(fmap, height=420, width=None, returned_objects=["last_object_clicked_tooltip"])
    clicked = map_state.get("last_object_clicked_tooltip")
    if clicked and clicked != loc["name"]:
        match = next((c for c in [*MAJOR_WORLD_CITIES, loc] if c["name"] == clicked), None)
        if match:
            st.session_state.location = match
            st.rerun()
except ImportError:
    st.info("Install `folium` and `streamlit-folium` to see the map (see requirements.txt).")

# --------------------------------------------------------------------------
# 14-day chart
# --------------------------------------------------------------------------
st.markdown("### 14-day observed + 5-day forecast")
if weather and weather["dates"]:
    import plotly.graph_objects as go

    dates = weather["dates"]
    maxc = weather["max_c"]
    observed_y = [v if is_observed_date(d) else None for d, v in zip(dates, maxc)]
    forecast_y = [v if not is_observed_date(d) else None for d, v in zip(dates, maxc)]
    # bridge the gap: carry the last observed point into the forecast series
    last_obs_idx = max((i for i, d in enumerate(dates) if is_observed_date(d)), default=None)
    if last_obs_idx is not None:
        forecast_y[last_obs_idx] = maxc[last_obs_idx]

    _, heatwave_c = get_climatology_for_location(loc)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=dates, y=observed_y, name="Observed", line=dict(color=CYAN_CHART, width=2), connectgaps=False))
    fig.add_trace(go.Scatter(x=dates, y=forecast_y, name="Forecast", line=dict(color=EMBER, width=2, dash="dash"), connectgaps=False))
    fig.add_hline(y=heatwave_c, line_dash="dot", line_color=EMBER, opacity=0.5, annotation_text="Heatwave threshold")
    fig.update_layout(
        template="plotly_dark", plot_bgcolor=SLATE, paper_bgcolor=SLATE, height=320,
        margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=1.1),
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.markdown("Loading...")

# --------------------------------------------------------------------------
# Gauges: UV, Humidity, Wind
# --------------------------------------------------------------------------
if weather and weather["dates"]:
    g1, g2, g3 = st.columns(3)
    idx = today_index(weather["dates"], weather["current_time_local"])

    with g1:
        import plotly.graph_objects as go

        uv = (weather["uv_index_max"][idx] if idx < len(weather["uv_index_max"]) else 0) or 0
        uv_color = CYAN if uv < 3 else (AMBER if uv < 6 else EMBER)
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=uv, title={"text": "UV Index"},
            gauge={"axis": {"range": [0, 12]}, "bar": {"color": uv_color},
                   "steps": [{"range": [0, 3], "color": "rgba(94,200,216,0.15)"},
                             {"range": [3, 6], "color": "rgba(242,169,60,0.15)"},
                             {"range": [6, 12], "color": "rgba(232,98,60,0.15)"}]},
        ))
        fig.update_layout(template="plotly_dark", paper_bgcolor=SLATE, height=200, margin=dict(l=20, r=20, t=40, b=10))
        st.plotly_chart(fig, use_container_width=True)

    with g2:
        humidity = weather["humidity_pct"] or 0
        h_color = CYAN if 30 <= humidity <= 65 else (AMBER if 20 <= humidity <= 85 else EMBER)
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=humidity, title={"text": "Humidity %"},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": h_color}},
        ))
        fig.update_layout(template="plotly_dark", paper_bgcolor=SLATE, height=200, margin=dict(l=20, r=20, t=40, b=10))
        st.plotly_chart(fig, use_container_width=True)

    with g3:
        speed = weather["wind_speed_kmh"] or 0
        deg = weather["wind_direction_deg"] or 0
        compass = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
        point = compass[round(deg / 22.5) % 16]
        fig = go.Figure(go.Scatterpolar(
            r=[0, speed], theta=[0, (deg + 180) % 360], mode="lines+markers",
            line=dict(color=CYAN, width=3), marker=dict(size=10, color=CYAN),
        ))
        fig.update_layout(
            template="plotly_dark", paper_bgcolor=SLATE, height=200, margin=dict(l=20, r=20, t=40, b=10),
            polar=dict(radialaxis=dict(visible=False), angularaxis=dict(direction="clockwise", rotation=90)),
            title=f"Wind: {round(speed)} km/h from {point}",
        )
        st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------------------------------
# Sun arc + 10-day high/low range
# --------------------------------------------------------------------------
if weather and weather["dates"]:
    sun_col, range_col = st.columns(2)

    with sun_col:
        import plotly.graph_objects as go

        idx = today_index(weather["dates"], weather["current_time_local"])
        sunrise = weather["sunrise"][idx] if idx < len(weather["sunrise"]) else None
        sunset = weather["sunset"][idx] if idx < len(weather["sunset"]) else None
        if sunrise and sunset:
            def to_minutes(iso: str) -> int:
                hh, mm = iso.split("T")[1].split(":")
                return int(hh) * 60 + int(mm)

            sunrise_m, sunset_m = to_minutes(sunrise), to_minutes(sunset)
            now_m = to_minutes(weather["current_time_local"])
            progress = max(0.0, min(1.0, (now_m - sunrise_m) / max(1, sunset_m - sunrise_m)))
            is_day = sunrise_m <= now_m <= sunset_m

            import numpy as np
            theta = np.linspace(0, np.pi, 100)
            arc_x, arc_y = np.cos(theta), np.sin(theta)
            sun_theta = progress * np.pi
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=arc_x, y=arc_y, mode="lines", line=dict(color=MUTED, dash="dot"), showlegend=False))
            fig.add_trace(go.Scatter(
                x=[float(np.cos(sun_theta))], y=[float(np.sin(sun_theta))], mode="markers",
                marker=dict(size=18, color=AMBER if is_day else MUTED), showlegend=False,
            ))
            fig.update_layout(
                template="plotly_dark", plot_bgcolor=SLATE, paper_bgcolor=SLATE, height=220,
                margin=dict(l=10, r=10, t=30, b=10),
                title=f"Sun position -- {loc['name']}",
                xaxis=dict(visible=False, range=[-1.2, 1.2]), yaxis=dict(visible=False, range=[-0.2, 1.3]),
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"{'Sun is up' if is_day else 'Sun is down'} — sunrise {sunrise[11:]}, sunset {sunset[11:]}")

    with range_col:
        import plotly.graph_objects as go

        n = 10
        dates_r = weather["dates"][-n:]
        mins_r = weather["min_c"][-n:]
        maxs_r = weather["max_c"][-n:]
        labels_r = [d[5:] for d in dates_r]
        colors_r = [CYAN_CHART if is_observed_date(d) else EMBER for d in dates_r]
        fig = go.Figure()
        fig.add_trace(go.Bar(x=labels_r, y=mins_r, marker_color="rgba(0,0,0,0)", showlegend=False))
        fig.add_trace(go.Bar(
            x=labels_r, y=[mx - mn for mx, mn in zip(maxs_r, mins_r)], marker_color=colors_r, showlegend=False,
        ))
        fig.update_layout(
            barmode="stack", template="plotly_dark", plot_bgcolor=SLATE, paper_bgcolor=SLATE, height=220,
            margin=dict(l=10, r=10, t=30, b=10), title=f"10-day high/low -- {loc['name']}",
        )
        st.plotly_chart(fig, use_container_width=True)

# --------------------------------------------------------------------------
# Famous destinations
# --------------------------------------------------------------------------
st.markdown("### Famous destinations")
dest_tuple = tuple((d["name"], d["country"], d["lat"], d["lon"]) for d in TOURIST_DESTINATIONS)
try:
    dest_weather = fetch_batch_forecast(dest_tuple)
    cols = st.columns(len(TOURIST_DESTINATIONS))
    for i, dest in enumerate(TOURIST_DESTINATIONS):
        with cols[i]:
            dw = dest_weather[i] if i < len(dest_weather) else {}
            temp = dw.get("current_c")
            if temp is not None:
                normal_c, heatwave_c = get_climatology_for_location(dest)
                category, label = categorize_heat_stress(temp, normal_c, heatwave_c)
                if st.button(f"{dest['name']}\n{round(temp)}°C", key=f"dest-{dest['name']}"):
                    st.session_state.location = dest
                    st.rerun()
                st.markdown(
                    f'<span style="color:{CATEGORY_COLOR[category]};font-size:0.75rem;">{label}</span>',
                    unsafe_allow_html=True,
                )
except Exception as exc:  # noqa: BLE001
    st.warning(f"Couldn't load destinations: {exc}")

# --------------------------------------------------------------------------
# Action plan + Chat (needs the visitor's own Anthropic key)
# --------------------------------------------------------------------------
st.markdown("---")
plan_col, chat_col = st.columns(2)

with plan_col:
    st.markdown("### Your action plan")
    if not user_api_key:
        st.info("Enter your Anthropic API key in the sidebar to generate a plan.")
    else:
        # st.button() only returns True on the single rerun right after the
        # click -- clicking ANY other widget on the page (chat, the
        # accountability button, a city pick) triggers a fresh rerun where it
        # goes back to False. Persisting the result in session_state is what
        # keeps the plan on screen across those unrelated reruns.
        if st.button("Generate action plan"):
            from app.agent import get_action_plan

            with st.spinner("Building your plan..."):
                try:
                    st.session_state.action_plan = get_action_plan(st.session_state.persona, loc["name"], api_key=user_api_key)
                except Exception as exc:  # noqa: BLE001
                    st.session_state.action_plan = None
                    st.session_state.action_plan_error = str(exc)
                else:
                    st.session_state.action_plan_error = None

        plan = st.session_state.get("action_plan")
        plan_error = st.session_state.get("action_plan_error")
        if plan_error:
            st.error(f"Couldn't reach the agent: {plan_error}")
        elif plan is not None:
            st.markdown(f"**{plan.summary}**")
            for item in plan.action_items:
                st.markdown(f"- {item}")
            if plan.graph_fact:
                st.caption(f"Graph fact: {plan.graph_fact}")
            st.caption(f"Grounded in: {plan.grounded_in}")
        elif "action_plan" in st.session_state:
            from app.agent import REFUSAL_MESSAGE

            st.warning(REFUSAL_MESSAGE)

with chat_col:
    st.markdown("### Ask PulseAtlas")
    if not user_api_key:
        st.info("Enter your Anthropic API key in the sidebar to chat.")
    else:
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
        question = st.chat_input("e.g. Is the current heat risk driven by El Nino?")
        if question:
            from app.agent import ask_with_contexts

            st.session_state.chat_history.append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.markdown(question)
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    try:
                        answer, _ = ask_with_contexts(
                            question, persona=st.session_state.persona, city=loc["name"], api_key=user_api_key,
                        )
                    except Exception as exc:  # noqa: BLE001
                        answer = f"Couldn't reach the agent: {exc}"
                st.markdown(answer)
            st.session_state.chat_history.append({"role": "assistant", "content": answer})

# --------------------------------------------------------------------------
# Accountability record
# --------------------------------------------------------------------------
st.markdown("### Accountability record")
st.caption("A past statement, checked against what happened")
if not user_api_key:
    st.info("Enter your Anthropic API key in the sidebar to pull a record.")
else:
    if st.button("Pull a record"):
        from app.agent import get_accountability_example

        with st.spinner("Checking the record..."):
            try:
                st.session_state.accountability_example = get_accountability_example(api_key=user_api_key)
            except Exception as exc:  # noqa: BLE001
                st.session_state.accountability_example = None
                st.session_state.accountability_error = str(exc)
            else:
                st.session_state.accountability_error = None

    example = st.session_state.get("accountability_example")
    acct_error = st.session_state.get("accountability_error")
    if acct_error:
        st.error(f"Couldn't reach the agent: {acct_error}")
    elif example is not None:
        verdict_color = CYAN if example.verdict == "called correctly" else EMBER
        st.markdown(f"**Statement:** {example.statement}")
        st.markdown(f"**Outcome:** {example.outcome}")
        st.markdown(f'**Verdict:** <span style="color:{verdict_color}">{example.verdict}</span>', unsafe_allow_html=True)
        st.caption(f"Source: {example.source}")
    elif "accountability_example" in st.session_state:
        st.warning("Nothing found in the accountability records for this.")
