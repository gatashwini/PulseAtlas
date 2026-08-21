import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

BACKEND_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_ROOT / ".env")

CACHE_DIR = BACKEND_ROOT / "data" / "cache"
OSCILLATION_CACHE_PATH = CACHE_DIR / "oscillation.json"

app = FastAPI(title="PulseAtlas API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Hello from PulseAtlas"}


class ChatRequest(BaseModel):
    message: str
    persona: str | None = None
    city: str | None = None


class ChatResponse(BaseModel):
    answer: str


@app.post("/chat")
def chat(request: ChatRequest) -> ChatResponse:
    from app.agent import ask

    answer = ask(request.message, persona=request.persona, city=request.city)
    return ChatResponse(answer=answer)


class ActionPlanRequest(BaseModel):
    persona: str
    city: str | None = None


class ActionPlanResponse(BaseModel):
    summary: str
    action_items: list[str]
    grounded_in: str
    graph_fact: str = ""


@app.post("/action-plan")
def action_plan(request: ActionPlanRequest) -> ActionPlanResponse:
    from app.agent import REFUSAL_MESSAGE, get_action_plan

    plan = get_action_plan(request.persona, request.city)
    if plan is None:
        return ActionPlanResponse(summary=REFUSAL_MESSAGE, action_items=[], grounded_in="")
    return ActionPlanResponse(
        summary=plan.summary,
        action_items=plan.action_items,
        grounded_in=plan.grounded_in,
        graph_fact=plan.graph_fact,
    )


class AccountabilityResponse(BaseModel):
    statement: str
    outcome: str
    verdict: str
    source: str


@app.get("/accountability")
def accountability() -> AccountabilityResponse:
    from app.agent import get_accountability_example

    example = get_accountability_example()
    if example is None:
        raise HTTPException(status_code=404, detail="No accountability example found")
    return AccountabilityResponse(
        statement=example.statement,
        outcome=example.outcome,
        verdict=example.verdict,
        source=example.source,
    )


class CompareRequest(BaseModel):
    question: str


class CompareResponse(BaseModel):
    naive_rag: str
    full_agent: str
    graph_only: str


@app.post("/compare")
def compare(request: CompareRequest) -> CompareResponse:
    from app.compare import compare as compare_impl

    result = compare_impl(request.question)
    return CompareResponse(**result)


def _check_webhook_secret(x_webhook_secret: str | None) -> None:
    """If N8N_WEBHOOK_SECRET is set, require it on write endpoints n8n calls.
    Unset (the local-dev default) means no check -- opt in for anything public-facing."""
    expected = os.environ.get("N8N_WEBHOOK_SECRET")
    if expected and x_webhook_secret != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-Webhook-Secret")


class IngestTextRequest(BaseModel):
    spoke: str
    source: str
    text: str


class IngestTextResponse(BaseModel):
    chunks_upserted: int


@app.post("/ingest/text")
def ingest_text(request: IngestTextRequest, x_webhook_secret: str | None = Header(default=None)) -> IngestTextResponse:
    """Chunk/embed/upsert one raw text document into a namespace -- used by the
    n8n "daily science-blog check" workflow (Step 9) to add newly found posts
    without a full scripts/ingest.py run."""
    _check_webhook_secret(x_webhook_secret)
    from app.ingestion import ingest_text as ingest_text_impl

    if request.spoke not in {"ifs_docs", "science_blog", "oscillation", "accountability"}:
        raise HTTPException(status_code=400, detail=f"Unknown spoke '{request.spoke}'")

    count = ingest_text_impl(request.spoke, request.source, request.text)
    return IngestTextResponse(chunks_upserted=count)


@app.post("/oscillation/cache")
def write_oscillation_cache(payload: dict, x_webhook_secret: str | None = Header(default=None)) -> dict:
    """Overwrites the cached oscillation-index JSON the dashboard reads -- used
    by the n8n "weekly Nino 3.4 / IOD pull" workflow (Step 9)."""
    _check_webhook_secret(x_webhook_secret)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OSCILLATION_CACHE_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {"status": "ok"}


@app.get("/oscillation/cache")
def read_oscillation_cache() -> dict:
    if not OSCILLATION_CACHE_PATH.exists():
        raise HTTPException(status_code=404, detail="No cached oscillation data yet")
    return json.loads(OSCILLATION_CACHE_PATH.read_text(encoding="utf-8"))
