"""Step 8: three-way comparison of retrieval strategies for one question.

(a) naive_rag   -- always searches only the ifs_docs namespace, no routing:
                   the "someone wired up one vector index and called it RAG" baseline.
(b) full_agent  -- the real Step 3 agent: routes across all five tools.
(c) graph_only  -- answers using only query_climate_graph's facts, no spoke search.

Each pipeline function returns (answer, contexts) -- contexts feeds RAGAS's
faithfulness/context-precision metrics in scripts/run_eval.py (Step 8 eval).
"""

from __future__ import annotations

import os

from app import graph as graph_module
from app.agent import _text_from_content, ask_with_contexts
from app.retrieval import search_namespace

NAIVE_NAMESPACE = "ifs_docs"

_model = None


def _get_model():
    global _model
    if _model is None:
        from langchain_anthropic import ChatAnthropic

        model_id = os.environ.get("AGENT_MODEL", "anthropic:claude-sonnet-5")
        # AGENT_MODEL is "provider:model" (e.g. "anthropic:claude-sonnet-5");
        # ChatAnthropic just wants the bare model name.
        name = model_id.split(":", 1)[1] if ":" in model_id else model_id
        _model = ChatAnthropic(model=name)
    return _model


def _simple_answer(question: str, context: str) -> str:
    prompt = (
        "Answer the question using ONLY the context below. If the context doesn't "
        "contain the answer, say plainly that you don't know rather than guessing.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}"
    )
    response = _get_model().invoke(prompt)
    return _text_from_content(response.content)


def naive_rag(question: str) -> tuple[str, list[str]]:
    context, _ = search_namespace(NAIVE_NAMESPACE, question)
    return _simple_answer(question, context), [context]


def graph_only(question: str) -> tuple[str, list[str]]:
    context = graph_module.query_climate_graph(question)
    return _simple_answer(question, context), [context]


def full_agent(question: str) -> tuple[str, list[str]]:
    return ask_with_contexts(question)


def compare(question: str) -> dict[str, str]:
    return {
        "naive_rag": naive_rag(question)[0],
        "full_agent": full_agent(question)[0],
        "graph_only": graph_only(question)[0],
    }
