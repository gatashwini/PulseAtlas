"""Step 8: run the QA pairs through all three pipelines and score with RAGAS.

Usage:
    uv run python scripts/run_eval.py                  # eval/qa_pairs.json, all pairs
    uv run python scripts/run_eval.py --limit 5         # first N pairs only (pilot)

Writes eval/results/<timestamp>.json with per-question, per-pipeline answers,
contexts, and RAGAS scores, and prints a mean-score summary table.
"""

from __future__ import annotations

# ragas 0.3.0 eagerly imports an unused VertexAI integration that no longer
# exists at that import path in the langchain-community version this project
# needs (langchain-community 0.4.x, required by langchain 1.x / create_agent).
# Stub it out before importing ragas -- we never use VertexAI.
import sys
import types

_stub = types.ModuleType("langchain_community.chat_models.vertexai")


class _ChatVertexAI:  # pragma: no cover -- never instantiated, import-only shim
    pass


_stub.ChatVertexAI = _ChatVertexAI
sys.modules["langchain_community.chat_models.vertexai"] = _stub

import argparse  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

from dotenv import load_dotenv  # noqa: E402

BACKEND_ROOT = Path(__file__).resolve().parent.parent
QA_PAIRS_PATH = BACKEND_ROOT / "eval" / "qa_pairs.json"
RESULTS_DIR = BACKEND_ROOT / "eval" / "results"

PIPELINES = ["naive_rag", "full_agent", "graph_only"]


def run_pipeline(name: str, question: str, persona: str | None, city: str | None) -> tuple[str, list[str]]:
    from app import compare

    if name == "naive_rag":
        return compare.naive_rag(question)
    if name == "graph_only":
        return compare.graph_only(question)
    if name == "full_agent":
        from app.agent import ask_with_contexts

        return ask_with_contexts(question, persona=persona, city=city)
    raise ValueError(name)


def build_dataset(rows: list[dict]):
    from ragas import EvaluationDataset, SingleTurnSample

    samples = [
        SingleTurnSample(
            user_input=row["question"],
            response=row["answer"],
            retrieved_contexts=row["contexts"] or [""],
            reference=row["reference"],
        )
        for row in rows
    ]
    return EvaluationDataset(samples=samples)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run PulseAtlas's 3-pipeline RAGAS eval")
    parser.add_argument("--limit", type=int, default=None, help="Only run the first N QA pairs")
    args = parser.parse_args()

    load_dotenv(BACKEND_ROOT / ".env")

    qa_pairs = json.loads(QA_PAIRS_PATH.read_text(encoding="utf-8"))
    if args.limit:
        qa_pairs = qa_pairs[: args.limit]
    print(f"Running {len(qa_pairs)} question(s) through {len(PIPELINES)} pipeline(s)...")

    # --- 1. generate answers -------------------------------------------------
    per_pipeline_rows: dict[str, list[dict]] = {p: [] for p in PIPELINES}
    for i, qa in enumerate(qa_pairs, start=1):
        print(f"[{i}/{len(qa_pairs)}] {qa['question'][:70]}")
        for pipeline in PIPELINES:
            answer, contexts = run_pipeline(pipeline, qa["question"], qa.get("persona"), qa.get("city"))
            per_pipeline_rows[pipeline].append(
                {
                    "question": qa["question"],
                    "reference": qa["reference"],
                    "category": qa.get("category", ""),
                    "answer": answer,
                    "contexts": contexts,
                }
            )
            print(f"  {pipeline}: {answer[:90]!r}")

    # --- 2. score with RAGAS --------------------------------------------------
    from langchain_anthropic import ChatAnthropic
    from ragas import evaluate
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import AnswerRelevancy, Faithfulness, LLMContextPrecisionWithReference, LLMContextRecall

    from app.embeddings import get_embeddings

    # Deliberately a *different*, smaller model than AGENT_MODEL for judging:
    # avoids self-evaluation bias, is much cheaper for the ~7 judge calls per
    # sample RAGAS makes, and (unlike the Claude 5 family used for AGENT_MODEL)
    # doesn't force extended thinking, which rejects the temperature override
    # ragas's LangchainLLMWrapper sets on every call.
    judge_model_id = os.environ.get("RAGAS_JUDGE_MODEL", "anthropic:claude-haiku-4-5-20251001")
    judge_model_name = judge_model_id.split(":", 1)[1] if ":" in judge_model_id else judge_model_id
    judge_llm = LangchainLLMWrapper(ChatAnthropic(model=judge_model_name))
    judge_embeddings = LangchainEmbeddingsWrapper(get_embeddings().embeddings)
    metrics = [Faithfulness(), AnswerRelevancy(), LLMContextPrecisionWithReference(), LLMContextRecall()]

    summary: dict[str, dict[str, float]] = {}
    detailed: dict[str, list[dict]] = {}

    for pipeline in PIPELINES:
        print(f"\nScoring '{pipeline}' with RAGAS...")
        dataset = build_dataset(per_pipeline_rows[pipeline])
        result = evaluate(dataset=dataset, metrics=metrics, llm=judge_llm, embeddings=judge_embeddings)
        df = result.to_pandas()

        summary[pipeline] = {
            "faithfulness": float(df["faithfulness"].mean()),
            "answer_relevancy": float(df["answer_relevancy"].mean()),
            "context_precision": float(df["llm_context_precision_with_reference"].mean()),
            "context_recall": float(df["context_recall"].mean()),
        }
        detailed[pipeline] = json.loads(df.to_json(orient="records"))

    # --- 3. save + print -------------------------------------------------------
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / f"eval_{int(time.time())}.json"
    out_path.write_text(
        json.dumps({"summary": summary, "detailed": detailed}, indent=2),
        encoding="utf-8",
    )

    print("\n=== Mean scores ===")
    header = f"{'pipeline':<14}{'faithfulness':>14}{'answer_rel':>14}{'ctx_precision':>16}{'ctx_recall':>14}"
    print(header)
    for pipeline, scores in summary.items():
        print(
            f"{pipeline:<14}{scores['faithfulness']:>14.3f}"
            f"{scores['answer_relevancy']:>14.3f}{scores['context_precision']:>16.3f}"
            f"{scores['context_recall']:>14.3f}"
        )
    print(f"\nFull results saved to {out_path.relative_to(BACKEND_ROOT)}")


if __name__ == "__main__":
    main()
