# 🌍 PulseAtlas

**A personal climate-risk decision assistant grounded in real ECMWF/Copernicus data.**

Ask it "should I worry about the heat this week" and it either answers from real
documents, real oscillation data, a knowledge graph, and live weather — or it tells you
it couldn't find an answer. It never guesses.

> **Prefer pictures over paragraphs?** There's a fully illustrated visual guide to how
> this all works: **[How PulseAtlas Thinks](https://claude.ai/code/artifact/2961904c-15cb-4a6c-9b77-d2dbbeb7e29b)**.

---

## What you actually get

- 🌡️ **A live dashboard** — hero anomaly card, 14-day forecast chart, UV/humidity/wind
  gauges, sunrise arc, a world map, and a "compare two cities" mode — all real Open-Meteo
  data, no mock numbers.
- 💬 **A research-assistant chat** ("Ask PulseAtlas") that answers strictly from what it
  actually retrieves, and says so honestly when it can't find anything.
- 🔁 **n8n automation** that keeps the oscillation readings and document corpus fresh
  on a schedule, with optional Slack/email alerts.

## The one idea worth understanding first: Naive RAG vs. Agentic RAG

A typical RAG app dumps every document into one index and always searches all of it —
whatever you ask, it retrieves the same way. PulseAtlas's chat instead gives Claude six
different tools and lets **the model itself decide** which ones a question actually
needs, calling several in sequence for a compound question.

```mermaid
flowchart LR
    subgraph naive[" Naive RAG "]
        direction TB
        NQ["Any question"] --> NIDX[("One mega-index<br/>everything blended together")]
        NIDX --> NTOP["Top-5 chunks<br/>(best guess match)"]
        NTOP --> NA["⚠️ Answer<br/>(no routing decision made)"]
    end

    subgraph agentic[" PulseAtlas's Agentic RAG "]
        direction TB
        AQ["Any question"] --> AGENT{"Claude agent<br/>reads the question first"}
        AGENT -->|"how does a model work?"| T1["search_ifs_docs"]
        AGENT -->|"current El Nino / IOD / etc?"| T2["search_oscillation_data"]
        AGENT -->|"was a forecast right?"| T3["search_accountability_records"]
        AGENT -->|"why does this matter here?"| T4["query_climate_graph"]
        AGENT -->|"which city / live weather?"| T5["compare_city_weather"]
        T1 & T2 & T3 & T4 & T5 --> AA["✅ Answer + sources<br/>(honest refusal if nothing found)"]
    end
```

A worked example — "Which city is better for travelling, Rome or Paris?" — actually
calls three of those tools in one turn:

```mermaid
sequenceDiagram
    participant You
    participant Agent as Claude agent
    participant Weather as compare_city_weather
    participant Osc as search_oscillation_data
    participant Graph as query_climate_graph

    You->>Agent: "Which city is better to visit, Rome or Paris?"
    Agent->>Weather: live forecast for both cities
    Weather-->>Agent: temps, UV, rain odds
    Agent->>Osc: any short-term oscillation risk?
    Osc-->>Agent: nothing specifically relevant (reported honestly)
    Agent->>Graph: regional risk chains?
    Graph-->>Agent: unavailable right now (disclosed, not hidden)
    Agent-->>You: structured comparison<br/>Sources: Open-Meteo (live data)
```

Nothing here is scripted per-question — the routing above is the model reading each
tool's description and deciding for itself, every time.

## How the app is split

Two systems share one frontend, and they don't talk to each other:

```mermaid
flowchart LR
    U["Your browser"]
    subgraph DASH["🌡️ Dashboard"]
        OM["Open-Meteo API"]
    end
    subgraph CHAT["💬 Ask PulseAtlas"]
        API["FastAPI backend"] --> AGENT2["Claude agent<br/>6 tools"]
        AGENT2 --> PC["Pinecone<br/>vector search"]
        AGENT2 --> N4J["Neo4j<br/>knowledge graph"]
        AGENT2 --> LW["Open-Meteo<br/>live weather tool"]
    end
    U -->|"hero, chart, gauges, map"| OM
    U -->|"chat question"| API
```

The dashboard never touches the backend — it's pure browser-to-Open-Meteo. Only the
chat goes through the agent.

## Repo layout

```
backend/            FastAPI + LangChain agent
  app/
    main.py           API routes (/chat, /action-plan, /compare, /ingest/text, /oscillation/cache)
    agent.py           System prompts, create_agent, the refusal gate
    tools.py           The 6 tools the agent can call
    retrieval.py        Plain vector search (Pinecone)
    graph.py            GraphRAG: vector search -> graph traversal -> persona filter
    live_weather.py     Real-time Open-Meteo geocode + forecast (not the document corpus)
    embeddings.py       Swappable embedding provider (HuggingFace / OpenAI)
    ingestion.py        Shared chunk/embed/upsert primitives
    compare.py          naive_rag / graph_only / full_agent, side by side
  scripts/
    ingest.py           Chunk + embed + upsert data/ into Pinecone
    build_graph.py      Seed the Neo4j domain model
    run_eval.py         RAGAS eval across the 3 pipelines
  data/                 Ingested documents, one folder per spoke
  eval/                 QA pairs + saved eval results
frontend/            Next.js dashboard + chat UI
n8n/                 Exported n8n workflows (see below)
```

## Prerequisites

- Node.js 18+ and npm
- Python 3.11+
- API keys: **Pinecone** and **Anthropic** (required); **Hugging Face** (required unless
  you switch to OpenAI embeddings); **Neo4j Aura** (optional — the graph tool degrades
  gracefully and reports "unavailable" without it, everything else still works)

## Backend setup

```bash
cd backend
uv venv .venv        # or: python -m venv .venv
.venv\Scripts\activate
uv pip install -e .  # or: pip install -e .
```

Create `backend/.env`:

| Variable | Required? | Notes |
|---|---|---|
| `ANTHROPIC_API_KEY` | Yes | Powers the agent (`claude-sonnet-5`) |
| `PINECONE_API_KEY` | Yes | Document vector store |
| `EMBEDDING_PROVIDER` | Yes | `huggingface` or `openai` |
| `HUGGINGFACE_API_KEY` | If provider is `huggingface` | Uses `BAAI/bge-small-en-v1.5` (384-dim) |
| `OPENAI_API_KEY` | If provider is `openai` | Uses `text-embedding-3-small` (1536-dim) |
| `NEO4J_URI` / `NEO4J_USERNAME` / `NEO4J_PASSWORD` | No | Enables `query_climate_graph`; omit and it just reports unavailable |
| `AGENT_MODEL` | No | Defaults to `anthropic:claude-sonnet-5` |
| `RAGAS_JUDGE_MODEL` | No | Defaults to `anthropic:claude-haiku-4-5-20251001` (eval only) |
| `PINECONE_CLOUD` / `PINECONE_REGION` | No | Default to `aws` / `us-east-1` |
| `N8N_WEBHOOK_SECRET` | No | If set, required as `X-Webhook-Secret` on `/ingest/text` and `/oscillation/cache` |

Whichever `EMBEDDING_PROVIDER` you ingest with **must** be the one you query with —
vectors from different models aren't comparable.

**Ingest the document corpus** (one-time, or after adding new docs to `data/`):

```bash
uv run python scripts/ingest.py                # all 4 spokes
uv run python scripts/ingest.py --spoke oscillation   # just one
```

**Build the knowledge graph** (optional, needs Neo4j credentials):

```bash
uv run python scripts/build_graph.py
```

**Run the backend:**

```bash
uv run python -m uvicorn app.main:app --port 8010
```

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Opens on `http://localhost:3001` by default (set `NEXT_PUBLIC_API_BASE_URL` if your
backend isn't on `localhost:8010`).

> **Known issue in some environments:** Next.js 16's Turbopack dev server can fail to
> resolve `next/font/google` (`Module not found: @vercel/turbopack-next/...`). If you
> hit this, run `npx next dev -p 3001 --webpack` instead — same app, the older bundler.

## n8n automation (optional)

Three exported workflows in `n8n/` automate the parts of the pipeline that should run
on a schedule rather than by hand:

```mermaid
flowchart TD
    W1["📅 Weekly Nino 3.4 / IOD Pull<br/>Mondays 06:00"] -->|"writes"| CACHE["/oscillation/cache"]
    CACHE -->|"read on page load"| CARD["Dashboard's<br/>Oscillation Watch card"]
    W1 -->|"hands values to"| W3["🔔 Oscillation Threshold Alert"]
    W3 -->|"if a threshold crossed"| ASK["Asks the agent<br/>to explain why"]
    ASK --> NOTIFY["Slack + Email"]
    W2["📰 Daily Science Blog Check<br/>07:00"] -->|"new posts only"| INGEST["/ingest/text"]
    INGEST -->|"embedded into"| PC2["Pinecone<br/>science_blog namespace"]
```

| Workflow | Runs | Does |
|---|---|---|
| `weekly-oscillation-index-pull.json` | Mondays 06:00 | Pulls live Niño 3.4 (NOAA ONI) and IOD (NOAA PSL DMI) readings, writes them to `/oscillation/cache`, which the dashboard's Oscillation Watch card reads and overlays on load |
| `daily-science-blog-check.json` | Daily 07:00 | Scrapes ECMWF's science blog for new posts, ingests any into the `science_blog` Pinecone namespace via `/ingest/text` |
| `oscillation-threshold-alert.json` | Triggered by the weekly pull | If Niño 3.4 or IOD crosses an alert threshold, asks the agent to explain why, then posts to Slack/email (needs your own credentials configured in n8n) |

**Run n8n locally:**

```bash
npx n8n start
```

Opens at `http://localhost:5678` — create a local owner account on first visit, then
**Workflows → Add workflow → ⋯ → Import from File** for each of the 3 JSON files. After
importing, point the weekly-pull workflow's "Execute Threshold Alert Workflow" node at
the imported alert workflow (it holds a placeholder ID until you do).

Without n8n running, the app works fine — the Oscillation Watch card just falls back to
its built-in reference values instead of live-updating ones.

## Streamlit deployment

`streamlit_app/` is a second, self-contained way to run PulseAtlas — the full dashboard
(map, chart, gauges, sun arc, destinations) plus chat/action-plan/accountability, all in
one Streamlit app. It reuses `backend/app`'s actual agent/retrieval code directly
(no HTTP hop) rather than reimplementing it.

**The key design choice:** the deployer's Pinecone/Hugging Face/Neo4j keys (retrieval
infra — cheap, not the cost driver) go in `st.secrets` as usual. The **Anthropic key
is deliberately not baked in** — every visitor enters their own in the sidebar, kept
only in that browser's session and never persisted. This is why a public deployment
doesn't put the deployer's own Anthropic billing on the line for anyone who opens the
chat. See `app.agent.get_agent()`'s `api_key` param docstring for how this stays safe
in a shared, multi-visitor server process.

**Run it locally:**

```bash
cd streamlit_app
uv pip install --python ../backend/.venv/Scripts/python.exe -r requirements.txt
../backend/.venv/Scripts/python.exe -m streamlit run app.py
```

It reads `backend/.env` automatically for local dev (same keys as the FastAPI backend,
minus `ANTHROPIC_API_KEY` — that one comes from the sidebar instead, even locally).

**Deploy on Streamlit Community Cloud:**

1. Push this repo to GitHub (already done if you're reading this from there).
2. [share.streamlit.io](https://share.streamlit.io) → New app → point it at this repo,
   branch `main`, main file path `streamlit_app/app.py`.
3. In the app's **Settings → Secrets**, paste the contents of
   `streamlit_app/.streamlit/secrets.toml.example` with real values filled in.
   **Do not add an Anthropic key here** — that's the whole point.
4. Deploy. Visitors provide their own Anthropic key in the sidebar to use the
   AI-driven sections; the weather dashboard works for everyone regardless.

## The refusal gate — the part that makes "agentic" trustworthy

Telling a model "don't guess" in a prompt is a request, not a guarantee. PulseAtlas
backs it with code: every tool result carries a similarity/confidence score, and if the
**best score across an entire turn** falls below 0.75, the model's answer is discarded —
regardless of what it wrote — and replaced with an honest refusal. This is why asking
about a made-up city, or something outside the document corpus, reliably gets "I
couldn't find this" instead of a confident-sounding guess.

## Evaluation

```bash
cd backend
uv run python scripts/run_eval.py --limit 5
```

Scores `naive_rag` / `full_agent` / `graph_only` on RAGAS's faithfulness, answer
relevancy, and context precision (context recall is available in RAGAS but not wired
in; NDCG isn't applicable without graded relevance judgments). Results save to
`eval/results/`.

## 🎨 Want the illustrated version?

The diagrams above render fine on GitHub, but if you'd rather explore this visually —
one page, illustrated, animated — see
**[How PulseAtlas Thinks](https://claude.ai/code/artifact/2961904c-15cb-4a6c-9b77-d2dbbeb7e29b)**.
