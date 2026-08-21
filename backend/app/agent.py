"""The PulseAtlas agent: LangChain 1.0's create_agent over the four spoke tools.

Refusal path: the system prompt nudges the model to say when it found nothing
useful, but that's a request, not a guarantee. The actual gate is
`_best_score_from_run`, which reads the real similarity scores every tool call
returned this turn (regardless of what the model chose to say) and overrides
the answer if none clear the threshold. This is what "implemented", not just
"prompted", means for the refusal path.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from pydantic import BaseModel, Field

from app.tools import ALL_TOOLS


def _cached_system_prompt(text: str) -> SystemMessage:
    """A SystemMessage with an Anthropic cache_control breakpoint on its one
    text block. Render order is tools -> system -> messages, so this caches
    the (fixed) tool definitions together with the system prompt -- every
    request to this agent reuses that prefix instead of reprocessing it.
    Each agent below is a singleton (see the `_agent`-style globals), so the
    system prompt + tool set are byte-identical across requests -- exactly
    the case caching is for. Requires >=1024 tokens combined for Claude
    Sonnet 5 to actually cache; verify via response.usage_metadata rather
    than assuming."""
    return SystemMessage(content=[{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}])

BACKEND_ROOT = Path(__file__).resolve().parent.parent
REFUSALS_LOG = BACKEND_ROOT / "refusals.jsonl"

REFUSAL_SIMILARITY_THRESHOLD = 0.75
REFUSAL_MESSAGE = (
    "I couldn't find this in ECMWF's documentation or current forecast data. "
    "You may want to check charts.ecmwf.int directly, or rephrase your question."
)

SYSTEM_PROMPT = """You are PulseAtlas's research assistant. You answer strictly using \
information returned by your six tools, which cover ECMWF/Copernicus \
documentation, forecast data, a climate knowledge graph, and live weather:

- search_ifs_docs: technical model/methodology documentation
- search_science_blog: narrative explainer articles
- search_oscillation_data: current oscillation index readings
- search_accountability_records: past-forecast-vs-outcome comparisons
- query_climate_graph: graph facts connecting forecast systems, oscillations, \
and weather patterns to regional risk (e.g. why an oscillation matters for a \
specific place) -- pass the user's region/persona when the conversation states them
- compare_city_weather: REAL live current + 6-day-forecast weather for one or \
more named cities -- use for "which city is better to visit", "is X or Y \
hotter", travel-timing questions. Not part of the documentation corpus.

For a compound question, first list the sub-questions it implies, then call \
one tool per sub-question before composing your answer. For a city-comparison \
or travel-suitability question specifically, always call compare_city_weather \
for the cities involved AND search_oscillation_data (plus query_climate_graph \
per city, if a persona/region angle applies) -- the answer should weigh \
background oscillation risk alongside the raw forecast numbers, not just list \
temperatures.

Never answer from your own general knowledge. If your tool calls don't surface \
anything sufficiently relevant, say plainly that you couldn't find it in \
ECMWF's documentation or current forecast data rather than guessing.

Every search_*/query_climate_graph result is prefixed with its source in \
parentheses, e.g. "(papers/seas5_user_guide.pdf, p.4, https://...)" or \
"(el_nino_forecast_confidence_2026.pdf)". End every substantive answer with a \
"Sources:" line listing the distinct documents you actually drew on -- as a \
markdown link `[filename](url)` ONLY when that exact parenthetical included a \
real https:// URL, otherwise write the bare filename as plain text with no \
link syntax and no invented URL. If compare_city_weather contributed to the \
answer, list it in that Sources line as plain text "Open-Meteo (live \
forecast data)" -- never invent a filename or URL for it. Skip the Sources \
line only for a refusal (nothing found)."""

_SCORE_RE = re.compile(r"Best match similarity:\s*([\d.]+)")


def _build_model(api_key: str | None):
    """Returns a chat model for create_agent's `model` param.

    No api_key -> the model-id string, letting LangChain init from the
    server's own ANTHROPIC_API_KEY env var (unchanged single-tenant
    behavior). A caller-supplied api_key -> a ChatAnthropic instance built
    with that key explicitly, never touching os.environ -- required for a
    multi-user deployment (e.g. Streamlit) where each visitor brings their
    own key and process-global env vars would leak one user's key/agent
    into another user's session.
    """
    model_id = os.environ.get("AGENT_MODEL", "anthropic:claude-sonnet-5")
    if not api_key:
        return model_id
    model_name = model_id.split(":", 1)[1] if ":" in model_id else model_id
    return ChatAnthropic(model=model_name, api_key=api_key)


_agent = None


def get_agent(api_key: str | None = None):
    """With no api_key: the existing server-wide singleton (unchanged).
    With an api_key: a fresh, uncached agent for that key -- deliberately
    not cached across calls, so a shared server process never accumulates
    other users' keys in a module-level dict."""
    global _agent
    if api_key:
        return create_agent(model=_build_model(api_key), tools=ALL_TOOLS, system_prompt=_cached_system_prompt(SYSTEM_PROMPT))
    if _agent is None:
        _agent = create_agent(model=_build_model(None), tools=ALL_TOOLS, system_prompt=_cached_system_prompt(SYSTEM_PROMPT))
    return _agent


