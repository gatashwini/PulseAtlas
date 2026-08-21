"use client";

import Link from "next/link";
import { useState } from "react";
import { Markdown } from "@/components/Markdown";
import { fetchCompare } from "@/lib/api";
import type { CompareResult } from "@/lib/types";

const PIPELINES: { key: keyof CompareResult; label: string; note: string }[] = [
  { key: "naive_rag", label: "Naive RAG", note: "single fixed namespace, no routing" },
  { key: "full_agent", label: "Full multi-tool agent", note: "routes across all five tools" },
  { key: "graph_only", label: "Graph tool alone", note: "knowledge-graph facts only" },
];

export default function ComparePage() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<CompareResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      setResult(await fetchCompare(question.trim()));
    } catch {
      setError("Couldn't reach PulseAtlas's agent. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-6 px-6 py-8">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="font-heading text-2xl font-semibold">Pipeline comparison</h1>
          <p className="text-sm text-muted">
            One question, three retrieval strategies, side by side.
          </p>
        </div>
        <Link href="/" className="font-mono text-xs text-cyan underline underline-offset-2">
          &larr; Back to dashboard
        </Link>
      </header>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="e.g. What is the current El Nino status?"
          className="flex-1 rounded-md border border-border bg-slate px-3 py-2 text-sm text-parchment placeholder:text-muted focus:border-cyan focus:outline-none"
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="rounded-md border border-cyan/40 bg-cyan/15 px-4 py-2 text-sm font-medium text-cyan transition-colors hover:bg-cyan/25 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {loading ? "Running…" : "Compare"}
        </button>
      </form>

      {error ? <p className="text-sm text-ember">{error}</p> : null}

      {result ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {PIPELINES.map(({ key, label, note }) => (
            <div key={key} className="rounded-xl border border-border bg-slate p-6">
              <h2 className="font-heading text-base font-semibold">{label}</h2>
              <p className="mb-4 font-mono text-xs text-muted">{note}</p>
              <div className="text-parchment/90">
                <Markdown>{result[key]}</Markdown>
              </div>
            </div>
          ))}
        </div>
      ) : null}
    </div>
  );
}