def _best_score_from_run(messages: list) -> float:
    best = 0.0
    for msg in messages:
        if isinstance(msg, ToolMessage):
            match = _SCORE_RE.search(str(msg.content))
            if match:
                best = max(best, float(match.group(1)))
    return best


def _log_refusal(question: str, best_score: float) -> None:
    entry = {"query": question, "best_score": best_score, "ts": time.time()}
    with open(REFUSALS_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def _text_from_content(content) -> str:
    """AIMessage.content is usually a str, but Anthropic sometimes returns a
    list of content blocks (text/thinking/citation/...) -- pull the text out."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return str(content)


def _with_context(question: str, persona: str | None, city: str | None) -> str:
    context_lines = []
    if persona:
        context_lines.append(f"User persona: {persona}")
    if city:
        context_lines.append(f"User location: {city}")
    if not context_lines:
        return question
    return "\n".join(context_lines) + "\n\n" + question


def ask_with_contexts(
    question: str, persona: str | None = None, city: str | None = None, api_key: str | None = None
) -> tuple[str, list[str]]:
    """Core agent turn, returning (answer, tool_contexts) -- the contexts are
    every ToolMessage's raw content, used by app/compare.py for RAGAS's
    faithfulness/context-precision metrics (Step 8).

    `api_key`, if given, is the caller's own Anthropic key (e.g. from a
    multi-tenant deployment) -- see get_agent()."""
    agent = get_agent(api_key)
    content = _with_context(question, persona, city)
    result = agent.invoke({"messages": [{"role": "user", "content": content}]})
    messages = result["messages"]
    contexts = [str(m.content) for m in messages if isinstance(m, ToolMessage)]

    best_score = _best_score_from_run(messages)
    if best_score < REFUSAL_SIMILARITY_THRESHOLD:
        _log_refusal(question, best_score)
        return REFUSAL_MESSAGE, contexts

    final = messages[-1]
    answer = _text_from_content(final.content) if isinstance(final, AIMessage) else str(final.content)
    return answer, contexts


def ask(question: str, persona: str | None = None, city: str | None = None, api_key: str | None = None) -> str:
    """Run the agent on `question`, enforcing the 0.75-similarity refusal gate.

    `persona`/`city`, if given, are prepended as context lines so the model's
    final phrasing can be persona-aware -- they don't change which tools exist
    or how the refusal gate is enforced. `api_key` is the caller's own
    Anthropic key, if this is a multi-tenant deployment -- see get_agent().
    """
    answer, _ = ask_with_contexts(question, persona, city, api_key)
    return answer


class ActionPlan(BaseModel):
    summary: str = Field(description="One-sentence summary of the relevant current conditions")
    action_items: list[str] = Field(description="2-3 concrete, persona-specific action items")
    grounded_in: str = Field(description="Which source(s) grounded this, e.g. 'oscillation data, ifs_docs'")
    graph_fact: str = Field(
        default="",
        description=(
            "The single clearest graph fact from query_climate_graph that grounds this "
            "recommendation, written as a short plain-English sentence -- e.g. 'El Nino is "
            "increasing drought risk in your region.' Empty string if query_climate_graph "
            "found nothing usable for this region/persona."
        ),
    )


ACTION_PLAN_SYSTEM_PROMPT = """You are PulseAtlas's action-plan generator. Given a user's \
persona and (optionally) location, use your tools to find the most relevant current \
ECMWF/Copernicus forecast, oscillation, and risk information, then produce a short, \
concrete action plan tailored to that persona.

Always call query_climate_graph (passing the user's region and persona) alongside your \
other tool calls, so the plan can be grounded in the region's specific impact chain \
(e.g. "El Nino -[:INCREASES]-> DroughtRisk -[:AFFECTS]-> your region") rather than just \
general oscillation state. Translate the clearest such fact into the graph_fact field as \
a short, plain-English, user-facing sentence -- not raw Cypher-style notation.

Never invent conditions or advice not grounded in what your tools returned -- if nothing \
relevant turns up, say so in the summary and return an empty action_items list rather \
than guessing."""

_action_plan_agent = None


def get_action_plan_agent(api_key: str | None = None):
    global _action_plan_agent
    if api_key:
        return create_agent(
            model=_build_model(api_key),
            tools=ALL_TOOLS,
            system_prompt=_cached_system_prompt(ACTION_PLAN_SYSTEM_PROMPT),
            response_format=ActionPlan,
        )
    if _action_plan_agent is None:
        _action_plan_agent = create_agent(
            model=_build_model(None),
            tools=ALL_TOOLS,
            system_prompt=_cached_system_prompt(ACTION_PLAN_SYSTEM_PROMPT),
            response_format=ActionPlan,
        )
    return _action_plan_agent


def get_action_plan(persona: str, city: str | None = None, api_key: str | None = None) -> ActionPlan | None:
    """Returns None (a refusal) if no tool call this turn cleared the similarity gate."""
    agent = get_action_plan_agent(api_key)
    location = f" in {city}" if city else ""
    question = (
        f"I am a {persona}{location}. Based on current ECMWF/Copernicus forecast and "
        "oscillation data, what should I do right now? Give me 2-3 concrete action items."
    )
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})

    best_score = _best_score_from_run(result["messages"])
    if best_score < REFUSAL_SIMILARITY_THRESHOLD:
        _log_refusal(question, best_score)
        return None

    return result["structured_response"]


class AccountabilityExample(BaseModel):
    statement: str = Field(description="The original forecast/seasonal statement, including its date")
    outcome: str = Field(description="What actually happened, including its date")
    verdict: str = Field(description="Exactly 'called correctly' or 'missed'")
    source: str = Field(description="Which accountability document this came from")


ACCOUNTABILITY_SYSTEM_PROMPT = """You extract one paired accountability example from \
PulseAtlas's accountability records using search_accountability_records: an older \
forecast/seasonal statement, paired with the later confirmed outcome, and a verdict on \
whether the statement was borne out.

verdict must be exactly "called correctly" or "missed" -- never anything else, never \
hedge. Base the verdict strictly on what the records say happened, not on general \
knowledge. If the records don't contain a clear statement-vs-outcome pair, say so in the \
statement field and leave outcome/source empty rather than inventing one."""

_accountability_agent = None


def get_accountability_agent(api_key: str | None = None):
    global _accountability_agent
    if api_key:
        return create_agent(
            model=_build_model(api_key),
            tools=[t for t in ALL_TOOLS if t.name == "search_accountability_records"],
            system_prompt=_cached_system_prompt(ACCOUNTABILITY_SYSTEM_PROMPT),
            response_format=AccountabilityExample,
        )
    if _accountability_agent is None:
        _accountability_agent = create_agent(
            model=_build_model(None),
            tools=[t for t in ALL_TOOLS if t.name == "search_accountability_records"],
            system_prompt=_cached_system_prompt(ACCOUNTABILITY_SYSTEM_PROMPT),
            response_format=AccountabilityExample,
        )
    return _accountability_agent


def get_accountability_example(api_key: str | None = None) -> AccountabilityExample | None:
    """Returns None (a refusal) if no tool call this turn cleared the similarity gate."""
    agent = get_accountability_agent(api_key)
    question = (
        "Give me one clear paired example from the accountability records: an older "
        "seasonal forecast statement and the later confirmed outcome, with a verdict."
    )
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})

    best_score = _best_score_from_run(result["messages"])
    if best_score < REFUSAL_SIMILARITY_THRESHOLD:
        _log_refusal(question, best_score)
        return None

    return result["structured_response"]
